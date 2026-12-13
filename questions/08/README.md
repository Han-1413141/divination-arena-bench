# 现代实占第八批

本批新增 **45 宗现代实占**。其中台湾 17 宗进入同案时刻百题，两宗证据受限，另外单列。所有样本均保留实际原盘或按所载原始数据复盘。各术数和证据等级各自统计。

| 术数 | 新案 | 现实证据与可核人答 |
|---|---:|---|
| 纳甲六爻 | 19 | 台湾 PTT 原问、盘、事前回复和后来反馈。17 宗用于严格同事实比较 |
| 日本周易射覆 | 9 | 四场研究会共九项实物揭晓。原答者用同卦同六个候选，命中 2/9。未取得同条件冠军记录 |
| 签占 | 6 | 两案事前问事、四案当事人回顾。一份明确的事前人答可比，命中 0/1 |
| 塔罗 | 4 | 俄语实际藏物开题、事前原盘答和后来揭晓。保留的历史原答按选取属性命中 1/4 |
| 小雷诺曼 | 3 | 同样是有揭晓的独立藏物轮次。保留的历史原答按选取属性命中 1/3 |
| 西洋卜问 | 3 | AstroWings 执业与投稿档案，双星历核对，无可复查的事前人答 |
| 印度 KP 编号卜问 | 1 | 原刊编号盘和回访。原作者刊物回顾的时间判断命中 0/1 |

人答日期、原盘、反馈和异文的作用按来源分别记录。俄语历史原答是自由描述，现代卷为文字选择题。日本原答者来自同一身份组。四场现场比赛未留下完备的提示与隔离记录。全文、照片和盘图的公开范围及原始字段见[题源和分发范围](RIGHTS.md)。

## 直接断事和查盘

从仓库根目录使用 Python 3.10 或更新版本。

~~~powershell
python -X utf8 -B field_round8/taiwan_time/paper.py paper --case F08-PTT-01 --method liuyao
python -X utf8 -B field_round8/taiwan_time/paper.py lookup --case F08-PTT-01 --method daliuren
python -X utf8 -B field_round8/choices.py paper --group oracles --case F08-OR-001
python -X utf8 -B field_round8/choices.py list --group cards
python -X utf8 -B field_round8/astro/exam.py paper --case P08BD64 --variant base
python -X utf8 -B bench.py --root field_round8/japan/edition paper --case JY-3A81
~~~

台湾卷有 19 份纳甲六爻盘与 88 份时刻盘。传给模型的是单案题干、选项和已经排好的盘及参考字段。组间原法、题序和封存的源档各有目录。[台湾原始观测和评分](taiwan_time/README.md)

日本原卦的初爻至上爻都可查。另用同一原卦提供[小成图、焦氏易林和单动爻梅花](japan/views/)，各九题，以原问、六候选和原揭晓对照。梅花的无来源月建留空。易林一案附外字图，依原卷说明随题提供。三个辅助条件及换序与原案共用分母。[日方原案与聚类](japan/edition/clusters.json)

[同案时刻百题](../../benchmarks/study_resources/modern_time_comparison/)四法共有 100 道，五法共有 52 道。另可在含原载大六壬的扩展条件下使用 108 道或 56 道。[印度 KP 辅助卷](../../benchmarks/study_resources/kp_numbered/)用现场原编号直接排上升、十二宫、各宫子主及 A–D 代表宫，共三宗原案。

## 换序和计分

原序、换序共用同一事实答案。塔罗和小雷诺曼也保留反向牌序对照，本批实际发生牌序变化的是 3 案。每单案独立下发，不附研究索引和工具权限以外的说明。运行过程禁止联网、跨题共享历史及附加无关工具。

以下是裁判使用命令。答案开启文件由组织者另行保存。牌占、签占和台湾卷把字母映射到当卷选项文字，随后按事实内容判分。日本附卷中的每个变体有独立文件摘要，用原案事实答案判分。各证据层和各术数分别报告，缺交单列。

~~~powershell
python -X utf8 -B field_round8/choices.py score --group cards --order alternate --opening <裁判文件.json> --submissions <作答映射.json>
python -X utf8 -B field_round8/astro/exam.py score --case P08BD64 --variant rotate --key <裁判文件.json> --answer A
python -X utf8 -B bench.py --root field_round8/japan/edition score --method yizhan_recorded --key <裁判文件.json> --answers <作答文件.json>
~~~

本批暂未新增正式模型答卷或同题冠军成绩。原已发布模型结果按原冻结卷使用。[已发布准确率](../../benchmarks/era_sets/scores/)
