# 金口诀现代断事 · field-v0.31.0

本批从 99 条非古籍候选中收录 73 宗金口诀实占，共 67 个问事人或会话组。另有[百题同案比较](../../benchmarks/study_resources/native_jinkou_100/)，选取本批 68 宗和已发行的 32 宗。两套试卷合计涉及 105 宗，新增事件只计 73 宗。全库原生金口诀累计 107 宗。

## 所测事实

| 问题 | 宗数 | 如何核对 |
|---|---:|---|
| 当时或以往的具体事实 | 51 | 来意、工作经历、地点、数量等当事人所述事实 |
| 事后的具体进展 | 17 | 按问题注明的时点判断，区分截至回帖的阶段状态和最终结果 |
| 射覆 | 5 | 核对揭晓的物品、颜色或口味 |

19 宗为论坛问答和回帖，54 宗由原作者或发帖人回述。其中包含作者记录的转述，证据层和定位见[来源表](source_index.json)。原载断语不作答案。问事人回帖、现场确认和作者转述的可信程度有差别，分层报告。公开网页可被训练集收录，禁止受试者检索。原作者常有现场线索或前次交谈，故不报同题冠军准确率。

[原课、匿名问题和内容选项](cases.json)保留当时的四位、地分和已知时间。5 宗没有可直接采用的完整网页日期，未补写年份。来源表的 `date` 可能是刊载日期，起课日期仅看 `recorded_cast_date` 和题中原始资料。40 宗能按公历日核对日柱，33 宗只核干支。原载月将 34 宗，按将神支、时支和地分反推 39 宗。6 宗按另一昼夜贵人法与原课相合，1 宗用爻与程序的阴阳法不同，题面保留差别。

## 输入与判分

程序展开四位、六组生克、取用、三动五动、四柱旬空、四大空亡和日柱神煞。若子初换日与午夜换日有差别，保留另一口径。程序只向模型交付当前案例的匿名题面。模型直接选择结果，排课步骤和解释不计分。每宗一份原序、一份换序。按选项内容判分，换序单报一致率。全部结案后，准确率按答对宗数除以本层计划宗数计算。弃答、无效或拒答计错，未决不发布完整准确率。

在仓库根目录运行以下命令，使用 Python 3.11 或更新版本的标准库。

```sh
python -X utf8 -B field_round31/exam.py verify
python -X utf8 -B field_round31/exam.py paper --case F31K001
python -X utf8 -B field_round31/exam.py lookup --case F31K001
python -X utf8 -B field_round31/exam.py request --case F31K001 --order reordered --provider astra --out astra-sample.json
python -X utf8 -B field_round31/verify.py
```

`request` 只写请求文件。每次正式作答在独立进程中使用冻结的单轮请求，不传入系统提示、工具、历史问答、其他题或来源表。正式卷优先使用配对百题，禁止再把同事件重复当作独立样本。评分环境持有开封文件。

```sh
python -X utf8 -B field_round31/exam.py score --case F31K001 --answer A --opening /judge/field31/opening.json
python -X utf8 -B field_round31/exam.py summary --receipts /archive/index.json --opening /judge/field31/opening.json
```

[冻结计划](manifest.json)记录卷面和两个接口的请求摘要。[选项排列](order.json)由隔离环境先按选项数分组，再平衡正确位置。[答案承诺](commitment.json)仅供核对开封文件。公开测试使用模拟回执，未运行受试模型。参阅[取证与许可](RIGHTS.md)、[未纳入的 26 宗](exclusions.json)及[百题的分组与结果比较](../../benchmarks/study_resources/native_jinkou_100/)。
