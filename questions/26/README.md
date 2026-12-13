# 第 26 批 · 现代测字 53 宗

本批从 DestinyNet 测字版整理 53 个独立主题，含 36 个匿名提问组。48 道是非题和 5 道四选题各提供原序、换序两版。标准答案来自提问者后续报告。以题干中限定的事件和期限计分，只看答中的比例。

- [逐案原始字段](cases.json)保留电子输入的原字、同问其余用字和可核对的背景。原字不作简繁转换。没有笔迹的题不推定书写过程。
- [来源索引](source_index.json)分别给出原问、回报、答帖定位及时间。部分本地日期与索引 UTC 日期跨日。研究者可沿链接核对，答题进程只能取得单案题面。
- [字形、音读和常用义](glyphs.json)覆盖本批及配对百题所需字形。字典笔画、部首、部件和简繁信息按字查询，中文短释只列日常用法，不给出预测。
- [数据卡](DATA_CARD.md)列出筛选和原答统计。[来源与许可](RIGHTS.md)说明原文使用范围。[测字百题](../../benchmarks/study_resources/native_wordtell_100/)使用其中 50 宗，跨卷按同一事件处理。

## 运行

在同版本仓库根目录用 Python 3.12 运行。题册和冻结请求均可离线生成。每条 `request` 只写一个新文件。

~~~sh
python -X utf8 -B field_round26/verify.py
python -X utf8 -B field_round26/characters.py 學 會
python -X utf8 -B field_round26/exam.py paper --case F26Z001
python -X utf8 -B field_round26/exam.py lookup --case F26Z001
python -X utf8 -B field_round26/exam.py request --case F26Z001 --order reordered --provider astra --out request.json
~~~

有外置裁判册时，在裁判进程执行以下命令。答卷仅输入选项字母或完整内容。字母先映射到本卷选项，再比对所选内容。

~~~sh
python -X utf8 -B field_round26/exam.py score --case F26Z001 --answer A --opening ../../judge/field26/opening.json
python -X utf8 -B field_round26/exam.py summary --receipts index.json --opening ../../judge/field26/opening.json
~~~

[冻结清单](manifest.json)绑定原序、换序、外置答案和两款模型的请求正文。公开检查使用模拟回执。发布本卷时尚无本批模型得分。
