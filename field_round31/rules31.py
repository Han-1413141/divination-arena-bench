"""Frozen copy of the four-position and relation functions for the Jinkou panel.

These functions come from study_resources/clock_replay/plates.py and
field_round24/jinkou24.py in this repository. They avoid unrelated chart imports.
"""
from copy import deepcopy
from chart_plugins import liuren as lr

def jinkou(day, hour, month_general, earth):
    """Use the recorded Earth branch and month general. Calculate four positions only."""
    _, empty = lr.dayfacts(day)
    if any(len(v) != 1 or v not in lr.BRANCHES for v in (hour, month_general, earth)):
        raise ValueError("须给时支、月将与实录地分")
    phase = lr.daymode({}, hour)
    noble = lr.JINKOU_NOBLES[lr.STEMS.index(day[0])][int(phase == "night")]
    direction = 1 if noble in "亥子丑寅卯辰" else -1
    general = lr.shift(earth, lr.BRANCHES.index(month_general) - lr.BRANCHES.index(hour))
    which = ((lr.BRANCHES.index(earth) - lr.BRANCHES.index(noble)) * direction) % 12
    values = [lr.hour_stem(day[0], earth), lr.GENERAL_BRANCH[which], general, earth]
    positions = []
    for layer, v in zip(("人元", "贵神", "将神", "地分"), values, strict=True):
        alphabet = lr.STEMS if layer == "人元" else lr.BRANCHES
        positions.append(dict(layer=layer, value=v, element=lr.ELEMENTS[v],
                              yin_yang="阳" if alphabet.index(v) % 2 == 0 else "阴"))
    positions[1].update(stem=lr.hour_stem(day[0], values[1]), name=lr.GENERALS[which])
    positions[2].update(stem=lr.hour_stem(day[0], general), name=lr.MONTH_NAMES[lr.BRANCHES.index(general)])
    polarities = [r["yin_yang"] for r in positions]
    count = polarities.count("阳")
    if count in (1, 3):
        used = polarities.index("阳" if count == 1 else "阴")
    else:
        used = 1 if count == 4 else 2
    return dict(day_gz=day, hour_branch=hour, month_general=month_general, earth_branch=earth,
                day_night=phase, xunkong=empty, noble_origin=noble, rotation="顺" if direction == 1 else "逆",
                four_positions=positions, used_position=positions[used]["layer"])


# 依甲乙丙丁戊己庚辛壬癸排列。日支三合局按子丑寅卯四支循环。
DAY_LU = "寅卯巳午巳午申酉亥子"
HORSE = "寅亥申巳"
PEACH = "酉午卯子"
FOUR_VOID = {"子丑": "金", "午未": "金", "辰巳": "水", "戌亥": "水",
             "寅卯": "无", "申酉": "无"}


def _usage(positions):
    polarities = [item["yin_yang"] for item in positions]
    yang = polarities.count("阳")
    if yang in (1, 3):
        chosen = "阳" if yang == 1 else "阴"
        index = polarities.index(chosen)
        rule = "三阴一阳取阳" if yang == 1 else "三阳一阴取阴"
    elif yang == 4:
        index, rule = 1, "四阳取贵神"
    else:
        index = 2
        rule = "四阴取将神" if not yang else "两阴两阳取将神"
    return {"阳数": yang, "阴数": 4 - yang, "取法": rule, "用爻": positions[index]["layer"]}


def _other_noble(default):
    """只改变起贵的昼夜口径，保留原日干、时支、月将、地分。"""
    result = deepcopy(default)
    day_stem = result["day_gz"][0]
    phase = "night" if default["day_night"] == "day" else "day"
    noble = lr.JINKOU_NOBLES[lr.STEMS.index(day_stem)][int(phase == "night")]
    direction = 1 if noble in "亥子丑寅卯辰" else -1
    distance = lr.BRANCHES.index(result["earth_branch"]) - lr.BRANCHES.index(noble)
    index = (direction * distance) % 12
    branch = lr.GENERAL_BRANCH[index]
    result["four_positions"][1].update(
        stem=lr.hour_stem(day_stem, branch), value=branch, name=lr.GENERALS[index],
        element=lr.ELEMENTS[branch], yin_yang="阳" if lr.BRANCHES.index(branch) % 2 == 0 else "阴",
    )
    result.update(day_night=phase, noble_origin=noble, rotation="顺" if direction == 1 else "逆",
                  used_position=_usage(result["four_positions"])["用爻"])
    return result


def _movements(positions):
    human, noble, general, earth = [position["value"] for position in positions]
    kin = lr.element_relation(human, earth)
    three = [kin + "动"] if kin in ("兄弟", "子孙", "父母") else []
    comparisons = [
        (general, noble, "财动"), (noble, general, "贼动"), (noble, human, "官动"),
        (human, earth, "妻动"), (earth, human, "鬼动"),
    ]
    five = [name for left, right, name in comparisons if lr.over(left, right)]
    return three, five


def _stars(day):
    stem = lr.STEMS.index(day[0])
    group = lr.BRANCHES.index(day[1]) % 4
    day_noble, night_noble = lr.JINKOU_NOBLES[stem]
    return {"日禄": DAY_LU[stem], "驿马": HORSE[group], "桃花": PEACH[group],
            "昼贵": day_noble, "夜贵": night_noble}
