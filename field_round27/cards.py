"""Supply all reported positions and look up card meanings offline."""
from collections import Counter
from functools import lru_cache

from .tarot import lookup

VIEWS = ("native", "cards_only", "question_only")


def require(value, message):
    if not value:
        raise ValueError(message)


@lru_cache(maxsize=600)
def entry(name, orientation):
    return lookup(name, orientation)


def explain(chart):
    require(chart["system"] == "tarot" and chart["draw_by"] == "participant",
            "Only a participant's original draw is supported")
    layout = chart["positions"]
    directions = chart["orientation"]
    require(layout and len(layout) == len(directions), "Incomplete position series")
    cards = []
    positions = []
    for index, (line, marks) in enumerate(zip(layout, directions, strict=True), 1):
        label, *names = line
        require(isinstance(label, str) and label and names and len(names) == len(marks),
                "Card counts and orientation marks differ")
        details = []
        for number, (name, orientation) in enumerate(zip(names, marks, strict=True), 1):
            detail = entry(name, orientation)
            cards.append(detail)
            details.append(dict(index=number, recorded=name, **detail))
        positions.append({"index": index, "position": label, "cards": details})

    by_name = Counter(card["name_zh"] for card in cards)
    summary = {
        "牌数": len(cards),
        "牌类": dict(Counter(card["category"] for card in cards)),
        "小牌花色": dict(Counter(card["suit"] for card in cards if "suit" in card)),
        "明示朝向与未标记": dict(Counter(card["orientation"] for card in cards)),
        "小牌点数或宫廷等级": dict(Counter(card["rank"] for card in cards if "rank" in card)),
        "重复出现的牌": {name: n for name, n in by_name.items() if n > 1},
    }
    return {
        "牌组": chart["deck"],
        "牌位与牌义": positions,
        "统计": summary,
        "读表": ("各组与组内均保持记录顺序。unmarked 指原答未标方向，正逆两组释义均供查阅。"
                  "upright 为正位，reversed 为逆位。basic 为常见义，extended 为延伸义。"
                  "多组抽牌分开记录，汇总只按出现次数计算。"),
    }


def paper(case, view):
    require(view in VIEWS, "Invalid information condition")
    result = {key: case[key] for key in ("case_id", "method", "question")}
    if view == "native":
        result["chart"] = explain(case["chart"])
    elif view == "cards_only":
        result["chart"] = case["chart"]
    return result
