"""Public time-chart engine. No case database or evaluation outcomes are loaded."""
import argparse
from datetime import datetime, timedelta
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from chart_plugins import liuren as lr, qimen, najia
from community_cases.engine.meihua_zhouyi import LINE_TEXTS


STATIONS = "子丑艮寅卯辰巽巳午未坤申酉戌乾亥"
SPIRITS = "地主 阳德 和德 吕申 高丛 太阳 大炅 大神 大威 天道 大武 武德 太簇 阴主 阴德 大义".split()
PALACES = dict(zip("乾午艮卯酉坤子巽", (1, 2, 3, 4, 6, 7, 8, 9), strict=True))
SEASONS = {"春": ("震巽", "坤艮"), "夏": ("离", "乾兑"), "秋": ("乾兑", "震巽"), "冬": ("坎", "离")}
BY_BITS = {info[3]: (name, *info[:3]) for name, info in najia.SIX_NAMES.items()}


def taiyi(day, hour, solar_qi):
    """Hourly count with a distinct editorial status for each of the 144 possible boards."""
    total = lr.DAYS.index(day) * 12 + lr.BRANCHES.index(hour) + 1
    number = (total - 1) % 72 + 1
    yang = solar_qi in ("冬至", "大寒", "雨水", "春分", "谷雨", "小满")
    mode = "阳" if yang else "阴"
    table = json.loads((HERE / "taiyi_status.json").read_bytes())["results"]
    collation = table[mode + str(number)]
    missing = collation["unattested_fields"]
    differences = collation["different_fields"]
    blocked = bool(missing or differences)
    status = dict(edition="太乙秘书公开录文", compared_fields=10 - len(missing),
                  different_fields=differences, unattested_fields=missing,
                  core_fields_agree_in_this_edition=not blocked, formal_core_chart_blocked=blocked)
    if blocked:
        return {"bureau": number, "dun": mode, "source_check": status}
    ring = list(PALACES) if yang else list(reversed(PALACES))
    station = ring[(number - 1) // 3 % 8]
    palace = PALACES[station]
    start = STATIONS.index("申" if yang else "寅")
    twice = "乾坤" if yang else "艮巽"
    path = "".join(s * (2 if s in twice else 1) for s in STATIONS[start:] + STATIONS[:start])
    eye = path[(number - 1) % len(path)]
    plan = lr.shift("寅" if yang else "申", 1 - number)
    strike = STATIONS[(STATIONS.index(eye) + STATIONS.index("艮") - STATIONS.index(plan)) % 16]

    def count(origin):
        begin = STATIONS.index(origin)
        distance = (STATIONS.index(station) - begin) % 16
        return PALACES.get(origin, 1) + sum(
            PALACES.get(STATIONS[(begin + i) % 16], 0) for i in range(1, distance))

    result = dict(count_mode="hourly", lunar_year=None, accumulated_units=total, bureau=number,
                  dun=mode, cycle_index=(total - 1) % 360 + 1, epoch=None,
                  origin="日序与时序入局，冬夏至换遁", palaces=PALACES.copy(),
                  stations=[dict(station=s, spirit=n) for s, n in zip(STATIONS, SPIRITS, strict=True)],
                  taiyi_palace=palace, sky_eye=eye, sky_eye_name=SPIRITS[STATIONS.index(eye)],
                  plan_spirit=plan, strike_spirit=strike, strike_spirit_name=SPIRITS[STATIONS.index(strike)],
                  source_check=status)
    for role, origin in (("host", eye), ("guest", strike)):
        value = count(origin)
        general = value % 10 or value // 10
        result[role + "_count"] = value
        result[role + "_general"] = general
        result[role + "_assistant"] = (general * 3 - 1) % 10 + 1
    return result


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


def describe(bits):
    name, full, upper, lower = BY_BITS[bits]
    return dict(name=name, full_name=full, upper=upper, lower=lower, bits_bottom_up=bits,
                upper_element=najia.TRIGRAM[upper][1], lower_element=najia.TRIGRAM[lower][1])


def meihua(year_branch, month, lunar_day, hour, day):
    order = "乾兑离震巽坎艮坤"
    upper_sum = lr.BRANCHES.index(year_branch) + 1 + month + lunar_day
    total = upper_sum + lr.BRANCHES.index(hour) + 1
    upper, lower = order[(upper_sum - 1) % 8], order[(total - 1) % 8]
    pivot = (total - 1) % 6
    bits = najia.TRIGRAM[lower][2] + najia.TRIGRAM[upper][2]
    changed = bits[:pivot] + str(1 - int(bits[pivot])) + bits[pivot + 1:]
    basis = changed if bits in {"000000", "111111"} else bits
    mutual = describe(basis[1:4] + basis[2:5])
    base, after = describe(bits), describe(changed)
    body, use = (upper, lower) if pivot < 3 else (lower, upper)
    changing = after["lower" if pivot < 3 else "upper"]
    body_element = najia.TRIGRAM[body][1]

    def relation(other, label):
        tag = najia.element_relation(body_element, najia.TRIGRAM[other][1])
        return {"同": f"体与{label}比和", "生": f"体生{label}", "克": f"体克{label}",
                "受生": f"{label}生体", "受克": f"{label}克体"}[tag]

    relations = dict(body=body, body_half="上" if pivot < 3 else "下", body_element=body_element,
                     use=use, use_half="下" if pivot < 3 else "上", use_element=najia.TRIGRAM[use][1],
                     changed_use=changing, changed_use_element=najia.TRIGRAM[changing][1],
                     base_relation=relation(use, "用"), changed_relation=relation(changing, "变用"),
                     mutual_upper_relation=relation(mutual["upper"], "上互"),
                     mutual_lower_relation=relation(mutual["lower"], "下互"))
    lines = []
    for i, bit in enumerate(bits):
        character = "九" if bit == "1" else "六"
        label = "初" + character if i == 0 else "上" + character if i == 5 else character + "二三四五"[i - 1]
        lines.append(dict(position=i + 1, line_name=label, before="阴阳"[int(bit)],
                          after="阴阳"[int(changed[i])], moving=i == pivot, text=LINE_TEXTS[base["name"]][i]))
    season = "春夏秋冬"[(month - 1) // 3]
    timing = [dict(days_after=i, ganzhi=lr.DAYS[(lr.DAYS.index(day) + i) % 60]) for i in range(1, 13)]
    return dict(method="meihua", version="meihua-1.0.0", moving_line=pivot + 1, lines=lines,
                hexagrams=dict(base=base, changed=after, mutual=mutual, mutual_basis="变卦" if basis == changed else "本卦"),
                relations=relations, timing=dict(following_twelve_days=timing),
                calendar=dict(day_ganzhi=day, hour_branch=hour, season_for_lookup=season,
                              seasonal_prosperous=list(SEASONS[season][0]), seasonal_weak=list(SEASONS[season][1])))


def build(clock, earth=None, recorded_general=None):
    moment = datetime.fromisoformat(clock)
    if moment.utcoffset() != timedelta(hours=8) or moment.microsecond or not 1901 <= moment.year <= 2099:
        raise ValueError("需要 1901 至 2099 年的东八区标准时，精确到整秒")
    if (earth is None) != (recorded_general is None):
        raise ValueError("金口诀要求同时提供地分和原录月将")
    civil = moment.isoformat(timespec="seconds")
    calendar = lr.calendar({"civil_datetime": civil})
    qi = qimen.build("qimen", {"mode": "civil_chaibu", "civil_time": civil})
    year, month, day, hour = qi["ganzhi"]
    if day != calendar["day_gz"] or hour[1] != calendar["hour_branch"]:
        raise ValueError("23 时换日和午夜换日口径分歧，停止联合出盘")
    qi = {k: v for k, v in qi.items() if k not in ("nianming", "subject_year_ganzhi")}
    year_branch = qi["calendar"].get("lunar_year_branch") or qimen._calendar(civil)["lunar_year_branch"]
    qi["calendar"] = {k: v for k, v in qi["calendar"].items()
                      if k in ("term", "yuan", "fu_tou", "ganzhi", "time_basis")}
    small = lr.build("xiaoliuren", {"civil_datetime": civil})
    small = {k: v for k, v in small.items()
             if k in ("hour_branch", "palaces", "month_palace", "day_palace", "hour_palace")}
    plum = meihua(year_branch, calendar["lunar_month"], calendar["lunar_day"], hour[1], day)
    if calendar["is_leap_month"]:
        for board in (plum, small):
            board["leap_month_rule"] = "沿用同名月份的月序数"
    charts = dict(daliuren=lr.build("daliuren", {"civil_datetime": civil, "noble_rule": "liuren_daquan"}),
                  xiaoliuren=small, meihua_time=plum, qimen_time=qi)
    ty = taiyi(day, hour[1], calendar["qi"])
    if not ty["source_check"]["formal_core_chart_blocked"]:
        charts["taiyi"] = ty
    if earth is not None:
        charts["jinkoujue"] = jinkou(day, hour[1], recorded_general, earth)
    return {"charts": charts, "pillars": [year, month, day, hour], "taiyi_check": ty["source_check"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--time", required=True)
    parser.add_argument("--earth")
    parser.add_argument("--month-general")
    parser.add_argument("--method", choices=("qimen_time", "meihua_time", "daliuren", "xiaoliuren", "jinkoujue", "taiyi"))
    args = parser.parse_args()
    result = build(args.time, args.earth, args.month_general)
    if args.method:
        if args.method not in result["charts"]:
            parser.error("该盘缺原始条件，或本局校勘未通过")
        result = result["charts"][args.method]
    print(json.dumps(result, ensure_ascii=False, indent=2))
