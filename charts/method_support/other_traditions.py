"""Structured pre-answer observations for regional divination traditions.

Only source-recorded inputs enter a case. Counting and lookup are deterministic.
"""
from copy import deepcopy
from math import atan2, degrees, hypot, isclose, isfinite


IFA_AUTHOR = "https://thinkyorubafirst.org/wp-content/uploads/2023/10/Ifa-An-exposition-of-Ifa-literary-corpus.pdf"
IFA_TABLE = "https://books.openedition.org/obp/pdf/1194#page=26"
COWRIES = "https://www.horniman.ac.uk/object/2017.34.6/"
AKINNASO = "https://doi.org/10.1017/S0010417500017448"
BONES = "https://artsandculture.google.com/story/jwXR4TVSwdHqeA?hl=en"
IWA = "https://web.prm.ox.ac.uk/southernsudan/details.php-a=1931.66.36%20.1%20.2&show=1931.66.36.1_b.jpg.html"
TEDLOCK = "https://www.nightfirefilms.org/breakingthemayacode/interviews/TedlocksTRANSCRIPT.pdf#page=24"
DAY_NAMES = "https://www.prensa.gob.gt/comunicado/lideresas-de-jalapa-fortalecen-conocimientos-sobre-los-nahuales-y-la-cosmovision-maya"
INNU = "https://innueducation.ca/wp-content/uploads/2022/11/The-Innu_Armitage-1.pdf#page=41"
COCA = "https://doi.org/10.1093/jaarel/lfad030"
NIU = "https://paperspast.natlib.govt.nz/periodicals/NZGRAP18930909.2.10"
YAP = "https://www.gutenberg.org/cache/epub/72830/pg72830-images.html"

# Finnegan, Oral Literature in Africa, printed p. 189. Preserve the edition's spelling.
HALF_ODU = {
    "1111": "ogbe", "2222": "oyeku", "2112": "iwori", "1221": "odi",
    "1122": "irosun", "2211": "owara", "1222": "obara", "2221": "okonron",
    "1112": "ogunda", "2111": "osa", "2122": "ika", "2212": "oturopon",
    "1211": "otuwa", "1121": "irete", "1212": "ose", "2121": "ofun",
}
NAWALES = (
    "B'atz'", "E", "Aj", "I'x", "Tz'ikin", "Ajmaq", "No'j", "Tijax", "Kawok",
    "Ajpu", "Imox", "I'q", "Aq'ab'al", "K'at", "Kan", "Kame", "Kej", "Q'anil",
    "Toj", "Tz'i'",
)
NAWAL_ALIASES = {"kawoq": "Kawok", "iq'": "I'q", "keme": "Kame", "ee": "E"}
COWRIE_FIGURES = (
    "opira", "okanran", "eji oko", "ogunda", "irosun", "ose", "obara", "odi",
    "eji ogbe", "osa", "ofun", "owonrin", "ejila sebora", "ika", "oturupon",
    "ofun kanran", "irete",
)

