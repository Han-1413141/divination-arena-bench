"""离线排一掌经四宫、姓名五格、皇极纪年及大定问事卦。"""

from __future__ import annotations

from datetime import datetime, timedelta
from importlib.metadata import version

BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
DAY_CYCLE = tuple("甲乙丙丁戊己庚辛壬癸"[n % 10] + BRANCHES[n % 12] for n in range(60))
STARS = ("天贵", "天厄", "天权", "天破", "天奸", "天文", "天福", "天驿", "天孤", "天刃", "天艺", "天寿")
PATHS = ("佛道", "鬼道", "人道", "畜道", "修罗", "仙道")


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
    if version("lunar-python") != "1.4.8":
        raise ValueError("公历输入使用随附的 lunar-python 1.4.8")
    from lunar_python import Solar

    return Solar.fromYmdHms(
        when.year, when.month, when.day, when.hour, when.minute, when.second
    ).getLunar()


def _yizhangjing(data):
    if "local_datetime" in data:
        _fields(data, ("sex", "local_datetime"))
        lunar = _local_calendar(data["local_datetime"])
        fields = {
            "sex": data["sex"],
            "year_branch": lunar.getYearZhi(),
            "lunar_month": abs(lunar.getMonth()),
            "is_leap_month": lunar.getMonth() < 0,
            "lunar_day": lunar.getDay(),
            "hour_branch": lunar.getTimeZhi(),
        }
        return {
            **_yizhangjing(fields),
            "calendar_conversion": "UTC+08:00 民用时，正月初一换年，零时换民用日",
            "normalized_input": fields,
        }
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
    for label, step in zip(("年", "月", "日", "时"), (0, month - 1, day - 1, hour), strict=True):
        pos = (pos + direction * step) % 12
        positions.append(
            {"period": label, "branch": BRANCHES[pos], "star": STARS[pos], "path": PATHS[pos % 6]}
        )
    return {
        "edition": "神机妙算达摩一掌经·十二星总论，非闰月",
        "direction": "顺" if direction == 1 else "逆",
        "positions": positions,
    }


def _wuge(data):
    variant = _symbol(data.get("stroke_convention"), ("source_recorded",))
    if variant == "source_recorded":
        _fields(data, ("stroke_convention", "surname_strokes", "given_strokes"))
        groups = []
        for field in ("surname_strokes", "given_strokes"):
            values = data[field]
            if not isinstance(values, list) or not values:
                raise ValueError("姓与名各须一组原始笔画数")
            groups.append([_integer(x, 1, 256) for x in values])
        surname, given = groups
    heaven = sum(surname) + int(len(surname) == 1)
    person = surname[-1] + given[0]
    earth = sum(given) + int(len(given) == 1)
    return {
        "edition": "熊崎健翁《最新姓名学》五格加假成一",
        "stroke_convention": variant,
        "surname_strokes": surname,
        "given_strokes": given,
        "grids": {
            "天格": heaven,
            "人格": person,
            "地格": earth,
            "外格": heaven + earth - person,
            "总格": sum(surname) + sum(given),
        },
    }


def _huangji(data):
    _fields(data, ("era", "year"))
    era = _symbol(data["era"], ("CE", "BCE"))
    year = _integer(data["year"], 1, 1000000000)
    astro = year if era == "CE" else 1 - year
    offset = (2236 - 1) * 30 + (astro - 34)
    if offset < 0:
        raise ValueError("该年份早于本纪元。第一元之前的循环没有定义")
    cycle, within = divmod(offset, 129600)
    hui_index, within_hui = divmod(within, 10800)
    yun_index, within_yun = divmod(within_hui, 360)
    shi_index, within_shi = divmod(within_yun, 30)
    return {
        "edition": "皇极经世书·四库本·以运经世",
        "epoch": {
            "era": "CE",
            "year": 34,
            "record": "汉光武建武十年甲午",
            "shi_in_yuan": 2236,
            "year_in_shi": 1,
        },
        "dated_unit": "标有该公元年份的中国纪年岁次",
        "year_ganzhi": DAY_CYCLE[(30 + astro - 34) % 60],
        "yuan": cycle + 1,
        "hui_in_yuan": hui_index + 1,
        "hui_branch": BRANCHES[hui_index],
        "yun_in_hui": yun_index + 1,
        "yun_in_yuan": within // 360 + 1,
        "shi_in_yun": shi_index + 1,
        "shi_in_yuan": within // 30 + 1,
        "shi_branch": BRANCHES[shi_index],
        "year_in_shi": within_shi + 1,
        "year_in_yuan": within + 1,
    }


def build(method, data):
    return {"name_wuge": _wuge, "huangji_yunshi": _huangji, "yizhangjing": _yizhangjing}[method](data)
