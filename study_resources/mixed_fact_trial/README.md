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
