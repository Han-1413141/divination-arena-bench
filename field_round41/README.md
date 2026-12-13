# 基珀牌问事与独立回帖 · field-v0.41.0

新增 11 宗真实问事。波兰语 6 宗，西班牙语 5 宗。按原站账号聚为 9 组提问者，由另外的用户解读。所有首答均在当事人的回报帖之前。公开时间能确定发言先后，不能排除事件在发牌前已经发生。题目按后续自述计分，没有统一的赛事裁判。

|分卷|内容与判定|可比较的人答|
|---|---|---|
|[是非题 8 宗](cases.json)|问感情、工作、沟通、申请和收款等具体结果。两个答案各 4 次，猜固定内容和猜固定字母均为 4/8。|6 宗能将事前答复直接映射到同一事实，4/6，66.67%。覆盖 75%。|
|[开放题 3 宗](open/cases.json)|原问范围宽，按反馈限定追问工作进展、联络方式、生活安排。每题都要答中两个细节。|原解读者未见改写后的问题，按两点同时命中不可比。|

只有 5 道是非题归入一般回访层。另有两道当天回报且原解读有编辑，以及一道以当事人收件情况为限的申请题。后者的原解读预测最终结果，与指定时点口径有差异。放宽至只看方向时，原答为 4/7，单列供核查。另一道原解读没有回答是否达成谅解。人答参考来自原论坛的第一位解读者，多题共享解读者；部分人可能另收到问事人补充说明。它只作为有重合事实时的描述性对照。

按[是非题来源](source_index.json)及[开放题来源](open/source_index.json)的 `analysis_groups` 连接人际关系。11 宗包括 4 个解读账号。有的账号先答题又提问。若做训练或调参留出，所有相连账号应在同侧。建议按原贴串实施整组留出，本批只有两串，且论坛、语言、解读者相互关联。不要随机拆楼层或用题数充当独立解读者数。

## 排盘与对照

[牌表](../field_round32/reference/cards.tsv)包含 36 张传统牌的中德名称、常用义与引申义。[程序](plates.py)逐案展开 42 个牌位及 28 组同排相邻牌，给出中间、对称、位置角色和人物朝向。两宗标明主题和过去未来位，三宗有单独补牌。只在原文指定时把补牌与原牌连接。三处明确的逆位逐张记录，其余摆向留空。牌本没有明确版本，不能据某版图像补人物朝向。出现背向相邻牌时仅计算相对位置。

- `native` 展开牌阵和随盘解释。单查牌义可用 `python -X utf8 -B field_round41/plates.py --card 17`。
- `recorded_only` 只提供原有牌号、顺序、摆向、位置及补牌。
- `question_only` 只提供问题和作答格式。用来检验题干和常识本身能给出多少信息。

8 宗选择题按语种分组，使各组内每个正确选项位置的次数相差最多一次。主序与换序各 24 份。3 道开放题各有三种输入，共 9 份。这 57 份题面只涉及 11 宗。程序用合成回执验证两个接口的全部 114 份请求，没有新增受试成绩。

[来源、选样和许可](RIGHTS.md) · [牌义资料](../field_round32/reference/SOURCE.md)

## 收件与评分

发给受试的只有单案 `request` 正文，受试无权读取整个目录。每案使用新进程和一条用户消息，不给网页搜索、插件、历史、额外系统指令或外部工具。两种接口采用相同题面文字。主卷及换序各用冻结文件，不重新抽题。对错、无效、弃答都留存完整请求和原生回执，保留逐段流、可见结构和非文本输出、工具调用记录、错误与中断。首答与补答分开。状态未知时停止该单元，不能重发补日志。

[选择计划](manifest.json)和[开放计划](open/manifest.json)固定题面、请求、程序依赖和加盐答案摘要。主成绩使用 `native`，选择题取 `baseline`。换序将每一选项移动一格，分数按实际内容比对，另报换序前后选择同一内容的比例。弃答、提交无效计错，未知、不完整和未提交不视作已结案。各方法、各题型、各输入条件独立给出准确率。原生回应 ID 不得复用。只给出本案的结构化资料，不给答案位置、作者、帖号、来源、同案另一盘、真实人答、回报日期或评审记录。

[开放题判据](open/rubrics.json)与外部事实逐项核对。按[独立签审办法](../field_round27/OPEN_GRADING.md)由两名评审在隐藏受试身份后给出判断，分歧交第三人。外部信任清单事先固定，使用[指定依赖](../field_round27/requirements-review.txt)验证签名。未闭合的结果不出准确率。公开检验只使用模拟回执。

以下操作在仓库或解压后的 `source_and_tools` 根目录运行。出卷、收件读取和公开验证使用 Python 3.11 以上版本标准库，不发送服务请求。

```sh
python -X utf8 -B field_round41/exam.py verify
python -X utf8 -B field_round41/exam.py paper --case F42K001
python -X utf8 -B field_round41/exam.py lookup --case F42K001
python -X utf8 -B field_round41/exam.py request --case F42K001 --order reordered --provider astra --out request-a.json
python -X utf8 -B field_round41/open/exam.py paper --case F42K002
python -X utf8 -B field_round41/open/exam.py request --case F42K002 --provider step --out request-b.json
python -X utf8 -B field_round41/verify.py
python -X utf8 -B field_round41/open/verify.py
```

下列命令需持有对应版本的隔离答案和回执。选择卷回执索引使用 `field41`，每个单元记录 provider、case_id、order、request、receipt。开放卷按提供商及视图分开建索引，改用 view 代替 order。两者均含 manifest_sha256 及 rows，文件路径相对各索引目录。

```sh
python -X utf8 -B field_round41/exam.py summary --receipts /archive/choice.json --opening /judge/field41/opening.json
python -X utf8 -B field_round41/open/exam.py inventory --receipts /archive/open.json --provider step --view native
python -X utf8 -B field_round41/open/exam.py prepare --receipts /archive/open.json --provider step --view native --opening /judge/field41open/opening.json --out review.json
python -X utf8 -B field_round41/open/grade_signed.py --receipts /archive/open.json --provider step --view native --opening /judge/field41open/opening.json --review review.json --votes /review/votes.json --trust /review/trust.json --trust-sha256 TRUST_SHA256
```
