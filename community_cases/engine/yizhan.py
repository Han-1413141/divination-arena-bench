"""有本卦、之卦或动爻记录的《周易》占筮。仅使用固定经文与本例卦画。"""
from __future__ import annotations

import re
import unicodedata
from copy import deepcopy

from .meihua_zhouyi import LINE_TEXTS
from .paipan import SIX_NAMES, TRIGRAM, canonical_name
from .yizhan_judgments import JUDGMENTS, SPECIAL_LINES

VERSION = "yizhan-1.0.0"
KING_WEN = (
    "乾 坤 屯 蒙 需 讼 师 比 小畜 履 泰 否 同人 大有 谦 豫 "
    "随 蛊 临 观 噬嗑 贲 剥 复 无妄 大畜 颐 大过 坎 离 咸 恒 "
    "遁 大壮 晋 明夷 家人 睽 蹇 解 损 益 夬 姤 萃 升 困 井 革 鼎 "
    "震 艮 渐 归妹 丰 旅 巽 兑 涣 节 中孚 小过 既济 未济"
).split()
KING_WEN_INDEX = {name: i for i, name in enumerate(KING_WEN, 1)}
BY_BITS = {bits: name for name, (_, _, _, bits) in SIX_NAMES.items()}
ALLOWED_SECTIONS = frozenset({"hexagrams", "line", "relations", "texts"})
INPUT_KEYS = frozenset({"base_hex", "changed_hex", "moving_lines"})
TEXT_SOURCE = "《周易》今本。卦辞、爻辞按中文维基文库固定修订，保留原繁体。"

if set(KING_WEN) != set(SIX_NAMES) or set(KING_WEN) != set(LINE_TEXTS) or set(KING_WEN) != set(JUDGMENTS):
    raise RuntimeError("文王卦序、六十四卦图与固定版本经文条目不一致")


def resolve_hexagram(value):
    """将卦名、1–64 序号或 Unicode 六十四卦符号还原为规范卦名。"""
    if type(value) is int:
        number = value
    elif isinstance(value, str):
        raw = unicodedata.normalize("NFKC", value).strip()
        if len(raw) == 1 and 0x4DC0 <= ord(raw) <= 0x4DFF:
            number = ord(raw) - 0x4DC0 + 1
        else:
            ordinal = re.fullmatch(r"(?:第\s*|(?:hex(?:agram)?|king\s+wen)\s*[#.]?\s*)?([0-9]{1,2})(?:\s*卦)?", raw, flags=re.I)
            if ordinal:
                number = int(ordinal[1])
            else:
                return canonical_name(raw)
    else:
        raise ValueError("须给六十四卦卦名或文王序号")
    if not 1 <= number <= 64:
        raise ValueError("文王卦序限 1–64")
    return KING_WEN[number - 1]


def _positions(value):
    if value is None:
        return None
    if not isinstance(value, (list, tuple)) or len(value) > 6:
        raise ValueError("动爻须为 1–6 的爻位数组；静卦用空数组，未载用 null")
    if any(type(p) is not int or not 1 <= p <= 6 for p in value):
        raise ValueError("动爻爻位限自下至上的整数 1–6")
    if len(set(value)) != len(value):
        raise ValueError("动爻爻位重复")
    return sorted(value)


def _reverse(bits, positions):
    mask = set(positions)
    return "".join(("0" if bit == "1" else "1") if pos in mask else bit
                   for pos, bit in enumerate(bits, 1))


def _hex(name):
    if name is None:
        return None
    full, upper, lower, bits = SIX_NAMES[name]
    return {"name": name, "full_name": full, "king_wen": KING_WEN_INDEX[name],
            "upper": upper, "upper_image": TRIGRAM[upper][0],
            "lower": lower, "lower_image": TRIGRAM[lower][0], "bits_bottom_up": bits}


def _line_title(bits, pos):
    number = "九" if bits[pos - 1] == "1" else "六"
    if pos == 1:
        return "初" + number
    if pos == 6:
        return "上" + number
    return number + "二三四五"[pos - 2]


