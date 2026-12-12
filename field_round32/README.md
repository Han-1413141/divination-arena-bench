# 基珀牌问事与回访 · field-v0.32.0

31 宗德国论坛日占，2007 年 7 月至 2011 年 9 月。每题只给当时抽到的牌和一个中文问题，直接回答发生的事。计分依据为发牌人后来的具体自述。原帖多为概括性日占，编辑按反馈涉及的方面限定问法，存在提问范围提示。题目未出自统一赛事，没有同卷冠军成绩。

| 题面 | 数量 | 分析范围 |
|---|---:|---|
| 目标日前已经发牌 | 11 | 单列此前可供判断的资料 |
| 目标日发牌 | 20 | 发牌楼早于回访楼，事件在当天的具体时刻不全 |
| 按账号合并 | 6 组 | 各组有 2、2、4、6、6、11 宗。每组先算准确率再取算术平均 |
| 旁人解读 | 27 | 其中两题含事后解读，不能给出事前人工准确率 |
| 自解 | 4 | 不作独立人类成绩 |

三种输入条件各 31 道开放题，共 93 份。每次只出一案，用全新会话和独立进程。禁止搜索、跨题历史或额外提示。答题请求只包含一个用户消息。没有固定选项，免做选项换序。每一条件和模型分别报告一次完整准确率，分组结果按发牌时点、解读时点及自解与否另列。

- `native` 提供手牌和[离线释义](reference/SOURCE.md)。覆盖 36 张的德中名称、基本义和引申义，48 对组合中 6 对有专门的公开示例，另 42 对以单牌义组合。程序计算同列、相邻、中间、隔牌、对称和方向提示。11 宗有 Mystisches 版名，20 宗未载版别。版本可核但正逆位未载的方向按正放假设标注。
- `draw_only` 只给原抽牌、牌位、附牌及实际记载的版别。保留原载的合计提示牌 QS，不按解释自行改号。
- `question_only` 只给问题和方法名称，检查现实常识与题干提供的线索。三个条件共用反馈事实。

[匿名原牌与问题](cases.json)有 147 个行内位置、49 个 QS 和 3 个掉牌记录。它们是位置数，隐藏或合计牌可由主牌推得。另附[逐案出处与发帖顺序](source_index.json)、[逐题判定条件](rubrics.json)、[评分承诺](commitment.json)、[冻结清单](manifest.json)及[来源与许可](RIGHTS.md)。这些研究文件与答题进程隔离。

## 离线复现

仓库根目录下运行，Python 3.12 或 3.13 标准库可出卷、核验结构和读取回执。下列命令只生成请求文件，不发起模型调用。

```sh
python -X utf8 -B field_round32/verify.py
python -X utf8 -B field_round32/reference/selftest.py
python -X utf8 -B field_round32/exam.py card 17
python -X utf8 -B field_round32/exam.py lookup --case F30K001
python -X utf8 -B field_round32/exam.py paper --case F30K001 --view native
python -X utf8 -B field_round32/exam.py request --provider astra --case F30K001 --out one.request
python -X utf8 -B field_round32/exam.py readback --provider astra --case F30K001 --request one.request --receipt one.sse
python -X utf8 -B field_round32/exam.py inventory --provider astra --receipts index.json
```

`--provider step` 使用相同题面。回执清单含 `manifest_sha256` 和 `rows`，每行给出 `provider`、`view`、`case_id` 和两个相对文件名 `request`、`receipt`。保留请求正文、原生流式回执以及任何可见的非文本输出、工具调用和错误。中断或回包不明保持未决。封签必须独立于答题进程。

## 判分

裁判端先核对加盐承诺，再按[开放题盲审约定](../field_round27/OPEN_GRADING.md)生成匿名材料。两位独立评阅人给出判断，有分歧时交第三人。只把全部关键事实符合且无实质矛盾的回答计为 1，部分命中、答错、有效空答和弃答计为 0。模型收件或裁决未齐不发布完整准确率。按账号等权为附加结果。

```sh
python -m pip install -r field_round27/requirements-review.txt
python -X utf8 -B field_round32/exam.py prepare --provider astra --receipts index.json --opening external/opening.json --out external/review.json
python -X utf8 -B field_round32/grade_signed.py --provider astra --view native --receipts index.json --opening external/opening.json --review external/review.json --votes external/votes.json --trust external/trust.json --trust-sha256 REGISTERED_SHA256
```

正式签审所用公钥和授权范围须由独立登记材料核对。开放题事实和签审票由裁判另存。公开测试使用模拟回执，不计入模型成绩。