METHODS = {
    "ifa": {
        "name": "约鲁巴伊法 Ifá", "mode": "figure_lookup",
        "required_inputs": ["mode", "right", "left"],
        "input_order": "从术者看盘，分别输入右列和左列，每列均自上而下。",
        "fields": ["rows", "right_name", "left_name", "name_components", "is_double", "mark_key"],
        "sources": [IFA_AUTHOR, IFA_TABLE, "https://ich.unesco.org/en/RL/ifa-divination-system-00146"],
    },
    "merindinlogun": {
        "name": "约鲁巴十六贝占及巴西 jogo de búzios", "mode": "shell_face_count",
        "required_inputs": ["convention", "shell_faces 或该版本的计数字段"],
        "fields": ["convention", "shell_faces", "counted_face", "counted_total", "opposite_total", "edition_figure"],
        "sources": [COWRIES, AKINNASO, "https://carlos.emory.edu/cash-cowries"],
    },
    "southern_african_bone_cast": {
        "name": "南部非洲掷骨与杂物占", "mode": "observed_spatial_layout",
        "required_inputs": ["community", "pieces"],
        "fields": ["community", "coordinate_frame", "pieces", "nearest_by_center"],
        "sources": [BONES, "https://collection.sciencemuseumgroup.org.uk/objects/co105146/divination-bones-south-africa-1880-1920"],
    },
    "zande_iwa": {
        "name": "阿赞德摩板占 iwa", "mode": "recorded_trials",
        "required_inputs": ["trials"],
        "fields": ["trials", "stick_count", "slide_count", "indeterminate_count"],
        "sources": [IWA, "https://web.prm.ox.ac.uk/southernsudan/details/1998.341.555/index.html"],
    },
    "maya_tzite": {
        "name": "危地马拉高地 K’iche’ 的 tz’ite’ 种子占", "mode": "single_count",
        "required_inputs": ["seed_count", "start_number", "start_day"],
        "fields": ["seed_count", "start_number", "start_day", "groups", "final_group"],
        "sources": [TEDLOCK, DAY_NAMES, "https://maya.nmai.si.edu/corn-and-maya-time"],
    },
    "innu_scapulimancy": {
        "name": "加拿大拉布拉多半岛 Innu 的 matinikashauew", "mode": "observed_marks",
        "required_inputs": ["species", "side", "marks"],
        "fields": ["species", "side", "coordinate_frame", "marks", "crack_count", "scorch_count"],
        "sources": [INNU, "https://americanindian.si.edu/collections-search/object/NMAI_153652"],
    },
    "andean_coca_qhaway": {
        "name": "秘鲁 Marcapata 古柯叶占 coca qhaway", "mode": "observed_leaf_layout",
        "required_inputs": ["leaves"],
        "fields": ["leaves", "coordinate_frame", "nearest_by_center", "recorded_overlaps"],
        "sources": [COCA, "https://ri.conicet.gov.ar/handle/11336/46102"],
    },
    "maori_niu": {
        "name": "新西兰 Māori 的 niu，Mathews 1893三枝记载", "mode": "observed_rod_layout",
        "required_inputs": ["reference", "sticks"],
        "fields": ["reference", "sticks", "coordinate_frame", "nearest_to_reference"],
        "sources": [NIU, "https://natlib.govt.nz/librarians/nga-upoko-tukutuku/niu"],
    },
    "yap_palm_knots": {
        "name": "雅浦岛 mach-mach 的四叶条结占", "mode": "knot_count_furness",
        "required_inputs": ["knot_counts"],
        "fields": ["knot_counts", "remainders", "ordered_pairs"],
        "sources": [YAP, "https://digitalpasifik.org/items/674598"],
    },
}


def describe(method):
    """Describe inputs, fields and source editions for a local method ID."""
    if method not in METHODS:
        raise ValueError(f"不支持的方法 {method!r}")
    return {"method": method, **deepcopy(METHODS[method])}


def _fields(obj, required, optional=()):
    if not isinstance(obj, dict):
        raise ValueError("请用 JSON 对象提供原始观测")
    missing = set(required) - obj.keys()
    extra = obj.keys() - set(required) - set(optional)
    if missing or extra:
        raise ValueError(f"缺少字段 {sorted(map(str, missing))}；未识别字段 {sorted(map(str, extra))}")


def _text(value, field):
    if not isinstance(value, str) or not value.strip() or any(ord(c) < 32 for c in value):
        raise ValueError(f"{field} 需要一行原始记录")
    return value.strip()


def _integer(value, low, high, field):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{field} 必须是 {low} 至 {high} 的整数")
    return value


def _number(value, low, high, field):
    if type(value) not in (int, float) or not low <= value <= high or not isfinite(value):
        raise ValueError(f"{field} 需要范围 {low} 至 {high} 内的有限数值")
    return value


def _ifa(inputs):
    _fields(inputs, ("mode", "right", "left"))
    mode = inputs["mode"]
    if mode not in ("marks", "opele_faces", "ikin_remainders"):
        raise ValueError("mode 可取 marks、opele_faces、ikin_remainders")
    columns = {}
    face_to_marks = {"concave": 1, "convex": 2}
    for side in ("right", "left"):
        values = inputs[side]
        if not isinstance(values, list) or len(values) != 4:
            raise ValueError("左右列各需要按盘位排列的四个原始观测")
        marks = []
        for value in values:
            if mode == "opele_faces":
                if not isinstance(value, str) or value not in face_to_marks:
                    raise ValueError("链片朝上的一面用 concave 或 convex 标记")
                mark = face_to_marks[value]
            else:
                number = _integer(value, 1, 2, side)
                mark = number if mode == "marks" else 3 - number
            marks.append(mark)
        columns[side] = marks
    right, left = columns["right"], columns["left"]
    keys = ["".join(map(str, col)) for col in (right, left)]
    names = [HALF_ODU[key] for key in keys]
    return {"rows": [{"left": a, "right": b} for a, b in zip(left, right)],
            "right_name": names[0], "left_name": names[1], "name_components": names,
            "is_double": right == left, "mark_key": "/".join(keys)}


