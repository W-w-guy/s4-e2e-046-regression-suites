# 验收证据（S4-E2E-046 回归套件分层）

四条验收标准逐条对应断言、复核命令与实际输出原文。全部输出可用
`python verify.py` 一条命令复现（约 58 秒）。

## 环境与总览

```
python --version            # Python 3.11.7
pip install -r requirements.txt
python tools/gen.py         # CASES 75 (chain 5 + contract 6 + loops loop1:12,loop2:12,loop3:11,loop4:11,sales:10 + slow 8)
python verify.py            # SUMMARY 31/31 PASS
python tools/mutate.py      # MUTATION SUMMARY CAUGHT 9 / MISSED 0 / INVALID 0 / WEAK 0
```

AC1 原文：run_suite.py --suite smoke 在测试环境 15 分钟内跑完（附计时日志）
判定方式：真跑 `--suite smoke`，断言退出码为 0、通过条数为 16（链式 5 + 契约 6 + 关键 5）、
墙钟耗时低于 900 秒，并检查 report/smoke_chain.log 里确实写了 ELAPSED 行。
复核命令：python run_suite.py --suite smoke && python verify.py
实际输出原文：[PASS] [AC1] smoke 退出码为 0 实测 rc=0
实际输出原文：[PASS] [AC1] smoke 通过 16 条（链式 5 + 契约 6 + 关键 5） 实测 passed=16 failed=0
实际输出原文：[PASS] [AC1] smoke 耗时低于 900 秒（15 分钟） 实测 elapsed=6.25s budget=900s 占用=0.69%
实际输出原文：[PASS] [AC1] 计时日志落盘且含 ELAPSED 行 日志=report/smoke_chain.log 记录耗时=1.56s
实际输出原文：[PASS] [AC1] 第二条路径：独立数日志里的 PASSED 行，与汇总行一致 日志里 PASSED 行数=16 汇总行=16

AC2 原文：删除任一用例的 case_id 后，收集阶段报错并指出文件与用例名
判定方式：在 tempfile 副本里删掉 tests/loop3/test_loop3.py 的 UAT-LOOP3-05 声明，
先反证未删时 rc=0，再断言删后 rc=4（pytest 收集错误码）、报错文本含文件路径
tests/loop3/test_loop3.py 与用例名 test_loop3_05、缺失计数恰为 1。
复核命令：python verify.py
实际输出原文：[PASS] [AC2] 未删 case_id 时可正常收集 实测 rc=0
实际输出原文：[PASS] [AC2] 删掉 1 处 case_id 后收集失败且退出码为 4 实测 rc=4（pytest 收集错误固定为 4）
实际输出原文：[PASS] [AC2] 报错文本指出文件路径 含 tests/loop3/test_loop3.py=True
实际输出原文：[PASS] [AC2] 报错文本指出用例名 含 test_loop3_05=True
实际输出原文：[PASS] [AC2] 报错计数恰为 1 个 实测缺失数=1
实际输出原文：[PASS] [AC2] 第二条路径：换一条用例再删，报错里的用例名随之改变 换用例后 rc=4 错误行报 loop1_07=True 不再报 loop3_05=True（首次确实报过 loop3_05=True）
实际输出原文：[PASS] [AC2] 两次都只报 1 个缺失，且报的是各自被删的那一条 第一次=1 第二次=1
实际输出原文：[PASS] [AC2] 全称覆盖：8 条用例逐条删除后逐个都被报出，且报出的正是被删那一条 8/8 逐条通过 逐对象读数={'UAT-CHAIN-03': 'ok', 'UAT-CONTRACT-02': 'ok', 'UAT-LOOP1-07': 'ok', 'UAT-LOOP2-04': 'ok', 'UAT-LOOP3-05': 'ok', 'UAT-LOOP4-09': 'ok', 'UAT-SALES-01': 'ok', 'UAT-SLOW-06': 'ok'}

