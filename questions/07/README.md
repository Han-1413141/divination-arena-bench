# 现代实占第七批

本版收录 **23 个新纳入的现代事件**。每案判断一个实际结果。三道旧版台湾六爻题也获得同案时刻盘，沿用原问与裁判语义。全部原案、换盘和换序可离线查阅。[题源与权利](RIGHTS.md) · [五种时刻盘的正式比较卷](../../benchmarks/study_resources/modern_time_comparison/)

| 术数 | 新案 | 结果和人答依据 |
|---|---:|---|
| 西洋卜问 | 7 | AstroWings 执业及练习档案，有当事人的后来反馈，无可复查的事前公开原答 |
| 印度 KP 编号卜问 | 2 | 专业刊物有原始编号盘和回报。原占者事后自述方向吻合 2/2，无独立的事前答卷 |
| 小雷诺曼 | 6 | 3 案有事前独立解读和后来单独回复，2 案的自解与更新同属可编辑留言，1 案只有反馈 |
| 签占 | 6 | 1 案有事前建议和后来回报，建议未明确回答是非。其余 5 案归入回顾组 |
| 六爻 | 2 | 台湾 PTT 原盘、原问和同帖分时反馈。六爻原盘和四种同案计算盘均可出卷 |

各组都没有可在当前匿名卷条件下复算的同题冠军准确率。本版未派发正式模型。牌占的 A 卷保留原牌序，B 卷只改变选项顺序，C 卷反转牌序以检查模型是否利用牌序。出卷时按证据层分别使用。

## 离线使用

在本目录使用 Python 3.10 或更新版本。出卷、查盘和判分均可离线进行。

~~~powershell
python -X utf8 -B exam.py verify
python -X utf8 -B exam.py groups
python -X utf8 -B exam.py list --group cards
python -X utf8 -B exam.py paper --group astro --case P07A9E2 --order base
python -X utf8 -B exam.py paper --group oracles --case F07-OR-003 --order rotate
python -X utf8 -B exam.py lookup --group oracles --case F07-OR-003 --pointer /lot_reference/签文
python -X utf8 -B exam.py paper --group cards --case FC7-185175C315 --order ablation
python -X utf8 -B taiwan_time/paper.py paper --method liuyao --case F07-PTT-1316232197
python -X utf8 -B taiwan_time/paper.py paper --method qimen_time --case F07-PTT-1316232197 --order alternate
~~~

签占每案随卷给出完整传统签文。小雷诺曼牌名、顺位和相关含义随盘输出。西洋和 KP 盘直接给出宫头、星体位置和源刊物可核的参考字段。台湾盘预先排出四柱、当法盘面及共同历表。[原始观测和出卷说明](taiwan_time/README.md)

组织者只下发单案题面及该案查盘信息。试验中使用独立进程，不开放联网、来源目录、答案或其他题的历史。开盲后由裁判提供原承诺对应的开启文件，并依据实际选择的文字判分。以下命令的两个 JSON 均由组织者在本地提供。

~~~powershell
python -X utf8 -B score.py --group cards --order rotate --opening <裁判开启文件.json> --submissions <作答映射.json>
python -X utf8 -B score.py --group taiwan-new --method daliuren --opening <裁判开启文件.json> --submissions <作答映射.json>
~~~

作答映射以案号为键，值为当卷选项文字或位置字母。明确弃答用 JSON null，缺交的案号保持缺失。判分先核对答案承诺，再按术数与证据层给出准确率。存在缺交时保留各类计数，完整分母准确率待回收完成。原案题包按[安装清单](INSTALL_FILES.json)验证 SHA-256。[签文原载与异文](oracles/LOT_SOURCES.md) · [原始星盘核对](astro/chart_check.json)
