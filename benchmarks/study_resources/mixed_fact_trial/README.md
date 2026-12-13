# 现代断事实验｜跨术数固定百题

从第十至第十二批的 158 宗候选中冻结 100 个独立现代事件，覆盖 16 类术数。各模型使用同一组事件、同一原生盘和参考资料。正式成绩按术数分别计算。每案冻结基准和换序两份，程序校验只有选项位置改变。另列 1 宗原始 PNG 案，仅用于支持图像的 Astra 条件。

| 设计 | 数量 |
| --- | ---: |
| 文本独立事件 | 100 |
| 首批计划事件 | 24 |
| 文本模型与顺序组合 | 400 个冻结请求体 |
| Astra 图像附录 | 1 宗、2 个冻结请求体 |

Astra 使用 `gpt-6.2-astra` / `max` 和 Responses 请求格式。Step 使用 `step-5` / `high` 和 Chat Completions 请求格式。每题一条用户消息，预排盘和允许的助查数据在消息内，两条路线均无工具配置。运行时须每题、每模型独立进程。题量表是冻结设计，实际收件数以正式记录为准。

## 复现

在仓库根目录运行。

```text
python -X utf8 -B study_resources/mixed_fact_trial/trial.py verify
python -X utf8 -B study_resources/mixed_fact_trial/verify_readback.py
python -X utf8 -B study_resources/mixed_fact_trial/trial.py paper --case RN-3EDAE986C9B2 --order baseline
python -X utf8 -B study_resources/mixed_fact_trial/trial.py lookup --case RN-3EDAE986C9B2 --order baseline
python -X utf8 -B study_resources/mixed_fact_trial/trial.py request --case RN-3EDAE986C9B2 --order baseline --provider astra --out request.json
python -X utf8 -B study_resources/mixed_fact_trial/readback.py --case RN-3EDAE986C9B2 --order baseline --provider astra --wire-request request.json --native-reply reply.sse
```

`--out` 写入与冻结 SHA-256 一致的字节，并在目标已存在时报错。收件程序读取已归档的原生回执，核对请求摘要，提取模型状态、可见文字及对应的选项内容。原生字节、非文本段、工具事件、错误和中断记录由正式运行入口逐次归档。回执提取会保留截断前可读的文字。评分由裁判使用来源组的冻结开启文件完成。合成回执测试只覆盖协议行为。

正式派题资格记录在 [冻结清单](manifest.json)。它包含逐案来源版、隔离评分组、冻结助查数据摘要和两种请求格式的字节摘要。

## 出分

裁判先按原题组兑现答案承诺，完成本轮签审。将同一批的收件和已裁决判定各编成一个 JSON 对象，包含 `manifest_sha256`、`cohort` 和 `rows`。两份索引的每行均含 `provider`、`case_id`、`order`。收件行另外含原始请求和原生回执文件的 `request`、`receipt` 路径，相对收件索引定位。判定行另外含 `receipt_sha256`、`option_content` 和 `status`。有效选择保留选项原文，裁判填 `correct` 或 `incorrect`。无效、弃答、拒答没有选项原文，`option_content` 为 null。给定回执不足以归属到冻结受试模型、缺少终止或内容判断待审时保留进度状态。

```text
python -X utf8 -B study_resources/mixed_fact_trial/accuracy.py --cohort first24 --receipts receipts.json --judgments judgments.json
python -X utf8 -B study_resources/mixed_fact_trial/verify_accuracy.py
```

一个术数的某模型和顺序所计划的题均进入裁决后，才输出准确率。同卷两模型比较亦以该术数和顺序的共同题为分母。换序检查用同案的选项原文，与主卷准确率无关。报告程序复验请求、回执、选项文字和裁判记录的一致性，裁判签名、来源答案的核验在原组评分步骤完成。
