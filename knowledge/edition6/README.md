# 占卜知识题库第六卷

本卷收录两门术数的 80 道四选一题，检验模型能否据指定版本读懂原文、区分相近条目、推导结论和核对记录。每个科目分别计算准确率。题中的记事、人物和投掷练习只用于理解文献，现代实占的案例数保持不变。

| 题号 | 科目 | 题量 | 取材与分组 |
| --- | --- | ---: | --- |
| KJL001–040 | 焦氏易林 | 40 | 文渊阁《四库全书》本四卷，每卷 10 条。40 个本卦篇，各取一条林辞 |
| KZC001–040 | 占察木轮 | 40 | 《占察善恶业报经》卷上。三种木轮、记录方法与果报表共用一卷，整卷同组 |

每科理解、辨析、推理、应用各 10 题。每题有主序和换序两种题面，四个选项均换位。每科每种顺序中，四个位置各有 10 道题的正确项。随机选择的期望准确率为 25%。只选最长的选项并在同长时随机选择，《焦氏易林》的期望准确率为 25.42%，占察木轮为 28.33%。同一原文的异本、改写和换序题共用留出组。按书留出时只有两部独立著作。

[公开题面](cases.json) · [逐题定位](sources.json) · [取材与校勘](SOURCES.md) · [评分和收件](SCORING.md) · [简单基线](baselines.json) · [试卷摘要](manifest.json)

## 查看单题

在仓库根目录或发行包解压目录运行。仅需 Python 3.12 或 3.13。以下命令只在本地出题。

```sh
python -X utf8 -B knowledge/edition6/exam.py paper --case KJL028 --order main
python -X utf8 -B knowledge/edition6/exam.py paper --case KJL028 --order reordered
python -X utf8 -B knowledge/edition6/exam.py request --case KZC038 --order main --provider astra --out astra.json
python -X utf8 -B knowledge/edition6/exam.py request --case KZC038 --order main --provider step --out step.json
python -X utf8 -B knowledge/edition6/verify.py
```

发行包内 `papers/main/` 和 `papers/reordered/` 各有 80 份独立题面。正式测评每个进程只接收一个请求。原文、题源、同卷其他题、实占查表和答案都不进入请求。主序首答计分，换序单列一致率。每道题按所选内容评分。公开验证使用模拟响应，当前无正式模型成绩。

## 统计解读

占察木轮 40 题只对应一个卷内来源组，按题计算的准确率描述该卷覆盖的内容。用出处推断泛化时，不能把这组题当成 40 份独立文献。公开古籍存在训练语料重合的可能。报告分别给出题级和来源组等权结果。
