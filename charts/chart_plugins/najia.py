"""六爻排盘规则。只从卦和干支推表，模块不读取文件或访问网络。"""

from __future__ import annotations

import unicodedata

VERSION = "liuyao-1.0.0"
STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
DAY_CYCLE = tuple(STEMS[i % 10] + BRANCHES[i % 12] for i in range(60))
ELEMENT = dict(zip(BRANCHES, "水土木木土火火土金金土水", strict=True))
GENERATES = dict(zip("木火土金水", "火土金水木", strict=True))
CONTROLS = dict(zip("木土水火金", "土水火金木", strict=True))
UNION = dict(zip(BRANCHES, "丑子亥戌酉申未午巳辰卯寅", strict=True))
CLASH = dict(zip(BRANCHES, BRANCHES[6:] + BRANCHES[:6], strict=True))
KIN = ("父母", "兄弟", "子孙", "妻财", "官鬼")
SPIRITS = ("青龙", "朱雀", "勾陈", "螣蛇", "白虎", "玄武")
SPIRIT_START = (0, 0, 1, 1, 2, 3, 4, 4, 5, 5)

# 爻位一律由下往上。每项为象名、宫五行、爻画、内干、内支、外干、外支。
TRIGRAM = {
    "乾": ("天", "金", "111", "甲", "子寅辰", "壬", "午申戌"),
    "兑": ("泽", "金", "110", "丁", "巳卯丑", "丁", "亥酉未"),
    "离": ("火", "火", "101", "己", "卯丑亥", "己", "酉未巳"),
    "震": ("雷", "木", "100", "庚", "子寅辰", "庚", "午申戌"),
    "巽": ("风", "木", "011", "辛", "丑亥酉", "辛", "未巳卯"),
    "坎": ("水", "水", "010", "戊", "寅辰午", "戊", "申戌子"),
    "艮": ("山", "土", "001", "丙", "辰午申", "丙", "戌子寅"),
    "坤": ("地", "土", "000", "乙", "未巳卯", "癸", "丑亥酉"),
}
# 行为上卦，列为下卦，均依 TRIGRAM 次序。
NAMES = (
    "乾 履 同人 无妄 姤 讼 遁 否",
    "夬 兑 革 随 大过 困 咸 萃",
    "大有 睽 离 噬嗑 鼎 未济 旅 晋",
    "大壮 归妹 丰 震 恒 解 小过 豫",
    "小畜 中孚 家人 益 巽 涣 渐 观",
    "需 节 既济 屯 井 坎 蹇 比",
    "大畜 损 贲 颐 蛊 蒙 艮 剥",
    "泰 临 明夷 复 升 师 谦 坤",
)
TO_SIMPLE = str.maketrans(
    dict(
        zip(
            "兌離為爲風澤無訟遯隨過濟晉壯歸豐恆渙漸觀節損賁頤蠱剝臨復師謙遊靜變陰陽財孫應龍蓄",
            "兑离为为风泽无讼遁随过济晋壮归丰恒涣渐观节损贲颐蛊剥临复师谦游静变阴阳财孙应龙畜",
            strict=True,
        )
    )
)
RANKS = ("八纯", "一世", "二世", "三世", "四世", "五世", "游魂", "归魂")
SHI = (6, 1, 2, 3, 4, 5, 4, 3)
# 顺序为本宫起首，初至五爻顺次变化，随后四爻还原、再还原下卦。
FLIPS = ((), (1,), (1, 2), (1, 2, 3), (1, 2, 3, 4), (1, 2, 3, 4, 5), (1, 2, 3, 5), (5,))
SIX_NAMES, ALIASES, HOUSE = {}, {}, {}
for outer, name_row in zip(TRIGRAM, NAMES, strict=True):
    for inner, name in zip(TRIGRAM, name_row.split(), strict=True):
        bits = TRIGRAM[inner][2] + TRIGRAM[outer][2]
        full = (
            f"{outer}为{TRIGRAM[outer][0]}"
            if outer == inner
            else TRIGRAM[outer][0] + TRIGRAM[inner][0] + name
        )
        SIX_NAMES[name] = (full, outer, inner, bits)
        for alias in (name, full, TRIGRAM[outer][0] + TRIGRAM[inner][0] + name):
            ALIASES[alias] = name
        if outer == inner:
            ALIASES["重" + name] = ALIASES["纯" + name] = name
