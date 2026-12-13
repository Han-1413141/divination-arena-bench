"""Typed, offline records for observed oracles. No random generation, I/O or interpretation."""

import math
import re

METHODS = {
    "tarot_rws": "塔罗（伟特系）",
    "petit_lenormand": "小雷诺曼",
    "playing_cards_52": "扑克牌占（52张法式花色）",
    "jiaobei": "筊杯",
    "temple_lots": "签占（有编号签本）",
    "geomantic_shield": "西方沙占盾盘",
    "ifa_signature": "伊法（双列签形）",
    "tibetan_mo_manjushri": "藏传文殊骰卜",
    "pyro_osteomancy": "甲骨卜（灼兆记录）",
    "character_divination": "测字",
    "oneiromancy": "梦占",
    "palm_record": "手相（掌纹记录）",
    "face_record": "面相（图像与标注记录）",
}
MAJOR = "愚者 魔术师 女祭司 皇后 皇帝 教皇 恋人 战车 力量 隐士 命运之轮 正义 倒吊人 死神 节制 魔鬼 高塔 星星 月亮 太阳 审判 世界".split()
SUITS = {"wands": "权杖", "cups": "圣杯", "swords": "宝剑", "pentacles": "星币"}
RANKS = [str(n) for n in range(1, 11)] + ["page", "knight", "queen", "king"]
LENORMAND = "骑士 三叶草 船 房屋 树 云 蛇 棺材 花束 镰刀 鞭子 鸟 孩子 狐狸 熊 星星 鹳 狗 塔 花园 山 岔路 鼠 心 戒指 书 信 男士 女士 百合 太阳 月亮 钥匙 鱼 锚 十字架".split()
MO_FACES = ("AH", "RA", "PA", "TSA", "NA", "DHI")
ROLE = {"upright": "正位", "reversed": "逆位", "not_recorded": "未记正逆", "not_used": "原例不分正逆"}


def fields(obj, required, optional=()):
    if type(obj) is not dict or set(required) - obj.keys() or obj.keys() - set(required) - set(optional):
        raise ValueError("字段缺失或包含未定义的字段")
    return obj


def array(value, minimum=1, maximum=100):
    if type(value) is not list or not minimum <= len(value) <= maximum:
        raise ValueError(f"须有 {minimum} 至 {maximum} 个条目")
    return value


def integer(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"整数越界（{low}..{high}）")
    return value


def one(value, options):
    if not isinstance(value, str) or value not in options:
        raise ValueError("类别或枚举值不在所选版本中")
    return value


def snippet(value, maximum=120):
    if type(value) is not str or not value.strip() or len(value) > maximum or not value.isprintable():
        raise ValueError("须给出经过脱敏的单行原始记录")
    return value


def digest(value):
    if type(value) is not str or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError("所需图像或文档摘要必须为SHA-256")
    return value


def fraction(value):
    if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError("坐标须在0至1之间")
    return value


def strokes(path):
    points = []
    for pair in array(path, 2, 256):
        x, y = array(pair, 2, 2)
        points.append([fraction(x), fraction(y)])
    return points


def card_spread(method, data):
    fields(data, ("spread", "cards"))
    seen, locations, sequence_numbers, cards = set(), set(), set(), []
    for item in array(
        data["cards"], 1, {"tarot_rws": 78, "petit_lenormand": 36, "playing_cards_52": 52}[method]
    ):
        fields(item, ("card", "position", "orientation"), ("cell", "draw_order"))
        code = item["card"]
        if method == "tarot_rws":
            if not isinstance(code, str):
                raise ValueError("塔罗牌编码不符")
            parts = code.split(":")
            if len(parts) != 2:
                raise ValueError("塔罗牌编码不符")
            family, rank = parts
            if family == "major" and rank in [str(n) for n in range(22)]:
                name = MAJOR[int(rank)]
            elif family in SUITS and rank in RANKS:
                display_rank = {
                    "1": "王牌",
                    "page": "侍从",
                    "knight": "骑士",
                    "queen": "王后",
                    "king": "国王",
                }.get(rank, rank)
                name = SUITS[family] + display_rank
            else:
                raise ValueError("超出伟特78张牌，需匹配原牌组")
        elif method == "petit_lenormand":
            name = LENORMAND[integer(code, 1, 36) - 1]
        else:
            if not isinstance(code, str) or not re.fullmatch(r"(10|[A2-9JQK])[SHDC]", code):
                raise ValueError("请输入52张牌使用的点数和花色")
            name = {"S": "黑桃", "H": "红桃", "D": "方块", "C": "梅花"}[code[-1]] + code[:-1]
        if code in seen:
            raise ValueError("同一副不放回的牌组中有重复牌")
        seen.add(code)
        card = {
            "listed_position": len(cards) + 1,
            "card": code,
            "name": name,
            "position": snippet(item["position"], 48),
            "orientation": one(item["orientation"], ROLE),
            "orientation_label": ROLE[item["orientation"]],
        }
        if "draw_order" in item:
            order = integer(
                item["draw_order"],
                1,
                {"tarot_rws": 78, "petit_lenormand": 36, "playing_cards_52": 52}[method],
            )
            if order in sequence_numbers:
                raise ValueError("原始抽牌序号重复")
            sequence_numbers.add(order)
            card["draw_order"] = order
        if "cell" in item:
            r, c = array(item["cell"], 2, 2)
            cell = integer(r, 1, 78), integer(c, 1, 78)
            if cell in locations:
                raise ValueError("两张牌使用同一格；叠牌请改用原位置名称说明")
            locations.add(cell)
            card["row_col"] = list(cell)
        cards.append(card)
    return {
        "spread": snippet(data["spread"], 64),
        "deck_size": {"tarot_rws": 78, "petit_lenormand": 36, "playing_cards_52": 52}[method],
        "cards": cards,
    }