AC3 原文：用例清单 CSV 行数等于收集到的用例数
判定方式：两条独立来源互校——CSV 文件本身的行数，与 pytest 现场 --collect-only 数出的
nodeid 数；另查 case_id 去重后仍为 75（防重复行充数）、列名恰为 5 列、耗时列 75/75 已填。
复核命令：python verify.py
实际输出原文：[PASS] [AC3] 重建用例清单后行数仍为 75（gen 幂等） gen rc=0 输出=CASES 75 (chain 5 + contract 6 + loops loop1:12,loop2:12,loo
实际输出原文：[PASS] [AC3] CSV 数据行数等于 pytest 收集数 75 条 实测 CSV=75 收集=75
实际输出原文：[PASS] [AC3] CSV 行数等于收集数（两者直接相等） CSV=75 收集=75 差=0
实际输出原文：[PASS] [AC3] 边界：差值为 0 才通过，差 1 必须判不等 实测差=0 反例 74 与 75 差=1
实际输出原文：[PASS] [AC3] case_id 无重复（去重后仍为 75） 去重后=75 总行数=75
实际输出原文：[PASS] [AC3] CSV 含 5 列 case_id/套件/框架/文件路径/最近平均耗时 实测列=case_id,suite,framework,path,avg_ms_recent 期望列=case_id,suite,framework,path,avg_ms_recent
实际输出原文：[PASS] [AC3] 平均耗时列已填充（来自上次运行） 已填 75 / 75 行

AC4 原文：4 个 worker 并发、用 pytest-randomly 打乱顺序运行 full，连续 3 次通过
判定方式：先断言不传 -n 时默认就是 4 个 worker（防默认值被改小），再连续 3 次跑
full，每次断言 75/75 通过、WORKERS=4、75 条用例各有独立 run_id（不共享执行状态）。
复核命令：python verify.py
实际输出原文：[PASS] [AC4] 不传 -n 时默认就是 4 个 worker 实测默认 WORKERS=4（期望 4）
实际输出原文：[PASS] [AC4] 连续 3 次 full 全部 75/75 通过 逐次 rc/passed/failed=1:0/75/0 2:0/75/0 3:0/75/0
实际输出原文：[PASS] [AC4] 每次都有 4 个 worker 参与 逐次 WORKERS=4,4,4
实际输出原文：[PASS] [AC4] 每次 75 条用例各有独立 run_id（不共享执行状态） 逐次 RUN_IDS=75,75,75
实际输出原文：[PASS] [AC4] 单次耗时远低于 900 秒 逐次 elapsed=4.77s,4.70s,4.59s
实际输出原文：[PASS] [AC4] 第二条路径：直接数各 worker 日志行，去重后恰好 75 条 run_id 各 worker 行数={'tsv.gw0': 18, 'tsv.gw1': 19, 'tsv.gw2': 19, 'tsv.gw3': 19} 去重后 run_id=75

## [保密] 非 AC 项：交付包 PII 扫描 hits 必须为 0

原文依据：工单【数据与保密】要求只用虚构数据、不出现真实个人信息与企业信息。
这一项不在四条 AC 里，但 DATA_PROVENANCE 里写的「命中数 0」必须有断言支撑，
否则那句话是空口声明。

判定方式：扫全包（四类正则：手机号 / 邮箱 / 身份证 / 银行卡），断言 scanned > 0
（扫到 0 个文件时 hits=0 毫无意义）且 hits == 0；另配一条反证证明正则真的有判别力
——真邮箱必须被命中、Python 装饰器串 `@pytest.mark` 必须不被误判。

复核命令：`python verify.py`

实际输出原文：[PASS] [保密] PII 扫描确实扫到了文件（scanned > 0，否则 hits=0 无意义） scanned=28
实际输出原文：[PASS] [保密] PII hits 必须为 0（包内 DATA_PROVENANCE 声明即以此为准） scanned=28 hits=0
实际输出原文：[PASS] [保密] 反证：邮箱正则能命中真邮箱，且不把 pytest 装饰器串误判为邮箱 真邮箱命中=True 装饰器串误报=False

> 为什么会有这一段：初版 verify.py 里**根本没有** pii 断言，而 DATA_PROVENANCE
> 已经写了 hits=0。Windows 侧一片绿，直到 Ubuntu 侧单独跑扫描才发现
> `tools/gen.py` 的装饰器模板串 `n@pytest.mark.x` 被邮箱正则误判（假阳性 hits=1）。
> 假阳性同样会让买家跑出 hits=1、与包内声明冲突，所以修了正则并补了这三条断言。
> 对应变异：M8（正则永不匹配）由反证那条抓、M9（正则放宽到误报）由 hits=0 那条抓。
