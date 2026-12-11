"""堪舆、选择和九星气学的离线规则。只生成赛时已知资料或由这些资料算出的盘。"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from functools import lru_cache
from math import atan2, degrees, hypot, isfinite


METHODS = {
    "mountain24": "罗经地盘正针二十四山",
    "bazhai_minggua": "八宅三元命卦",
    "bazhai_house": "八宅大游年（坐山起伏位）",
    "xuankong_xiagua": "三元玄空飞星（宅盘下卦）",
    "sanhe_water_yang": "三合水法（四阳局双山十二长生）",
    "landform_survey": "形势堪舆（现场相对测绘）",
    "jianchu_day": "择日（建除十二值日）",
    "huanghei_day": "择日（黄黑道十二神值日）",
    "kigaku_year_month": "九星气学（年盘与月盘）",
}
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
STEMS = "甲乙丙丁戊己庚辛壬癸"
SECTORS = ("壬子癸", "丑艮寅", "甲卯乙", "辰巽巳", "丙午丁", "未坤申", "庚酉辛", "戌乾亥")
COMPASS = ("北", "东北", "东", "东南", "南", "西南", "西", "西北")
TRIGRAMS = "坎艮震巽离坤兑乾"
YANG = frozenset("甲庚丙壬乾坤艮巽寅申巳亥")
FLIGHT = "中乾兑艮离坎坤震巽"
BASE = {1: "坎", 2: "坤", 3: "震", 4: "巽", 5: "中", 6: "乾", 7: "兑", 8: "艮", 9: "离"}
LOSHU = {palace: number for number, palace in BASE.items()}
POSITIONS = {palace: bearing for palace, bearing in zip(TRIGRAMS, COMPASS)}
POSITIONS["中"] = "中"
LOCALS = ("地元龙", "天元龙", "人元龙")
CN = timezone(timedelta(hours=8))
JP = timezone(timedelta(hours=9))
TERMS = ("立春", "惊蛰", "清明", "立夏", "芒种", "小暑", "立秋", "白露", "寒露", "立冬", "大雪", "小寒")
NINE_NAMES = (
    "一白水星",
    "二黑土星",
    "三碧木星",
    "四绿木星",
    "五黄土星",
    "六白金星",
    "七赤金星",
    "八白土星",
    "九紫火星",
)


def only(fields, required=(), optional=()):
    if not isinstance(fields, dict):
        raise ValueError("输入须为 JSON 对象")
    missing = set(required).difference(fields)
    unexpected = set(fields).difference((*required, *optional))
    if missing or unexpected:
        raise ValueError(f"缺少字段 {sorted(missing)}；无法识别的字段 {sorted(unexpected)}")


def number(value):
    if type(value) not in (int, float) or not isfinite(value):
        raise ValueError("需要有限数值")
    return float(value)


def instant(value):
    if not isinstance(value, str):
        raise ValueError("时间须为含偏移的 ISO 8601 字符串")
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("时间须为含偏移的 ISO 8601 字符串") from exc
    if dt.utcoffset() is None:
        raise ValueError("时间缺少明确的时区偏移")
    if not 1901 <= dt.year <= 2099:
        raise ValueError("本版本的历法输入限 1901–2099 年")
    return dt


def north(value):
    if value not in ("true", "magnetic", "grid"):
        raise ValueError("north_reference 须为 true、magnetic 或 grid 字符串")
    return value


def profile(name):
    for sector, mountains in enumerate(SECTORS):
        if name in mountains and len(name) == 1:
            slot = mountains.index(name)
            return {
                "mountain": name,
                "bearing_center_deg": (sector * 45 + (slot - 1) * 15) % 360,
                "palace": TRIGRAMS[sector],
                "direction": COMPASS[sector],
                "yuanlong": LOCALS[slot],
                "polarity": "阳" if name in YANG else "阴",
            }
    raise ValueError("山名无效")


def sector_of(azimuth):
    angle = number(azimuth)
    if not 0 <= angle <= 360:
        raise ValueError("罗盘角须在 0–360 度之间")
    angle %= 360
    index = int((angle + 7.5) // 15) % 24
    center = index * 15
    offset = ((angle - center + 180) % 360) - 180
    if abs(abs(offset) - 7.5) < 1e-9:
        raise ValueError("给定方位落在两山界线上")
    sector, slot = divmod((index + 1) % 24, 3)
    return {**profile(SECTORS[sector][slot]), "bearing_deg": angle, "offset_from_center_deg": offset}


def polar_axis(data):
    if "facing_deg" in data and "sitting_deg" in data:
        raise ValueError("只需提供 facing_deg 或 sitting_deg 之一")
    field = "facing_deg" if "facing_deg" in data else "sitting_deg"
    if field not in data:
        raise ValueError("缺少 facing_deg 或 sitting_deg")
    ref = north(data["north_reference"])
    if ref == "grid":
        raise ValueError("地图格网北需先以原案测量参数换算为真北或磁北方位")
    given = sector_of(data[field])
    opposite = sector_of((given["bearing_deg"] + 180) % 360)
    facing, sitting = (given, opposite) if field == "facing_deg" else (opposite, given)
    return {
        "north_reference": ref,
        "ring": "地盘正针",
        "azimuth_rule": "沿用原案选用的北向；不自动补磁偏角",
        "facing": facing,
        "sitting": sitting,
    }


def nine(n):
    return (n - 1) % 9 + 1


def stars(center, direction=1):
    return {palace: nine(center + index * direction) for index, palace in enumerate(FLIGHT)}


def bazhai_palaces(gua):
    bits = {"坤": 0, "震": 1, "坎": 2, "兑": 3, "艮": 4, "离": 5, "巽": 6, "乾": 7}
    relations = ("伏位", "祸害", "绝命", "天医", "生气", "六煞", "五鬼", "延年")
    labels = {
        "伏位": "辅弼",
        "祸害": "禄存",
        "绝命": "破军",
        "天医": "巨门",
        "生气": "贪狼",
        "六煞": "文曲",
        "五鬼": "廉贞",
        "延年": "武曲",
    }
    zones = {}
    for palace in TRIGRAMS:
        relation = relations[bits[gua] ^ bits[palace]]
        zones[palace] = {"direction": POSITIONS[palace], "relation": relation, "star": labels[relation]}
    return zones


def minggua(data):
    only(data, ("birth_timestamp", "formula_sex"), ("term_boundary",))
    sex = data["formula_sex"]
    if sex not in ("男式", "女式"):
        raise ValueError("formula_sex 须显式指定原案采用的男式或女式")
    moment = instant(data["birth_timestamp"]).astimezone(CN)
    basis = season(moment, data.get("term_boundary", "instant"))
    diff = basis["cycle_year"] - 1864
    seed = nine(1 - diff) if sex == "男式" else nine(5 + diff)
    assigned = (2 if sex == "男式" else 8) if seed == 5 else seed
    gua = BASE[assigned]
    return {
        "school": "三元命卦，以立春换年，中五男寄坤女寄艮",
        "cycle_year": basis["cycle_year"],
        "cycle_year_ganzhi": basis["cycle_year_ganzhi"],
        "term_boundary": basis["term_boundary"],
        "formula_sex": sex,
        "original_number": seed,
        "assigned_number": assigned,
        "gua": gua,
        "group": "东四命" if gua in "坎震巽离" else "西四命",
        "palaces": bazhai_palaces(gua),
    }


def compass_chart(data, method):
    optional = ("facing_deg", "sitting_deg")
    if method == "xuankong_xiagua":
        optional += ("period", "construction_timestamp")
    only(data, ("north_reference",), optional)
    result = polar_axis(data)
    if method == "mountain24":
        result["sectors"] = [profile(SECTORS[(i + 1) % 24 // 3][(i + 1) % 3]) for i in range(24)]
        return result
    sitting = result["sitting"]
    if method == "bazhai_house":
        dwelling = sitting["palace"]
        result.update(
            {
                "school": "坐山定宅卦并起伏位",
                "house_gua": dwelling,
                "house_group": "东四宅" if dwelling in "坎震巽离" else "西四宅",
                "palaces": bazhai_palaces(dwelling),
            }
        )
        return result
    if abs(sitting["offset_from_center_deg"]) >= 4.5:
        raise ValueError("本版只计算每山中央九度以内的下卦；兼向及界线须另定法")
    if ("period" in data) == ("construction_timestamp" in data):
        raise ValueError(
            "须提供已由原案确定的宅运 period 或已认定的起运时刻 construction_timestamp，二选一"
        )
    if "period" in data:
        period = data["period"]
        if type(period) is not int or not 1 <= period <= 9:
            raise ValueError("宅运须为 1–9 的整数")
        result["period_basis"] = "原案给定元运"
    else:
        moment = instant(data["construction_timestamp"]).astimezone(CN)
        effective_year = season(moment, "instant")["cycle_year"]
        period = ((effective_year - 1864) // 20) % 9 + 1
        result["period_basis"] = {
            "timestamp": moment.isoformat(),
            "cycle_year": effective_year,
            "rule": "1864年立春起一运，每二十个立春换运；该时刻作为起运依据由原案指定",
        }
    base = stars(period)
    layers = {}
    for name, mark in (("mountain_star", sitting), ("facing_star", result["facing"])):
        seed = base[mark["palace"]]
        slot = LOCALS.index(mark["yuanlong"])
        ref_mountain = mark["mountain"] if seed == 5 else SECTORS[TRIGRAMS.index(BASE[seed])][slot]
        step = 1 if ref_mountain in YANG else -1
        layers[name] = stars(seed, step)
        result[name + "_flight"] = {
            "center": seed,
            "polarity_mountain": ref_mountain,
            "direction": "顺" if step == 1 else "逆",
        }
    result.update(
        {
            "period": period,
            "school": "玄空下卦、五黄取本山同元阴阳",
            "palaces": {
                p: {
                    "direction": POSITIONS[p],
                    "period_star": base[p],
                    "mountain_star": layers["mountain_star"][p],
                    "facing_star": layers["facing_star"][p],
                }
                for p in FLIGHT
            },
        }
    )
    return result


@lru_cache(maxsize=48)
def year_terms(year):
    from lunar_python import Solar

    table = Solar.fromYmd(year, 7, 1).getLunar().getJieQiTable()
    return tuple(
        (datetime.fromisoformat(table[name].toYmdHms()).replace(tzinfo=CN), name) for name in TERMS
    )


def season(local, boundary):
    if boundary not in ("instant", "local_date"):
        raise ValueError("term_boundary 须为 instant 或 local_date")
    events = sorted(
        (dt.astimezone(local.tzinfo), term)
        for year in (local.year - 1, local.year, local.year + 1)
        for dt, term in year_terms(year)
    )

    def arrived(dt):
        return dt <= local if boundary == "instant" else dt.date() <= local.date()

    active = [(dt, name) for dt, name in events if arrived(dt)]
    term_at, term = active[-1]
    end_at, end_term = next(x for x in events if not arrived(x[0]))
    spring = max(dt for dt, name in active if name == "立春")
    month_index = TERMS.index(term)
    cycle_year = spring.year
    year_index = (cycle_year - 1984) % 60
    month_stem = (year_index * 2 + 2 + month_index) % 10
    month_branch = BRANCHES[(month_index + 2) % 12]
    return {
        "cycle_year": cycle_year,
        "cycle_month": month_index + 1,
        "cycle_year_ganzhi": STEMS[year_index % 10] + BRANCHES[year_index % 12],
        "cycle_month_ganzhi": STEMS[month_stem] + month_branch,
        "current_jie": term,
        "current_jie_at": term_at.isoformat(),
        "next_jie": end_term,
        "next_jie_at": end_at.isoformat(),
        "term_boundary": boundary,
    }


def calendar_chart(data, method):
    from lunar_python import Solar

    only(data, ("timestamp",), ("term_boundary",))
    jp = method == "kigaku_year_month"
    local = instant(data["timestamp"]).astimezone(JP if jp else CN)
    convention = data.get("term_boundary", "instant" if jp else "local_date")
    facts = season(local, convention)
    facts["local_timestamp"] = local.isoformat()
    facts["calendar_clock"] = "JST UTC+09:00" if jp else "北京时间 UTC+08:00"
    month_branch = BRANCHES.index(facts["cycle_month_ganzhi"][1])
    if jp:
        year = facts["cycle_year"]
        y_branch = BRANCHES.index(facts["cycle_year_ganzhi"][1])
        year_center = nine(1 + 2026 - year)
        # 子午卯酉、辰戌丑未、寅申巳亥的寅月中宫分别为八、五、二。
        first = (8, 5, 2)[y_branch % 3]
        month_center = nine(first - facts["cycle_month"] + 1)
        facts["school"] = "九星气学年家、月家；宫位按洛书顺行"
        for label, center in (("annual", year_center), ("monthly", month_center)):
            facts[label] = {
                "center": center,
                "palaces": {
                    p: {"direction": POSITIONS[p], "star": v, "name": NINE_NAMES[v - 1]}
                    for p, v in stars(center).items()
                },
            }
        return facts
    day = Solar.fromYmd(local.year, local.month, local.day).getLunar().getDayInGanZhi()
    facts["civil_day_ganzhi"] = day
    facts["civil_day_boundary"] = "北京时间子夜"
    day_index = BRANCHES.index(day[1])
    if method == "jianchu_day":
        names = list("建除满平定执破危成收开闭")
        start = month_branch
    else:
        names = "青龙 明堂 天刑 朱雀 金匮 天德 白虎 玉堂 天牢 玄武 司命 勾陈".split()
        start = (2 * (month_branch - 2)) % 12
    governing = names[(day_index - start) % 12]
    facts["day_officer"] = governing
    facts["month_table"] = {z: names[(i - start) % 12] for i, z in enumerate(BRANCHES)}
    if method == "huanghei_day":
        facts["traditional_class"] = (
            "黄道" if governing in ("青龙", "明堂", "金匮", "天德", "玉堂", "司命") else "黑道"
        )
    return facts


def sanhe_chart(data):
    only(data, ("bureau", "inlet_mountain", "outlet_mountain"))
    starts = {"木": "亥", "火": "寅", "金": "巳", "水": "申"}
    if data["bureau"] not in starts:
        raise ValueError("本版本只列四阳局，须指定原案已定的木、火、金或水局")
    pairs = "壬子 癸丑 艮寅 甲卯 乙辰 巽巳 丙午 丁未 坤申 庚酉 辛戌 乾亥".split()
    terms = "长生 沐浴 冠带 临官 帝旺 衰 病 死 墓 绝 胎 养".split()
    start = BRANCHES.index(starts[data["bureau"]])
    stages = {pair: terms[(i - start) % 12] for i, pair in enumerate(pairs)}

    def observed(field):
        value = data[field]
        if not isinstance(value, str) or not 1 <= len(value) <= 2:
            raise ValueError("需要实测天盘缝针所读山名或双山名")
        pair = next((pair for pair in pairs if value in pair), None)
        if not pair:
            raise ValueError("水口山名无效")
        return {"measured": value, "double_mountain": pair, "stage": stages[pair]}

    return {
        "bureau": data["bureau"],
        "ring": "天盘缝针读数",
        "school": "双山四阳局顺布",
        "inlet": observed("inlet_mountain"),
        "outlet": observed("outlet_mountain"),
        "twelve_stages": stages,
    }


def surveyed_landform(data):
    only(data, ("north_reference", "site_type", "features"))
    ref = north(data["north_reference"])
    if data["site_type"] not in ("阳宅", "阴宅"):
        raise ValueError("site_type 须为阳宅或阴宅")
    rows = data["features"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("至少需要一个实测地物")
    outputs = []
    for row in rows:
        only(row, ("kind", "east_m", "north_m", "up_m"))
        if row["kind"] not in (
            "山顶",
            "山脊点",
            "坡面点",
            "水面点",
            "水口",
            "来水点",
            "道路点",
            "建筑点",
            "树木点",
            "其他地物",
        ):
            raise ValueError("地物类别无效")
        east, north_m, up = (number(row[k]) for k in ("east_m", "north_m", "up_m"))
        horizontal = hypot(east, north_m)
        if not isfinite(horizontal) or not horizontal:
            raise ValueError("需有可计算的非零水平距离")
        outputs.append(
            {
                **row,
                "horizontal_m": horizontal,
                "azimuth_deg": degrees(atan2(east, north_m)) % 360,
                "elevation_angle_deg": degrees(atan2(up, horizontal)),
            }
        )
    return {
        "site_type": data["site_type"],
        "north_reference": ref,
        "datum": "以本案立极点为原点，东西、南北与高差均以米为单位",
        "features": outputs,
        "scope": "仅列已实测地物及其几何关系，不推定来龙、穴位和地形吉凶",
    }


def build(method: str, inputs: dict) -> dict:
    if method not in METHODS:
        raise ValueError(f"未知术数 {method}")
    if not isinstance(inputs, dict):
        raise ValueError("输入须为 JSON 对象")
    if method in ("mountain24", "bazhai_house", "xuankong_xiagua"):
        return compass_chart(inputs, method)
    if method in ("jianchu_day", "huanghei_day", "kigaku_year_month"):
        return calendar_chart(inputs, method)
    if method == "bazhai_minggua":
        return minggua(inputs)
    if method == "sanhe_water_yang":
        return sanhe_chart(inputs)
    return surveyed_landform(inputs)
