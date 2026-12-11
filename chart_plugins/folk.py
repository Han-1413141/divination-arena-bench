"""Offline, edition-specific chart preparation from observations made at consultation."""

METHODS = {
    "sikidy_antandroy": "马达加斯加 Antandroy 籽卜",
    "mo_mipham": "藏地麦彭文殊骰卜",
    "kerala_ashtamangala": "喀拉拉贝卜的八吉数",
    "japan_rokuyo": "日本六曜历注",
    "omikuji_sensoji": "浅草寺观音百签",
}


def _fields(data, required, optional=()):
    if not isinstance(data, dict):
        raise ValueError("输入须为对象")
    missing = set(required) - set(data)
    extra = set(data) - set(required) - set(optional)
    if missing or extra:
        raise ValueError(f"缺少 {sorted(missing)}，未许可字段 {sorted(extra)}")


def _integer(x, low, high):
    if type(x) is not int or not low <= x <= high:
        raise ValueError(f"需要 {low} 到 {high} 的整数")
    return x


def _cells(x, size):
    if not isinstance(x, list) or len(x) != size:
        raise ValueError(f"需要恰好 {size} 个原始观测")
    return x


MO_SYLLABLES = ("AH", "RA", "PA", "TSA", "NA", "DHI")
MO_FACES = ("DHI", "RA", "PA", "NA", "TSA", "AH")


def _mo(data):
    if set(data) == {"ordered_pips"}:
        syllables = [MO_FACES[_integer(v, 1, 6) - 1] for v in _cells(data["ordered_pips"], 2)]
        input_kind = "numbered_die"
    else:
        _fields(data, ("ordered_syllables",))
        syllables = []
        for v in _cells(data["ordered_syllables"], 2):
            if not isinstance(v, str) or v.upper() not in MO_SYLLABLES:
                raise ValueError("音节须与本版本的六面一致")
            syllables.append(v.upper())
        input_kind = "syllable_die"
    row, col = [MO_SYLLABLES.index(s) + 1 for s in syllables]
    return {
        "edition": "mipham_goldberg_snow_lion",
        "input_kind": input_kind,
        "rolls": [{"throw": i, "syllable": s} for i, s in enumerate(syllables, 1)],
        "table_row": row,
        "table_column": col,
        "entry_number": 6 * (row - 1) + col,
        "ordered_pair": " ".join(syllables),
    }


ADDENDS = (
    (15, 1, 2),
    (13, 3, 4),
    (14, 13, 15),
    (11, 5, 6),
    (9, 7, 8),
    (10, 9, 11),
    (12, 10, 14),
    (16, 12, 1),
)


def _sikidy(data):
    if set(data) == {"seed_counts_display_rows"}:
        rows = [
            [1 if _integer(v, 1, 1000000) % 2 else 2 for v in _cells(row, 4)]
            for row in _cells(data["seed_counts_display_rows"], 4)
        ]
        provenance = "original_handful_sizes"
    else:
        _fields(data, ("mother_display_rows",))
        rows = [
            [_integer(v, 1, 2) for v in _cells(row, 4)] for row in _cells(data["mother_display_rows"], 4)
        ]
        provenance = "observed_remainders"
    # Display columns run 4,3,2,1. Reading order inside a row is also right to left.
    positions = {pos: [row[4 - pos] for row in rows] for pos in range(1, 5)}
    positions.update({pos: list(reversed(row)) for pos, row in enumerate(rows, 5)})
    parentage = {}
    for child, a, b in ADDENDS:
        positions[child] = [2 if left == right else 1 for left, right in zip(positions[a], positions[b])]
        parentage[child] = [a, b]
    figures = []
    for pos in range(1, 17):
        cells = positions[pos]
        figures.append(
            {
                "position": pos,
                "seeds": cells,
                "even_seed_count": sum(cells) % 2 == 0,
                "parents": parentage.get(pos, []),
            }
        )
    return {
        "edition": "antandroy_chemillier",
        "input_kind": provenance,
        "mother_display_rows": rows,
        "figures": figures,
        "daughter_display_rows": [[positions[p][i] for p in range(9, 17)] for i in range(4)],
    }


ROKUYO = ("大安", "赤口", "先勝", "友引", "先負", "仏滅")