def _cowries(inputs):
    _fields(inputs, ("convention",), ("shell_faces", "open_count", "eye_up_count"))
    convention = inputs["convention"]
    if convention not in ("horniman_2017.34.6", "akinnaso_1992_table1", "as_labelled_in_record"):
        raise ValueError("convention 应选馆藏、田野表1或原题标记版本")
    counting_eyes = convention == "akinnaso_1992_table1"
    count_key = "eye_up_count" if counting_eyes else "open_count"
    counted_face, other_face = ("eye_up", "eye_down") if counting_eyes else ("open", "closed")
    if ("open_count" if counting_eyes else "eye_up_count") in inputs:
        raise ValueError("计数口径与本版本不符")
    if "shell_faces" not in inputs and count_key not in inputs:
        raise ValueError(f"需要十六枚贝的观测或原文直接记载的 {count_key}")
    observed = inputs.get("shell_faces")
    if "shell_faces" in inputs:
        if not isinstance(observed, list) or len(observed) != 16:
            raise ValueError("逐枚观测须有十六项")
        if any(face not in (counted_face, other_face) for face in observed):
            raise ValueError(f"本版本的贝面取值为 {counted_face}、{other_face}")
        total = observed.count(counted_face)
    if count_key in inputs:
        recorded = _integer(inputs[count_key], 0, 16, count_key)
        if observed is not None and recorded != total:
            raise ValueError("原文数量与逐枚观测不符")
        total = recorded
    figure = None
    if counting_eyes:
        figure = COWRIE_FIGURES[total]
    elif convention == "horniman_2017.34.6" and total == 6:
        figure = "obará"
    return {"convention": convention, "shell_faces": deepcopy(observed), "counted_face": counted_face,
            "counted_total": total, "opposite_total": 16 - total, "edition_figure": figure}


def _bone_layout(inputs):
    _fields(inputs, ("community", "pieces"))
    community = _text(inputs["community"], "community")
    items = inputs["pieces"]
    if not isinstance(items, list) or not items:
        raise ValueError("需要原盘的器物清单与位置")
    pieces = []
    identifiers = set()
    for item in items:
        _fields(item, ("id", "label", "x", "y"), ("visible_face", "heading_degrees", "source_role"))
        piece = {"id": _text(item["id"], "id"), "label": _text(item["label"], "label"),
                 "x": _number(item["x"], 0, 1, "x"), "y": _number(item["y"], 0, 1, "y")}
        if piece["id"] in identifiers:
            raise ValueError("同一盘的器物编号不能重复")
        identifiers.add(piece["id"])
        for key in ("visible_face", "source_role"):
            if key in item:
                piece[key] = _text(item[key], key)
        if "heading_degrees" in item:
            heading = _number(item["heading_degrees"], 0, 360, "heading_degrees")
            piece["heading_degrees"] = heading % 360
        pieces.append(piece)
    neighbours = _nearest({piece["id"]: (piece["x"], piece["y"]) for piece in pieces})
    return {"community": community, "coordinate_frame": "同一等比例方格，右为+x、下为+y；朝向由图上方顺时针计。",
            "pieces": pieces, "nearest_by_center": neighbours}


def _iwa(inputs):
    _fields(inputs, ("trials",))
    trials = inputs["trials"]
    if not isinstance(trials, list) or not trials:
        raise ValueError("需要依发生顺序记下的至少一次观测")
    records = []
    for index, trial in enumerate(trials, 1):
        _fields(trial, ("question", "motion"))
        motion = trial["motion"]
        if motion not in ("stick", "slide", "indeterminate"):
            raise ValueError("motion 可取 stick、slide、indeterminate")
        records.append({"sequence": index, "question": _text(trial["question"], "question"), "motion": motion})
    return {"trials": records, **{motion + "_count": sum(t["motion"] == motion for t in records)
                                 for motion in ("stick", "slide", "indeterminate")}}


