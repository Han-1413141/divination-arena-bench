# 现代实占第十五批

本批共 16 宗现代案例，每宗只计一个事实。11 宗西洋卜问纳入[西洋卜问固定百题](../../benchmarks/study_resources/native_western_100/)，5 宗 Vera Sibilla 单独计分。重复使用、查盘和换序均不增加事件数。累计事件见[跨版登记](../../docs/modern100/registry/)。

| 分卷 | 题面输入 | 结果依据 | 可比较的人答 |
|---|---|---|---|
| [西洋卜问](astro/source_index.json) | 10 宗据图转录，1 宗据时地重建。固定卷附行星、宫位和尊贵信息 | 占者事后记载的回访 | Taalumot 10 宗中 8 宗原断可与本题对应，命中 5/8。另 2 宗缺唯一时间判断或只有行动建议 |
| [意大利 Vera Sibilla](europe/source_index.json) | 5 个独立讨论串。保留牌序、明示的逆位及切牌，随题附[牌义](europe/card_meanings.json) | 题主另帖反馈 | 揭晓前首个可判分的非题主回答命中 4/5。限制为主要输入与原题型接近的 4 宗时命中 3/4 |

西洋原断未取得独立事前存档。意大利读者能看到题主原解或其他回帖。人答是历史资料，两组均无同条件冠军成绩。公开材料有进入训练语料的可能，研究索引及部分网址本身会暴露结果。只允许单案进程读取指定题面。研究者应把源码、索引、其他答卷、答案与模型执行环境分开。

## 离线使用

在完整仓库根目录用 Python 3.11 运行。下载包中的西洋题面沿用百题预分配的主序和换序。原来源工具 `astro/exam.py` 的 `base` 表示来源顺序，未必等于百题中的 `baseline`。

```sh
python -X utf8 -B field_round15/astro/exam.py verify
python -X utf8 -B study_resources/native_western_100/routes.py paper --case F15WH01 --order baseline
python -X utf8 -B field_round15/europe/exam.py verify
python -X utf8 -B field_round15/europe/exam.py paper --case F15-SIB-01 --order baseline
python -X utf8 -B field_round15/europe/exam.py lookup --case F15-SIB-01
python -X utf8 -B field_round15/europe/exam.py score --case F15-SIB-01 --order reordered --opening OPENING.json --key SCORE.json --answer A
```

纸牌卷含 3 道二选一和 2 道三选一。主序按选项数分别轮转，换序另移一位。答案按显示内容匹配。主序准确率等于命中数除以本组全部计划事件数，弃答和无效作答均未命中。提交状态未知须单列，未收齐不报最终成绩。换序结果独立报告。命令示例中的 A 只演示参数。评分需要持有人提供外置评分文件。[来源分层和使用范围](RIGHTS.md)
