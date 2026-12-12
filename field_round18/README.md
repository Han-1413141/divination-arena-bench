# 现代小雷诺曼 · 第十八批

12 宗日常事件，单案四选一。每题只判一项实际回报。[原牌序及题面](cases.json) · [来源与使用范围](RIGHTS.md) · [出处索引](source_index.json) · [冻结清单](manifest.json) · [答案承诺](commitment.json)

|组别|数量|记录方式|
|---|---:|---|
|forum_self_report|10|德语论坛先发牌阵，随后本人回报，开放日占或周占改为单选|
|retrospective_forum_self_report|2|英语论坛寻物个案，当事人事后同时发布抽牌和结果|

每宗提供三张主牌，原帖有辅助牌、跳牌或焦点说明时一并给出。主牌、辅助牌和跳牌都带有中文牌名、核心含义和组合含义。出题程序按牌号查[36 牌表](../reference_cards/lenormand_zh.tsv)并核对题面。牌义不针对结果定制。主卷的四个正确位置各三次，另给循环换序卷。两卷分别按选项内容判分。

## 单案使用

在完整仓库根目录运行。提供给模型的只有一份 paper 输出。每个案例和顺序独立进程，关闭联网、历史会话、外部工具及其他提示。lookup 用于检查已附资料，request 只生成冻结请求文件。来源索引及原帖不得进入答题环境。

```sh
python -X utf8 -B field_round18/exam.py verify
python -X utf8 -B field_round18/verify.py
python -X utf8 -B field_round18/exam.py paper --case F18L007
python -X utf8 -B field_round18/exam.py lookup --case F18L007
python -X utf8 -B field_round18/exam.py request --case F18L007 --provider step --order reordered --out item.json
```

## 独立评分

```sh
python -X utf8 -B field_round18/exam.py score --case F18L007 --answer A --opening /judge/field18/opening.json
python -X utf8 -B field_round18/exam.py summary --receipts /archive/index.json --opening /judge/field18/opening.json
```

A 为语法示例。回执沿用[前批索引格式](../field_round17/)，cohort 为 field18，manifest_sha256 使用本批冻结清单摘要。封存全部原始收件，完成盲审签署后由裁判提供答案文件，省略 --opening 只核收件。模型与顺序分别统计本批及两个来源组准确率。分母为各组计划题数，弃答、格式无效及拒答计错。缺件或身份待核时不发布对应组准确率。模拟协议检查只验证代码。
