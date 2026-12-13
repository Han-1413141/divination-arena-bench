# 23 宗现代事件的同案换盘对照

[固定名单](cohorts.json)从[第十六批](../../../questions/16/)和[第十七批](../../../questions/17/)筛选起课日期、时刻和四柱可复核的原案。沿用原版请求字节及答案承诺，不另出题。每宗保留同一段问题与选项，只更换术数、程序化盘面和相应的辅助资料。东八区标准时是假设。原帖没有提供独立的时区确认。[排盘规则与校勘](../clock_replay/)

|比较组|事件数|可同题比较的盘|
|---|---:|---|
|four|23|大六壬、时间梅花、拆补转盘奇门、小六壬时课|
|five|15|四法另加太乙时计。只取校勘通过的共同事件|
|four_without_bid_time|22|四法，剔除按开标时刻起盘的 F17Q002|
|five_without_bid_time|14|五法，剔除 F17Q002|
|original_daliuren|6|大六壬原课与四法|
|original_jinkoujue|3|金口诀原课与四法|
|original_qimen|14|奇门原盘与四法|

各组有重合。原盘按原始术数分别比较。金口诀需要原录地分与月将，不能仅据时刻替其他原案补地分。23 宗包含 19 个登记作者分组，跨帖身份未必可识别。原生六壬与奇门可能和统一重排结果部分相同。各组样本小，来源有选择偏差，不用于建立术数优劣排名。

## 本地处理

使用 Python 3.11 或 3.12，从完整仓库根目录执行。以下入口不发送网络请求，verify.py 使用合成回执。

```sh
python -X utf8 -B study_resources/clock_matched/compare.py
python -X utf8 -B study_resources/clock_matched/verify.py
python -X utf8 -B study_resources/clock_matched/compare.py --field16 /archive/f16/index.json --field17 /archive/f17/index.json
python -X utf8 -B study_resources/clock_matched/compare.py --field16 /archive/f16/index.json --field17 /archive/f17/index.json --judge /judge
```

每批用原命令出单题。索引格式同各批 summary，分别绑定两份冻结清单的摘要，文件在 [field_round16](../../../questions/16/panel.json) 和 [field_round17](../../../questions/17/manifest.json) 中。cohort 分别是 field16 和 field17。索引所在目录内存放每题的请求及原生回执。没有受理依据的未知回合保留在研究档案中，不重发。两批之间的重复服务端回执编号会被拒绝。

判分前省略 --judge。研究方完成盲审签署后才传入评分目录，分别读取 field16/opening.json、field17/opening.json。程序核对原始请求、服务端模型标识和评分册承诺。两种模型、主序和换序独立统计。每组每种术数的准确率等于正确数除以组内计划事件数，格式无效、拒答及弃答计错。该模型、该顺序的组内任何一盘缺件或待核，就不显示该组比较准确率。下游分析不得合并重叠组的分母。
