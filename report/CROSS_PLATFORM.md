# 跨平台实跑记录（同一份 zip，Windows 与 Ubuntu 各跑一遍）

## 传输与一致性

交付包在 Windows 侧打成 `dist/s4e2e046.zip`，用 scp 传到 Ubuntu 虚拟机（192.168.112.128），
两侧 zip 的 sha256 逐位相同：

```
1e16949b632eecf1f5e867c208336beddeae2e7b980707a146ef53454bc951aa  s4e2e046.zip
```

## 环境与依赖

| 项 | Windows 11 | Ubuntu 24.04 |
| --- | --- | --- |
| Python | 3.11.7 | 3.12.3 |
| pytest | 9.1.1 | 9.2.0 |
| pytest-xdist | 3.9.0 | 3.9.0 |
| pytest-randomly | 5.1.0 | 5.1.0 |

本单无外部数据库与服务依赖，五个业务域全部走 `app/stub.py` 接口桩。

## 结果对照

| 检查项 | Windows | Ubuntu |
| --- | --- | --- |
| sha256sum -c | 30/30 OK | **30/30 OK** |
| verify.py | **31/31 PASS**（72.8s） | **31/31 PASS**（76.9s） |
| smoke 实测耗时 | 5.71 s（预算 900 s，占 0.63%） | 5.73 s（占 0.64%） |
| full 连续 3 次 | 75/75 × 3，WORKERS=4 | 75/75 × 3，WORKERS=4（5.42/4.98/5.03 s） |
| 七套件条数 | smoke16 / loop1 12 / loop2 12 / loop3 11 / loop4 11 / sales 10 / full 75 | 同左 |
| PII 扫描 | scanned=28 hits=0 | scanned=28 hits=0 |
| mutate | CAUGHT 9 / MISSED 0 / INVALID 0 / WEAK 0 | （变异只在主平台跑，见下） |

两侧 `verify.py` 的断言条数与结论完全一致，差异只在耗时数值（机器性能差异，属预期）。

## 为什么变异测试只在 Windows 跑

`tools/mutate.py` 会把实现改坏再跑 verify，共 9 条，约 4 分钟。它的作用是证明
「断言真的咬得住」，与平台无关；两侧各跑一次并不能带来额外信息，反而拉长交付周期。
Ubuntu 侧跑的是同一份 zip 的 verify，已覆盖「代码在 Linux 上行为一致」这一项。

变异读数（Windows）：

```
[CAUGHT] M1 去掉收集期 case_id 校验 -> 5 条 FAIL
[CAUGHT] M2 smoke 不选关键用例 -> 2 条 FAIL
[CAUGHT] M3 清单去掉耗时列 -> 2 条 FAIL
[CAUGHT] M4 默认 worker 数改 1 -> 1 条 FAIL
[CAUGHT] M5 run_id 固定不变 -> 2 条 FAIL
[CAUGHT] M6 冒烟预算改 1 秒 -> 1 条 FAIL
[CAUGHT] M7 CSV 少写一行 -> 3 条 FAIL
[CAUGHT] M8 邮箱正则永不匹配（检查器失明） -> 1 条 FAIL
[CAUGHT] M9 邮箱正则放宽到会误报装饰器串 -> 2 条 FAIL

MUTATION SUMMARY CAUGHT 9 / MISSED 0 / INVALID 0 / WEAK 0 （共 9 条）
交付树未被改动：是
```

## 过程中修掉的一个真问题

初版 `verify.py` **没有** PII 断言，而 `DATA_PROVENANCE.md` 已经写了 hits=0 ——
那是一句没有断言支撑的声明。Windows 侧因这条本来就没人查，所以一片绿；直到
Ubuntu 侧单独跑扫描才发现 `tools/gen.py` 里的装饰器模板串 `n@pytest.mark.x`
被邮箱正则误判（假阳性 hits=1）。

修法两条：①把邮箱正则收紧为「local part ≥ 2 字符 + TLD 为 2~24 位纯字母」；
②在 verify 里补 [保密] 三段断言（scanned>0、hits=0、以及「正则真有判别力」的反证），
并补两条变异 M8/M9 分别验证这两种失效方向——M8 由反证抓、M9 由 hits=0 抓。
反证样例用字符串拼接构造，源码里不留完整邮箱串，否则这条反证自己会被同一扫描器命中。

## 日志

- Windows：`report/verify_win.log`、`report/mutate_win.log`
- Ubuntu：`report/verify_ubuntu.log`（含环境、sha256sum -c、完整 verify 输出）
