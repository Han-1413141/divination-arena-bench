# 波兰卢恩工作坊的 40 宗事实题

这批题目对应 2010 年 4 月至 2011 年 11 月 EzoForum 工作坊的 40 个主题。每场只取一个有真值反馈的具体问题，如来客人数、物品种类和出行地点。事件在发题时已经发生。出题人知道答案，答题者在揭晓前抽符并作答。原始事实依据是当事人的公开自述。

## 优胜者在同一问上的表现

16 场能核对唯一优胜者和对应原答。按本卷抽取的一问重评，**3/16 命中，准确率 18.75%**，来自 7 个答题账号。原主持按整场多问、接近程度等评出优胜者。这里要求选定结论，多个互斥猜测中碰到真值也计错。因此，18.75% 只用于本卷这 16 问的对照。原论坛没有公布按本卷口径计算的冠军正确率。本卷不属于协会正式比赛。

- 8 场由原帖直接点名，1 场由计分规则和单独表彰确定。另 5 场逐一核对称呼变格、简称和上下文，2 场靠答卷细节及后续回复对应。
- 另外 24 场包括指定接办 10 场、评为最佳 8 场、并列 1 场、仅祝贺 1 场、普通参与者 4 场。这些场次只进入事件题库。
- [优胜者题号](human_reference.json)和[逐题评分要求](rubrics.json)随卷固定。模型同问准确率在 `same_winner_items` 中单列。原答人可看到整场题目、其他楼层，且亲自抽符。模型只看到一个子问和当时选用的符列，双方的输入条件不同。
- [来源表](source_index.json)保留角色、原楼、抽符时间、编辑时点和揭晓时间。16 个主持账号和 12 个答题账号通过重复参与连成 1 组。逐场成绩同时附按出题者和答题者分别等权的准确率，不据此估计 40 个相互独立人群的统计误差。

## 三种独立输入

原始记录合计 121 个符位，其中 30 个明确逆位、91 个未注明方向。未注明方向的符不自动转为正位。程序按原位置列符名、序位、组别、含义、引申及方向说明。原帖对部分对称符标了逆位时，保留该标记并提示所用义表是否另设逆义。另有一场使用现代空白符。

|条件|内容|事件数|
|---|---|---:|
|native|原符及自动整理的逐位资料|40|
|draw_only|原符及记录方向|40|
|question_only|只给问题和术数名|40|

[120 份冻结题面](manifest.json)只对应 40 个事件。主测用 native。两种对照均需独立启动，禁止共享历史。开放题不设可交换位置的字母选项。受试接口只接收单条用户消息，不接触网页、题库文件、其他技能、原帖、真值、评审或其他答卷。

```sh
python -X utf8 -B field_round34/exam.py paper --case F34P20999 --view native
python -X utf8 -B field_round34/exam.py lookup --case F34P20999
python -X utf8 -B field_round34/exam.py rune Othala --direction reversed
python -X utf8 -B field_round34/exam.py request --case F34P20999 --view native --provider step --out step-input.json
python -X utf8 -B field_round34/verify.py
```

## 判分

正式请求保留原始输入和响应、逐段可见文字、工具和非文本内容、错误及中断。首答和补答分开。受理情况不明或评审尚有分歧时，不发布全卷准确率。两名评审独立签审。分歧由第三人裁定，依据为封存的事实及公开的评分条件。仅最终结论计分。详见[签审说明](../field_round27/OPEN_GRADING.md)。

```sh
python -X utf8 -B field_round34/exam.py inventory --receipts /archive/index.json --provider astra --view native
python -X utf8 -B field_round34/exam.py prepare --receipts /archive/index.json --provider astra --view native --opening /judge/field34/opening.json --out review.json
python -X utf8 -B field_round34/grade_signed.py --receipts /archive/index.json --provider astra --view native --opening /judge/field34/opening.json --review review.json --votes /review/votes.json --trust /review/trust.json --trust-sha256 TRUST_SHA256
```

本版通过离线协议检查。没有新增受试模型成绩。
