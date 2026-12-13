# 第 27 批 · 波兰塔罗工作坊百题

100 场有单人优胜记录的工作坊，每场取一道主问，输入这位答手当时列出的牌，直接答事。原问没有固定候选项，因此不合成选项，也没有换序卷。主指标为完整答中主问的比例。

历史优胜者答对 12/100（12%），其中明确评为单独优胜的场次答对 11/94（11.70%）。这项准确率由项目按主问重新判读，原论坛按整场表现评选。尚无本卷模型成绩。

[题面与原牌](cases.json) · [逐题出处](source_index.json) · [数据卡](DATA_CARD.md) · [历史原答准确率](human_reference.json) · [牌义来源](TAROT.md) · [许可](RIGHTS.md) · [冻结清单](manifest.json)

| 输入条件 | 提供的材料 |
|---|---|
| `native` | 主问、原答牌组、牌位顺序、逐张中英文名与分类、正逆位基本义和延伸义、花色与等级统计、重复用牌 |
| `cards_only` | 同一主问和实录牌阵，不附牌义与计数 |
| `question_only` | 只保留术数名和同一主问 |

每组各有 100 题，条件之间的差异按相同事件配对。受试模型只收到一条用户消息。试卷文件中的题号不进入模型输入。所有释义由程序按牌查表，未注明朝向时同时提供两种读法。没有替原答手重抽牌。对比不同条件时，受试者不能访问来源、其他题目、历史对话、外部搜索或额外系统提示。

## 生成题面与原生请求

在对应版本仓库根目录或发行包 `source_and_tools` 下使用 Python 3.12。生成文件时采用独占写入，避免覆盖既有回执。

~~~sh
python -X utf8 -B field_round27/verify.py
python -X utf8 -B field_round27/check_open.py
python -X utf8 -B field_round27/exam.py card 女祭司 --direction reversed
python -X utf8 -B field_round27/exam.py lookup --case F26A001
python -X utf8 -B field_round27/exam.py paper --case F26A001
python -X utf8 -B field_round27/exam.py paper --case F26A001 --view cards_only
python -X utf8 -B field_round27/exam.py request --case F26A001 --provider astra --out first.json
~~~

允许的接口格式为 Astra 的 Responses 与 Step 的 Chat Completions。每次只写请求字节，不发起付费调用。两种格式中的可见输入文本逐题一致。

## 归档与计分

每个模型、每种条件分别保存首发请求正文、完整响应流、工具入参与返回、可见的结构化和非文本内容、错误与中断时收到的字节。补答另存，不重发受理未知的请求。归档剔除凭据，不补写不可见推理。预期索引格式见 [收件和验签](SCORING.md)。

~~~sh
python -X utf8 -B field_round27/exam.py readback --case F26A001 --provider astra --request first.json --receipt reply.sse
python -X utf8 -B field_round27/exam.py inventory --provider astra --receipts index.json
python -X utf8 -B field_round27/exam.py prepare --provider astra --receipts index.json --opening ../../judge/field27/opening.json --out review.json
~~~

最后一步仅限隔离裁判，需原生收件和外置答案。评审只看到匿名材料。收件完整、签署有效、争议全部解决才计算本条件的百题准确率。模拟测试只验证程序，不产生模型成绩。
