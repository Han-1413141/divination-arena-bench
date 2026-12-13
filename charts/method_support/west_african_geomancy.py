"""从四母复排法语西非论坛校例采用的十六宫；点形自上而下。"""
from __future__ import annotations

PROGRAM = "west_african_raml_16"
# 以下是本卷或三个校例能核到的名称；地区及作者另有拼法。
NAMES = {
    "1111": "Ibrahim / Tariki", "1112": "Al Hassane / Loussiné",
    "1122": "Allahou Taala / Kallalah", "1211": "Younous", "1212": "Issa",
    "1221": "Souleymane", "1222": "Adama", "2111": "Mahdiou", "2112": "Badra Ali / Aliou",
    "2121": "Ousmane", "2122": "Omar", "2211": "Nouh", "2212": "Idriss",
    "2221": "Ayoub", "2222": "Moussa",
}
PARENTS = ((1, 2), (3, 4), (5, 6), (7, 8), (9, 10), (11, 12), (13, 14), (1, 15))


def build(method, inputs):
    """mothers 中依次放 M1 至 M4，每个四位字符串的第一个字符表示顶行。"""
    if method != PROGRAM:
        raise ValueError("未登记的西非地占程序")
    if not isinstance(inputs, dict) or inputs.keys() != {"mothers"}:
        raise ValueError("输入须包含且仅包含 mothers")
    mothers = inputs["mothers"]
    if not isinstance(mothers, list) or len(mothers) != 4:
        raise ValueError("须按原次序给出四个母卦")
    for figure in mothers:
        if not isinstance(figure, str) or len(figure) != 4 or set(figure) - {"1", "2"}:
            raise ValueError("每母须从上到下写四位点数，仅用字符 1、2")

    marks = mothers.copy()
    provenance = [{"operation": "mother", "input_index": n} for n in range(1, 5)]
    for row, dot_counts in enumerate(zip(*mothers), 1):
        marks.append("".join(dot_counts))
        provenance.append({"operation": "daughter", "mother_order": [1, 2, 3, 4], "row": row})
    for left, right in PARENTS:
        combined = "".join("2" if a == b else "1" for a, b in zip(marks[left - 1], marks[right - 1]))
        marks.append(combined)
        provenance.append({"operation": "parity", "parents": [left, right]})
    return {
        "program": PROGRAM,
        "row_order": "top_to_bottom",
        "houses": {str(i): {"house": i, "marks": mark, "local_name": NAMES.get(mark), "formation": source}
                   for i, (mark, source) in enumerate(zip(marks, provenance), 1)},
    }


def explain_unit(unit):
    """只从当前题已给的四母复算，并与冻结的原题包校对。"""
    printed = unit["chart"]["houses"]
    mothers = [house["marks"] for house in printed[:4]]
    rebuilt = build(PROGRAM, {"mothers": mothers})
    if len(printed) != 16:
        raise ValueError("该地方传承的题包须含十六宫")
    for i, house in enumerate(printed, 1):
        computed = rebuilt["houses"][str(i)]
        if house["house"] != i or house["marks"] != computed["marks"]:
            raise ValueError(f"已发表盘与本传承复排不符，第 {i} 宫")
        if "local_name" in house:
            computed["local_name"] = house["local_name"]
    if "mother_names_in_source_order" in unit["chart"]:
        rebuilt["original_mother_names"] = list(unit["chart"]["mother_names_in_source_order"])
    return {
        **rebuilt,
        "notation": "每卦自上而下四行。1 为单点，2 为双点。宫号从 1 起。",
        "formation_rule": "第 5 至 8 宫依次取四母的同一行，母序为 1、2、3、4。后八宫逐行合两宫的点数，奇数记 1，偶数记 2。",
    }
