CYCLE = "木火土金水"
STEM_PAIRS = dict(zip(CYCLE, ("甲乙", "丙丁", "戊己", "庚辛", "壬癸")))
KINS = ("兄弟", "子孙", "妻财", "官鬼", "父母")


def wuzhao(inputs):
    fields(inputs, ("omen", "branches"), ("day_stem",))
    omen = inputs["omen"]
    branches = seq(inputs["branches"], 5, "五乡所得各支，自本乡按相生次序")
    if any(type(x) is not str or len(x) != 1 or x not in CYCLE for x in [omen, *branches]):
        raise ValueError("兆及各支均须为原案单独记录的木、火、土、金、水之一")
    base = CYCLE.index(omen)
    rows = []
    for i, b in enumerate(branches):
        town = CYCLE[(base + i) % 5]
        rows.append(
            {
                "cast_order": i + 2,
                "town": town,
                "town_stems": STEM_PAIRS[town],
                "town_kin": KINS[i],
                "observed_branch": b,
                "branch_kin_to_omen": KINS[(CYCLE.index(b) - base) % 5],
                "branch_kin_to_town": KINS[(CYCLE.index(b) - CYCLE.index(town)) % 5],
            }
        )
    chart = {"omen": omen, "towns": rows, "rule": "P.2859、P.2905 兆乡支；从原案所得兆和各支开始"}
    if "day_stem" in inputs:
        day = inputs["day_stem"]
        if type(day) is not str or len(day) != 1 or day not in "甲乙丙丁戊己庚辛壬癸":
            raise ValueError("日干须为单个天干")
        element = next(el for el, pair in STEM_PAIRS.items() if day in pair)
        offset = (CYCLE.index(element) - base) % 5
        chart["day"] = {
            "stem": day,
            "element": element,
            "omen_day_relation": ("身命同类", "身生命", "身克命", "命克身", "命生身")[offset],
        }
    return chart


def fields(inputs, required=(), optional=()):
    if (
        not isinstance(inputs, dict)
        or set(required) - inputs.keys()
        or inputs.keys() - (set(required) | set(optional))
    ):
        raise ValueError("输入字段不符，本方法需要 " + "、".join(required))


def seq(value, length, name):
    if not isinstance(value, list) or len(value) != length:
        raise ValueError(f"{name} 需要完整的 {length} 项记录")
    return value


def build(method, inputs):
    return wuzhao(inputs)