for alias, name in (
    ("习坎", "坎"),
    ("習坎", "坎"),
    ("剝", "剥"),
    ("夬", "夬"),
    ("遯", "遁"),
    ("噬㗐", "噬嗑"),
):
    ALIASES[alias] = name
for house, spec in TRIGRAM.items():
    original = spec[2] * 2
    for rank, positions in enumerate(FLIPS):
        bits = "".join(
            str(1 - int(bit)) if i in positions else bit for i, bit in enumerate(original, start=1)
        )
        if bits in HOUSE:
            raise RuntimeError("八宫卦序冲突")
        HOUSE[bits] = (house, rank)
if len(HOUSE) != 64:
    raise RuntimeError("八宫卦序不全")

PROGRESS = frozenset(("寅卯", "巳午", "申酉", "亥子", "丑辰", "辰未", "未戌", "戌丑"))
TRIPLE = {"水": "申子辰", "木": "亥卯未", "火": "寅午戌", "金": "巳酉丑"}
# 《增删卜易·生旺墓绝章》，土寄生于申。这里只列相应地支。
LIFE = dict(zip("木火土金水", ("亥卯未申", "寅午戌亥", "申子辰巳", "巳酉丑寅", "申子辰巳"), strict=True))


def _clean(value):
    if not isinstance(value, str):
        raise ValueError("字段须为字符串")
    return unicodedata.normalize("NFKC", value).strip().translate(TO_SIMPLE)


def canonical_name(name):
    key = _clean(name).removesuffix("卦").strip()
    if key not in ALIASES:
        raise ValueError("卦名不在六十四卦表内")
    return ALIASES[key]


def _cycle_input(raw, unit, *, require_day=False):
    if raw is None or raw == "":
        return None, None
    value = _clean(raw).removesuffix(unit).strip()
    if len(value) == 1 and value in BRANCHES and not require_day:
        return None, value
    if value in DAY_CYCLE:
        return value, value[1]
    raise ValueError(f"{unit}须为有效干支" + ("" if require_day else "或一个地支"))


def element_relation(source, target):
    if source == target:
        return "同"
    if GENERATES[source] == target:
        return "生"
    if CONTROLS[source] == target:
        return "克"
    if GENERATES[target] == source:
        return "受生"
    return "受克"


def relation_text(src_name, src_el, tgt_name, tgt_el):
    rel = element_relation(src_el, tgt_el)
    if rel == "同":
        return src_name + tgt_name + "比和"
    if rel in ("生", "克"):
        return src_name + rel + tgt_name
    return tgt_name + rel[-1] + src_name


def kin_for(palace_element, line_element):
    return {"同": "兄弟", "生": "子孙", "克": "妻财", "受生": "父母", "受克": "官鬼"}[
        element_relation(palace_element, line_element)
    ]


def _special(left, right):
    if left == right:
        return "同支"
    if UNION[left] == right:
        return "六合"
    if CLASH[left] == right:
        return "六冲"
    return None


def _stem_branches(outer, inner):
    a, b = TRIGRAM[inner], TRIGRAM[outer]
    return [(a[3], branch) for branch in a[4]] + [(b[5], branch) for branch in b[6]]


def _hex(name):
    full, outer, inner, bits = SIX_NAMES[name]
    house, rank = HOUSE[bits]
    branches = [x[1] for x in _stem_branches(outer, inner)]
    inner_outer = [_special(branches[i], branches[i + 3]) for i in range(3)]
    hex_type = (
        "六合卦"
        if inner_outer == ["六合"] * 3
        else ("六冲卦" if inner_outer == ["六冲"] * 3 else "普通卦")
    )
    return {
        "name": name,
        "full_name": full,
        "upper": outer,
        "lower": inner,
        "bits_bottom_up": bits,
        "palace": house,
        "palace_element": TRIGRAM[house][1],
        "palace_rank": rank + 1,
        "palace_stage": RANKS[rank],
        "shi": SHI[rank],
        "ying": (SHI[rank] + 2) % 6 + 1,
        "hex_type": hex_type,
    }


