"""宿曜、演禽。只计算所列历制与版式。"""

from datetime import datetime, date, timedelta


def moment(data):
    raw = data.get("datetime")
    if not isinstance(raw, str) or "T" not in raw:
        raise ValueError("datetime 需要含 UTC 偏移的公历日期和钟点")
    dt = datetime.fromisoformat(raw)
    if dt.utcoffset() is None or not 1901 <= dt.year <= 2099:
        raise ValueError("需要1901至2099年内含明确 UTC 偏移的公历时刻")
    if "site_timezone" in data:
        from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

        try:
            local = dt.astimezone(ZoneInfo(data["site_timezone"]))
        except (ValueError, TypeError, ZoneInfoNotFoundError):
            raise ValueError("site_timezone 需要有效的 IANA 时区名") from None
        if local.utcoffset() != dt.utcoffset() or local.replace(tzinfo=None) != dt.replace(tzinfo=None):
            raise ValueError("datetime 不是 site_timezone 的当地民用时间")
    return dt


def int_in(v, lo, hi, name):
    if type(v) is not int or not lo <= v <= hi:
        raise ValueError(name)
    return v


XIUS = "角亢氐房心尾箕斗牛女虚危室壁奎娄胃昴毕觜参井鬼柳星张翼轸"
ANIMALS = "蛟龙貉兔狐虎豹獬牛蝠鼠燕猪貐狼狗雉鸡乌猴猿犴羊獐马鹿蛇蚓"
DAYS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
WUXING = "木金土日月火水"
NOX = XIUS.replace("牛", "")


def xiu(i):
    return {"宿": XIUS[i % 28], "禽": ANIMALS[i % 28], "七曜": WUXING[i % 7]}


def chinese_lunar(d):
    if not 1901 <= d.year <= 2099:
        raise ValueError("本程序公历换算范围1901至2099")
    from lunar_python import Solar

    lunar = Solar.fromYmd(d.year, d.month, d.day).getLunar()
    return lunar.getYear(), lunar.getMonth(), lunar.getDay()


def sukuyo(data):
    if data.get("calendar") == "chinese_modern":
        d = date.fromisoformat(data["civil_date"])
        yr, m, dnum = chinese_lunar(d)
        leap = m < 0
        m = abs(m)
    elif data.get("calendar") == "recorded_lunisolar":
        m = int_in(data.get("lunar_month"), 1, 12, "lunar_month")
        dnum = int_in(data.get("lunar_day"), 1, 30, "lunar_day")
        leap = data.get("leap_month")
        if type(leap) is not bool:
            raise ValueError("必须明确原历是否闰月")
        if data.get("calendar_name") not in ("中国旧历", "日本旧历", "原谱月日"):
            raise ValueError("calendar_name 需为中国旧历、日本旧历或原谱月日")
    else:
        raise ValueError("需选择 chinese_modern 或 recorded_lunisolar，并提供对应日期")
    if leap and data.get("leap_rule") != "repeat_month":
        raise ValueError("闰月须明示所用谱本按 repeat_month 处理，本版无其他闰法")
    start = NOX.index("室奎胃毕参鬼张角氐心斗虚"[m - 1])
    return {
        "profile": "月宿傍通历，二十七宿，去牛",
        "calendar": (
            data.get("calendar_name")
            if data["calendar"] == "recorded_lunisolar"
            else "中国现代农历，按民用历日"
        ),
        "农历月": m,
        "农历日": dnum,
        "是否闰月": leap,
        "月朔宿": NOX[start],
        "本日宿": NOX[(start + dnum - 1) % 27],
        "初一至本日值宿": [{"日": i, "宿": NOX[(start + i - 1) % 27]} for i in range(1, dnum + 1)],
        "宿序": list(NOX),
    }


def yanqin(data):
    # Historical source may already state day cycle, yuan and branch (unambiguous inputs to the rule).
    if data.get("basis") == "recorded_cycle":
        yuan = int_in(data.get("yuan"), 1, 7, "yuan")
        g = data.get("ganzhi_day")
        cycle = next((i for i in range(60) if DAYS[i % 10] + BRANCHES[i % 12] == g), None)
        if cycle is None:
            raise ValueError("ganzhi_day")
        idx = (XIUS.index("虚奎毕鬼翼氐箕"[yuan - 1]) + cycle) % 28
        branch = data.get("hour_branch")
        if not isinstance(branch, str) or len(branch) != 1 or branch not in BRANCHES:
            raise ValueError("hour_branch")
        hour = BRANCHES.index(branch)
        lm = data.get("lunar_month")
        if lm is not None:
            int_in(lm, 1, 12, "lunar_month")
        ly = data.get("lunar_year")
        if ly is not None:
            int_in(ly, 1000, 3000, "lunar_year")
    elif data.get("basis") == "chinese_civil":
        dt = moment(data)
        if dt.utcoffset() != timedelta(hours=8):
            raise ValueError("本版民用日界固定 UTC+08:00，其他传统请用 recorded_cycle")
        delta = (dt.date() - date(2024, 2, 10)).days
        idx = (XIUS.index("氐") + delta) % 28
        cycle = (40 + delta) % 60
        yuan = "虚奎毕鬼翼氐箕".index(XIUS[(idx - cycle) % 28]) + 1
        hour = ((dt.hour + 1) // 2) % 12
        ly, lm, _ = chinese_lunar(dt.date())
        if lm < 0:
            if data.get("leap_rule") != "repeat_month":
                raise ValueError("闰月演禽须提供明确的 repeat_month 约定，或改用原始元日输入")
            lm = abs(lm)
    else:
        raise ValueError("basis: recorded_cycle/chinese_civil")
    first = XIUS.index(dict(zip("日月火水木金土", "虚鬼箕毕氐奎翼"))[WUXING[idx % 7]])
    hourly = (first + hour) % 28
    fu = (idx - cycle % 15) % 28
    distance_to_hour = ((hourly - fu) % 28) % 12
    other = (hourly + distance_to_hour) % 28
    active_start = XIUS.index(dict(zip("日月木火土金水", "毕尾虚奎箕牛氐"))[WUXING[hourly % 7]])
    active_land = (2 - (hourly - active_start) % 28) % 12
    active = (hourly + (hour - active_land) % 12) % 28
    plane = {"日": xiu(idx), "时": xiu(hourly), "番禽": xiu(other), "活曜": xiu(active), "符头": xiu(fu)}
    if ly is not None:
        iy = (XIUS.index("虚") + ly - 1564) % 28
        plane["年"] = xiu(iy)
        if lm is not None:
            first_month = XIUS.index(dict(zip("日月火水木金土", "角室星牛参心胃"))[WUXING[iy % 7]])
            plane["月"] = xiu(first_month + lm - 1)
    return {
        "profile": "《选择纪要》下编番禽；日初时中番末",
        "basis": data["basis"],
        "元": yuan,
        "日干支": DAYS[cycle % 10] + BRANCHES[cycle % 12],
        "时支": BRANCHES[hour],
        "各禽": plane,
        "年禽月禽缺项": ("需原农历年、月" if "月" not in plane else None),
        "换日": (
            "民用零时，时支以双小时划分"
            if data["basis"] == "chinese_civil"
            else "以原课元、日干支、时支为准"
        ),
    }


def build(method, inputs):
    return {"yanqin": yanqin, "sukuyo": sukuyo}[method](inputs)
