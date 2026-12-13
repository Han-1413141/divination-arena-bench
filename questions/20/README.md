# 第二十批现代断事 · field-v0.20.0

本批有 44 宗现代问事，每宗只问一件后来有反馈的事。公开资料包含[原盘结构化数据与题目](cases.json)、[逐案出处与分组](source_index.json)、[冻结清单](manifest.json)、[答案摘要](commitment.json)和[权利说明](RIGHTS.md)。题目和选项经过匿名改写。原帖和答帖先于发帖人反馈，部分事件可能在答帖前已经发生。结果依据为当事人或代问者的回报。

|原盘|宗数|提供给模型的信息|
|---|---:|---|
|奇门遁甲|20|原局九宫、星门神干索引、宫位地支、旬空、星门本宫与落宫的五行关系|
|梅花易数|12|本互变卦、动爻、体用、生克、错综卦和本卦爻辞|
|大六壬|11|天地盘、天将、四课三传、六亲、旬遁、空亡、六合与六冲|
|金口诀|1|地分及原录四位，复核人元、贵神、将神、用爻、旬空|

每案另附原载钟时、相应四柱与旬空、次日起十二日干支表。有年命资料的沿用原录。盘面和历法只作答题材料。准确率只计算事件判断。43 个匿名分组用于处理重复发帖，身份不足时按主题保留。古籍校勘独立于事件成绩。

## 同一问事换盘

|范围|来源|数量|
|---|---|---:|
|native|原帖实际盘面|44|
|recorded_hexagram|沿用 12 宗梅花原卦与动爻，分别装纳甲和排小成图|24|
|under_assumed_utc08|41 宗采用东八区标准时假设，分别排大六壬、小六壬时课、时间梅花、拆补转盘奇门、时间卦纳甲、时间卦小成图|246|
|under_assumed_utc08 中的太乙时计|上述 41 宗中通过十项原文校勘者|24|

共 338 份主序卷及 338 份换序卷。每个视图保留同一事件号、问句、选项和判据。比较七种按时刻复排的方法时只取 24 宗交集，汇总程序另列 seven_common。它是前表的子集。不同起法的命中数不相加。相同输入不得重发充作独立答卷。

- [时刻复排](../../benchmarks/study_resources/clock_replay/)对 41 宗逐一核对四柱。F20L003、F20L008 的起课时支与钟时不同，F20L009 有地方钟时差异，三案仅出原课。8 宗可复排的大六壬三传地支均与原课一致。
- 奇门 F20Q006、F20Q020 采用的原始定局法与拆补法有别，两版局数不同，各自保留。梅花 12 宗中有 7 宗的时间起卦与原卦完全相同，另外 5 宗沿用原起卦记录。原卦和时间卦的纳甲、小成图须按来源分开统计。时间卦换盘不计作独立摇卦。
- [同一卦的两种排法](../../benchmarks/study_resources/timed_hexagrams/)另有 104 宗旧案，沿用早期冻结题面。没有把这 104 宗计作新增事件。

## 离线出卷

在完整仓库根目录安装固定依赖，使用 Python 3.12。研究人员在受试环境之外生成试卷。每次只将一份请求交给独立进程，禁用联网搜索、跨题历史、额外系统提示和其他工具。lookup 显示题面已包含的盘面与辅助信息。不要向受试进程开放仓库、卷包、来源、裁判目录或其他题。

```sh
python -m pip install -r chart_plugins/requirements.txt
python -X utf8 -B field_round20/exam.py verify
python -X utf8 -B field_round20/verify.py
python -X utf8 -B field_round20/exam.py paper --case F20Q001
python -X utf8 -B field_round20/exam.py lookup --case F20L012
python -X utf8 -B field_round20/exam.py paper --case F20M001 --view najia_recorded_hexagram --order reordered
python -X utf8 -B field_round20/exam.py request --case F20M001 --view xiaochengtu_time_hexagram --provider astra --out paper.json
```

原盘省略 --view。原卦换盘可选 najia_recorded_hexagram、xiaochengtu_recorded_hexagram。钟时复排可选 daliuren、xiaoliuren、meihua_time、qimen_time、najia_time_hexagram、xiaochengtu_time_hexagram、taiyi。可用组合见冻结清单。request 只生成文件，分别登记 gpt-6.2-astra/max 和 step-5/high 的单轮请求格式。verify.py 使用模拟回执。

## 判分

二选一 20 题，四选一 22 题，五选一 2 题。主卷在相同术数和选项数内平衡正确位置，最多相差一次。换序卷只将选项循环左移一位。均匀猜测的期望命中率为 36.14%，只猜最长选项且并列时均匀随机为 40.23%。选项长度仍可能带来偏差。各术数各自报告分子与分母。详见[历史答帖统计](HUMAN_REFERENCE.md)。

裁判按原请求、实际回执、模型标识及签署结果核定收件。每次尝试分别封存输入、完整可见输出、结构化与非文本事件、工具轨迹、错误和中断。凭据不入档。未确定状态的请求不重发。盲审通过后再开启独立答案文件，程序核对其摘要。签署由研究方另行完成。

```sh
python -X utf8 -B field_round20/exam.py score --case F20M001 --order reordered --answer A --opening /judge/field20/opening.json
python -X utf8 -B field_round20/exam.py summary --receipts /archive/index.json --opening /judge/field20/opening.json
```

A 仅为命令示例。提交字母按实际呈现顺序转换成选项文字。回执索引有 manifest_sha256、cohort（field20）和 rows，每行含 provider、case_id、order、request、receipt。换盘标识写作 F20M001@najia_recorded_hexagram。请求和回执路径相对索引。省略 --opening 可查看收件状态。答对数除以该组计划数，弃答、拒答、无效格式计错，收件或核验未完成的组暂不出分。换序另报，不加入主分。