def _calendar(month, day, year, hour):
    month_gz, month_branch = _cycle_input(month, "月")
    day_gz, day_branch = _cycle_input(day, "日", require_day=True)
    year_gz, year_branch = _cycle_input(year, "年")
    hour_gz, hour_branch = _cycle_input(hour, "时")
    if day_gz:
        index = DAY_CYCLE.index(day_gz)
        xun_start = index - index % 10
        start_branch_index = BRANCHES.index(DAY_CYCLE[xun_start][1])
        empty = [BRANCHES[(start_branch_index + i) % 12] for i in (10, 11)]
        until_next_xun = 10 - index % 10
        days = [{"offset_days": n, "ganzhi": DAY_CYCLE[(index + n) % 60]} for n in range(1, 13)]
        xun = DAY_CYCLE[xun_start]
    else:
        xun, empty, until_next_xun, days = None, None, None, None

    def upcoming_periods(gz, branch, key):
        if not branch:
            return None
        start_b = BRANCHES.index(branch)
        start_g = DAY_CYCLE.index(gz) if gz else None
        return [
            {
                "offset_" + key: n,
                "branch": BRANCHES[(start_b + n) % 12],
                "ganzhi": DAY_CYCLE[(start_g + n) % 60] if start_g is not None else None,
            }
            for n in range(1, 13)
        ]

    return {
        "month_ganzhi": month_gz,
        "month_branch": month_branch,
        "month_element": ELEMENT[month_branch] if month_branch else None,
        "month_clash": CLASH[month_branch] if month_branch else None,
        "month_union": UNION[month_branch] if month_branch else None,
        "day_ganzhi": day_gz,
        "day_branch": day_branch,
        "day_element": ELEMENT[day_branch] if day_branch else None,
        "day_clash": CLASH[day_branch] if day_branch else None,
        "day_union": UNION[day_branch] if day_branch else None,
        "year_ganzhi": year_gz,
        "year_branch": year_branch,
        "hour_ganzhi": hour_gz,
        "hour_branch": hour_branch,
        "xun": xun,
        "xun_empty": empty,
        "days_until_next_xun": until_next_xun,
        "next_12_days": days,
        "next_12_months": upcoming_periods(month_gz, month_branch, "months"),
        "next_12_years": upcoming_periods(year_gz, year_branch, "years"),
    }


def _features(branch, calendar):
    features = {}
    for prefix in ("month", "day"):
        other = calendar[prefix + "_branch"]
        features[prefix + "_branch_relation"] = _special(other, branch) if other else None
        period = "月" if prefix == "month" else "日"
        # 只写双方五行关系。爻五行生/克日月五行时，不作爻能改变月令或日辰的解释。
        labels = {
            "同": "与" + period + "比和",
            "生": "得" + period + "生",
            "克": "受" + period + "克",
            "受生": "爻生" + period + "五行",
            "受克": "爻克" + period + "五行",
        }
        features[prefix + "_element_relation"] = (
            labels[element_relation(ELEMENT[other], ELEMENT[branch])] if other else None
        )
    features["xun_empty"] = (
        branch in calendar["xun_empty"] if calendar["xun_empty"] is not None else None
    )
    return features


def _slot(position, stem, branch, hex_info, reference_element, calendar):
    role = "世" if position == hex_info["shi"] else "应" if position == hex_info["ying"] else None
    return {
        "position": position,
        "polarity": "阳" if hex_info["bits_bottom_up"][position - 1] == "1" else "阴",
        "role": role,
        "stem": stem,
        "branch": branch,
        "ganzhi": stem + branch,
        "element": ELEMENT[branch],
        "kin": kin_for(reference_element, ELEMENT[branch]),
        **_features(branch, calendar),
    }


def _motion(original, change):
    start, end = original["branch"], change["branch"]
    direction = "进神" if start + end in PROGRESS else "退神" if end + start in PROGRESS else None
    rel = relation_text("变爻", change["element"], "本爻", original["element"])
    return {"branch_relation": _special(start, end), "element_relation": rel, "progress": direction}


def _line_pairs(lines):
    pairs = []
    for index, a in enumerate(lines):
        for b in lines[index + 1 :]:
            special = _special(a["branch"], b["branch"])
            if special in ("六合", "六冲"):
                pairs.append({"positions": [a["position"], b["position"]], "relation": special})
    return pairs


def _triples(lines):
    present = {line["branch"] for line in lines}
    return {
        element: {
            branch: [line["position"] for line in lines if line["branch"] == branch]
            for branch in triplet
        }
        for element, triplet in TRIPLE.items()
        if set(triplet) <= present
    }


