"""离线排一掌经四宫、姓名五格、皇极纪年及大定问事卦。"""
from __future__ import annotations

import gzip
from datetime import datetime, timedelta
from functools import lru_cache
from .calendar import solar_class
from pathlib import Path

from .hexagrams import BRANCHES, DAY_CYCLE, HOUSE, SIX_NAMES, STEMS, TRIGRAM

METHODS = {
    "yizhangjing": "一掌经四宫",
    "name_wuge": "姓名五格",
    "huangji_yunshi": "皇极经世元会运世纪年",
    "dading_wenshi": "大定数问事起策与合卦",
    "dading_birth": "大定新编生辰先天元数",
}

EVIDENCE = Path(__file__).resolve().parents[1] / "data"
STARS = ("天贵", "天厄", "天权", "天破", "天奸", "天文", "天福", "天驿", "天孤", "天刃", "天艺", "天寿")
PATHS = ("佛道", "鬼道", "人道", "畜道", "修罗", "仙道")
WUGE_EXAMPLE_COUNTS = dict(zip("吉田茂乾新兵衛原敬", (6, 5, 11, 11, 13, 7, 16, 10, 13), strict=True))


def _fields(inputs, required):
    if not isinstance(inputs, dict) or set(inputs) != set(required):
        raise ValueError("这套排法只接受以下原始字段：" + "、".join(required))


def _integer(value, lo, hi):
    if type(value) is not int or not lo <= value <= hi:
        raise ValueError(f"数值须为 {lo} 至 {hi} 的整数")
    return value


def _symbol(value, options):
    if not isinstance(value, str) or value not in tuple(options):
        raise ValueError("需要以下值之一：" + "、".join(options))
    return value


def _local_calendar(timestamp):
    if not isinstance(timestamp, str) or "T" not in timestamp:
        raise ValueError("需要带 +08:00 的 ISO 公历时间")
    when = datetime.fromisoformat(timestamp)
    if when.utcoffset() != timedelta(hours=8) or not 1901 <= when.year <= 2100:
        raise ValueError("公历模式只接受 1901 至 2100 年间明确以 UTC+08:00 记录的时间")
    Solar = solar_class()
    return Solar.fromYmdHms(when.year,when.month,when.day,when.hour,when.minute,when.second).getLunar()


def _yizhangjing(data):
    if "local_datetime" in data:
        _fields(data, ("sex","local_datetime"))
        lunar = _local_calendar(data["local_datetime"])
        fields = {"sex":data["sex"], "year_branch":lunar.getYearZhi(), "lunar_month":abs(lunar.getMonth()),
                  "is_leap_month":lunar.getMonth()<0, "lunar_day":lunar.getDay(), "hour_branch":lunar.getTimeZhi()}
        return {**_yizhangjing(fields), "calendar_conversion":"UTC+08:00 民用时，正月初一换年，零时换民用日",
                "normalized_input":fields}
    _fields(data, ("sex", "year_branch", "lunar_month", "is_leap_month", "lunar_day", "hour_branch"))
    if data["is_leap_month"] is not False:
        raise ValueError("本版只纳入原历明确为非闰月的记录")
    direction = 1 if _symbol(data["sex"], ("male", "female")) == "male" else -1
    year = BRANCHES.index(_symbol(data["year_branch"], BRANCHES))
    month = _integer(data["lunar_month"], 1, 12)
    day = _integer(data["lunar_day"], 1, 30)
    hour = BRANCHES.index(_symbol(data["hour_branch"], BRANCHES))
    positions = []
    pos = year
    for label, step in zip(("年", "月", "日", "时"), (0, month-1, day-1, hour), strict=True):
        pos = (pos + direction*step) % 12
        positions.append({"period": label, "branch": BRANCHES[pos], "star": STARS[pos], "path": PATHS[pos%6]})
    return {"edition": "神机妙算达摩一掌经·十二星总论，非闰月", "direction": "顺" if direction==1 else "逆",
            "positions": positions}


@lru_cache(maxsize=1)
def _unihan():
    with gzip.open(EVIDENCE / "kTotalStrokes-17.0.tsv.gz", "rt", encoding="ascii") as stream:
        return {chr(int(code, 16)): int(count) for code, count in (line.split("\t") for line in stream)}


