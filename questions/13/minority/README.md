# 第十三批｜现代卢恩与 Symbolon

本批收录 5 个独立事件，卢恩 2 宗、Symbolon 3 宗。原盘或抽取结果和事前解读有公开记录，后续事实由各自当事人在论坛回报。卷面保留原记录中的符文或牌序，正逆位未注明时照实标注，附研究者自撰词义。A/B 两卷只轮换选项顺序。

历史自由答复中，4 宗可以对应到本题的某一选项，答中 2 宗，另 1 宗只给出方向性的判断。历史答手使用自由文本，严格同条件人类答卷为零。本批和第十二批均包含卢恩与 Symbolon，考查的是不同事件。第十二批的 Symbolon 是主持人揭晓的看图题，本批是当事人就现实事件发问并在事后回报。

受试卷只需所选形式下的题面文件。研究索引列出带判定事实的来源链接，供研究者和裁判查源。公开文件以 `publish_allowlist.json` 为准，论坛原件和裁判答案在本地保管。

```powershell
python -X utf8 -B bench.py verify
python -X utf8 -B bench.py paper M13-R01 --form A
python -X utf8 -B bench.py lookup M13-R01
python -X utf8 -B bench.py verify --key /path/judge_opening.json
python -X utf8 -B bench.py score --key /path/judge_opening.json submissions.json
```

答卷为题号到选项完整文字的 JSON 对象。离线工具校验外置裁判答案与加盐承诺，区分答对、答错、弃答和格式无效。