def plate(base, change, month, day, *, year=None, hour=None):
    """排本、变六爻。未知变卦传 None，已知静卦传同一卦名。"""
    base_name = canonical_name(base)
    if change in (None, ""):
        changed_name = None
    elif _clean(change) in ("静", "静卦", "不变"):
        changed_name = base_name
    else:
        changed_name = canonical_name(change)
    base_hex = _hex(base_name)
    changed_hex = _hex(changed_name) if changed_name else None
    cal = _calendar(month, day, year, hour)
    reference = base_hex["palace_element"]
    source_pairs = _stem_branches(base_hex["upper"], base_hex["lower"])
    target_pairs = _stem_branches(changed_hex["upper"], changed_hex["lower"]) if changed_hex else None
    spirit_start = SPIRIT_START[STEMS.index(cal["day_ganzhi"][0])] if cal["day_ganzhi"] else None
    lines = []
    for i, (stem, branch) in enumerate(source_pairs):
        n = i + 1
        line = _slot(n, stem, branch, base_hex, reference, cal)
        line["six_spirit"] = SPIRITS[(spirit_start + i) % 6] if spirit_start is not None else None
        line["moving"] = (
            (base_hex["bits_bottom_up"][i] != changed_hex["bits_bottom_up"][i]) if changed_hex else None
        )
        change_line = None
        if changed_hex:
            tstem, tbranch = target_pairs[i]
            change_line = _slot(n, tstem, tbranch, changed_hex, reference, cal)
            change_line["own_palace_kin"] = kin_for(
                changed_hex["palace_element"], change_line["element"]
            )
        line["changed"] = change_line
        line["motion_relation"] = _motion(line, change_line) if line["moving"] else None
        lines.append(line)
    missing = set(KIN) - {line["kin"] for line in lines}
    hidden = []
    home = base_hex["palace"]
    for i, (stem, branch) in enumerate(_stem_branches(home, home)):
        kin = kin_for(reference, ELEMENT[branch])
        if kin not in missing:
            continue
        fly = lines[i]
        hidden.append(
            {
                "position": i + 1,
                "stem": stem,
                "branch": branch,
                "ganzhi": stem + branch,
                "kin": kin,
                "element": ELEMENT[branch],
                "fly_ganzhi": fly["ganzhi"],
                "fly_element": fly["element"],
                "fly_kin": fly["kin"],
                "fly_to_hidden": relation_text("飞", fly["element"], "伏", ELEMENT[branch]),
                **_features(branch, cal),
            }
        )
    kin_index = {}
    for category in KIN:
        goal = next(e for e in GENERATES if kin_for(reference, e) == category)
        resource = next(e for e in GENERATES if GENERATES[e] == goal)
        opponent = next(e for e in CONTROLS if CONTROLS[e] == goal)
        adversary = next(e for e in GENERATES if GENERATES[e] == opponent and CONTROLS[e] == resource)
        kin_index[category] = {
            "element": goal,
            "derived_roles": {
                r: {"element": e, "kin": kin_for(reference, e)}
                for r, e in (("元神", resource), ("忌神", opponent), ("仇神", adversary))
            },
            "visible": [line["position"] for line in lines if line["kin"] == category],
            "moving_to": [
                line["position"]
                for line in lines
                if line["moving"] and line["changed"]["kin"] == category
            ],
            "hidden": [line["position"] for line in hidden if line["kin"] == category],
            "month_matches_kin": (
                (kin_for(reference, cal["month_element"]) == category) if cal["month_element"] else None
            ),
            "day_matches_kin": (
                (kin_for(reference, cal["day_element"]) == category) if cal["day_element"] else None
            ),
        }
    return {
        "version": VERSION,
        "input": {
            "base_hex": base_name,
            "changed_hex": changed_name,
            "month_branch": cal["month_branch"],
            "month_ganzhi": cal["month_ganzhi"],
            "day_ganzhi": cal["day_ganzhi"],
            "year": cal["year_ganzhi"] or cal["year_branch"],
            "hour": cal["hour_ganzhi"] or cal["hour_branch"],
        },
        "calendar": cal,
        "base": base_hex,
        "changed": changed_hex,
        "moving_positions": [x["position"] for x in lines if x["moving"]] if changed_hex else None,
        "lines": lines,
        "hidden": hidden,
        "kin_index": kin_index,
        "relations": {
            "base_type": base_hex["hex_type"],
            "changed_type": changed_hex["hex_type"] if changed_hex else None,
            "base_position_pairs": _line_pairs(lines),
            "changed_position_pairs": (
                _line_pairs([x["changed"] for x in lines]) if changed_hex else None
            ),
            "base_three_branches_present": _triples(lines),
        },
    }
