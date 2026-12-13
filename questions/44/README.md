# KP 报数问事百题

本卷按同一宗问事、同一制盘时刻和地点比较不同起盘方法。百题取自 2003 至 2026 年间的占者记述和问事记录。只判实际结果。**60 宗二选、38 宗答年月，另有日期、时分各 1 宗**。按方法、精度分别报正确数与计划题数。没有可覆盖这批原题的赛事冠军成绩。

## 这 100 宗从哪里来

[选样及跨版对照](selection.json)记录 110 条原始记录的去向。最早第 7 至 13 批保留 17 宗原表，第 23 批 3 宗论坛问答，第 36 批 21 宗，第 42 批 56 宗。[补录 3 宗](new/source_index.json)。其余 97 宗沿用原案号。起盘复排和换序均不增加独立事件。所用公开档案可能进入预训练，原刊还有选登偏差。

- 一宗就业记录有两种提问。保留先入库的按期就业题 P09E9C2，剔除其月份版本 F46P003。
- 同届五位会考考生只留第一位。无可查地点、同日先后不明、只报告预定婚期的各去一宗。另两宗补录材料的时刻或日期互相冲突。
- [二选来源](source_index.json)与[时间题来源](timing/source_index.json)给出原始数值、重排假设、原刊页码和网址。制盘时刻有时取占者起盘时刻，未必与首次询问重合。原作者报告的结果单列证据等级，未取得独立行政记录。
- 全卷有 42 个作者或材料组、60 个期次或来源组。部分署名不全，近似拼法按组归并。训练开发与实测按这些分组和跨版事件号共同留出。同一活动只取一案，未知身份不作独立性保证。
- 4 宗地方选举或内部表决、1 宗放榜日可能另有公开记录。2 宗结果可能受建议影响。剔除这 7 宗的 `reduced_exposure` 层保留二选 54 宗、年月 37 宗、日期和时分各 1 宗。

## 同一问事的六种输入

| 条件 | 给出的信息 | 用途 |
|---|---|---|
| `native` | 原报数、时地、转宫、宫尖、逐曜、按宫和按星索引、月宿分期 | KP 主卷 |
| `recorded_only` | 同一份 KP 重排数值，移除查表资料 | 检查查表的影响 |
| `question_time` | 同一问题和制盘时刻 | 无盘对照 |
| `clock_kp` | 同一时地取自然上升，保留原转宫约定及查表，去除报数 | 起盘方式对照 |
| `prashna` | Lahiri 恒星黄道、整宫、平均交点、D1、D9、宫主、月宿、分期和转宫表 | 印度卜问重排 |
| `western` | 回归黄道、Regiomontanus 宫位、七曜、相位、运动、尊贵和古典查表 | 西洋卜问重排 |

后两种重排只用制盘时地，按各自体系取自然上升，原问题保持一致。它们属于迁移试验，原生方法仍登记为 KP。程序不给出吉凶倾向或备选结论。分期表按统一两年展示，不限定作答窗口。原书署名、选题编号、来稿期次、真实反馈和裁判卷不进入请求。

## 判分和基线

1. 60 道二选只认正确选项的内容。主卷正确位置 30 比 30，组内相差至多 1。56 道“是、否”分别配平，另外 4 道采用原有的两个情境选项。复卷交换两项，只用于检查同题内容稳定性。
2. 40 道时间题不提供选项，按当地公历 `YYYY-MM`、`YYYY-MM-DD` 或 `HH:MM` 分别精确计分。后两项各一宗，只作个案。弃答和无效答不加分。收件不全的单元另报覆盖率，未决请求不重发。
3. 六种条件各 160 份输入，合计 960 份。不同方法、对照、主序和换序单列。跨模型比较只使用同一版本、同一条件和相同事件。原生主卷仅占 100 个首次作答名额。
4. [无需排盘的基线](baselines.json)中，二选始终选 A 或 B 均为 30/60。56 道是非题总答“是”为 36/56，总答“否”为 20/56。38 道年月题取制盘当月为 5/38，取下一个月为 11/38。固定偏移逐项列示，未按答案为单案挑月份。

