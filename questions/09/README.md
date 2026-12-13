# 现代实占第九批

本批新增 **40 宗现代断事案**。每个案件对应一个可判事实，现有研究登记累计 507 宗。换序、图像与文字条件以及换盘均沿用原案。模型收到预排盘、原观察和必要解释，只需断事选答。

| 原法 | 新案 | 原结果与历史人类参照 |
|---|---:|---|
| 日本周易射覆 | 23 | 12 场现场研究活动。同一位参与者见同卦同六个候选，按揭晓命中 3/23。四类盘均可出卷。 |
| 测字 | 5 | 原字、事前论坛答与同账号后来反馈。5 题归 4 个当事人组，论坛回复身份与道具未独立核定。 |
| 时家奇门 | 4 | 元亨普通实占，有原载四柱和时刻、事前回帖和后来反馈。4 宗共用四法，2 宗另有太乙。 |
| 西洋卜问 | 3 | 有问时时地、回访的执业与投稿档。按原时地和已注明的宫制重排。 |
| 印度 KP 编号卜问 | 3 | 有原报数、原盘和刊物回访。两份明确的日期判断按原刊记录相合 1/2。 |
| 正式塔罗比赛 | 2 | 有原开题、官方揭晓、赛前原牌和冠军答卷。冠军这两题 0/2。两题挡图允许用自制纯色 PNG 逐像素复现。 |

原赛第一轮的三道三选一，冠军原答为 1/3。入选两道由能否等价复现遮盖图确定。第三题的原遮盖底边留有底图像素，独立保留为未收录的候选。官方 26.83 分为全赛综合积分，原题准确率按同一事实另外计算。模型复测使用中文题面和预给的冠军原牌。原赛用俄文，并允许自行抽牌及使用工具。[原赛总榜](https://10tarot.org/index.php?/topic/273-itogi-konkursa-oko-saurona/#comment-5516) · [题源和许可](RIGHTS.md)

## 出卷与评分

从完整仓库根目录使用 Python 3.10 或更新版本。管理员向模型下发单案及当前术数相关工具。事件、榜单、原帖和揭晓的索引仅供研究者核查。

~~~powershell
python -X utf8 -B field_round9/verify.py
python -X utf8 -B field_round9/tarot_competition/edition_cli.py issue D09-F8D1 --form A
python -X utf8 -B field_round9/wordtell/glyphs.py paper --case F09-WD-001 --order alternate
python -X utf8 -B field_round9/time/paper.py paper --case F09-QM-01 --method qimen_time
python -X utf8 -B field_round9/astro/exam.py paper --case P09ACB1 --variant base
python -X utf8 -B bench.py --root field_round9/japan/edition paper --case J9-018DD6B3
python -X utf8 -B bench.py --root field_round9/japan/views/xiaochengtu/reordered paper --case J9-018DD6B3
~~~

本批 23 宗日本射覆每案可借同一原卦换成小成图、单动爻梅花和焦氏易林。69 份换盘主序另有 69 份选项对照。梅花未见原始月建的场次不代填。易林使用[有许可的固定校录](japan/views/yilin_sources.json)。现场答者的 3/23 归属原易占，不沿用到三种程序条件。

测字按原始电子字形提供 Unicode、部首、总画数、读音、仓颉、可核简繁对应和结构顺序。字典笔画与笔迹分别记录。五题均是电子输入字，未生成手写轨迹。[测字字形参考来源](wordtell/GLYPH_SOURCES.md)

塔罗两题提供同像素图像条件和含尺寸、RGB 的文字条件。两者各有 A/B，预先冻结。托特牌义、星座十度段及宫廷元素已按牌组区分，每次只列本案用到的牌。[图文材料与接口格式](tarot_competition/MULTIMODAL.md)

四宗奇门原问分别预排时家奇门、大六壬、小六壬和梅花时间法，两宗补太乙，共 18 份时刻盘。[元亨时刻卷](time/) 海外卜问中三宗 KP 并入[编号重排](../../benchmarks/study_resources/kp_numbered/)，现有六宗，均从原报数独立求上升。

## 裁判端

选择题依当卷内容评分。原序与换序的候选语义及答案一致。加盐开启文件只交裁判，由各评分命令校验承诺。未送达、无效、弃答和错误分别留存，单案运行无附加系统指令、联网或跨题历史。

~~~powershell
python -X utf8 -B field_round9/tarot_competition/edition_cli.py score <作答内容映射.json> <裁判开启.json>
python -X utf8 -B field_round9/wordtell/glyphs.py score --case F09-WD-001 --order alternate --opening <裁判开启.json> --choice A
python -X utf8 -B field_round9/time/paper.py score --case F09-QM-01 --method taiyi --opening <裁判开启.json> --choice A
python -X utf8 -B field_round9/astro/exam.py score --case P09ACB1 --variant rotate --key <裁判开启.json> --answer A
~~~

已冻结的四法百题仍按[第八批相同题卷](../../benchmarks/study_resources/modern_time_comparison/)使用。本批未产生新的正式模型成绩。[已发布准确率](../../benchmarks/era_sets/scores/)
