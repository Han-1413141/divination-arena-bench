# 怎样在古籍卷与现代卷之间选题

从[原盘年代出卷器](../../benchmarks/era_sets/)选定一个时代。现代实占、现代选手对已知谜底的竞猜、现代作者事后选编的案例在同一时代中仍分组。对照人类成绩时，使用同一原问、术数、材料条件及计分标准。每次运行只交付当前一案的题面与同号辅助信息。

| 需要核对的资料 | 入口 |
|---|---|
| 赛事或实占的原问、原始盘面、时代证据 | [四个版本逐事件的年代和证据](../../benchmarks/era_sets/evidence/native/events.jsonl)、[前三版逐盘原始数据](../../sources/raw_data/field_sources/cases.jsonl)、[第三增补的原始观测](../../questions/03/catalog/observations.jsonl) |
| 古籍和另行收录的现代档案 | [逐案索引](../../benchmarks/era_sets/evidence/archives/cases.csv)。原案年代、实际采用的刊本、后人复原和允许判定的事实分别记录。 |
| 现代卷或古籍卷的匿名题面 | [分卷及离线命令](../../benchmarks/era_sets/README.md)、[两份单独的下载包](https://github.com/Han-1413141/divination-arena-bench/releases/tag/era-v1.0.0) |
| 查某一旧题在本版应归哪卷 | [赛事首测百题投影](../../benchmarks/era_sets/contest100/)、[早期 Astra 百题的逐案分类](../../benchmarks/era_sets/evidence/native/legacy_pilot.jsonl) |
| 用同一原卦换术数作答 | [按时代使用的辅助盘](../../benchmarks/study_resources/)。保留原问与事件编号，换出的盘面不增加案件数，原赛冠军分数留在原术数。 |
| 查已公开的模型答对数、分母和覆盖率 | [按时代及术数分开的成绩](../../benchmarks/era_sets/scores/)。只接受原卷已放行的判分。 |

## 例子

《明月记》中的射覆记于正治二年（1200 年）。[日本文化厅著录](https://online.bunka.go.jp/heritages/detail/134397)可核这卷日记记述的月份。[国立国会图书馆所藏 1911 年刊本第 169 页](https://dl.ndl.go.jp/pid/991253/1/90)有署日和占文，次页续述。[日本国立公文书馆藏的另一部写本](https://www.digital.archives.go.jp/item/4272823)第 25 帧可交叉核对。仓库附[三段原刊影像和 32 个盘面字段的出处](../../benchmarks/era_sets/evidence/meigetsuki/)，逐项标明古刊原载和 2004 年讲义的复原。这一案只对原书可核的实物形制计分，未取得现代赛事冠军参照，也未测得模型成绩。

现代读者对一件失物实际起卦，即使使用《周易》占辞或据《焦氏易林》换盘，原案仍登记在现代。若一份赛事卦图只有循环干支，且原问和同期见证都没有提供可核时代，先放入年代待定目录。以后找到带公历日期的原图或能定位时代的原问时，在新版本更新分类；旧考试成绩与冻结卷保持原状。

[年代判定口径](CLASSIFICATION.md) · [题源和许可](SOURCES_AND_RIGHTS.md) · [如何增加案例](../ADDING_CASES.md)
