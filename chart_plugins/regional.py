"""各地历占与实物占的离线排盘。规则及版本见同名 evidence 目录。"""

from __future__ import annotations

from datetime import date

METHODS = {
    "java_weton": "爪哇 Weton 七日、五日与 Neptu",
    "bali_pawukon": "巴厘 Pawukon 的 Wuku、七日与五日",
    "maya_tzolkin_gmt": "玛雅 Tzolk'in、Haab 与长纪历（GMT 584283）",
    "korean_yutjeom": "朝鲜半岛柶占三投",
    "mongol_shagai": "蒙古沙嘎四距骨",
}

JAVA_WEEK = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
JAVA_MARKET = ("Legi", "Pahing", "Pon", "Wage", "Kliwon")
JAVA_WEEK_VALUE = dict(zip(JAVA_WEEK, (4, 3, 7, 8, 6, 9, 5)))
JAVA_MARKET_VALUE = dict(zip(JAVA_MARKET, (5, 9, 7, 4, 8)))
JAVA_START = date(1633, 7, 8)
BALI_ANCHOR = date(2025, 5, 3)
BALI_WUKU = (
    "Sinta",
    "Landep",
    "Ukir",
    "Kulantir",
    "Tolu",
    "Gumbreg",
    "Wariga",
    "Warigadean",
    "Julungwangi",
    "Sungsang",
    "Dungulan",
    "Kuningan",
    "Langkir",
    "Medangsia",
    "Pujut",
    "Pahang",
    "Krulut",
    "Merakih",
    "Tambir",
    "Medangkungan",
    "Matal",
    "Uye",
    "Menail",
    "Prangbakat",
    "Bala",
    "Ugu",
    "Wayang",
    "Kelawu",
    "Dukut",
    "Watugunung",
)
BALI_WEEK = ("Redite", "Soma", "Anggara", "Buda", "Wraspati", "Sukra", "Saniscara")
BALI_MARKET = ("Umanis", "Paing", "Pon", "Wage", "Kliwon")
BALI_FESTIVALS = {
    ("Buda", "Kliwon", "Dungulan"): "Galungan",
    ("Saniscara", "Kliwon", "Kuningan"): "Kuningan",
    ("Saniscara", "Kliwon", "Landep"): "Tumpek Landep",
}
TZOLKIN = (
    "Imix",
    "Ik'",
    "Ak'bal",
    "K'an",
    "Chikchan",
    "Kimi",
    "Manik'",
    "Lamat",
    "Muluk",
    "Ok",
    "Chuwen",
    "Eb",
    "Ben",
    "Ix",
    "Men",
    "Kib",
    "Kab'an",
    "Etz'nab",
    "Kawak",
    "Ajaw",
)
HAAB = (
    "Pop",
    "Wo",
    "Sip",
    "Sotz'",
    "Sek",
    "Xul",
    "Yaxk'in",
    "Mol",
    "Ch'en",
    "Yax",
    "Sak",
    "Keh",
    "Mak",
    "K'ank'in",
    "Muwan",
    "Pax",
    "K'ayab",
    "Kumk'u",
    "Wayeb",
)
YUT = ("mo", "do", "gae", "geol", "yut")
YUT_KO = {"mo": "모", "do": "도", "gae": "개", "geol": "걸", "yut": "윷"}
YUT_VALUES = {"mo": 4, "do": 1, "gae": 2, "geol": 3, "yut": 4}
SHAGAI = {"horse": "морь", "sheep": "хонь", "goat": "ямаа", "camel": "тэмээ"}


def _one_of(value, allowed):
    if not isinstance(value, str) or value not in allowed:
        raise ValueError("输入须使用指定的名称或面向")
    return value


def _list(value, length):
    if not isinstance(value, list) or len(value) != length:
        raise ValueError(f"须提供 {length} 项原始记录")
    return value


def _keys(inputs, *forms):
    if not isinstance(inputs, dict) or not any(set(inputs) == set(form) for form in forms):
        raise ValueError("原始记录字段与本方法不符")


def _date(inputs):
    _keys(inputs, ("calendar_date",))
    value = inputs["calendar_date"]
    if not isinstance(value, str):
        raise ValueError("须提供已经确定的当地历日 YYYY-MM-DD")
    parsed = date.fromisoformat(value)
    if value != parsed.isoformat():
        raise ValueError("须采用 YYYY-MM-DD 格式")
    return parsed


