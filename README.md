# 回归套件分层：冒烟、闭环与全量三档及用例清单（S4-E2E-046）

一套可直接跑起来的 pytest 回归工程：七个套件入口、用例清单 CSV、收集期强制
`case_id` 绑定。全部为虚构数据与接口桩，不连任何真实系统。

## 环境

```
Python 3.11+
pip install -r requirements.txt      # pytest / pytest-xdist / pytest-randomly
```

## 跑起来

```bash
python tools/gen.py                    # 生成用例文件与清单（幂等）
python run_suite.py --suite smoke      # 发版闸门，约 5.5 秒
python run_suite.py --suite loop1      # 单个闭环
python run_suite.py --suite full       # 全部用例，4 worker 并发
python verify.py                       # 四条 AC + 保密项自检，共 31 条断言（约 75 秒）
python tools/mutate.py                 # 变异测试 9 条（约 4 分钟）
```

## 自检覆盖

`verify.py` 共 31 条断言：AC1 5 条、AC2 8 条、AC3 7 条、AC4 6 条，
另加 [范围] 2 条（七套件独立跑通、顺序确实被打乱）与 [保密] 3 条
（PII 扫描 scanned>0 且 hits=0，并配一条「正则真有判别力」的反证）。

`tools/mutate.py` 有 9 条变异，覆盖收集期校验、套件选择、清单列、worker 默认值、
run_id 唯一性、预算阈值、CSV 行数，以及 PII 扫描器的两种失效方向
（正则永不匹配 / 正则放宽到误报）。每条都必须让 verify 变红；
MISSED、INVALID、WEAK 任一非零即整体失败。


## 七个套件与时间预算

| 套件 | 内容 | 用例数 | 实测耗时 |
|---|---|---|---|
| `smoke` | 链式冒烟 5 + 契约基线 6 + 每条闭环 1 条关键用例 5 | 16 | 5.5 s |
| `loop1` | 会员数据闭环 | 12 | 3.8 s |
| `loop2` | SOP 闭环 | 12 | 3.8 s |
| `loop3` | 需求成交闭环 | 11 | 3.9 s |
| `loop4` | 小程序回流闭环 | 11 | 3.9 s |
| `sales` | 招商闭环 | 10 | 4.0 s |
| `full` | 全部用例（含 `slow` 标记） | 75 | 3.9 s |

`smoke` 的预算上限是 **15 分钟**，实测 5.5 秒，占预算 0.61%。

## 三个设计取舍

**① 链式冒烟串行、其余并发。** `smoke` 分两段执行：先 `-n 0` 串行跑
`tests/smoke`（链式 5 步有先后依赖），再 `-n 4` 并发跑契约基线与关键用例。
把链式冒烟也塞进并发会让步骤间状态互相踩。

**② 缺 `case_id` 就在收集阶段报错。** `tests/conftest.py` 的
`pytest_collection_modifyitems` 逐条检查，缺一个就 `raise pytest.UsageError`，
退出码 4，报错文本带文件路径 + 用例名 + nodeid。不是运行时跳过、不是打警告。

**③ 耗时列是真实跑出来的。** `tests/conftest.py` 在 teardown 记每条用例耗时，
`run_suite.py` 汇总成 `data/durations.json`，`gen.py` 再写进清单 CSV。
默认**不刷新**这份数据（`--record-durations` 才刷新）——它是被校验和覆盖的
交付数据，每次运行都变会让买家跑一遍就校验和不一致。
