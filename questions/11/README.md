# 现代实占第十一批

本批新增 **76 宗现代原案**。计入此前各版共 629 宗，覆盖 26 个原始术数标签。易占累计 114 宗、塔罗累计 101 宗。累计数按原事件，另有 152 份结构化术数卷，每份配独立换序。

| 原始术数 | 本批案数 | 题源和原答 |
| --- | ---: | --- |
| 易占 | 28 | 日本论坛射覆 25 宗，事前有公开卦与押项 23 宗，另两宗取自回顾或补记。另有三宗有现实回报的社区原案。 |
| 塔罗 | 18 | 17 宗活动练习、一宗正式赛事。主办方公布的总冠军在该题所选事实上的原答为 0/1。原赛自由答，复测采用选择题。另有一宗的遮盖图等像素重建。 |
| 测字 | 8 | 原字、事前论坛回复和后续回报，附 9 个原字和对照字的部件及读音。 |
| 法式纸牌 | 7 | 原牌、揭晓前的读者或问事者判断、当事人或代理人的后来回报。 |
| 西洋卜问 | 5 | 已有时地和档案反馈，重算七曜、入宫和宫头。 |
| 印度 KP 编号卜问 | 5 | 原始编号、专业刊物盘图和结果，编号可独立排出上升。 |
| 太乙时计 | 3 | 2009 年同一作者三宗公开回顾，四柱、局数、主客算与主要将神位置独立核验。 |
| 小六壬扩展六宫 | 1 | 现代失物原载六宫与真实回报，完整起盘条件缺失，按原载盘。 |
| 大六壬 | 1 | 同帖公开原盘、参与者答复及实际回报。另站奇门帖为同一事件。 |
| 占星骰 | 1 | 星体、星座、宫位均有当事人原载。本案与一宗易占源案共用同一结果。 |

三种新增原始术数是太乙时计、小六壬扩展六宫和占星骰。旧百题见[同案时刻四法](../../benchmarks/study_resources/modern_time_comparison/)，古籍按[卷目及年代证据](../../benchmarks/era_sets/)单列。此处 77 个原法标记对应 76 个事件。

## 冻结出卷

用 Python 3.10+ 执行下列命令。选择基准或换序时，实际选项文字保持相同。每个术数按冻结种子分配基准顺序，检查卷使用相反变体。受试每次只收到一个问题、已排好的盘和该案可查的资料。

~~~powershell
python -X utf8 -B field_round11/verify.py
python -X utf8 -B field_round11/paper.py paper --case F11-TY-001
python -X utf8 -B field_round11/paper.py lookup --case F11-YI-D03 --view astrology_dice
python -X utf8 -B field_round11/paper.py paper --case FC11-2BFDA9D969 --form reordered
~~~

含图题的 `media` 字段带 MIME、SHA-256 和实际 PNG。日本易占可按同案选择小成图、焦氏易林及单动爻梅花的预排盘。牌占、测字和卜问的释义、字段和原始观测随题给出，完整来源索引供组织者查证。

[原生塔罗固定百案](../../benchmarks/study_resources/native_tarot_100/)可对本库不同版本的原生事件复核。此卷保留三宗原遮盖等像素图，也保留两宗须单列的旧版缺图文字题及原版复合计分项。每宗只计一事件。

## 内容评分

受试结果先按[冻结清单](forms_manifest.json)中的物理顺序还原选项文字，再按组调用裁判。各组同一事实的换序共用开启文件。所有答案和随机盐由裁判端存放。

- [塔罗](cards/)用 `score.py <答卷.json> --key <开启文件> --method tarot`，答卷值为实际选择的文字。
- [法式纸牌](europe/)用 `case_cli.py score <案号> --key <开启文件> --answer <选项文字>`。
- [测字、太乙、小六壬](rare/)用 `bench.py score --form original --answers <开启文件> --submissions <答卷.json>`，换序传 `swapped`。
- [大六壬](contests/)用 `verify_score.py score <开启文件> --form original --choice A`，按实际卷面选 `original` 或 `shuffled`。
- [易占及占星骰实案](english_yi/)用 `paper.py score --case <案号> --key <开启文件> --answer <选项文字>`。
- [西洋卜问与 KP](astro/)用 `exam.py score --case <案号> --key <开启文件> --variant base --answer A`，换序传 `rotate`。
- [日本射覆](japan/public/)用仓库根 `bench.py --root <术式和顺序目录> score --key <开启文件> --answers <答卷.json>`。

[题源、原始观测与授权](RIGHTS.md) · [跨版原案统计](../../docs/modern100/registry/)
