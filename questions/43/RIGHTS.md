# 日本论坛原盘和查表依据

## 问事与反馈

[开放题原始索引](open/source_index.json)和[选择题原始索引](source_index.json)分列原题、首份合格盘、答复、首次揭晓和文字揭晓。在 2026 年 12 月 13 日复核先前保存的 5ch 旧档快照，依据原始 HTML 的 SHA-256、主题号、楼号、页面显示的当地时间和正文定位。同一主题不同楼层共用一个页面摘要。原始网页按 CP932 解码，字符损坏或卦爻冲突时不擅自补字。复制链接可能因旧站迁移或区域限制失效。

本批通过论坛主题号与原题楼号比对前批，材料来自已取回的 21 个主题，其中 9 个提供本批事件。按已核出的题主关联分 13 组。未查到论坛全文、署名信息、图片或现代解说的再发行许可。公开题面为匿名中文改写，附识别原始卦画所需的卦名、爻位、方向、文字简记和时间定位。公开的早年讨论有被检索、转载及训练收录的可能。现存档案无法恢复全部历史编辑状态。原书、论坛和本项目各有各的使用范围。

- [发题示例](https://kako.5ch.io/test/read.cgi/uranai/1180881855/448)给出题主的卦。[首次答者](https://kako.5ch.io/test/read.cgi/uranai/1180881855/450)另投一卦。第 460 楼只给盘，直至第 483 楼才在追加提示后交名称。[题主揭晓](https://kako.5ch.io/test/read.cgi/uranai/1180881855/486)在两份回答之后。
- [站台问题](https://kako.5ch.io/test/read.cgi/uranai/1192190234/915)保留题主给出的穿戴品提示。另一道照片题在[第 362 楼](https://kako.5ch.io/test/read.cgi/uranai/1275305109/362)先发图片，按该时刻截断，核验另用第 363 楼文字。
- [八面骰解释](https://kako.5ch.io/test/read.cgi/uranai/1437566381/47)逐项列出六次所得爻卦与爻位关系。[早期做法](https://kako.5ch.io/test/read.cgi/uranai/1149467508/48)也以乾坤为老阳、老阴。仅对记载了完整六个爻卦的题目做交叉验证。第 7 题以原列两套卦画确定本卦和之卦。第 16、17 题均明列中卦与最终之卦，[一例](https://kako.5ch.io/test/read.cgi/uranai/1407075865/561)可追到原答。
- [附盘登记](reader_boards.json)按交出明确判断的先后排列，保留报盘楼号、最终判断楼号、盘面、此前可见判断和追加信息标记。均在揭晓前。同题的原盘再答不另算。主问为 9 号的讨论中还包含另一题的事后解释，已从受试文本移除。论坛时刻只作先后凭据，未替代起卦时刻。

## 经文、程序与许可

《周易》经文依此前核对过的[卦辞](../community/engine/yizhan_judgments.py)与[爻辞](../community/engine/meihua_zhouyi.py)简表。原著公版，转录贡献者及上游许可见[此前版本权利说明](../../LICENSE.md)。两套卦变程序交叉核对爻位与爻数。按[《易学启蒙》相应条文](../../benchmarks/study_resources/qimeng_100/)整理变占参考，只给经文，不用题主的解释。小成图采用八宫布图，梅花只取单动爻体用互变，均为研究者的同案复排。原答者实际用何流派按原记录处理。

[本批 19 处林辞](yilin_sources.json)只包含这 18 个答者主盘和题主另给的一盘。底本为文渊阁四库全书本，旧题汉焦赣撰。数字录文署名 Kanseki Repository（漢籍リポジトリ）及 KR3g0029 录入者，取自[四卷固定提交](https://github.com/kanripo/KR3g0029/tree/764e995ce74aa249081918ca1b0c23bbca62bec8)，上游录文按 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 使用。逐卷核对字节摘要，按本篇同卦先列、其余之卦依文王序排列定位。保留原字形和行数，另作合并折行、去夹注及排版标记的版本。19 个目标栏均同名或仅异体，无外字占位符。详见[上游授权和整理说明](../../benchmarks/paired/RIGHTS_YILIN.md)及[查表程序](../../benchmarks/study_resources/hexagram_views_by_source/engine/yilin_witness.py)。