## 盘面复核

[逐案核对记录](reconstruction.json)中 64 宗可核原表第一宫，最大绝对差 40 角秒。17 宗可逐项核算十二宫尖、九曜。P08BD64、P11C059、P11E205 各有一个宫尖的次子主因临界值改变，未发现星座主、宿主、子主或落宫变更。原表和复排均保留，主卷用统一算法。

74 宗有成套原始参数，23 宗需补一项或多项，3 宗论坛记录只留局部盘面。后者中另有 2 宗也需补参数。合计 25 宗用到估算。[83 次单项扰动](sensitivity.json)对缺失岁差加 73 角秒，城市代表点的经度、纬度分别平移 0.05 度。18 宗至少一个报数盘字段变化，6 宗有子主变化，九曜落宫没有变化。9 宗自然上升点的对应字段有变化。

[七曜黄纬表](planet_latitudes.json)保留首次出卷的小数。不同系统的数学库可能产生末位差异。每次先重算并核对误差小于十亿分之一度，再取同一组小数写入请求。

另用 [Swiss Ephemeris 独立星历核算](ephemeris_check.json)比较 100 个时刻的自然上升、700 个七曜黄经和两套各 1,200 个宫尖。黄经绝对差中位数 0.91 角秒，最大 11.09 角秒以内。两套自然时地盘宫尖最大差在 0.20 角秒内。按黄经归宫，西洋盘没有跨星座或跨宫差异。独立核算用于检查天文计算，实际出卷使用随包的 Astronomy Engine。原盘记录的容差、经纬度取值和文献依据见[来源与许可](RIGHTS.md)。

## 复现与隔离

在仓库根目录或发行包 `source_and_tools` 运行，Python 3.12 或 3.13。以下操作离线执行。最后两项需要承诺摘要相符的裁判卷和归档回执。

```sh
python -B -X utf8 field_round44/verify.py
python -B -X utf8 field_round44/timing/verify.py
python -B -X utf8 field_round44/sensitivity.py
python -B -X utf8 field_round44/plates.py --case P09E9C2 --view western --house 9
python -B -X utf8 field_round44/plates.py --case F50P003 --view prashna --house 3
python -B -X utf8 field_round44/plates.py --case F36K015 --body Moon
python -B -X utf8 field_round44/plates.py --case F43P060 --view clock_kp --periods
python -B -X utf8 field_round44/exam.py paper --case F50P001 --view native
python -B -X utf8 field_round44/timing/exam.py paper --case F50P003 --view western
python -B -X utf8 field_round44/exam.py request --case F50P001 --view native --provider astra --order baseline --out choice.json
python -B -X utf8 field_round44/timing/exam.py request --case F50P003 --view native --provider step --out timing.json
python -B -X utf8 field_round44/exam.py summary --receipts /archive/choice.json --opening /judge/field44/opening.json
python -B -X utf8 field_round44/timing/exam.py summary --receipts /archive/timing.json --provider astra --view native --opening /judge/field44timing/opening.json
```

[二选冻结表](manifest.json)和[时间冻结表](timing/manifest.json)分别绑定代码、题面、请求与裁判文件摘要。`paper` 给研究人员核对。`request` 仅生成单题输入，不会发送。每次答一题，使用独立进程和单条用户消息，禁搜索、联网工具、跨题历史、额外提示和技能。存档保留首试、补答、正常与错误回执、可见文字、非文本片段、工具和中断。保留原件与费用记录，排除鉴权信息。与旧卷按事件和请求摘要查重。

二选回执索引见[统一规程](../../benchmarks/study_resources/field_protocol_v1/)。时间题索引按接口与输入条件分开，包含 `manifest_sha256` 和 `rows`。每行记录 `case_id`、`provider`、`view`、`request`、`receipt`，文件名相对索引。公开验证使用模拟响应。本版尚无受试模型成绩。
