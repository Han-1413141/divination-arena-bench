"""Offline board calculation. Civil times use local UTC+08 and a midnight day boundary."""

from datetime import datetime, timedelta

METHODS = {"daliuren": "大六壬", "xiaoliuren": "小六壬"}
STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
STEM_LODGES = "寅辰巳未巳未申戌亥丑"
DAYS = [STEMS[n % 10] + BRANCHES[n % 12] for n in range(60)]
ELEMENTS = dict(zip(STEMS + BRANCHES, "木木火火土土金金水水水土木木土火火土金金土水"))
GENERALS = "贵人 螣蛇 朱雀 六合 勾陈 青龙 天空 白虎 太常 玄武 太阴 天后".split()
GENERAL_BRANCH = "丑巳午卯辰寅戌申未子酉亥"
MONTH_NAMES = "神后 大吉 功曹 太冲 天罡 太乙 胜光 小吉 传送 从魁 河魁 登明".split()
TERM_GENERAL = dict(
    zip(
        "冬至 大寒 雨水 春分 谷雨 小满 夏至 大暑 处暑 秋分 霜降 小雪".split(), "丑子亥戌酉申未午巳辰卯寅"
    )
)
JINKOU_NOBLES = ["丑未", "子申", "亥酉", "亥酉", "丑未", "子申", "丑未", "午寅", "巳卯", "巳卯"]
LIUREN_NOBLES = {
    "liuren_daquan": list(zip("丑子亥酉丑申未午巳卯", "未申酉亥未子丑寅卯巳")),
    "xingli_kaoyuan": list(zip("未申酉亥丑子丑寅卯巳", "丑子亥酉未申未午巳卯")),
}
SIX = "大安 留连 速喜 赤口 小吉 空亡".split()


def index(obj, sequence):
    if not isinstance(obj, str) or len(obj) != 1 or obj not in sequence:
        raise ValueError("无效的干支字段")
    return sequence.index(obj)


def integer(value, low, high, field):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{field}应为{low}至{high}的整数")
    return value


def calendar(src):
    value = src.get("civil_datetime")
    if not isinstance(value, str):
        raise ValueError("需要含+08:00时区的日期时刻")
    dt = datetime.fromisoformat(value)
    if not 1901 <= dt.year <= 2099 or dt.utcoffset() != timedelta(hours=8) or dt.microsecond:
        raise ValueError("历法只支持1901至2099年UTC+08整秒，不作真太阳时换算")
    from lunar_python import Solar

    lunar = Solar.fromYmdHms(dt.year, dt.month, dt.day, dt.hour, dt.minute, dt.second).getLunar()
    qi = lunar.getPrevQi()
    return dict(
        day_gz=lunar.getDayInGanZhiExact2(),
        hour_branch=lunar.getTimeZhi(),
        month_general=TERM_GENERAL[qi.getName()],
        lunar_month=abs(lunar.getMonth()),
        lunar_day=lunar.getDay(),
        is_leap_month=lunar.getMonth() < 0,
        lunar_year=lunar.getYear(),
        jdn=dt.date().toordinal() + 1721425,
        month_cycle_year=dt.year + int(dt.month == 12 and lunar.getMonthZhiExact() == "子"),
        month_branch=lunar.getMonthZhiExact(),
        qi=qi.getName(),
        qi_started_local=qi.getSolar().toYmdHms(),
        civil_datetime=value,
    )


def hour_stem(day_stem, branch):
    return STEMS[(2 * index(day_stem, STEMS) + index(branch, BRANCHES)) % 10]


def element_relation(day, target):
    d = ("木火土金水".index(ELEMENTS[target]) - "木火土金水".index(ELEMENTS[day])) % 5
    return ("兄弟", "子孙", "妻财", "官鬼", "父母")[d]


def over(a, b):
    return ("木火土金水".index(ELEMENTS[b]) - "木火土金水".index(ELEMENTS[a])) % 5 == 2


def shift(branch, amount):
    return BRANCHES[(index(branch, BRANCHES) + amount) % 12]