def _java(inputs):
    _keys(inputs, ("calendar_date",), ("weekday", "pasaran"))
    if "calendar_date" in inputs:
        day = _date(inputs)
        if day < JAVA_START:
            raise ValueError("给定日期早于苏丹阿贡历起点")
        weekday = JAVA_WEEK[day.weekday()]
        pasaran = JAVA_MARKET[(day - JAVA_START).days % 5]
        origin = {"calendar_date": day.isoformat()}
    else:
        weekday = _one_of(inputs["weekday"], JAVA_WEEK)
        pasaran = _one_of(inputs["pasaran"], JAVA_MARKET)
        origin = {"observed_weton": [weekday, pasaran]}
    return {
        **origin,
        "weekday": weekday,
        "pasaran": pasaran,
        "weekday_neptu": JAVA_WEEK_VALUE[weekday],
        "pasaran_neptu": JAVA_MARKET_VALUE[pasaran],
        "weton_neptu": JAVA_WEEK_VALUE[weekday] + JAVA_MARKET_VALUE[pasaran],
    }


def _bali(inputs):
    day = _date(inputs)
    delta = (day - BALI_ANCHOR).days
    cycle_index = (83 + delta) % 210
    wuku = BALI_WUKU[cycle_index // 7]
    weekday = BALI_WEEK[cycle_index % 7]
    pancawara = BALI_MARKET[(4 + delta) % 5]
    festival = BALI_FESTIVALS.get((weekday, pancawara, wuku))
    return {
        "calendar_date": day.isoformat(),
        "cycle_day_1_to_210": cycle_index + 1,
        "wuku_number": cycle_index // 7 + 1,
        "wuku": wuku,
        "saptawara": weekday,
        "pancawara": pancawara,
        "festival_from_three_checked_names": festival,
    }


def _maya(inputs):
    day = _date(inputs)
    julian_day = day.toordinal() + 1721425
    elapsed = julian_day - 584283
    haab_index = (elapsed + 348) % 365
    remainder = elapsed
    long_count = []
    for unit in (144000, 7200, 360, 20, 1):
        count, remainder = divmod(remainder, unit)
        long_count.append(count)
    return {
        "calendar_date": day.isoformat(),
        "gregorian_jdn": julian_day,
        "correlation_jdn": 584283,
        "long_count": long_count,
        "tzolkin_numeral": 1 + (elapsed + 3) % 13,
        "tzolkin_sign": TZOLKIN[(elapsed + 19) % 20],
        "haab_day": haab_index % 20,
        "haab_month": HAAB[haab_index // 20],
    }


def _korean(inputs):
    _keys(inputs, ("throws",), ("throw_names",))
    throws = []
    if "throws" in inputs:
        for four in _list(inputs["throws"], 3):
            faces = [_one_of(v, ("flat", "round")) for v in _list(four, 4)]
            throws.append({"stick_faces_up": faces, "name": YUT[faces.count("flat")]})
    else:
        inverse = {ko: en for en, ko in YUT_KO.items()}
        for item in _list(inputs["throw_names"], 3):
            item = _one_of(item, tuple(YUT_KO) + tuple(inverse))
            throws.append({"name": inverse.get(item, item)})
    for throw, position in zip(throws, ("상괘", "중괘", "하괘")):
        name = throw["name"]
        throw.update({"position": position, "name_ko": YUT_KO[name], "number": YUT_VALUES[name]})
    code = "".join(str(item["number"]) for item in throws)
    return {"throws_in_order": throws, "three_throw_code": code}


def _mongol(inputs):
    _keys(inputs, ("faces",))
    inverse = {mn: en for en, mn in SHAGAI.items()}
    faces = []
    for value in _list(inputs["faces"], 4):
        value = _one_of(value, tuple(SHAGAI) + tuple(inverse))
        faces.append(inverse.get(value, value))
    counts = {name: faces.count(name) for name in SHAGAI}
    return {
        "faces_in_recorded_order": faces,
        "animal_names_mn": [SHAGAI[name] for name in faces],
        "face_counts": counts,
        "four_distinct": len(set(faces)) == 4,
        "attested_pattern": "дөрвөн бэрх" if len(set(faces)) == 4 else None,
    }


def build(method, inputs):
    implementations = {
        "java_weton": _java,
        "bali_pawukon": _bali,
        "maya_tzolkin_gmt": _maya,
        "korean_yutjeom": _korean,
        "mongol_shagai": _mongol,
    }
    if method not in implementations:
        raise ValueError("没有登记此传统方法")
    return implementations[method](inputs)
