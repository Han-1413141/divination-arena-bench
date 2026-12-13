# 法式普通纸牌百题 · 第 30 批

100 宗真实问事，433 个牌位。模型只需判断问事结果。程序把原牌与牌位、朝向、用牌习惯和逐张释义直接放入题面。每种条件都用原来的手牌。同题换表或调换选项顺序均不增加独立事件数。

**历史论坛答复命中 16/23（69.57%）。** 同组固定选“是”可得 13/23（56.52%）。9 个回访账号各占相同权重时，历史答复准确率为 78.89%，固定选“是”为 56.67%。这是能逐题比较的子集。站方没有颁发统一冠军名次，当前版本未录入受试模型成绩。

| 资料条件 | 提供给模型的信息 |
|---|---|
| `native` | 原牌记录、可核实的原流派释义、两套独立对照表、位置分组和花色点数统计 |
| `kapherus` | 原牌与统计，只查 Kapherus 牌表 |
| `hedge` | 原牌与统计，只查 Hedge 牌表 |
| `draw_only` | 原牌、原始位置、明示方向及起牌约定 |
| `question_only` | 问题、背景和选项，移除所有指定牌与牌阵字段 |

在同一笔问事中换用不同的外部牌表，可以比较辅助资料对准确率的影响。所有条件的题干、选项内容和同一轮的选项顺序完全一致。保留原帖记载的读法名称，替换释义时明确说明所用对照表。不会根据回访重抽牌。

[匿名题目和实录牌位](cases.json) · [逐案出处及时间](source_index.json) · [数据卡](DATA_CARD.md) · [来源与许可](RIGHTS.md) · [流派牌表与命令](reference/) · [原序和换序摘要](manifest.json)

## 离线复现

在同版仓库根目录或下载包的 `source_and_tools` 下运行。出卷和解析只用 Python 标准库，建议 Python 3.12。

~~~sh
python -X utf8 -B field_round30/verify.py
python -X utf8 -B field_round30/reference/french29.py --system Kapherus 7q 4f Qc
python -X utf8 -B field_round30/reference/french29.py --system Hedge 7q 4f Qc
python -X utf8 -B field_round30/exam.py paper --case F29F001
python -X utf8 -B field_round30/exam.py lookup --case F29F001 --view hedge
python -X utf8 -B field_round30/exam.py request --case F29F001 --view kapherus --provider astra --out request.json
python -X utf8 -B field_round30/exam.py paper --case F29F001 --view draw_only --order reordered
~~~

受试者只看到指定单案。冻结的接口请求无附加系统消息、工具、网络搜索及对话历史。每案在独立进程中调用。原始输入、输出、工具往返、可见非文本事件、流中断和错误均由组织者保存在本地。状态未知的请求不可重发。

以下命令供持有本地裁判文件的组织者使用。开发验收使用模拟回执。

~~~sh
python -X utf8 -B field_round30/baselines.py --opening ../../judge/field30/opening.json
python -X utf8 -B field_round30/exam.py score --case F29F001 --answer B --opening ../../judge/field30/opening.json
python -X utf8 -B field_round30/exam.py readback --case F29F001 --view kapherus --provider astra --request request.json --receipt output.sse
python -X utf8 -B field_round30/exam.py summary --receipts index.json --opening ../../judge/field30/opening.json
~~~

索引包含 `manifest_sha256`、`cohort`（field30）、`rows`。每项列出 `provider,case_id,order,request,receipt`。原件使用索引目录下的相对路径。对照条件在登记编号后加 `@hedge` 等名称。主卷用原始编号。CLI 使用案号和 `--view` 分别指定。不同单元不可重复使用同一原生响应。