def dayfacts(gz):
    if gz not in DAYS:
        raise ValueError("日干支须为六十甲子之一")
    beginning = (DAYS.index(gz) // 10 * 10) % 12
    hidden = {BRANCHES[(beginning + i) % 12]: STEMS[i] for i in range(10)}
    return hidden, [BRANCHES[(beginning + i) % 12] for i in (10, 11)]


def derive_three(gz, offset, low, high):
    stem, day = gz

    def upper(b):
        return shift(b, offset)

    def cycle(b):
        return [b, upper(b), upper(upper(b))]

    pairs = list(
        dict.fromkeys(zip([STEM_LODGES[STEMS.index(x)] if x in STEMS else x for x in low], high))
    )
    yang = STEMS.index(stem) % 2 == 0

    def unique(a):
        return list(dict.fromkeys(a))

    def matches_day(b):
        return (BRANCHES.index(b) % 2 == 0) == yang

    def select(options, lower_wins):
        if len(options) == 1:
            return options[0], "重审" if lower_wins else "元首"
        aligned = [x for x in options if matches_day(x)]
        if len(aligned) == 1:
            return aligned[0], "知一"
        options = aligned or options

        def depth(b):
            ground = shift(b, -offset)
            distance = (BRANCHES.index(b) - BRANCHES.index(ground)) % 12
            encountered = []
            for n in range(1, distance):
                each = shift(ground, n)
                encountered += [each] + [k for k, l in zip(STEMS, STEM_LODGES) if l == each]
            return sum(over(v, b) if lower_wins else over(b, v) for v in encountered)

        depths = [depth(x) for x in options]
        options = [x for x, n in zip(options, depths) if n == max(depths)]
        if len(options) == 1:
            return options[0], "涉害"
        for positions, label in [("寅申巳亥", "见机"), ("子午卯酉", "察微")]:
            subset = [x for x in options if shift(x, -offset) in positions]
            if len(subset) == 1:
                return subset[0], label
            if subset:
                options = subset
                break
        order = high if yang else high[2:] + high[:2]
        return next(x for x in order if x in options), "缀瑕"

    down = unique([u for l, u in zip(low, high) if over(l, u)])
    up = unique([u for l, u in zip(low, high) if over(u, l)])
    first, label = select(down or up, bool(down)) if down or up else (None, None)
    if offset == 0:
        punishment = dict(zip(BRANCHES, "卯戌巳子辰申午丑寅酉未亥"))
        a = first or (high[0] if yang else high[2])
        b = punishment[a]
        if b == a:
            b = high[2] if a == high[0] else high[0]
        c = punishment[b]
        if c in (a, b):
            c = shift(b, 6)
        return [a, b, c], "伏吟"
    if first:
        return cycle(first), "返吟" if offset == 6 else label
    if offset == 6:
        horse = "寅亥申巳"[BRANCHES.index(day) % 4]
        return [horse, high[2], high[0]], "返吟井栏"
    if len(pairs) == 2:
        return [shift(high[0], 2) if yang else shift(high[3], -2), high[0], high[0]], "八专"
    for hits, category in [
        ([x for x in high[1:] if over(x, stem)], "蒿矢"),
        ([x for x in high[1:] if over(stem, x)], "弹射"),
    ]:
        if hits:
            selected = next((x for x in hits if matches_day(x)), hits[0])
            return cycle(selected), category
    if len(pairs) == 3:
        a = upper(STEM_LODGES[(STEMS.index(stem) + 5) % 10]) if yang else shift(day, 4)
        return [a, high[0], high[0]], "别责"
    return (
        [upper("酉"), high[2], high[0]] if yang else [shift("酉", -offset), high[0], high[2]]
    ), "昴星"


def daymode(src, hour):
    mode = src.get("day_night", "day" if hour in "卯辰巳午未申" else "night")
    if mode not in ("day", "night"):
        raise ValueError("day_night 应为 day 或 night")
    return mode


def liuren(src):
    gz = src.get("day_gz")
    dungeon, void = dayfacts(gz)
    m = src.get("month_general")
    h = src.get("hour_branch")
    offset = (index(m, BRANCHES) - index(h, BRANCHES)) % 12

    def upper(b):
        return shift(b, offset)

    mode = daymode(src, h)
    edition = src.get("noble_rule", "liuren_daquan")
    if edition not in LIUREN_NOBLES:
        raise ValueError("贵人版本须为liuren_daquan或xingli_kaoyuan")
    noble = LIUREN_NOBLES[edition][STEMS.index(gz[0])][int(mode == "night")]
    noble_ground = shift(noble, -offset)
    sign = 1 if noble_ground in "亥子丑寅卯辰" else -1
    spirits = {shift(noble, i * sign): name for i, name in enumerate(GENERALS)}
    ground_stem = STEM_LODGES[STEMS.index(gz[0])]
    lower = [gz[0], upper(ground_stem), gz[1], upper(gz[1])]
    higher = [upper(ground_stem), upper(lower[1]), upper(gz[1]), upper(lower[3])]
    trans, door = derive_three(gz, offset, lower, higher)
    stem_no = STEMS.index(gz[0])
    markers = dict(
        day_horse="寅亥申巳"[BRANCHES.index(gz[1]) % 4],
        ding_horse=next(branch for branch, stem in dungeon.items() if stem == "丁"),
        day_virtue="寅申巳亥巳寅申巳亥巳"[stem_no],
        day_prosperity="寅卯巳午巳午申酉亥子"[stem_no],
        day_blade="卯辰午未午未酉戌子丑"[stem_no],
        day_ghosts=[branch for branch in BRANCHES if over(branch, gz[0])],
    )
    if "month_branch" in src:
        markers["heaven_horse"] = shift("午", 2 * ((index(src["month_branch"], BRANCHES) - 2) % 12))
    return dict(
        general_rule=edition,
        noble_origin=noble,
        day_markers=markers,
        day_gz=gz,
        hour_branch=h,
        month_general=m,
        day_night=mode,
        xunkong=void,
        heaven_earth=[
            dict(
                earth=b,
                heaven=upper(b),
                general=spirits[upper(b)],
                hidden_stem=dungeon.get(upper(b)),
                five_rat_stem=hour_stem(gz[0], upper(b)),
                kin=element_relation(gz[0], upper(b)),
                xunkong=upper(b) in void,
            )
            for b in BRANCHES
        ],
        lessons=[
            dict(n=i + 1, lower=l, upper=u, general=spirits[u])
            for i, (l, u) in enumerate(zip(lower, higher))
        ],
        course=door,
        transmissions=[
            dict(
                branch=b,
                hidden_stem=dungeon.get(b),
                xunkong=b in void,
                general=spirits[b],
                kin=element_relation(gz[0], b),
            )
            for b in trans
        ],
    )


def small(src):
    month = integer(src.get("lunar_month"), 1, 12, "农历月")
    day = integer(src.get("lunar_day"), 1, 30, "农历日")
    h = index(src.get("hour_branch"), BRANCHES)
    if type(src.get("is_leap_month")) is not bool:
        raise ValueError("必须指定is_leap_month，闰月沿原月序")
    a = (month - 1) % 6
    b = (a + day - 1) % 6
    c = (b + h) % 6
    return dict(
        lunar_month=month,
        is_leap_month=src["is_leap_month"],
        lunar_day=day,
        hour_branch=BRANCHES[h],
        palaces=list(SIX),
        month_palace=SIX[a],
        day_palace=SIX[b],
        hour_palace=SIX[c],
        increments=[month - 1, day - 1, h],
    )


def build(method, inputs):
    raw = {
        "daliuren": {
            "day_gz",
            "hour_branch",
            "month_general",
            "day_night",
            "noble_rule",
            "month_branch",
        },
        "xiaoliuren": {"lunar_month", "lunar_day", "is_leap_month", "hour_branch"},
    }[method]
    if set(inputs) - raw - {"civil_datetime"}:
        raise ValueError("输入字段超出所选方法")
    src = inputs.copy()
    if "civil_datetime" in src:
        calculated = calendar(src)
        if any(k in src and src[k] != calculated[k] for k in calculated):
            raise ValueError("所给历日与原始资料冲突")
        src.update(calculated)
    return (liuren if method == "daliuren" else small)(src)
