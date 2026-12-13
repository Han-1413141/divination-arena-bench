"""田园派《新玄机》221、223期的八数。只算号，不选刻，不查辞。"""
import argparse
import json
from pathlib import Path

STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
PILLARS = [STEMS[i % 10] + BRANCHES[i % 12] for i in range(60)]
UPPER = dict(zip(STEMS, "乾坤艮兑坎离震巽乾坤"))
LOWER = dict(zip(BRANCHES, "坎坤震乾兑离离艮艮乾巽坎"))

# 依次为后天数、作上卦时四至六爻总值、作下卦时初至三爻总值。
# 地支从子丑起，每两支一组，依次取 30、60、90、120、150、180。
VALUES = {
    "乾": (6, 450, 180), "兑": (7, 450, 180),
    "离": (9, 360, 270), "震": (3, 450, 180),
    "巽": (4, 270, 360), "坎": (1, 360, 270),
    "艮": (8, 270, 360), "坤": (2, 360, 270),
}


def column(pillar):
    if pillar not in PILLARS:
        raise ValueError("每柱须属六十甲子")
    top = UPPER[pillar[0]]
    bottom = LOWER[pillar[1]]
    head, high_sum, _ = VALUES[top]
    tail, _, low_sum = VALUES[bottom]
    return (pillar, top, bottom, head, tail, high_sum, low_sum,
            1000 * head + high_sum + low_sum + tail)


def calculate(pillars):
    if len(pillars) != 4:
        raise ValueError("须按年、月、日、时提供四柱")
    rows = [column(p) for p in pillars]
    upper = "".join(str(row[3]) for row in rows)
    lower = "".join(str(row[4]) for row in rows)
    pairs = "".join(a + b for a, b in zip(upper, lower))
    return {
        "horizontal": [int(upper), int(lower), int(pairs[:4]), int(pairs[4:])],
        "vertical": [row[-1] for row in rows],
    }


def read_cases():
    path = Path(__file__).resolve().with_name("examples.json")
    return json.loads(path.read_text(encoding="utf-8"))


def select(arguments=None):
    parser = argparse.ArgumentParser(description="田园派条号与邵子讲义两项校例")
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--pillar", metavar="干支", help="查询单柱的卦、爻值与纵数")
    options.add_argument("--shaozi", choices=("性情", "祖业"), help="查壬午女命讲义校例")
    options.add_argument("--variants", action="store_true", help="对照两部资料的异文")
    parser.add_argument("pillars", nargs="*", metavar="四柱", help="年、月、日、时四柱，各占一个参数")
    args = parser.parse_args(arguments)
    if args.pillars and (args.pillar is not None or args.shaozi or args.variants):
        parser.error("四柱试算与查询选项不可混用")
    if args.pillar is not None:
        fields = ("pillar", "upper", "lower", "head", "tail", "upper_sum", "lower_sum", "vertical")
        try:
            return dict(zip(fields, column(args.pillar)))
        except ValueError as error:
            parser.error(str(error))
    if args.shaozi:
        case = read_cases()["shaozi"]
        key = {"性情": "temperament", "祖业": "ancestral_property"}[args.shaozi]
        return {
            "source": case["source"], "input": case["input"], "printed": case["printed"],
            "topic": args.shaozi, "example": case[key], "note": case["conflict"],
        }
    if args.variants:
        cases = read_cases()
        ty = cases["tianyuan"]
        sz = cases["shaozi"]
        return {
            "tianyuan": {
                "source": ty["source"], "input": ty["input"], "printed": ty["printed"],
                "recomputed": calculate(ty["input"]["pillars"]), "note": ty["conflict"],
            },
            "shaozi": {
                "source": sz["source"], "ancestral_property": sz["ancestral_property"],
                "note": sz["conflict"],
            },
        }
    try:
        return calculate(args.pillars)
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    print(json.dumps(select(), ensure_ascii=False, indent=2))
