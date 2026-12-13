"""Siku Lingqi lookup. Input order is upper, middle, lower, including zero counts."""
import csv
from functools import lru_cache
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
TABLE = HERE / "lingqi" / "positions.tsv"
MARKS = ("上", "中", "下")
LEVELS = ("天", "人", "地")
DYNAMICS = ("空", "少阳", "少阴", "盛阳", "盛阴")


def canonical_order():
    """The lower number varies fastest in each group of occupied positions."""
    for mask in (7, 6, 3, 5, 4, 2, 1, 0):
        axes = [range(1, 5) if mask & bit else (0,) for bit in (4, 2, 1)]
        yield from product(*axes)


@lru_cache(maxsize=1)
def index():
    with TABLE.open(encoding="utf-8", newline="") as stream:
        records = list(csv.DictReader(stream, delimiter="\t"))
    if len(records) != 125:
        raise ValueError("灵棋经目录应有 124 个有字结果和 1 个全覆结果")
    table = {}
    for n, (counts, record) in enumerate(zip(canonical_order(), records, strict=True), 1):
        if int(record["index"]) != n or record["counts"] != "".join(map(str, counts)):
            raise ValueError(f"灵棋经正文位置与组合不符，第 {n} 项")
        if (record["attribute"] == "-") != (n == 125):
            raise ValueError("全覆与普通卦的配象字段冲突")
        table[counts] = record
    return table


def reading(counts):
    """Show only pre-outcome structural features. Never select an event prediction."""
    key = tuple(counts)
    if len(key) != 3 or any(type(n) is not int or not 0 <= n <= 4 for n in key):
        raise ValueError("三位须分别提供 0 至 4 枚实投有字数")
    record = index()[key]
    n = int(record["index"])
    notation = "".join("零一二三四"[m] + mark for mark, m in zip(MARKS, key) if m)
    places = []
    for level, mark, value in zip(LEVELS, MARKS, key):
        places.append({"position": mark, "domain": level, "visible": value, "covered": 4 - value,
                       "phase": DYNAMICS[value], "polarity": None if not value else "阳" if value % 2 else "阴"})
    pairs = []
    for i,j in ((0, 1), (1, 2), (0, 2)):
        left, right = places[i]["polarity"], places[j]["polarity"]
        relation = None if not (left and right) else ("同" if left == right else "异")
        pairs.append({"positions": MARKS[i] + MARKS[j], "polarity_relation": relation})
    label = record["attribute"]
    attribute = None if label == "-" else {"trigram": label[0], "symbol": label[1], "direction": label[2:]}
    return {
        "edition": "lingqi-siku-body-v1",
        "slot": n,
        "number": None if n == 125 else n,
        "name": record["name"] + "卦",
        "image": record["image"] + "之象",
        "notation": notation or "十二枚全覆",
        "positions": places,
        "vacant": [p["position"] for p in places if not p["visible"]],
        "pairs": pairs,
        "attribute_as_listed": attribute,
        "volume": "卷上" if record["volume"] == "1" else "卷下",
        "leaf": record["leaf"],
    }
