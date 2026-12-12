# 意大利记法的普通扑克牌资料查询

单文件 `french29.py`，Python 3.10 以上，仅用标准库。查询时不联网，不读取题库、作答或判分文件，不预测结果。

## 查询

在本目录运行。命令行以 UTF-8 输出 JSON。指定 `--system` 时按输入顺序把牌列为主牌。指定 `--chart` 可保留原牌位和朝向。

```sh
python -B french29.py --system Hedge 7q 4f Qc
python -B french29.py --system Kapherus 7q 4f Qc
python -B french29.py --system Kismet 7fR
python -B french29.py --chart chart.json
python -B test_french29.py
```

默认排除题源帖中的 Kismet 词条。非盲测查阅时可用 `assist(chart, include_case_sources=True)` 或 `python -B french29.py --include-case-sources --system Kismet 4f 9f`。同批词条在结果中以 M.1 或 M.2 标示。

也可用 `--chart -` 从标准输入传入一个 JSON 对象。可直接传 `chart`，也可传含有 `chart` 的单条公开记录。程序只取牌面所需字段。

```python
from french29 import assist

result = assist({
    "reading_system": "Hedge / Kapherus",
    "recorded_draw": [
        {"order": 1, "name_as_reported": "7q", "card_zh": "方块7",
         "orientation_reported": "unknown", "role": "主牌", "facing_zh": None}
    ]
})
print(result["cards"][0]["meanings"])
```

这个例子中，Hedge 的方块 7 涉及钱财困难，Kapherus 的方块 7 涉及努力获酬。两条资料分别列出，不合并为一个结论。

## 记录方式

- 牌号由点数 A、2 至 10、J、Q、K 和小写花色组成。c 为 cuori 红心，q 为 quadri 方块，f 为 fiori 梅花，p 为 picche 黑桃。D 指正位，R 指逆位。牌号和注明的方向矛盾时程序报错。
- `orientation_reported` 保留原值。未注方向时给常规牌表索引，方向仍为 unknown。逆位没有核实的规则时，释义留空。人物面向和背向保留在 `facing_zh`，不依牌号推定左右，不补画图像。Cortez 的方位象征不当作人物朝向。
- `order` 和 `role` 来自输入。程序按原数组顺序返回，`role_runs` 记录连续同名牌位，`within_role_run` 给出这一段的内部次序。切牌、主牌、上下行与不同主题均按原标记保留。重复的牌位名称不自动确认为上下配对。
- `reading_system` 含斜线时，若原始角色名正好分列全部体系，按分组各自查表。其他情况并列相应资料，保留无依据的分项。混合体系中某一分项可查，不表示原作者采用了该表所有释义。仅称相近、个人或未指明时不自动套表。MQS 和 MSQ 保持原拼法。
- 每张牌的 `meanings` 按体系列出常用义、扩展方向与来源键。这里的常用义是便于查阅的主题词，不表示统计频率。扩展义也不表示本例已经发生的事实。缺资料时 `source` 和两项释义均为 null，`gap_zh` 说明原因。需要另表比较可独立查询，保留原记录的体系名。
- `rules` 只列相应体系有出处的用法。原牌阵标出的各牌用途优先。五张同为主牌时仅给出采用横排法的条件，不把这五个位置强制解释为时间线。

公开资料、权利范围与核对记录见 [SOURCE.md](SOURCE.md)。程序返回的来源代号和中文标签不含网址。

自测使用合成牌列，检查两套 52 张牌表、分次起牌、同列多体系、正逆与人物朝向、资料缺口、牌号冲突和 JSON 输出。
