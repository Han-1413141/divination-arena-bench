"""单例排盘，不生成随机起卦，不读取案例、评分或远端资料。"""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timedelta

BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
DAY_CYCLE = tuple("甲乙丙丁戊己庚辛壬癸"[n % 10] + BRANCHES[n % 12] for n in range(60))
RING = (1, 8, 3, 4, 9, 2, 7, 6)
STARS = dict(zip(RING, ("天蓬", "天任", "天冲", "天辅", "天英", "天芮", "天柱", "天心")))
DOORS = dict(zip(RING, "休生伤杜景死惊开"))
GODS = ("值符", "螣蛇", "太阴", "六合", "白虎", "玄武", "九地", "九天")
STEMS = "戊己庚辛壬癸丁丙乙"
TERMS = dict(
    zip(
        (
            "冬至",
            "小寒",
            "大寒",
            "立春",
            "雨水",
            "惊蛰",
            "春分",
            "清明",
            "谷雨",
            "立夏",
            "小满",
            "芒种",
            "夏至",
            "小暑",
            "大暑",
            "立秋",
            "处暑",
            "白露",
            "秋分",
            "寒露",
            "霜降",
            "立冬",
            "小雪",
            "大雪",
        ),
        (
            "174",
            "285",
            "396",
            "852",
            "963",
            "174",
            "396",
            "417",
            "528",
            "417",
            "528",
            "639",
            "936",
            "825",
            "714",
            "258",
            "147",
            "936",
            "714",
            "693",
            "582",
            "693",
            "582",
            "471",
        ),
        strict=True,
    )
)
PALACE = dict(zip("子丑寅卯辰巳午未申酉戌亥", (1, 8, 8, 3, 4, 4, 9, 2, 2, 7, 6, 6)))


def _keys(data, allowed, required=()):
    if not isinstance(data, dict) or set(data) - set(allowed) or set(required) - set(data):
        raise ValueError(
            f"输入字段不符合方法要求。可用字段 {sorted(allowed)}，必需 {sorted(required)}。"
        )


def _calendar(clock):
    if not isinstance(clock, str) or "T" not in clock:
        raise ValueError("civil_time须为带+08:00的日期及时分秒")
    local = datetime.fromisoformat(clock)
    if local.utcoffset() != timedelta(hours=8) or not 1901 <= local.year <= 2099:
        raise ValueError("此历算版本支持1901–2099年的UTC+08:00标准时，未换算地方真太阳时")
    from lunar_python import Solar

    lunar = Solar.fromYmdHms(
        local.year, local.month, local.day, local.hour, local.minute, local.second
    ).getLunar()
    prev_term = lunar.getPrevJieQi(False)
    return {
        "civil_time": clock,
        "time_basis": "UTC+08:00标准时，干支日23时换日，节气按交节时刻",
        "ganzhi": [
            lunar.getYearInGanZhiExact(),
            lunar.getMonthInGanZhiExact(),
            lunar.getDayInGanZhiExact(),
            lunar.getTimeInGanZhi(),
        ],
        "lunar_year_branch": lunar.getYearZhi(),
        "lunar_month": lunar.getMonth(),
        "lunar_day": lunar.getDay(),
        "term": prev_term.getName(),
        "term_began": prev_term.getSolar().toYmdHms(),
    }


def _shift_map(original, start, target):
    offset = RING.index(target) - RING.index(start)
    return {RING[(index + offset) % 8]: original[palace] for index, palace in enumerate(RING)}


def _spirits(start, step):
    return {RING[(RING.index(start) + step * i) % 8]: name for i, name in enumerate(GODS)}


