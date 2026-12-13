# KP 报数问事 · 阶段性收录 63 题

本批收录 36 道是非题、25 道年月题、1 道日期题和 1 道时分题。每题只核对原记载的一项实际结果。新旧问卷有[一宗重合](crosswalk.json)，全库新增 [62 宗](new/source_index.json)，KP 报数累计登记 104 宗。五名考生来自同一次会考。跨批依据事件分组，另按作者和刊物做留出，不能把 104 宗视作 104 名相互独立的问事人。

## 分卷和比较基准

|计分单位|题数|可复算的参照|
|---|---:|---|
|[是否发生](cases.json)|36|总答“是”20/36，总答“否”16/36，任一常数的平衡准确率为 50%|
|是非卷中原刊参数齐全且不属会考的子集|20|两类各 10 题|
|[公历年月](timing/cases.json)|25|总答制盘当月 1/25，总答次月 8/25。限新增事件，相应为 1/24、8/24|
|公历日期|1|题设给出预期月份，只核对日期|
|当地时分|1|仅核对 24 小时制的小时、分钟|

[固定月差及常数](baselines.json)均依结局实算。主表按精度分列准确率，日期和时分只作单例观察。是非题按选项内容计分，主序正确位置各 18 次，另测交换顺序。年月要求 YYYY-MM，日期要求 YYYY-MM-DD，时间要求 HH:MM。选多个、报区间、格式错误、拒答或弃答均记错。发生中断、模型身份不符、回执缺失时，先报覆盖情况，整组正式分数留空。没有本批模型成绩，也没有附原始赛前提交和正式排名的冠军成绩。

## 证据和分组

[是非来源](source_index.json)与[时间来源](timing/source_index.json)有 44 个网页位置、33 个署名或文章组，含刊物案例、问事人的回信、作者转述和本人经历。公开可搜，也存在事后选登的影响。某些文章只有结果公布后的回顾。作者援引自己的判断并不等于赛前存档。每案的原载时刻、报数、地点、可读坐标及岁差见 `original_observations`。等价参数、重排字段与出处见[制盘核对](reconstruction.json)和[来源说明](RIGHTS.md)。

- 34 宗有原载参数，1 宗直接读完整黄经表，28 宗按统一约定补估个别制盘条件。三层分开报告，`band` 表示排盘材料，`layer` 另标同一考试和旧案。
- F43P027 至 031 共用一次会考和同一篇回顾，整组留出。F46P003 和 P09E9C2 是同一次求职，两道题分别问找到工作的年月和限期内是否找到工作。跨版比较不得分置开发集与测试集，时间卷另给仅新增事件的 `new_event_subset`。
- F43P038 和 F46P002 的决策可能受解读影响。F43P056 属地方提名。F46P008 只核对当事人回访时宣布的预定婚期，未追踪实际举行日期。时间卷按 `flag` 另列。提问和制盘可能不在同一时刻。
- 72 条初查记录中，3 条医疗材料留在研究参考，3 条只有问时，3 条时间或原盘有疑点，本批均未采用。

## 模型看到什么

|输入|适用题数|内容|
|---|---:|---|
|`native`|63|问题、原载报数、预排盘与结构化辅助表|
|`recorded_only`|63|相同问题与预排盘，省去辅助表|
|`question_time`|63|问题和制盘时刻，评估语境及时间线索|
|`clock_kp`|62|按同一时地的自然上升点另排，不给报数及区间|

主条件自动提供十二宫尖，七曜和两交点，原宫和转宫，星座主、宿主、子主、次子主，按宫和按星体检索的四级征象星，以及从制盘时刻开始的两年月宿分期。有地点时给出实际时刻上升点和主星条件。F43P016 缺地点，直接保留原表，不补造日出或自然上升。所有条件共用同案结局。是非题 286 份卷面，时间题 108 份，合计 394 份。正确答案、题号、作者、来源和历史答卷均不进入模型请求。

[估算敏感性](sensitivity.json)只比较盘面。对缺失的岁差加 73 角秒，对采用城市代表点的经纬度逐项上移、下移 0.05 度，共做 85 次单变量扰动。28 宗中，20 宗的 93 个报数盘字段至少有一项变化，7 宗变动涉及子主，未见九曜所落宫位改变。自然上升点另查 4 个字段，10 宗有变化。此项不测答题正确率。

## 离线出卷和评分

在仓库根目录或发行包的 `source_and_tools` 目录运行。使用 Python 3.12，天文计算源代码与许可随包附上。以下命令均不会提交模型请求。最后两行需要组织者掌管的裁判卷和原生回执。

```sh
python -X utf8 -B field_round42/verify.py
python -X utf8 -B field_round42/timing/verify.py
python -X utf8 -B field_round42/sensitivity.py
python -X utf8 -B field_round42/plates.py --case F43P060 --house 5
python -X utf8 -B field_round42/plates.py --case F43P016 --body Moon
python -X utf8 -B field_round42/plates.py --case F43P004 --view clock_kp --periods
python -X utf8 -B field_round42/exam.py paper --case F43P001 --view native
python -X utf8 -B field_round42/timing/exam.py paper --case F43P004 --view native
python -X utf8 -B field_round42/exam.py request --case F43P001 --order reordered --provider step --out choice.json
python -X utf8 -B field_round42/timing/exam.py request --case F43P004 --view native --provider astra --out month.json
python -X utf8 -B field_round42/exam.py summary --receipts /archive/choice.json --opening /judge/field42/opening.json
python -X utf8 -B field_round42/timing/exam.py summary --receipts /archive/timing.json --provider astra --view native --opening /judge/field42timing/opening.json
```

[是非卷冻结表](manifest.json)和[时间卷冻结表](timing/manifest.json)分别绑定题面和请求摘要。`paper` 显示本地审阅稿，`request` 生成单次实际输入。每案、每序单独进程，禁用搜索和联网工具、历史、附加系统消息。仅给受试接口用户请求。首试、补答、非文本内容、错误及中断原件分存。时间卷回执索引按接口与条件拆分，含 `manifest_sha256` 和 `rows`，行内含 `case_id`、`provider`、`view`、`request`、`receipt`，文件路径相对于索引。两份裁判卷各自核对承诺摘要。公开验收全用模拟回执。
