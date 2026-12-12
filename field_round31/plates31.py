"""Derive isolated Jinkou and Daliuren boards from recorded chart inputs only."""
from collections import Counter
from copy import deepcopy
from datetime import date, datetime, timedelta
from itertools import combinations
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from chart_plugins import liuren as lr, najia
from field_round31.rules31 import FOUR_VOID, jinkou, _other_noble, _usage, _movements, _stars


def require(test, message):
    if not test:
        raise ValueError(message)


def inverse_month(general, earth, hour):
    """Invert the offset of the month general over the hour. This is not a date conversion."""
    require(all(isinstance(v, str) and len(v) == 1 and v in lr.BRANCHES
                for v in (general, earth, hour)), "Incomplete branches")
    return lr.shift(hour, lr.BRANCHES.index(general) - lr.BRANCHES.index(earth))


def check_record(pillars, recorded):
    for name in ("year", "month", "day", "hour"):
        require(pillars[name] in lr.DAYS, "Invalid pillar")
    day = pillars["day"]
    hour = pillars["hour"]
    require(lr.hour_stem(day[0], hour[1]) == hour[0], "Hour stem differs")
    timestamp = recorded.get("cast_local_time") or recorded.get("recorded_date")
    if not timestamp:
        return "仅核干支"
    calendar_date = date.fromisoformat(timestamp[:10])
    if recorded.get("cast_local_time") and recorded["precision"] in ("minute", "hour"):
        clock = datetime.fromisoformat(timestamp)
        require(lr.BRANCHES[((clock.hour + 1) // 2) % 12] == hour[1], "Hour branch differs")
    rollover = "子初换日" in recorded.get("recorded_convention", "")
    if rollover:
        require(hour[1] == "子" and datetime.fromisoformat(timestamp).hour == 23, "Invalid late Zi")
        calendar_date += timedelta(days=1)
    expected = lr.DAYS[(calendar_date - date(2000, 1, 7)).days % 60]
    require(day == expected, "Day differs")
    return "子初换日" if rollover else "公历日柱相符"


def original_matches(board, chart):
    human, noble, general, earth = board["four_positions"]
    return (human["value"] == chart["human_stem"] and earth["value"] == chart["earth_branch"]
            and all(item["stem"] + item["value"] == chart[key]["pillar"] and
                    item["name"] == chart[key]["name"].replace("腾蛇", "螣蛇")
                    for item, key in ((noble, "noble_spirit"), (general, "general_spirit"))))


def assist(chart, recorded):
    """Never read a case ID, outcome, question, options or author to choose a rule."""
    pillars = chart["pillars"]
    earth = chart["earth_branch"]
    day, hour = pillars["day"], pillars["hour"][1]
    require(pillars == recorded["pillars"] and earth == recorded["recorded_earth_branch"]
            and chart.get("month_general") == recorded.get("month_general"), "Inconsistent metadata")
    calendar = check_record(pillars, recorded)
    inverse = inverse_month(chart["general_spirit"]["pillar"][1], earth, hour)
    observed = bool(chart.get("month_general"))
    month = chart["month_general"] if observed else inverse
    require(month == inverse, "Recorded general cannot reproduce the original position")
    board = jinkou(day, hour, month, earth)
    matches = original_matches(board, chart)
    alternate = None
    if not matches:
        alternate, board = board, _other_noble(board)
        require(original_matches(board, chart), "Unresolved original chart")
    positions = board["four_positions"]
    usage = _usage(positions)
    require(usage["用爻"] == board["used_position"], "Use position differs")
    three, five = _movements(positions)
    empty = board["xunkong"]
    four_void = FOUR_VOID["".join(empty)]
    for key, result in (("void_branches", empty), ("five_movements", five),
                        ("three_movements", three), ("four_void_element", four_void)):
        if chart.get(key) is not None:
            require(sorted(chart[key]) == sorted(result), "Rule differs for " + key)
    details = deepcopy(recorded)
    basis = "原载月将" if observed else "由将神支、时支、地分反推，原课未载月将"
    details.update({
        "月将依据": basis,
        "日时核对": calendar,
        "四位对照": board,
        "昼夜依据": "卯至申为昼，其余为夜" if matches else "另一昼夜贵人法与原课相合，下面另列时支法",
        "四位生克": [najia.relation_text(a["layer"], a["element"], b["layer"], b["element"])
                       for a, b in combinations(positions, 2)],
        "取用": usage,
        "三动": three, "五动": five,
        "四柱旬空": {name: lr.dayfacts(gz)[1] for name, gz in pillars.items()},
        "四大空亡": four_void, "日柱神煞": _stars(day),
    })
    if alternate:
        details["时支法对照"] = alternate
    if calendar == "子初换日":
        previous = lr.DAYS[(lr.DAYS.index(day) - 1) % 60]
        details["零点换日对照"] = jinkou(previous, hour, month, earth)
    if chart.get("use_line") and chart["use_line"] != usage["用爻"]:
        details["用爻差别"] = {"原记": chart["use_line"], "阴阳法": usage["用爻"]}
    return details


def transfer(chart, recorded):
    """Build the second method independently. Never expose Jinkou roles or the original author."""
    pillars = chart["pillars"]
    hour = pillars["hour"][1]
    month = chart.get("month_general")
    track = "daliuren" if month else "daliuren_inferred"
    if not month:
        month = inverse_month(chart["general_spirit"]["pillar"][1], chart["earth_branch"], hour)
    inputs = dict(day_gz=pillars["day"], hour_branch=hour, month_general=month,
                  month_branch=pillars["month"][1], noble_rule="liuren_daquan")
    board = lr.liuren(inputs)
    require(len(board["lessons"]) == 4 and len(board["transmissions"]) == 3 and
            len(board["heaven_earth"]) == 12, "Incomplete Daliuren board")
    role = ("月将为原课明载" if track == "daliuren" else
            "月将由原课将神支、时支、地分按月将加时反推，未独立查历")
    ref = {k: recorded[k] for k in ("cast_local_time", "time_zone", "precision", "recorded_date")
           if k in recorded}
    ref.update(pillars=deepcopy(pillars), 月将依据=role,
               排课="六壬大全起贵，按原载日柱与时支，卯至申为昼，酉至寅为夜。",
               四柱旬空={k: lr.dayfacts(v)[1] for k, v in pillars.items()})
    return track, dict(chart=board, reference=ref)


def native(case):
    chart, recorded = case["chart"], case["reference"]
    return dict(chart=deepcopy(chart), reference=assist(chart, recorded))


def views(case):
    track, second = transfer(case["chart"], case["reference"])
    return {"native": native(case), "chart_only": dict(chart=deepcopy(case["chart"]), reference={}),
            "question_only": dict(chart={}, reference={}), track: second}


def all_cases():
    rows = json.loads((HERE / "cases.json").read_bytes())
    packets, checks, positions = {}, Counter(), set()
    for case in rows:
        i, chart = case["case_id"], case["chart"]
        require(i not in packets and case["method"] == "jinkoujue", "Duplicate or incompatible event")
        signature = tuple(chart["pillars"][k] for k in ("year", "month", "day", "hour")) + (chart["earth_branch"],)
        require(signature not in positions, "Same four pillars and Earth branch")
        positions.add(signature)
        packet = native(case)
        packets[i] = {"native": packet}
        ref = packet["reference"]
        checks["charts"] += 1
        checks["recorded_month" if chart.get("month_general") else "inferred_month"] += 1
        checks["alternative_day_night"] += int("时支法对照" in ref)
        checks["use_line_difference"] += int("用爻差别" in ref)
        checks[ref["日时核对"]] += 1
    return packets, dict(checks)