def blocks(data):
    fields(data, ("upward_faces",))
    throws = []
    for pair in array(data["upward_faces"]):
        a, b = array(pair, 2, 2)
        count = sum(one(x, ("flat", "convex")) == "flat" for x in (a, b))
        throws.append(
            {
                "sequence": len(throws) + 1,
                "upward_faces": [a, b],
                "form": ("阴筊", "圣筊", "笑筊")[count],
            }
        )
    return {"throws": throws}


def shield(data):
    if type(data) is not dict or len(set(data) & {"mothers", "line_counts"}) != 1:
        raise ValueError("须明确原始四母形或十六行点数")
    raw = "mothers" if "mothers" in data else "line_counts"
    fields(data, (raw,), ("include_reconciler",))
    extra = data.get("include_reconciler", False)
    if type(extra) is not bool:
        raise ValueError("include_reconciler必须为布尔值")
    if raw == "mothers":
        figures = [[integer(dot, 1, 2) for dot in array(row, 4, 4)] for row in array(data[raw], 4, 4)]
    else:
        marks = [integer(n, 1, 1000000) for n in array(data[raw], 16, 16)]
        figures = [[1 if k % 2 else 2 for k in marks[i : i + 4]] for i in range(0, 16, 4)]
    figures += [list(column) for column in zip(*figures)]
    parents = [[] for _ in range(4)] + [[1, 2, 3, 4] for _ in range(4)]
    pairs = [(1, 2), (3, 4), (5, 6), (7, 8), (9, 10), (11, 12), (13, 14)]
    if extra:
        pairs.append((1, 15))
    for a, b in pairs:
        figures.append([1 if u != v else 2 for u, v in zip(figures[a - 1], figures[b - 1])])
        parents.append([a, b])
    names = ["母"] * 4 + ["女"] * 4 + ["侄"] * 4 + ["右证人", "左证人", "裁判", "调解人"]
    rows = [
        {"position": i, "role": names[i - 1], "points_top_down": fig, "from_positions": parents[i - 1]}
        for i, fig in enumerate(figures, 1)
    ]
    return {"count_direction": "以第一母为始，从右向左排位，每图从上向下记点", "figures": rows}


def signature(data):
    remainders = type(data) is dict and "right_ikin_remainders" in data
    order = (
        ("right_ikin_remainders", "left_ikin_remainders")
        if remainders
        else ("right_top_down", "left_top_down")
    )
    fields(data, order)
    columns = [[integer(mark, 1, 2) for mark in array(data[key], 4, 4)] for key in order]
    if remainders:
        columns = [[3 - mark for mark in side] for side in columns]
    return {
        "right_top_down": columns[0],
        "left_top_down": columns[1],
        "rows_left_to_right": [[l, r] for r, l in zip(*columns)],
        "same_columns": columns[0] == columns[1],
        "input_notation": "ikin_remainders" if remainders else "written_marks",
    }


def dice(data):
    fields(data, ("throws",))
    a, b = [one(face, MO_FACES) for face in array(data["throws"], 2, 2)]
    return {
        "first_syllable": a,
        "second_syllable": b,
        "ordered_pair": a + " " + b,
        "school": "文殊六字双掷法",
        "physical_faces": list(MO_FACES),
    }