def _polarity(bits, pos):
    return "阳" if bits[pos - 1] == "1" else "阴"


def _relation(bits, pos):
    counterpart = pos + 3 if pos <= 3 else pos - 3
    parity_matches = ((pos % 2) == int(bits[pos - 1]))
    neighbours = []
    for n in (pos - 1, pos + 1):
        if not 1 <= n <= 6:
            continue
        # 承刚、乘刚专指阴爻与紧邻阳爻的相对位置。
        term = None
        if bits[pos - 1] == "0" and bits[n - 1] == "1":
            term = "承刚" if n > pos else "乘刚"
        neighbours.append({"position": n, "relative": "上邻" if n > pos else "下邻",
                           "polarity": _polarity(bits,n),
                           "opposite_polarities": bits[n - 1] != bits[pos - 1],
                           "soft_against_firm": term})
    return {"position": pos, "matches_position_polarity": parity_matches,
            "central": pos in (2, 5), "paired_position": counterpart,
            "response": bits[pos - 1] != bits[counterpart - 1], "neighbours": neighbours}


def plate_yizhan(data):
    """仅从事前公开字段重建卦画。未交代阴阳变化时保留未知，明确静卦才给 []。"""
    if not isinstance(data, dict) or not data or set(data) - INPUT_KEYS:
        raise ValueError("易占输入只接受 base_hex、changed_hex、moving_lines")
    def optional_name(key):
        raw = data.get(key)
        return None if raw is None or raw == "" else resolve_hexagram(raw)
    base = optional_name("base_hex")
    changed = optional_name("changed_hex")
    moving = _positions(data.get("moving_lines"))
    if base is None and (changed is None or moving is None):
        raise ValueError("本卦缺失时，必须同时给出之卦与明确的动爻")
    if base is None:
        base = BY_BITS[_reverse(SIX_NAMES[changed][3], moving)]
    base_bits = SIX_NAMES[base][3]
    if changed is not None:
        changed_bits = SIX_NAMES[changed][3]
        different = [i for i,(a,b) in enumerate(zip(base_bits, changed_bits, strict=True), 1) if a != b]
        if moving is not None and moving != different:
            raise ValueError(f"明载动爻 {moving} 与两卦爻画比对所得 {different} 不符")
        moving = different
    elif moving is not None:
        changed = BY_BITS[_reverse(base_bits, moving)]

    changed_bits = None if changed is None else SIX_NAMES[changed][3]
    # 互卦的内卦取二、三、四爻，外卦取三、四、五爻。
    nuclear = BY_BITS[base_bits[1:4] + base_bits[2:5]]
    complement = BY_BITS[_reverse(base_bits, range(1,7))]
    reversed_name = BY_BITS[base_bits[::-1]]
    rows = []
    for pos in range(1,7):
        is_yang = base_bits[pos - 1] == "1"
        is_moving = None if moving is None else pos in moving
        number = None if is_moving is None else (9 if is_yang else 6) if is_moving else (7 if is_yang else 8)
        rows.append({
            "position": pos, "title": _line_title(base_bits, pos), "polarity": _polarity(base_bits, pos),
            "moving": is_moving, "usual_6_to_9_value": number,
            "changed_polarity": None if changed_bits is None else _polarity(changed_bits, pos),
            "base_text": LINE_TEXTS[base][pos - 1],
            "changed_text": None if changed is None else LINE_TEXTS[changed][pos - 1],
        })
    special = None
    if moving == [1,2,3,4,5,6] and base in SPECIAL_LINES:
        special = dict(SPECIAL_LINES[base])
    return {
        "version": VERSION, "method": "yizhan",
        "input": {"base_hex": base, "changed_hex": changed, "moving_lines": moving},
        "base": _hex(base), "nuclear": _hex(nuclear), "changed": _hex(changed),
        "complement": _hex(complement), "reversed": _hex(reversed_name),
        "moving_positions": moving, "lines": rows,
        "relations": {
            "base": [_relation(base_bits, p) for p in range(1,7)],
            "changed": None if changed_bits is None else [_relation(changed_bits, p) for p in range(1,7)],
        },
        "texts": {"source": TEXT_SOURCE, "base_judgment": JUDGMENTS[base],
                  "changed_judgment": None if changed is None else JUDGMENTS[changed],
                  "base_lines": list(LINE_TEXTS[base]),
                  "changed_lines": None if changed is None else list(LINE_TEXTS[changed]),
                  "all_moving_special": special},
    }


