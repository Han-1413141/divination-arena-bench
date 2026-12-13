"""第 24 批金口诀原课的规则辅助。只读取盘面和已有参考字段。"""

from copy import deepcopy
from datetime import datetime
from itertools import combinations

from chart_plugins import liuren as lr, najia
from study_resources.clock_replay.plates import jinkou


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


def _check_chart(board, chart):
    human, noble, general, earth = board["four_positions"]
    three, five = _movements(board["four_positions"])
    expected = {
        "human_stem": human["value"], "earth_branch": earth["value"],
        "noble_spirit": {"pillar": noble["stem"] + noble["value"], "name": noble["name"]},
        "general_spirit": {"pillar": general["stem"] + general["value"], "name": general["name"]},
        "void_branches": board["xunkong"], "use_line": board["used_position"],
        "four_void_element": FOUR_VOID["".join(board["xunkong"])],
    }
    for name, value in expected.items():
        if chart[name] != value:
            raise ValueError("原盘与复算不符，需核对 " + name)
    if sorted(five) != sorted(chart["five_movements"]) or sorted(three) != sorted(chart["three_movements"]):
        raise ValueError("原盘与复算的三动或五动不符")
    if _usage(board["four_positions"])["用爻"] != board["used_position"]:
        raise ValueError("用爻规则与复算结果不符")


def assist(row):
    """返回独立的参考字典。题干、选项、案号和来源均不参与计算。"""
    if row["method"] != "jinkoujue":
        raise ValueError("仅适用于金口诀")
    chart = row["chart"]
    ref = deepcopy(row["reference"])
    pillars = ref["pillars"]
    day = pillars["day"]
    hour = pillars["hour"][1]
    month = ref["month_general"]
    earth = ref["recorded_earth_branch"]
    if (pillars != chart["pillars"] or month != chart["month_general"]
            or earth != chart["earth_branch"]):
        raise ValueError("四柱、月将或地分与原盘不一致")

    board = jinkou(day, hour, month, earth)
    convention = ref.get("recorded_convention", "")
    if "夜贵" in convention and board["day_night"] == "day":
        ref["取贵对照"] = {
            "说明": "按卯至申为昼试排如下。另取夜贵与原课四位相合，原课没有说明昼夜分界。",
            "时支法": board,
        }
        board = _other_noble(board)
    if "子初换日" in convention:
        clock = datetime.fromisoformat(ref["cast_local_time"])
        if hour != "子" or clock.hour != 23:
            raise ValueError("当前换日对照只适用晚子时")
        # 只对照日干支更替，不把未载时区转换为东八区。
        previous = lr.DAYS[(lr.DAYS.index(day) - 1) % 60]
        ref["换日对照"] = {
            "说明": "原课子初换日。若改为零点换日，仍属前一日，沿用原时支、月将和地分试排。",
            "零点换日": jinkou(previous, hour, month, earth),
        }
    _check_chart(board, chart)
    positions = board["four_positions"]
    three, five = _movements(positions)
    ref["四位复算"] = board
    ref["时支依据"] = (
        "原课只载时柱，按时支排课，未推算钟点或分钟。"
        if ref["precision"] == "hour_branch"
        else "按原载时柱取时支，保留原载钟时。"
    )
    ref["取贵依据"] = "复算采用仓库金口诀贵人表，卯至申为昼，酉至寅为夜。"
    if "取贵对照" in ref:
        ref["取贵依据"] = "四位复算列与原盘相合的夜贵排法，时支法另列。"
    ref["取用"] = _usage(positions)
    ref["四位生克"] = [
        najia.relation_text(left["layer"], left["element"], right["layer"], right["element"])
        for left, right in combinations(positions, 2)
    ]
    ref["三动"] = three
    ref["五动"] = five
    ref["四柱旬空"] = {key: lr.dayfacts(pillars[key])[1] for key in ("year", "month", "day", "hour")}
    ref["四大空亡"] = FOUR_VOID["".join(board["xunkong"])]
    ref["日柱神煞"] = _stars(day)
    return ref