def _wuge(data):
    variant = _symbol(data.get("stroke_convention"), ("kumasaki_examples", "source_recorded", "unihan17"))
    if variant == "source_recorded":
        _fields(data, ("stroke_convention", "surname_strokes", "given_strokes"))
        groups = []
        for field in ("surname_strokes", "given_strokes"):
            values = data[field]
            if not isinstance(values, list) or not values:
                raise ValueError("姓与名各须一组原始笔画数")
            groups.append([_integer(x, 1, 256) for x in values])
        surname, given = groups
    else:
        _fields(data, ("stroke_convention", "surname", "given_name"))
        table = _unihan() if variant == "unihan17" else WUGE_EXAMPLE_COUNTS
        groups = []
        for field in ("surname","given_name"):
            name = data[field]
            if not isinstance(name, str) or not name or any(ch not in table for ch in name):
                raise ValueError("指定笔画版本不含输入字，或姓/名为空")
            groups.append([table[ch] for ch in name])
        surname, given = groups
    heaven = sum(surname) + int(len(surname)==1)
    person = surname[-1] + given[0]
    earth = sum(given) + int(len(given)==1)
    return {"edition": "熊崎健翁《最新姓名学》五格加假成一", "stroke_convention":variant,
            "surname_strokes":surname, "given_strokes":given,
            "grids":{"天格":heaven, "人格":person, "地格":earth,
                     "外格":heaven+earth-person, "总格":sum(surname)+sum(given)}}


def _huangji(data):
    _fields(data, ("era", "year"))
    era = _symbol(data["era"], ("CE", "BCE"))
    year = _integer(data["year"], 1, 1000000000)
    astro = year if era=="CE" else 1-year
    offset = (2236-1)*30 + (astro-34)
    if offset < 0:
        raise ValueError("该年份早于本纪元。第一元之前的循环没有定义")
    cycle, within = divmod(offset, 129600)
    hui_index, within_hui = divmod(within, 10800)
    yun_index, within_yun = divmod(within_hui, 360)
    shi_index, within_shi = divmod(within_yun, 30)
    return {"edition":"皇极经世书·四库本·以运经世", "epoch":{
            "era":"CE", "year":34, "record":"汉光武建武十年甲午", "shi_in_yuan":2236, "year_in_shi":1},
            "dated_unit":"标有该公元年份的中国纪年岁次", "year_ganzhi":DAY_CYCLE[(30+astro-34)%60],
            "yuan":cycle+1, "hui_in_yuan":hui_index+1, "hui_branch":BRANCHES[hui_index],
            "yun_in_hui":yun_index+1, "yun_in_yuan":within//360+1,
            "shi_in_yun":shi_index+1, "shi_in_yuan":within//30+1,
            "shi_branch":BRANCHES[shi_index], "year_in_shi":within_shi+1, "year_in_yuan":within+1}


