# 西班牙纸牌实占百题 · field-v0.38.0

百题来自 2011 年 6 月至 2024 年 9 月在两个论坛发表的 94 个主题。每宗只问一个结果。原始纸牌合计 541 个位置，488 个方向未记，40 个逆位，13 个正位。另有一次问事留下独立的法式九张牌，两个原盘各自施测，按同一事件对照。

| 题型 | 主卷题数 | 不同输入 | 判分 |
|---|---:|---:|---|
| [二选一](cases.json) | 66 | 398 | 选择对应的内容与回访事实相符。标准三种输入各有原序、换序，共 396 份。另有一案两份法式题面。 |
| [直接回答](open/cases.json) | 34 | 102 | 每题三种输入，依据[逐题判据](open/rubrics.json)和隔离的事实独立判分。 |

**主成绩分别报告两项准确率**。选择题用 native 的 baseline，开放题用 native。弃答、无效或明确拒答占分母。未知、中断和未提交保留状态，缺少最终记录时不冒充完整成绩。换序一致性和只给问题的对照另报。法式牌的同题样本数为 1，仅作个案配对。未发送新受试请求。

## 样本与基线

[逐案证据](source_index.json)及[开放题证据](open/source_index.json)把发牌和回报分开定位。73 宗由原发牌账号事后回报，18 宗由原帖人转述他人经历，4 宗可追到独立问帖、发牌账号、原提问账号回访，5 宗来自第 2 批。85 宗未见发牌帖编辑标记，15 宗有早于回报的编辑，6 宗回报本身有编辑标记。两论坛为西语 93 宗、意语 7 宗。账号反馈未经机构核证，公开页面可编辑，也可能被预训练收录。

选择题正确位置各 33。固定答 A 或 B 均为 33/66，固定答多数内容为 43/66（65.15%）。按账号连通组做五折，每次只在其余折选多数内容，同样为 43/66。两站互留的多数预测也是 43/66。开放题不设二选一基线。以上为程序基线。

[分析清单](roster100.json)列出 36 个回报账号归并的 32 组及每组最早一题。最大组有 22 宗。发牌或回访任一账号重合即同组，关联关系可传递。按组容量从大到小、不读答案划成五折，分别 22、20、20、19、19 宗。外部验证应整站留出。主报告同时给出按组等权的准确率，避免活动频繁的账号左右均值。旧题编号沿用原样，所有衍生题面随原事件分组。

全库[新增登记](new/source_index.json)97 宗，95 宗入本次百题，2 宗只作[补充资料](supplement/)并独立封存答案。百题另含早期 7 宗中的 5 宗。累计 104 宗，其他 4 宗的排除原因见[来源说明](RIGHTS.md)。统计事件、提问者、题面和请求时使用各自的计数单位。

## 给模型的材料

- `native` 给原牌、原位和按位置查好的牌义，含花色、牌点、方向、同点牌位置、通常含义、逆位说明和补充条件。方向未记时保留未知。
- `draw_only` 保留问题与原牌。`question_only` 只给问题和作答所需的选项或说明，供检验情境线索。
- `french_recorded` 只适用于 F38ES10964。原问帖有法式九张牌，另一个账号又投了西班牙牌。两次起牌原样保留，不按花色换算。法式牌义按 Kapherus 和 Hedge 独立列出，两者均为参考。原记录没有指定三行的时间意义。
- 正式发题只取单案 `request` 文件。公开项目还含题号、回访位置、判据和分组，不能把整个目录交给受试。每案另起进程，一条用户消息，无联网、会话历史、插件或另附系统指令。

在仓库根目录或解压后的 `source_and_tools` 运行 Python 3.11 以上版本。以下命令不请求服务商。

```sh
python -X utf8 -B field_round38/roster.py
python -X utf8 -B field_round38/plates38.py --card 6S --direction reversed
python -X utf8 -B field_round38/exam.py paper --case F38ES10964
python -X utf8 -B field_round38/exam.py lookup --case F38ES10964 --view french_recorded
python -X utf8 -B field_round38/exam.py request --case F38ES10964 --order reordered --provider astra --out request-a.json
python -X utf8 -B field_round38/open/exam.py paper --case F38ES100585
python -X utf8 -B field_round38/open/exam.py request --case F38ES100585 --view native --provider step --out request-b.json
python -X utf8 -B field_round38/verify.py
python -X utf8 -B field_round38/open/verify.py
```

## 回收和评分

[选择题计划](manifest.json)与[开放题计划](open/manifest.json)绑定题面、分组、请求和答案承诺。原始请求、流式事件、可见文字、非文本输出、报错、中断和工具记录留在本地。无论对错、弃答或无效均保留原件，初答和补答分档。选择卷的回执索引使用 `field38`。开放卷按接口和输入条件分开，根据[签审程序](../field_round27/OPEN_GRADING.md)准备独立评审和分歧复判，受试身份与原作答人互盲。评审验签依赖见[固定版本](../field_round27/requirements-review.txt)。以下命令供持有隔离答案与合规回执的评测方使用。

```sh
python -X utf8 -B field_round38/roster.py --opening /judge/field38/opening.json
python -X utf8 -B field_round38/exam.py summary --receipts /archive/choice.json --opening /judge/field38/opening.json
python -X utf8 -B field_round38/open/exam.py inventory --receipts /archive/open.json --provider step --view native
python -X utf8 -B field_round38/open/exam.py prepare --receipts /archive/open.json --provider step --view native --opening /judge/field38open/opening.json --out review.json
python -X utf8 -B field_round38/open/grade_signed.py --receipts /archive/open.json --provider step --view native --opening /judge/field38open/opening.json --review review.json --votes /review/votes.json --trust /review/trust.json --trust-sha256 TRUST_SHA256
```

公开验证使用模拟回执。模拟结果仅用于检查评分程序。