def _void(ganzhi):
    return ("戌亥", "申酉", "午未", "辰巳", "寅卯", "子丑")[DAY_CYCLE.index(ganzhi) // 10]


def _flying(chart, scheme):
    """飞盘的星、门、神不沿转盘的八宫环旋转。两种已指明的排法分别计算。"""
    ju, dun = chart["ju"], chart["dun"]
    hour = chart["ganzhi"][3]
    step = 1 if dun == "阳" else -1
    if scheme not in ("nine_spirits_skip_center", "longyin21_yin_nine_gates"):
        raise ValueError("未登记的飞盘版本")
    if scheme == "longyin21_yin_nine_gates" and dun != "阴":
        raise ValueError("龙隐21期的九门排法只核到阴遁，不外推至阳遁")
    rows = chart["palaces"]
    earth = {r["palace"]: r["earth_stem"] for r in rows}
    wherever = {s: p for p, s in earth.items()}
    first = wherever[chart["concealed_jia_stem"]]
    target = wherever[hour[0]] if hour[0] != "甲" else first
    hour_offset = DAY_CYCLE.index(hour) % 10
    door_target = (first - 1 + step * hour_offset) % 9 + 1
    three_rings = scheme == "longyin21_yin_nine_gates"
    # 龙隐第21期原图阴遁的星、门按洛书号递增，九神按阴遁逆飞。
    star_step = 1 if three_rings else step
    star_base = {p: STARS.get(p, "天禽") for p in range(1, 10)}
    sky = {}
    stars = {}
    for i in range(9):
        place = 1 + (target - 1 + star_step * i) % 9
        old = 1 + (first - 1 + i) % 9
        sky[place], stars[place] = earth[old], star_base[old]
    gates = {**DOORS, 5: "中"} if three_rings else DOORS
    places = sorted(gates)
    source_door = first if first in gates else 2
    final_door = door_target if door_target in gates else 2
    gate_map = {
        places[(places.index(final_door) + star_step * i) % len(places)]: gates[
            places[(places.index(source_door) + i) % len(places)]
        ]
        for i in range(len(places))
    }
    spirit_order = (
        "值符",
        "螣蛇",
        "太阴",
        "六合",
        "勾陈" if step == 1 else "白虎",
        "太常",
        "朱雀" if step == 1 else "玄武",
        "九地",
        "九天",
    )
    spirits = {1 + (target - 1 + step * i) % 9: g for i, g in enumerate(spirit_order)}
    for r in rows:
        palace = r["palace"]
        for k in ("hosted_earth_stem", "hosted_sky_stem", "hosted_star", "hidden_stem", "earth_god"):
            r.pop(k, None)
        r.update(
            sky_stem=sky[palace],
            sky_god=spirits[palace],
            door=gate_map.get(palace),
            star=stars[palace],
            original_star=star_base[palace],
            original_door=gates.get(palace),
        )
    chart.pop("center_hosting")
    chart["zhi_fu"] = {"star": star_base[first], "palace": target}
    chart["zhi_shi"] = {"door": gates[source_door], "palace": final_door, "before_hosting": door_target}
    if chart["nianming"]:
        n = chart["nianming"]
        n.update(
            earth_display_palace=n["earth_palace"],
            sky_palace=next(p for p, s in sky.items() if s == n["earth_and_sky_symbol"]),
        )
    chart["school"] = (
        "龙隐第21期所见阴遁飞盘，九门含中，星门顺布，九神逆布"
        if three_rings
        else "飞盘九神，星神随阴阳顺逆，八门跳中五，值使落五寄二"
    )
    return chart


def _qimen(data):
    mode = data.get("mode")
    common = {"mode", "subject_year_ganzhi", "plate_style"}
    cal = None
    if mode == "civil_chaibu":
        _keys(data, common | {"civil_time"}, {"civil_time"})
        cal = _calendar(data["civil_time"])
        terms = cal["term"]
        pillars = cal["ganzhi"]
        # 六十日三元分段每五日一换，甲子、己卯、甲午、己酉符头均起上元。
        yuan_index = (DAY_CYCLE.index(pillars[2]) // 5) % 3
        dun = "阳" if tuple(TERMS).index(terms) < 12 else "阴"
        ju = int(TERMS[terms][yuan_index])
        cal.update(
            yuan=("上元", "中元", "下元")[yuan_index],
            fu_tou=DAY_CYCLE[(DAY_CYCLE.index(pillars[2]) // 5) * 5],
        )
    elif mode == "recorded_ju":
        _keys(data, common | {"dun", "ju", "ganzhi"}, {"dun", "ju", "ganzhi"})
        dun, ju, pillars = data["dun"], data["ju"], data["ganzhi"]
        if dun not in ("阳", "阴") or type(ju) is not int or not 1 <= ju <= 9:
            raise ValueError("已知局须给阴/阳和1至9局")
        if (
            not isinstance(pillars, list)
            or len(pillars) != 4
            or any(s not in DAY_CYCLE for s in pillars)
        ):
            raise ValueError("须给原盘年、月、日、时四柱")
    else:
        raise ValueError("支持civil_chaibu和recorded_ju；按置闰推局或飞盘须采用其他规则")
    subject = data.get("subject_year_ganzhi")
    if subject is not None and subject not in DAY_CYCLE:
        raise ValueError("年命须用六十甲子干支")
    step = 1 if dun == "阳" else -1
    earth = {1 + (ju - 1 + step * i) % 9: s for i, s in enumerate(STEMS)}
    positions = {s: p for p, s in earth.items()}
    hour = pillars[3]
    idx = DAY_CYCLE.index(hour)
    hidden_jia = STEMS[idx // 10]
    hour_stem = hidden_jia if hour[0] == "甲" else hour[0]
    original = positions[hidden_jia]
    raw_star = positions[hour_stem]
    raw_door = 1 + (original - 1 + step * (idx % 10)) % 9

    def host(p):
        return 2 if p == 5 else p

    anchor, target, door_target = map(host, (original, raw_star, raw_door))
    sky = _shift_map(earth, anchor, target)
    stars = _shift_map(STARS, anchor, target)
    doors = _shift_map(DOORS, anchor, door_target)
    sky_gods, earth_gods = _spirits(target, step), _spirits(anchor, step)
    # 值使加时干，时干若与该宫地盘干重叠，从中五起布。
    dark_start = 5 if earth[raw_door] == hour_stem else raw_door
    dark = {
        1 + (dark_start - 1 + step * i) % 9: STEMS[(STEMS.index(hour_stem) + i) % 9] for i in range(9)
    }
    sky_host = next(p for p, s in stars.items() if s == "天芮")
    void = _void(hour)
    horse = next(
        horse
        for group, horse in (("申子辰", "寅"), ("寅午戌", "申"), ("巳酉丑", "亥"), ("亥卯未", "巳"))
        if hour[1] in group
    )
    palaces = [
        {
            "palace": p,
            "earth_stem": earth[p],
            "sky_stem": sky.get(p),
            "hidden_stem": dark[p],
            "sky_god": sky_gods.get(p),
            "earth_god": earth_gods.get(p),
            "star": stars.get(p),
            "door": doors.get(p),
            "hosted_earth_stem": earth[5] if p == 2 else None,
            "hosted_sky_stem": earth[5] if p == sky_host else None,
            "hosted_star": "天禽" if p == sky_host else None,
            "hour_void_branches": [b for b in void if PALACE[b] == p],
            "horse": p == PALACE[horse],
        }
        for p in range(1, 10)
    ]
    names = ("坎", "坤", "震", "巽", "中", "乾", "兑", "艮", "离")
    directions = ("北", "西南", "东", "东南", "中央", "西北", "西", "东北", "南")
    elements = ("水", "土", "木", "木", "土", "金", "金", "土", "火")
    for row in palaces:
        p = row["palace"]
        row.update(
            name=names[p - 1],
            direction=directions[p - 1],
            element=elements[p - 1],
            branches=[b for b in BRANCHES if PALACE[b] == p],
            original_star="天禽" if p == 5 else STARS[p],
            original_door=DOORS.get(p),
        )
    nianming = None
    if subject:
        symbol = STEMS[DAY_CYCLE.index(subject) // 10] if subject[0] == "甲" else subject[0]
        nianming = {
            "ganzhi": subject,
            "earth_and_sky_symbol": symbol,
            "earth_palace": positions[symbol],
            "earth_display_palace": host(positions[symbol]),
            "sky_palace": (
                sky_host if positions[symbol] == 5 else next(p for p, s in sky.items() if s == symbol)
            ),
            "branch_palace": PALACE[subject[1]],
        }
    chart = {
        "nianming": nianming,
        "school": "时家转盘，中五寄坤二，天禽随芮，值使加时干飞布暗干",
        "ju_source": "按北京时间拆补定局" if cal else "使用事前记录的局数；不推算置闰或定局方式",
        "calendar": cal,
        "ganzhi": list(pillars),
        "subject_year_ganzhi": subject,
        "dun": dun,
        "ju": ju,
        "xun_head": DAY_CYCLE[(idx // 10) * 10],
        "concealed_jia_stem": hidden_jia,
        "hour_void": list(void),
        "void_by_pillar": [_void(s) for s in pillars],
        "horse": horse,
        "horse_palace": PALACE[horse],
        "zhi_fu": {
            "star": "天禽" if original == 5 else STARS[anchor],
            "palace": target,
            "before_hosting": raw_star,
        },
        "zhi_shi": {"door": DOORS[anchor], "palace": door_target, "before_hosting": raw_door},
        "center_hosting": {
            "earth_center_stem": earth[5],
            "earth_host_palace": 2,
            "sky_center_star": "天禽",
            "sky_center_stem": earth[5],
            "sky_host_palace": sky_host,
        },
        "palaces": palaces,
    }
    style = data.get("plate_style", "rotating")
    return chart if style == "rotating" else _flying(chart, style)


def build(method, inputs):
    return _qimen(inputs)
