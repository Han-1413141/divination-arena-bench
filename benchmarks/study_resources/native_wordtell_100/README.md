# 测字百题 · native-wordtell-100-v1

本卷用同一批真实断事问题，分别测量在附字表、只给原字、去掉指定用字时的准确率。每宗计一次，换序单独出表。

## 来源和选择

[逐案定位](sources.json)覆盖五批共 103 宗。第 9、10、11、25 批分别进入 5、12、8、25 宗，第 26 批进入 50 宗。保留早期原卷，第 26 批改过范围或截止日期的 3 宗只进分卷。第 25 批的 3 道改编题随卷保留，以来源字段标明。F25Z006 在三套卷中统一改写题干，把两人对应的字留在指定字段。所有题均为公开咨询记录，结果依据发帖人的报告。

共 67 个匿名组，最大的组有 7 宗。两卷可对照[重合清单](overlap.json)。第 26 批与本卷共用 50 宗，94 对题面及请求正文一致。不同排列或不同信息条件不会增加事件数。同一模型和配置已收过的相同正文应复用原件，未决请求不重复派发。

| 条件 | 受试者可见内容 |
|---|---|
| `native` | 提问、背景、原字和同问对照字，以及按字列出的简繁、部件、部首、笔画、音读、仓颉和常用义等可用数据 |
| `glyph_only` | 提问、背景和原字，不附字表 |
| `question_only` | 保留问题与背景，移除原字和对照字字段 |

本卷实际用到 104 个不同字。[综合字表](../../../questions/26/glyphs.json)收录 110 字。去掉指定字段后，仍有 7 道题在“高考”“面试”等正常措辞里出现同形字。可用下方程序列出题号。该条件检验明确提供原字的作用，未做全字符遮蔽。

## 准确率参照

93 道是非题固定答“是”正确 49/93（52.69%），固定答“否”正确 44/93（47.31%）。加上 7 道四选题，在每题可选项中等概率抽取的期望准确率为 48.25%。全卷原序一直选 A、B、C、D 分别为 48%、49%、1%、2%，换序分别为 49%、47%、2%、2%。字母位置按选项数量分层安排，同一模型的两种顺序独立报告。

第 25、26 批中有 [55 宗可比历史答帖](historical.json)，其中 27 宗与回报结果一致（49.09%）。这是论坛明确作答的子集。不能把它当作冠军成绩，也不与未筛选的百题全卷直接比较。模型结果分别按全卷与同题子集报告。对比不同条件时按事件配对，同一提问组聚类。无效和弃答不计命中。缺收与不确定请求单列。

## 离线复现

在对应版本仓库根目录使用 Python 3.12。程序仅构造请求、解析本地回执和判分。受试者只取得单案内容，无来源和答案，禁用浏览、跨题历史与额外系统提示。

~~~sh
python -X utf8 -B study_resources/native_wordtell_100/verify.py
python -X utf8 -B study_resources/native_wordtell_100/baselines.py
python -X utf8 -B study_resources/native_wordtell_100/exam.py paper --case F09-WD-001
python -X utf8 -B study_resources/native_wordtell_100/exam.py paper --case F09-WD-001 --view glyph_only --order reordered
python -X utf8 -B study_resources/native_wordtell_100/exam.py lookup --case F09-WD-001 --view question_only
python -X utf8 -B study_resources/native_wordtell_100/exam.py request --case F09-WD-001 --provider step --out request.json
~~~

外置答案和收件只在本地裁判端使用。单题按本卷字母还原选项内容。汇总按条件、模型和顺序分开。以下命令需有相应文件。

~~~sh
python -X utf8 -B study_resources/native_wordtell_100/baselines.py --opening ../../judge/wordtell100/opening.json
python -X utf8 -B study_resources/native_wordtell_100/exam.py score --case F09-WD-001 --answer A --opening ../../judge/wordtell100/opening.json
python -X utf8 -B study_resources/native_wordtell_100/exam.py readback --case F09-WD-001 --provider step --request request.json --receipt output.sse
python -X utf8 -B study_resources/native_wordtell_100/exam.py summary --receipts index.json --opening ../../judge/wordtell100/opening.json
~~~

[原字许可](../../../questions/26/RIGHTS.md)和[旧卷依据](LEGACY.md)与[仓库声明](../../../LICENSE.md)一同使用。下载包里的来源和工具限研究使用，受试进程不可访问。发布时未测本卷模型准确率。
