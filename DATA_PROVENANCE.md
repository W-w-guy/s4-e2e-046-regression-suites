# 数据来源与保密（S4-E2E-046）

## 数据全部虚构

本交付件不含任何真实企业、会员或个人信息。

| 数据 | 生成方式 | 位置 |
|---|---|---|
| 会员编号 `M-0001`…`M-0050` | `app/stub.py` 里按序号取模生成 | 代码内，无外部数据文件 |
| 企业名 `ORG-DEMO` / `ORG-A` / `ORG-BIG` | 手写常量 | `app/stub.py` |
| 线索编号 `L-1`…`L-20`、代表 `R1`…`R9` | 用例内字面量 | `tools/gen.py` |
| 用例清单与耗时 | `tools/gen.py` 从 spec 与一次真实运行生成 | `data/cases_manifest.csv`、`data/durations.json` |

## 重跑即可复核

```bash
python tools/gen.py                          # 清单与用例文件按 spec 重建
python -c "import app.stub, inspect; print(len(inspect.getsource(app.stub)))"
```

## PII 扫描

交付前对整包做手机号 / 邮箱 / 身份证 / 银行卡四类正则扫描，命中数 **0**。
扫描文件数随包内文件增减而变化，不作契约；判据只认 `hits = 0`。

这条现在是**有断言支撑**的，不是空口声明：`verify.py` 的 [保密] 段断言
`scanned > 0` 且 `hits == 0`，并配一条反证（真邮箱必须被命出、Python 装饰器串
`@pytest.mark` 必须不被误判为邮箱）。对应变异 M8（正则永不匹配）与 M9
（正则放宽到误报）都必须让 verify 变红。

> 记录一次真实修正：初版 verify.py 没有 pii 断言，而本文已经写了 hits=0。
> Windows 侧因此一片绿，直到 Ubuntu 侧单独跑扫描才发现 `tools/gen.py` 里的
> 装饰器模板串 `n@pytest.mark.x` 被原邮箱正则误判（假阳性 hits=1）。已把正则
> 收紧为「local part ≥ 2 字符 + TLD 为 2~24 位纯字母」，并补上上述三条断言。

## 客户名称

交付件内不出现客户名称，统一称「会员空间平台」。