def lots(data):
    fields(data, ("edition", "number", "total", "verse"), ("confirmation_faces",))
    total = integer(data["total"], 1, 10000)
    row = {
        "edition": snippet(data["edition"], 90),
        "number": integer(data["number"], 1, total),
        "edition_lot_count": total,
        "verse_lines": [snippet(line, 120) for line in array(data["verse"], 1, 24)],
    }
    if "confirmation_faces" in data:
        row["confirmation"] = blocks({"upward_faces": data["confirmation_faces"]})["throws"]
    return row


def bone(data):
    fields(data, ("material", "surface", "image_sha256", "cracks"))
    cracks = []
    for item in array(data["cracks"], 1, 200):
        fields(item, ("trace",))
        cracks.append({"crack_number": len(cracks) + 1, "trace_xy": strokes(item["trace"])})
    return {
        "material": one(data["material"], ("plastron", "scapula", "other_bone")),
        "surface": one(data["surface"], ("front", "back", "both")),
        "pre_reveal_cropped_image_sha256": digest(data["image_sha256"]),
        "normalized_coordinates": "原图左上角为(0,0)，向右下递增",
        "marked_cracks": cracks,
    }


def character(data):
    fields(data, ("character", "form"), ("stroke_paths", "image_sha256", "recorded_radical"))
    char = snippet(data["character"], 1)
    if not any(
        lo <= ord(char) <= hi
        for lo, hi in ((0x3400, 0x4DBF), (0x4E00, 0x9FFF), (0xF900, 0xFAFF), (0x20000, 0x323AF))
    ):
        raise ValueError("本版仅处理单个汉字")
    form = one(data["form"], ("typed", "handwritten"))
    if form == "handwritten" and not ("image_sha256" in data or "stroke_paths" in data):
        raise ValueError("手写例须留字形或真实笔迹")
    row = {"original_character": char, "unicode": f"U+{ord(char):04X}", "form": form}
    if "stroke_paths" in data:
        row["recorded_strokes"] = [strokes(path) for path in array(data["stroke_paths"], 1, 128)]
        row["recorded_stroke_count"] = len(row["recorded_strokes"])
    if "image_sha256" in data:
        row["image_sha256"] = digest(data["image_sha256"])
    if "recorded_radical" in data:
        row["recorded_radical"] = snippet(data["recorded_radical"], 8)
    return row


def dream(data):
    fields(data, ("dream_segments",))
    return {
        "pre_reveal_dream": [
            {"sequence": i, "account": snippet(text, 800)}
            for i, text in enumerate(array(data["dream_segments"], 1, 80), 1)
        ]
    }


def observations(method, data):
    if method == "palm_record":
        fields(data, ("hand", "image_sha256", "lines"))
        lines = []
        for item in array(data["lines"], 1, 64):
            fields(item, ("line_kind", "trace"))
            lines.append(
                {
                    "line": one(item["line_kind"], ("heart", "head", "life", "fate", "other")),
                    "trace_xy": strokes(item["trace"]),
                }
            )
        return {
            "hand": one(data["hand"], ("left", "right")),
            "unidentified_image_sha256": digest(data["image_sha256"]),
            "lines": lines,
        }
    fields(data, ("view", "image_sha256", "landmarks"))
    marks = []
    for item in array(data["landmarks"], 1, 64):
        fields(item, ("region", "xy"))
        x, y = array(item["xy"], 2, 2)
        marks.append(
            {
                "region": one(
                    item["region"], ("forehead", "brow", "eye", "nose", "cheek", "mouth", "chin", "ear")
                ),
                "point": [fraction(x), fraction(y)],
            }
        )
    return {
        "view": one(data["view"], ("frontal", "left_profile", "right_profile")),
        "approved_image_sha256": digest(data["image_sha256"]),
        "landmarks": marks,
    }


def build(method: str, inputs: dict) -> dict:
    """Use only adjudicator-redacted, pre-reveal observations. Returns no live source or result."""
    if method not in METHODS:
        raise ValueError("未知观测术数版本")
    if method in ("tarot_rws", "petit_lenormand", "playing_cards_52"):
        chart = card_spread(method, inputs)
    elif method in ("palm_record", "face_record"):
        chart = observations(method, inputs)
    else:
        chart = {
            "jiaobei": blocks,
            "geomantic_shield": shield,
            "ifa_signature": signature,
            "tibetan_mo_manjushri": dice,
            "temple_lots": lots,
            "pyro_osteomancy": bone,
            "character_divination": character,
            "oneiromancy": dream,
        }[method](inputs)
    return chart
