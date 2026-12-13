# 大六壬射覆十题与两张奇门原盘 · field-v0.39.0

10 宗事件来自 2023 年 4 月至 2024 年 1 月的 12 个公开论坛主题。每题只断一件事，例如市场摊位卖哪种肉、纸下盖的是什么、网购物品在哪个地支日收到。都保留题主出题、公开首答及题主揭晓的位置。9 宗新查得，纸盒题以前在内部奇门卷，现首次进入公开事件表。与同一题主或同一活动有关的记录整体留出。

| 方法与答题形式 | 事件数 | 题面数 | 最早可判的公开人答 |
|---|---:|---:|---:|
| 大六壬[单选](cases.json) | 6 | 36 | 1/6，16.67% |
| 大六壬[直接回答](open/cases.json) | 4 | 12 | 1/4，25.00% |
| 同一事件的[奇门单选](paired.json) | 2 | 4 | 0/2 |

主卷为大六壬。奇门两盘均对应已有单选事件，不另计事件。研究题面共 52 份，未向受试模型发送。人答按每帖揭晓前首份明确且可判的答案记录，略过多猜、只说材料形状、讨论和补充问答。两位题主各出 5 题，六壬入选首答来自 7 个账号，参与者可以阅读其他回复，且未必使用指定术式。原站没有赛事冠军榜。题主自述为本批的判据，未取得独立物证。此批的价值在于能逐案对齐两种原盘和原始人答，规模及来源均不足以比较术式优劣。

## 输入、对照和分组

- `native` 给原盘字段和预先计算的资料。六壬含四柱、12 组天地盘与天将、四课、三传、六亲、旬空、遁干、五行生克、六合六冲六害、三合局与驿马。四课转成一至四，保留每课的下、上、将。天将的天空与日旬空分列。十盘中五盘另指定占时，钟表时柱仍在原位。收货日题列发题日起完整的十二支日历，没有用反馈日期截断选项。
- `recorded_only` 给整理后的原盘，省去查表资料。`question_only` 只给问题、术式及作答所需的选项。两种对照使用同一个事实。
- `qimen_recorded` 给底层事件的第二张实录盘。九宫按洛书序，列原星、门、神、天干、地干、寄宫符号及四柱旬空等资料。F39EC005 的奇门原选项 A 至 E 分别对应六壬 E、D、C、A、B。F39EC010 两帖选项顺序一致。出卷时先对应内容，再对两盘使用完全相同的题干和选项排列。两组的时刻、答者和术式同时改变，比较结果限于成对观察。
- 六道选择的候选数依次为 6、4、5、7、5、5。按候选数分组打乱，正确项在同一组内的各位置计数相差至多一。逐题均匀猜测的平均准确率为 487/2520（19.33%），奇门两道均为 20%。没有给开放题设虚构的均猜概率。日支题按一个字精确匹配，程序拒绝与精确规则冲突的评审结果。其余三题只评物品名称。
- 主分析按案计分，同时按题主及首答者分别等权复核。单站、两位题主，不能把十案当成十位独立出题者。题主和首答者之间有跨题重复，只能整体留出本站进行外部验证。位置、原账号代号和回报证据不进入受试请求。

可直接查看[单选题源](source_index.json)、[开放题源](open/source_index.json)、[题源与盘式说明](RIGHTS.md)，或按项调用[查盘程序](plates.py)。

```sh
python -X utf8 -B field_round39/plates.py F39EC007 --part 日支查表
python -X utf8 -B field_round39/plates.py F39EC005 --part 天地盘
python -X utf8 -B field_round39/plates.py F39EC010 --method qimen --part 九宫
python -X utf8 -B field_round39/exam.py paper --case F39EC005 --view qimen_recorded
```

## 收件与评分

发给受试的只有单案 `request` 正文，受试无权读取整个目录。每案使用新进程和一条用户消息，不给网页搜索、插件、历史、额外系统指令或外部工具。两种接口采用相同题面文字。主卷及换序各用冻结文件，不重新抽题。对错、无效、弃答都留存完整请求和原生回执，保留逐段流、可见结构和非文本输出、工具调用记录、错误与中断。首答与补答分开。状态未知时停止该单元，不能重发补日志。

[选择计划](manifest.json)和[开放计划](open/manifest.json)固定题面、请求、程序依赖和加盐答案摘要。主成绩使用 `native`，选择题取 `baseline`。换序将每一选项移动一格，分数按实际内容比对，另报换序前后选择同一内容的比例。弃答、提交无效计错，未知、不完整和未提交不视作已结案。各方法、各题型、各输入条件独立给出准确率。原生回应 ID 不得复用。只给出本案的结构化资料，不给答案位置、作者、帖号、来源、同案另一盘、真实人答、回报日期或评审记录。

[开放题判据](open/rubrics.json)与外部事实逐项核对。按[独立签审办法](../field_round27/OPEN_GRADING.md)由两名评审在隐藏受试身份后给出判断，分歧交第三人。外部信任清单事先固定，使用[指定依赖](../field_round27/requirements-review.txt)验证签名。未闭合的结果不出准确率。公开检验只使用模拟回执。

以下操作在仓库或解压后的 `source_and_tools` 根目录运行。出卷、收件读取和公开验证使用 Python 3.11 以上版本标准库，不发送服务请求。

```sh
python -X utf8 -B field_round39/exam.py verify
python -X utf8 -B field_round39/exam.py paper --case F39EC005
python -X utf8 -B field_round39/exam.py lookup --case F39EC005
python -X utf8 -B field_round39/exam.py request --case F39EC005 --order reordered --provider astra --out request-a.json
python -X utf8 -B field_round39/open/exam.py paper --case F39EC008
python -X utf8 -B field_round39/open/exam.py request --case F39EC008 --provider step --out request-b.json
python -X utf8 -B field_round39/verify.py
python -X utf8 -B field_round39/open/verify.py
```

下列命令需持有对应版本的隔离答案和回执。选择卷回执索引使用 `field39`，每个单元记录 provider、case_id、order、request、receipt。开放卷按提供商及视图分开建索引，改用 view 代替 order。两者均含 manifest_sha256 及 rows，文件路径相对各索引目录。

```sh
python -X utf8 -B field_round39/exam.py summary --receipts /archive/choice.json --opening /judge/field39/opening.json
python -X utf8 -B field_round39/open/exam.py inventory --receipts /archive/open.json --provider step --view native
python -X utf8 -B field_round39/open/exam.py prepare --receipts /archive/open.json --provider step --view native --opening /judge/field39open/opening.json --out review.json
python -X utf8 -B field_round39/open/grade_signed.py --receipts /archive/open.json --provider step --view native --opening /judge/field39open/opening.json --review review.json --votes /review/votes.json --trust /review/trust.json --trust-sha256 TRUST_SHA256
```
