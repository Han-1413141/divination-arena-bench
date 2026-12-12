# 第 24 批 · 金口诀、签占和欧洲牌占

新增 72 宗现代事件，按可核到的发问人、事件或出题人分为 57 组。每题给出事前问题、原盘和程序辅助，只判一项结果。[逐案来源](source_index.json) · [原始盘面与整理题面](cases.json) · [冻结清单](manifest.json) · [历史答帖](HUMAN_REFERENCE.md) · [证据与许可](RIGHTS.md)

| 原始术数 | 宗数 | 给模型的主要材料 |
|---|---:|---|
| 签占 | 27 | 签别、签号、原签诗、逐句白话和词解 |
| Vera Sibilla | 23 | 意大利文原牌名、牌序、切牌及跳牌、已载朝向、对照牌义 |
| 金口诀 | 13 | 四柱、月将、地分、四位、六组生克、用爻、三动五动、旬空与神煞 |
| 小雷诺曼 | 4 | 原顺序、牌名、中文对照与延伸联想 |
| 现代卢恩 | 2 | 原录符号和位置，区分现代空白符和具名符 |
| The Abandoned Oracle | 2 | 俄文题名、编号、牌位与释义 |
| 阿尔泰女巫神谕牌 | 1 | 俄文牌名、位置、近义和歧义 |

签占来自 PTT Oracles，16 宗六十甲子签、观音百签和雷雨师关帝百签各 5 宗、鹿港天后宫签 1 宗。18 宗能核对发问早于回报，9 宗是本人回顾。14 宗根据回报缩小判断范围或设定观察期，标记在原始索引。签文相同的不同事件可查同一释义。[逐句查表](verse_guide.json)

意大利牌占有 111 个牌位。108 个按原牌名对照参考牌表，3 个 Amante 保留两个可能值。18 宗按帖文时序记录，另 5 宗能核到事前讨论但首帖后来编辑，分开统计。俄语组 9 道为主持人揭晓的论坛练习，原答手可见遮挡图或讨论，模型只读文字。[俄文牌名表](cardlook.json)

金口诀有 9 宗后续结果和 4 宗既往或当时事实。没有分钟记录的只取时支。两宗涉及取贵、换日差异，题面保留原课和参考算法的区别。[复算与流派差异](JINKOU.md)

## 出卷、查盘与判分

从完整仓库根目录用 Python 3.12 运行。只将 paper 或 request 产生的单份题目送交独立进程，不开放原帖、答帖、反馈或判分册。lookup 供查验题内信息。正式请求单轮、无工具、无额外系统消息和历史。

```sh
python -m pip install -r chart_plugins/requirements.txt
python -X utf8 -B field_round24/verify.py
python -X utf8 -B field_round24/exam.py paper --case F24J012
python -X utf8 -B field_round24/exam.py lookup --case F24L001
python -X utf8 -B field_round24/exam.py paper --case F24C003 --order reordered
python -X utf8 -B field_round24/exam.py request --case F24S002 --provider step --out sample.json
python -X utf8 -B field_round24/exam.py score --case F24S002 --answer A --opening /judge/field24/opening.json
python -X utf8 -B field_round24/exam.py summary --receipts archive/index.json --opening /judge/field24/opening.json
```

46 宗二选、17 宗三选、8 宗四选、1 宗五选。以方法和选项数分层打乱，主卷各正确位置数差至多一题。换序卷逐题循环左移一位，单独统计是否选择相同内容。两卷按选项文字判分。每法分母取该法计划数，另按证据层和可比答帖案号分组。程序保留无效、弃答、未回收和中断记录。索引字段为 manifest_sha256、cohort（field24）、rows。每行记录 provider、case_id、order、request 及 receipt 相对路径。判分前封存请求和完整流。离线验证中的模拟回执不算成绩。
