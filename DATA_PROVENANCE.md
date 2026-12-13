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

交付前对整包做手机号 / 邮箱 / 身份证 / 银行卡四类正则扫描，
命中数 **0**。扫描文件数随包内文件增减而变化，不作契约；
判据只认 `hits = 0`。

## 客户名称

交付件内不出现客户名称，统一称「会员空间平台」。