STICK_VALUES = dict(zip(("乾","兑","离","震","巽","坎","艮","坤"), range(126, 169, 6), strict=True))
DADING_BY_STEM = {
    "甲":(112,137,109,119,228,248), "丙":(35,34,98,57,131,135),
    "戊":(62,107,75,70,222,225), "庚":(83,129,94,107,99,266), "壬":(105,158,202,112,249,249),
    "乙":(190,228,98,177,177,303), "丁":(61,56,83,187,86,122),
    "己":(49,116,91,171,95,190), "辛":(105,120,136,217,101,163), "癸":(183,249,91,293,190,296),
}
PILLAR_VALUES = {pair:DADING_BY_STEM[pair[0]][BRANCHES.index(pair[1])//2] for pair in DAY_CYCLE}
DADING_GUA = {1:"艮", 2:"兑", 3:"坎", 4:"离", 5:"震", 6:"巽", 7:"巽", 8:"坤", 9:"乾"}
OLD_BRANCHES = frozenset("子寅辰未酉亥")
PAIR_NAMES = {(upper,lower):name for name,(_,upper,lower,_) in SIX_NAMES.items()}
BITS_TO_TRI = {row[2]:name for name,row in TRIGRAM.items()}
MOVING = {branch:i for i,pair in enumerate(("亥子","丑戌","寅酉","卯申","辰未","巳午"), 1) for branch in pair}


def _dading_hex(number, day_branch):
    raw = [int(c) for c in f"{_integer(number, 1, 9999):04d}"]
    pair_sums = [sum(raw[:2]), sum(raw[2:])]
    tri = [DADING_GUA[(v-1)%9+1] if v else None for v in pair_sums]
    upper, lower = tri[0] or tri[1], tri[1] or tri[0]
    moving = MOVING[_symbol(day_branch, BRANCHES)]
    before = TRIGRAM[lower][2] + TRIGRAM[upper][2]
    after = before[:moving-1] + ("1" if before[moving-1]=="0" else "0") + before[moving:]
    changed_lower, changed_upper = BITS_TO_TRI[after[:3]], BITS_TO_TRI[after[3:]]
    return {"four_digits":raw, "digits_with_borrowing":[v or raw[(i+2)%4] or None for i,v in enumerate(raw)],
            "pair_sums":pair_sums, "moving_line_from_bottom":moving,
            "base_hexagram":{"upper":upper, "lower":lower, "name":PAIR_NAMES[(upper,lower)],
                             "lines_bottom_up":before},
            "changed_hexagram":{"upper":changed_upper, "lower":changed_lower,
                                "name":PAIR_NAMES[(changed_upper,changed_lower)], "lines_bottom_up":after}}


PILLAR_FIELDS = ("year_pillar","month_pillar","day_pillar","hour_pillar")


def _printed_pillars(data):
    pillars = [_symbol(data[field], DAY_CYCLE) for field in PILLAR_FIELDS]
    expected_month = (2*(STEMS.index(pillars[0][0])%5)+2+(BRANCHES.index(pillars[1][1])-2)%12)%10
    expected_hour = (2*(STEMS.index(pillars[2][0])%5)+BRANCHES.index(pillars[3][1]))%10
    if STEMS[expected_month] != pillars[1][0] or STEMS[expected_hour] != pillars[3][0]:
        raise ValueError("年与月或日与时的干支不相配")
    return pillars


def _calendar_pillars(value):
    lunar = _local_calendar(value)
    return dict(zip(PILLAR_FIELDS,(lunar.getYearInGanZhiExact(), lunar.getMonthInGanZhiExact(),
                                   lunar.getDayInGanZhiExact(), lunar.getTimeInGanZhi()),strict=True))


PILLAR_CONVENTION = "UTC+08:00 民用时，立春换年、交节换月、23时换日"


def _dading(data):
    if "local_datetime" in data:
        obs = ("observation_type","first_observed_trigram","second_observed_trigram")
        _fields(data, (*obs, "local_datetime"))
        fields = {key:data[key] for key in obs}
        fields.update(_calendar_pillars(data["local_datetime"]))
        return {**_dading(fields), "calendar_conversion":PILLAR_CONVENTION}
    _fields(data, ("observation_type","first_observed_trigram","second_observed_trigram",
                   "year_pillar","month_pillar","day_pillar","hour_pillar"))
    mode = _symbol(data["observation_type"], ("two_movements","motion_and_stillness"))
    upper = _symbol(data["first_observed_trigram"], STICK_VALUES)
    lower = _symbol(data["second_observed_trigram"], STICK_VALUES)
    fields = PILLAR_FIELDS
    pillars = _printed_pillars(data)
    old = sum(pillar[1] in OLD_BRANCHES for pillar in pillars)
    addition = 720 if old>=2 else 360
    deduction = (11,11,3,3,11,11,4,4,9,9)[STEMS.index(pillars[0][0])]
    number = STICK_VALUES[upper] + STICK_VALUES[lower] + sum(PILLAR_VALUES[p] for p in pillars) + addition - deduction
    return {"edition":"皇极经世心易发微四·大定根源至卦有动爻", "observation_type":mode,
            "initial_trigrams":[{"role":role,"trigram":v,"sticks":STICK_VALUES[v]}
                for role,v in zip(("上","下"),(upper,lower), strict=True)],
            "pillars":[{"period":k,"pillar":p,"sticks":PILLAR_VALUES[p]} for k,p in zip(fields,pillars, strict=True)],
            "old_count":old, "young_count":4-old, "added_sticks":addition, "year_deduction":deduction,
            "sticks":number, **_dading_hex(number,pillars[2][1])}


DD_BIRTH_STEMS = dict(zip(STEMS, "乾坤艮兑坎离震巽乾坤", strict=True))
DD_BIRTH_BRANCHES = dict(zip(BRANCHES, "坎艮艮震巽巽离坤坤兑乾乾", strict=True))
DD_BIRTH_BASE = dict(zip("艮兑坎离震巽坤乾", (1,2,3,4,5,6,8,9), strict=True))
DD_BIRTH_PALACE = dict(zip("乾坎艮震巽离坤兑", (12,7,9,5,8,6,16,17), strict=True))


def _birth_sticks(pair):
    upper, lower = DD_BIRTH_STEMS[pair[0]], DD_BIRTH_BRANCHES[pair[1]]
    palace = HOUSE[TRIGRAM[lower][2] + TRIGRAM[upper][2]][0]
    base = DD_BIRTH_BASE[upper] + (DD_BIRTH_BASE[lower] if lower != upper else 0)
    multiplier = DD_BIRTH_PALACE[palace]
    return {"pillar":pair,"upper":upper,"lower":lower,"hexagram":PAIR_NAMES[(upper,lower)],
            "palace":palace,"base":base,"palace_sticks":multiplier,"sticks":base*(multiplier+1)}


def _dading_birth(data):
    if "period_request" in data:
        req = data["period_request"]
        if not isinstance(req, dict):
            raise ValueError("所问时期须为对象")
        period_fields = ("year_pillar","month_pillar","day_pillar")
        if "local_datetime" in req:
            _fields(req, ("local_datetime","precision"))
            depth = ("year","month","day").index(_symbol(req["precision"],("year","month","day")))+1
            converted = _calendar_pillars(req["local_datetime"])
            period = {f:converted[f] for f in period_fields[:depth]}
        else:
            depth = len(req)
            if depth not in (1,2,3):
                raise ValueError("起流年须给年柱，起月日须按年月日依次给齐")
            _fields(req, period_fields[:depth])
            period = {f:_symbol(req[f], DAY_CYCLE) for f in period_fields[:depth]}
            if depth >= 2:
                _printed_pillars({**period,"day_pillar":"甲子","hour_pillar":"甲子"})
        chart = _dading_birth({k:v for k,v in data.items() if k != "period_request"})
        total = chart["prenatal_number"]
        periods = []
        for field, pillar in period.items():
            row = _birth_sticks(pillar)
            total += row["sticks"]
            periods.append({"period":field,"pillar":pillar,"added_sticks":row["sticks"],
                            "total":total, "four_digits":[int(v) for v in f"{total:04d}"]})
        return {**chart,"target_periods":periods}
    if "local_datetime" in data:
        _fields(data, ("local_datetime",))
        return {**_dading_birth(_calendar_pillars(data["local_datetime"])), "calendar_conversion":PILLAR_CONVENTION}
    _fields(data,PILLAR_FIELDS)
    pillars = _printed_pillars(data)
    birth_rows = [dict(period=field, **_birth_sticks(pair)) for field,pair in zip(PILLAR_FIELDS,pillars,strict=True)]
    addition = 720 if pillars[0][1] in OLD_BRANCHES else 360
    total = sum(r["sticks"] for r in birth_rows) + addition
    return {"edition":"杨向春《大定新编》卷一·起先天例", "pillars":birth_rows,
            "birth_year_branch":pillars[0][1], "added_sticks":addition, "prenatal_number":total,
            "places":[{"place":k,"digit":int(v),"trigram":DADING_GUA.get(int(v))}
                       for k,v in zip("元会运世",f"{total:04d}",strict=True)]}


def build(method, inputs):
    functions = {"yizhangjing":_yizhangjing, "name_wuge":_wuge,
                 "huangji_yunshi":_huangji, "dading_wenshi":_dading, "dading_birth":_dading_birth}
    if method not in functions or not isinstance(inputs, dict):
        raise ValueError("需要已登记的方法和原始输入对象")
    return functions[method](inputs)
