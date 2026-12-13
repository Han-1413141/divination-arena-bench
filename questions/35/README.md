# 欧洲地占原盘和同案换盘

本批新增 **13 宗**实际问事，涉及 9 个发帖账号。旧卷的 18 宗只用于对照排盘。题目涵盖寻找物品、工作、通信、居住安排及其他具体结果。每宗有一问，其中 6 道二选、7 道四选。按题目分别均匀猜测，整体正确率期望为 36.54%。

|应分别查看的题组|宗数|使用限制|
|---|---:|---|
|先贴原盘、后另帖回访|2|原帖未见编辑。仍以发帖人的回访判定|
|作者回顾，排除事后重算案|10|包括同帖补记、同日回忆和作者回顾|
|作者事后订正裁判位|1|F35R011 只供回顾分析|
|每账号取最小题号|9|与上述各行交叉。另 4 宗只用于同账号补充分析|

[纳入记录](source_index.json)按账号归组。主要看每个账号取一宗的 `one_per_author`，并列出两宗分时回访的 `separate_followup` 和排除事后改盘的 `all_except_reconstructed`。全样本还按发帖账号等权。题量很小，所有新例均非正式比赛，暂无可核冠军同问成绩。

## 原始点形和结构化排盘

[四母索引](mother_index.json)保留第 16、25、35 批共 25 宗欧洲地占和 6 宗西非原例的四母与旧题号。登记表沿用原有 `is.raml` 家族标签，分传统查看时区分两类原盘。31 组输入互不相同。旧例未再次计入题量。接入转排不改变问事时点、问题和实际结局。

- 西方盘列出四母、四女、四侄、证人、裁判、可选调解者、前十二图顺排宫位、点数、同行合成依据、同图位置、拉丁名、中文义及传统配属。
- 指定的阿拉伯地占刊例用相同四母，生成四女时倒转行向和母序。按另一版本列十六位、生成关系、器物宫名和两套印本的阿文名称。对照表不具备唯一读法的地方明确留空。
- 每张新盘按原图转录和校验。13 张原图共可见 199 个盘位。16 位全列后共 208 位，9 位由程序补列。按第二种规则换盘，原四母 52 位全部相同，其余 156 位中有 110 位点形改变。该变化只用于比较输入条件。

```sh
python -X utf8 -B field_round35/plates35.py --case G16-01
python -X utf8 -B field_round35/plates35.py --case F25R001 --profile islamic_16
python -X utf8 -B field_round35/plates35.py --mothers 2211 1212 2222 1211
python -X utf8 -B field_round35/plates35.py --figure 2121
python -X utf8 -B field_round35/exam.py lookup --case F35R002
```

## 出卷与结果

[原题](cases.json)与[冻结清单](manifest.json)对应四种输入。主条件 `native` 给出完整西方盘与参考资料，`draw_only` 只给排好的西方盘，`question_only` 只给情境和选项，`islamic_16` 给换盘和对应版本资料。每种输入另有换序，合计 104 份，均不增加事件数。模型只接收当前一题的单条用户消息，移除题号、来源和答案。两家接口用同一份材料，逐题独立进程，不开放搜索或工具。

```sh
python -X utf8 -B field_round35/verify.py
python -X utf8 -B field_round35/exam.py paper --case F35R002 --view native
python -X utf8 -B field_round35/exam.py request --case F35R002 --view islamic_16 --order reordered --provider astra --out paper.json
python -X utf8 -B field_round35/exam.py summary --receipts /archive/index.json --opening /judge/field35/opening.json
```

[回执格式](../../benchmarks/study_resources/mixed_fact_trial/)的 cohort 为 `field35`。按选项内容评分。正式评价只用首答。弃答、拒答和无效格式计零。丢失回执、模型不符、流中断或未处理完的请求留空，相关组暂不出分。保留完整输入输出、工具和非文本返回及各轮错误。公开自检使用模拟回执，未派发本批模型试卷。
