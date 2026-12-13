# 现代实占第十四批

本批新增 17 宗现代事件。西洋卜问 14 宗，小雷诺曼 3 宗。逐术数计算准确率，古籍与年代待定记录使用既有分卷。每宗有一个可按来源反馈判定的结果，冻结基准和换序题面共 34 份。

| 术数 | 来源与助查 |
| --- | --- |
| 西洋卜问 | 11 宗从公开的当地时刻与城市复算，9 宗有正文上升点对照。另 3 宗从原图转录七曜和十二宫尖。卷面给出宫尖、行星入宫、与下个宫尖的距离、尊贵状态及互容。 |
| 小雷诺曼 | 3 宗有事前牌序、事前答复和当事人另发的事后结果，两宗来自英语社区，一宗来自西语论坛。卷面保留原牌位、组合与隐藏牌，并附本题牌义。 |

西洋卜问有 13 宗事后公开的执业案例。另 1 宗由作者记载曾在事前发表，现可核到的是后来重刊。小雷诺曼的结果来自当事人公开回报，现无独立机构出具的结果记录。上述材料没有正式比赛的同卷人类冠军准确率。[盘面来源和许可](RIGHTS.md)

## 出卷和判分

用 Python 3.12 在仓库根目录运行。只把当次单案题面和允许的牌义或盘面助查交给受试。源索引和答案开启由研究者保管。每题单独进程，换序卷用于检查选项位置。

~~~text
python -X utf8 -B field_round14/paper.py verify
python -X utf8 -B field_round14/paper.py paper --case W14A1CB --form baseline
python -X utf8 -B field_round14/paper.py paper --case F14-LEN-02 --form reordered
python -X utf8 -B field_round14/paper.py lookup --case F14-LEN-03 --form baseline
~~~

用[冻结清单](forms_manifest.json)定位当前的实际 A/B 卷。按原组验证答案承诺后，以完整选项文字和原案事实为准。裁判命令及依赖见[西洋卜问](astro/)与[小雷诺曼](europe/)。铁板神数等少样本术数的[赛事筛选记录](screening/)与本批计分卷分开使用。

另有[同案时刻换盘增补](../../benchmarks/study_resources/modern_time_comparison_v2/)，严格可比的四法和五法分别为 104 宗和 54 宗。另一组采用推定东八区的案例单独记录。

西洋卜问的 A 卷对应 base，B 卷对应 rotate。小雷诺曼按当次选项的完整中文文字判分。下列命令在仓库根目录执行，尖括号内由组织者指定。

~~~text
python -X utf8 -B field_round14/astro/exam.py score --case W14A1CB --variant base --key <西洋裁判文件> --answer <选项文字>
python -X utf8 -B field_round14/europe/case_cli.py score F14-LEN-02 --key <小雷诺曼裁判文件> --answer <选项文字>
~~~

[其他实证渠道及排除依据](screening/实证渠道.md)