def _rokuyo(data):
    _fields(data, ("old_month", "old_day"), ("is_leap_month", "days_in_month"))
    month = _integer(data["old_month"], 1, 12)
    length = _integer(data.get("days_in_month", 30), 29, 30)
    day = _integer(data["old_day"], 1, length)
    leap = data.get("is_leap_month")
    if "is_leap_month" in data and type(leap) is not bool:
        raise ValueError("闰月标志须为布尔值")
    remainder = (month + day) % 6
    return {
        "edition": "modern_japanese_rokuyo",
        "old_month": month,
        "old_day": day,
        "is_leap_month": leap,
        "remainder_mod_6": remainder,
        "rokuyo": ROKUYO[remainder],
        "first_day_rokuyo": ROKUYO[(month + 1) % 6],
    }


COWRY_RULERS = ("Sun", "Mars", "Jupiter", "Mercury", "Venus", "Saturn", "Moon", "Rahu")


def _cowries(data):
    if set(data) == {"observed_remainders"}:
        digits = [_integer(x, 1, 8) for x in _cells(data["observed_remainders"], 3)]
        if sum(digits) % 8 != 108 % 8:
            raise ValueError("三个余数不可能来自本版本的108枚贝")
        provenance = "reported_remainders"
    else:
        _fields(data, ("left", "front", "right"))
        counts = [_integer(data[p], 1, 106) for p in ("left", "front", "right")]
        if sum(counts) != 108:
            raise ValueError("三堆贝总数须为108")
        digits = [(v - 1) % 8 + 1 for v in counts]
        provenance = "observed_pile_sizes"
    return {
        "edition": "kerala_deva_prasna_108_cowries",
        "input_kind": provenance,
        "ashtamangala_number": 100 * digits[0] + 10 * digits[1] + digits[2],
        "digits": [
            {"pile": pile, "period": period, "digit": val, "ruler": COWRY_RULERS[val - 1]}
            for pile, period, val in zip(
                ("left", "front", "right"), ("past", "present", "future"), digits
            )
        ],
    }


_JAPANESE_DIGITS = "〇一二三四五六七八九"


def _kanji_number(i):
    if i == 100:
        return "百"
    if i < 10:
        return _JAPANESE_DIGITS[i]
    tens, ones = divmod(i, 10)
    return (
        ("" if tens == 1 else _JAPANESE_DIGITS[tens]) + "十" + (_JAPANESE_DIGITS[ones] if ones else "")
    )


_OMIKUJI_LOOKUP = {_kanji_number(i): i for i in range(1, 101)}


def _lot_no(x):
    if type(x) is int:
        return _integer(x, 1, 100)
    if isinstance(x, str):
        cleaned = x.strip().removeprefix("第").removesuffix("番")
        if cleaned in _OMIKUJI_LOOKUP:
            return _OMIKUJI_LOOKUP[cleaned]
    raise ValueError("须输入1–100或签面上印的日文汉数字")


def _omikuji(data):
    _fields(data, ("drawn_stick",), ("printed_number", "printed_grade"))
    i = _lot_no(data["drawn_stick"])
    if "printed_grade" in data and "printed_number" not in data:
        raise ValueError("必须先核对签纸编号")
    if "printed_number" in data and _lot_no(data["printed_number"]) != i:
        raise ValueError("籤棒、签纸号码不一致")
    grade = data.get("printed_grade")
    if "printed_grade" in data and grade not in ("大吉", "吉", "半吉", "小吉", "末小吉", "末吉", "凶"):
        raise ValueError("签面等级不在此版本列出的等级中")
    return {
        "edition": "sensoji_kannon_100",
        "number": i,
        "drawer_kanji": _kanji_number(i),
        "paper_number_checked": "printed_number" in data,
        "observed_paper_grade": grade,
    }


_HANDLERS = {
    "mo_mipham": _mo,
    "sikidy_antandroy": _sikidy,
    "kerala_ashtamangala": _cowries,
    "japan_rokuyo": _rokuyo,
    "omikuji_sensoji": _omikuji,
}


def build(method, inputs):
    if method not in _HANDLERS:
        raise ValueError("未登记的术数")
    if not isinstance(inputs, dict):
        raise ValueError("输入须为对象")
    return _HANDLERS[method](inputs)