def _maya(inputs):
    _fields(inputs, ("seed_count", "start_number", "start_day"))
    # A single case is one original handful and one specified pass over it.
    count = _integer(inputs["seed_count"], 1, 4096, "seed_count")
    number = _integer(inputs["start_number"], 1, 13, "start_number")
    label = _text(inputs["start_day"], "start_day").replace("’", "'").replace("ʼ", "'").casefold()
    canonical = {name.casefold(): name for name in NAWALES}
    canonical.update(NAWAL_ALIASES)
    if label not in canonical:
        raise ValueError("起始日名需采用已列出的 K’iche’ 版本")
    start = canonical[label]
    first = NAWALES.index(start)
    groups = []
    for offset in range((count + 3) // 4):
        groups.append({"position": offset + 1, "seeds": min(4, count - 4 * offset),
                       "day_number": (number - 1 + offset) % 13 + 1,
                       "day_name": NAWALES[(first + offset) % 20]})
    return {"seed_count": count, "start_number": number, "start_day": start,
            "groups": groups, "final_group": dict(groups[-1])}


# Spatial coordinates are entered at the archive, from an actual image or measured plan.
_FRAME = "同一等比例方格，横轴向右、纵轴向下；图上方为零度，顺时针增加。"


def _point(value, name):
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError(f"{name} 应为按原图等比例归一化的 [x,y]")
    return [_number(v, 0, 1, name) for v in value]


def _register_id(raw, existing):
    ident = _text(raw, "id")
    if ident in existing:
        raise ValueError(f"重复的标记编号 {ident}")
    existing.add(ident)
    return ident


def _heading(start, end):
    dx, dy = end[0] - start[0], end[1] - start[1]
    if dx == 0 and dy == 0:
        raise ValueError("方向的起点和终点必须不同")
    return degrees(atan2(dx, -dy)) % 360


def _innu(inputs):
    _fields(inputs, ("species", "side", "marks"))
    species = inputs["species"]
    if species not in ("caribou", "porcupine", "not_recorded"):
        raise ValueError("本版所据记录的肩胛骨种类为驯鹿或豪猪，未知请标示 not_recorded")
    side = inputs["side"]
    if side not in ("left", "right", "not_recorded"):
        raise ValueError("side 应为 left、right 或 not_recorded")
    marks = inputs["marks"]
    if not isinstance(marks, list):
        raise ValueError("marks 需要标记清单")
    converted, identifiers = [], set()
    for mark in marks:
        _fields(mark, ("id", "kind", "points"))
        ident = _register_id(mark["id"], identifiers)
        kind = mark["kind"]
        if kind not in ("crack", "scorch"):
            raise ValueError("kind 应为 crack 或 scorch")
        points = mark["points"]
        if not isinstance(points, list) or len(points) < (2 if kind == "crack" else 1):
            raise ValueError("裂纹需要有序轨迹；焦斑至少需要一个定位点")
        trace = [_point(pt, "points") for pt in points]
        xs, ys = zip(*trace)
        row = {"id": ident, "kind": kind, "points": trace, "bounds": [min(xs), min(ys), max(xs), max(ys)]}
        if kind == "crack":
            length = sum(hypot(x2-x1, y2-y1) for (x1,y1), (x2,y2) in zip(trace, trace[1:]))
            if length == 0:
                raise ValueError("退化为一点的轨迹不能当裂纹")
            row["traced_length"] = length
        converted.append(row)
    return {"species": species, "side": side, "coordinate_frame": _FRAME, "marks": converted,
            "crack_count": sum(m["kind"] == "crack" for m in converted),
            "scorch_count": sum(m["kind"] == "scorch" for m in converted)}


def _nearest(centres):
    result = {}
    for ident, (x, y) in centres.items():
        distances = [(other, hypot(x-p[0], y-p[1])) for other, p in centres.items() if other != ident]
        minimum = min((dist for _, dist in distances), default=None)
        result[ident] = [other for other, dist in distances
                         if isclose(dist, minimum, rel_tol=1e-12, abs_tol=1e-12)]
    return result


def _coca(inputs):
    _fields(inputs, ("leaves",), ("overlaps",))
    rows = inputs["leaves"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("需要本次撒落的逐叶原始观测")
    leaves, identifiers, centres = [], set(), {}
    for row in rows:
        _fields(row, ("id", "center", "face", "colour", "condition"), ("tip",))
        ident = _register_id(row["id"], identifiers)
        centre = _point(row["center"], "center")
        face = row["face"]
        if face not in ("upper", "lower", "not_recorded"):
            raise ValueError("叶面应为 upper、lower 或 not_recorded")
        leaf = {"id": ident, "center": centre, "face": face, "colour": _text(row["colour"], "colour"),
                "condition": _text(row["condition"], "condition")}
        if "tip" in row:
            leaf["tip"] = _point(row["tip"], "tip")
            leaf["tip_degrees"] = _heading(centre, leaf["tip"])
        leaves.append(leaf)
        centres[ident] = centre
    overlaps = None
    if "overlaps" in inputs:
        if not isinstance(inputs["overlaps"], list):
            raise ValueError("overlaps 需要原图中可见的上下叠放清单")
        overlaps, pairs = [], set()
        for pair in inputs["overlaps"]:
            if not isinstance(pair, list) or len(pair) != 2 or not all(isinstance(v,str) and v in identifiers for v in pair):
                raise ValueError("每项叠放需引用本图两片叶子的编号，排列为上、下")
            above, below = pair
            if above == below or (below, above) in pairs or (above, below) in pairs:
                raise ValueError("重复、相反或自相叠放的记录")
            overlaps.append([above, below])
            pairs.add((above, below))
    return {"leaves": leaves, "coordinate_frame": _FRAME,
            "nearest_by_center": _nearest(centres), "recorded_overlaps": overlaps}


def _maori(inputs):
    _fields(inputs, ("reference", "sticks"))
    reference = _point(inputs["reference"], "reference")
    sticks = inputs["sticks"]
    if not isinstance(sticks, list) or len(sticks) != 2:
        raise ValueError("Mathews 所记方法有两根落地枝，另给竖立参照枝的位置")
    rows, identifiers, hands = [], set(), set()
    for stick in sticks:
        _fields(stick, ("id", "ends"), ("source_hand",))
        ident = _register_id(stick["id"], identifiers)
        ends = stick["ends"]
        if not isinstance(ends,list) or len(ends) != 2:
            raise ValueError("每枝需要图上可见的两个端点")
        a, b = [_point(p, "ends") for p in ends]
        axis = _heading(a, b) % 180
        # Project the reference onto the finite segment, including when it lies beyond an end.
        dx, dy = b[0]-a[0], b[1]-a[1]
        length = hypot(dx, dy)
        ux, uy = dx/length, dy/length
        projection = (reference[0]-a[0])*ux + (reference[1]-a[1])*uy
        projection = min(length, max(0.0, projection))
        distance = hypot(reference[0]-a[0]-projection*ux, reference[1]-a[1]-projection*uy)
        row = {"id": ident, "ends": [a, b], "axis_degrees_mod_180": axis,
               "distance_to_reference": distance}
        if "source_hand" in stick:
            hand = stick["source_hand"]
            if hand not in ("left", "right", "not_recorded") or hand != "not_recorded" and hand in hands:
                raise ValueError("已知的两根投枝应分别来自左、右手")
            hands.add(hand)
            row["source_hand"] = hand
        rows.append(row)
    minimum = min(row["distance_to_reference"] for row in rows)
    return {"reference": reference, "sticks": rows, "coordinate_frame": _FRAME,
            "nearest_to_reference": [r["id"] for r in rows
                                     if isclose(r["distance_to_reference"], minimum, abs_tol=1e-12)]}


# Furness gives a named list on pp.134–135. The earlier exercise assigns (4,2)
# to a different name, and the prose spells the (1,1) name differently.
_YAP_NAMES = {
    (3,3): "Thugalup", (3,1): "Languperran", (1,4): "Wunumerr", (4,4): "Sayuk",
    (1,1): "Thilibil", (2,2): "Nagaman", (3,4): "Trunuwil", (1,2): "Saupis",
    (2,1): "Navai", (3,2): "Fawgomon", (1,3): "Nebul", (2,3): "Musauk",
    (2,4): "Namen", (4,2): "Nafau", (4,3): "Vengek", (4,1): "Liverr",
}


def _yap(inputs):
    _fields(inputs, ("knot_counts",))
    counts = inputs["knot_counts"]
    if not isinstance(counts, list) or len(counts) != 4:
        raise ValueError("按从拇指一侧到小指一侧的顺序，录入四根叶条的实际结数")
    if any(type(n) is not int or n < 1 for n in counts):
        raise ValueError("每根原叶条的结数须为正整数")
    remainders = [(n-1) % 4 + 1 for n in counts]
    pairs = []
    for pos in (0,2):
        key = tuple(remainders[pos:pos+2])
        entry = {"remainders": list(key), "table_name": _YAP_NAMES[key]}
        if key == (4,2):
            entry["example_name"] = "Vengek"
            entry["source_disagreement"] = "示例称 Vengek，随后的表及人物对话称 Nafau。"
        elif key == (1,1):
            entry["prose_spelling"] = "Thilibik"
        pairs.append(entry)
    return {"knot_counts": list(counts), "remainders": remainders, "ordered_pairs": pairs}


_BUILDERS = {"ifa": _ifa, "merindinlogun": _cowries, "southern_african_bone_cast": _bone_layout,
             "zande_iwa": _iwa, "maya_tzite": _maya, "innu_scapulimancy": _innu,
             "andean_coca_qhaway": _coca, "maori_niu": _maori, "yap_palm_knots": _yap}


def build(method, inputs):
    """Return the deterministic chart fields for a pre-screened single case."""
    if method not in _BUILDERS:
        raise ValueError(f"不支持的方法 {method!r}")
    return _BUILDERS[method](inputs)
