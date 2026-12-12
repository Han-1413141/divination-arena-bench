# KP 报数问事的事件年月与是非判断

本版新增 21 宗现代问事，全部是《KP Ezine》作者事后刊出的原例。14 宗只评实际发生的年月，7 宗评约定结果是否发生。题号只在一个分卷出现。问事涉及就业、签证、购房、婚期、提交论文、出行和失联后归家等。旧卷另有 21 宗，未并入本批。

|分卷|题数|评分|预设控制组|
|---|---:|---|---|
|[事件年月](timing/cases.json)|14|与刊载事实的公历年月完全一致|总答制盘当月 4/14，下月 3/14|
|[是否发生](cases.json)|7|按选中内容与原事实核对|总答“是”6/7，均匀随机期望 50%|

[控制组实算](baselines.json)另列若干固定月差。年月为主要结果。是非卷正例占比很高，适合查验判断偏差。两题与地方选举或行业理事会有关，另报五宗私人事务的 `private_matters` 结果。没有可核的赛期冠军。没有本卷模型成绩。

## 题源和分组

[年月卷目录](timing/source_index.json)和[是非卷目录](source_index.json)给出原始报数、地点、制盘时间、指定岁差数值、作者、原刊期页和署名分组。21 宗分为 13 个保守署名组，7 宗作者转述反馈，2 宗本人或家庭回顾，12 宗作者记述结果。这些记载有选登成功案例的偏差。按作者分组留出。原断、反馈和封存答案分开，原断只供本地查证。刊物可公开检索，存在记忆风险。详见[来源与使用范围](RIGHTS.md)。

## 自动提供的信息

- 主条件 `native` 按原报数确定上升度，排出十二宫尖、七曜和两个平均交点、宫位及星体对应表。转宫时同时列原宫和转换后宫号。星座主、宿主、子主、次子主以及四级征象星均可按宫或星体查询。
- 资料包含实际时刻上升点、月亮主星、当地民用星期与上一次日出对应的星期主星、转宫后十二宫和月宿分期。所有输入用同一长度的两年分期表，末端不构成答案范围。模型不需自行推算。
- `clock_kp` 使用相同地点、同一制盘时刻的自然上升点重排十二宫，剔除报数及其区间。该时间可能晚于最初发问，只作为配对输入。与主条件共享实际结局。
- `draw_only` 只给预排原盘的数值与位置，`question_only` 只给情境和制盘时间，避免让年月题在没有日期依据的条件下作答。

21 宗原例首宫与程序结果的最大绝对差为 6.773 角秒。[核对记录](reconstruction.json)保留原图所取第一宫、角度码和逐例差异。其余星位由程序重算。主卷和对照共 112 份题面，逐宗启动，禁止共享答题历史、搜索、引用题源、外部工具或额外系统提示。

## 复现和评分

在仓库根目录或独立包的 `source_and_tools` 中使用 Python 3.12。Astronomy Engine 连同上游许可已包含。程序不调用付费模型。

```sh
python -X utf8 -B field_round36/verify.py
python -X utf8 -B field_round36/timing/verify.py
python -X utf8 -B field_round36/plates36.py --case F36K019 --house 5
python -X utf8 -B field_round36/plates36.py --case F36K019 --body Moon
python -X utf8 -B field_round36/plates36.py --case F36K019 --view clock_kp --periods
python -X utf8 -B field_round36/timing/exam.py paper --case F36K019 --view native
python -X utf8 -B field_round36/timing/exam.py request --case F36K019 --view native --provider astra --out month.json
python -X utf8 -B field_round36/exam.py request --case F36K001 --order reordered --provider step --out choice.json
python -X utf8 -B field_round36/timing/exam.py summary --receipts /archive/month.json --provider astra --view native --opening /judge/field36timing/opening.json
python -X utf8 -B field_round36/exam.py summary --receipts /archive/choice.json --opening /judge/field36/opening.json
```

年月卷提交一个 YYYY-MM。不给相邻月份部分分，附加理由、多个日期、月份不合法均按无效计零。是非卷两种顺序的正确位置数相差 1，按内容核对。拒答和弃答计零，缺失、模型不符或中断未解决时不发布相应准确率。两卷均保留原始流式请求、完整可见输出、工具与非文本记录、错误和中断，首答与补答分存。

[是非卷冻结表](manifest.json)使用 `field36` 作为收件分组。[年月卷冻结表](timing/manifest.json)每次只核同一接口和条件。回执索引含 manifest_sha256 及 rows，年月每行含 case_id、provider、view、request、receipt，文件路径相对于索引。同一服务端编号不能重复使用。