def query_yizhan(chart, section, value=None):
    """按单例读取固定字段。无命例、网络、文件或自由检索参数。"""
    if not isinstance(chart, dict) or chart.get("method") != "yizhan" or chart.get("version") != VERSION:
        raise ValueError("须传当前版本易占盘")
    if not isinstance(section, str) or section not in ALLOWED_SECTIONS:
        raise ValueError("易占只接受 hexagrams、line、relations、texts 四个分区")
    if section == "line":
        if type(value) is not int and not (isinstance(value, str) and value in tuple("123456")):
            raise ValueError("line 须给 1–6 的爻位")
        pos = int(value)
        if not 1 <= pos <= 6:
            raise ValueError("line 须给 1–6 的爻位")
        row = deepcopy(chart["lines"][pos - 1])
        row["relation"] = deepcopy(chart["relations"]["base"][pos - 1])
        row["changed_relation"] = None if chart["relations"]["changed"] is None else deepcopy(chart["relations"]["changed"][pos - 1])
        return row
    if value is not None:
        raise ValueError("只有 line 分区接受爻位参数")
    if section == "hexagrams":
        return {k: deepcopy(chart[k]) for k in ("base","nuclear","changed","moving_positions","complement","reversed")}
    return deepcopy(chart[section])


def format_yizhan(chart):
    names = query_yizhan(chart, "hexagrams")
    summary = []
    for label,key in (("本卦","base"),("互卦","nuclear"),("之卦","changed"),
                      ("错卦","complement"),("综卦","reversed")):
        info = names[key]
        if info is None:
            summary.append(f"{label}未载")
        else:
            summary.append(f'{label}为第{info["king_wen"]}卦{info["full_name"]}（上{info["upper"]}下{info["lower"]}）')
    out = ["。".join(summary) + "。"]
    positions = chart["moving_positions"]
    if positions is None:
        out.append("记录未说明动爻，之卦无法确定。")
    elif not positions:
        out.append("静卦。")
    else:
        out.append("动爻在第" + "、".join(str(v) for v in positions) + "爻。")
    out.append(f'本卦卦辞「{chart["texts"]["base_judgment"]}」')
    if chart["changed"] is not None and chart["changed"]["name"] != chart["base"]["name"]:
        out.append(f'之卦卦辞「{chart["texts"]["changed_judgment"]}」')
    out.append("自初爻向上排列。")
    for row, rel in zip(chart["lines"], chart["relations"]["base"], strict=True):
        motion = "动" if row["moving"] else "静" if row["moving"] is False else "动静未载"
        name = f'{row["title"]}（{row["polarity"]}，{motion}）'
        position = "当位" if rel["matches_position_polarity"] else "不当位"
        if rel["central"]:
            position += "，居中"
        paired = f'与第{rel["paired_position"]}爻' + ("相应" if rel["response"] else "同阴阳")
        adjacent = [f'对第{v["position"]}爻{v["soft_against_firm"]}' for v in rel["neighbours"] if v["soft_against_firm"]]
        relationships = "，".join([position, paired, *adjacent])
        phrase = f'{name}，{relationships}。爻辞「{row["base_text"]}」'
        if chart["changed"] and chart["changed"]["name"] != chart["base"]["name"]:
            changed_label = f'该位变为{row["changed_polarity"]}，' if row["moving"] else ''
            phrase += f'，{changed_label}之卦同位爻辞「{row["changed_text"]}」'
        out.append(phrase + "。")
    if chart["texts"]["all_moving_special"]:
        out.extend(f'{key}「{text}」' for key,text in chart["texts"]["all_moving_special"].items())
    return "\n".join(out)
