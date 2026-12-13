# 第 28 批 · 西比拉牌 36 宗

这 36 宗来自意大利 Cuori & Fiori 的[西比拉讨论区](https://cuorifiori.forumattivo.it/f6-sibille-corti-d-amore-1)。提问时间为 2011 年 5 月至 2023 年 5 月。每案提供一次原始问事的牌序、问题、选项和按位置整理的参考资料。答案以当事人或代问人的回访为准。

- [逐题匿名原始字段](cases.json)有 198 个牌位，含明确正位 10 个、逆位 7 个，另 181 个未注明方向。保留切牌、重抽和分组。
- [来源索引](source_index.json)按题号给出问题、回复与回访的日期和原楼定位，链接会打开含结局的讨论页，须与答卷隔离。
- [数据卡](DATA_CARD.md)记录适用范围和人类对照。[来源与许可](RIGHTS.md)列出牌版、原帖和项目整理内容的区别。
- [西比拉百题](../../benchmarks/study_resources/native_sibilla_100/)从七批 108 宗里选 100 宗，其中 29 宗来自本批。题号保留原采集批次前缀，F26S 与第 26 批的测字卷没有重复。

## 运行

在同版本仓库根目录用 Python 3.12 运行。题册和冻结请求均可离线生成。每条 `request` 只写一个新文件。

~~~sh
python -X utf8 -B field_round28/verify.py
python -X utf8 -B field_round28/plates28.py Belvedere --orientation reversed
python -X utf8 -B field_round28/exam.py paper --case F26S001
python -X utf8 -B field_round28/exam.py lookup --case F26S001
python -X utf8 -B field_round28/exam.py request --case F26S001 --order reordered --provider astra --out request.json
~~~

有外置裁判册时，在裁判进程执行以下命令。答卷仅输入选项字母或完整内容。字母先映射到本卷选项，再比对所选内容。

~~~sh
python -X utf8 -B field_round28/exam.py score --case F26S001 --answer A --opening ../../judge/field28/opening.json
python -X utf8 -B field_round28/exam.py summary --receipts index.json --opening ../../judge/field28/opening.json
~~~

[冻结清单](manifest.json)绑定原序、换序、外置答案和两款模型的请求正文。公开检查使用模拟回执。发布本卷时尚无本批模型得分。
