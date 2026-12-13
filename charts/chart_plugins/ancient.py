def _fields(inputs, required, optional=()):
    if (
        not isinstance(inputs, dict)
        or not set(required).issubset(inputs)
        or set(inputs) - set(required) - set(optional)
    ):
        raise ValueError(f"字段不符，必需 {sorted(required)}，可选 {sorted(optional)}。")


def _number(value, lo, hi):
    if type(value) is not int or not lo <= value <= hi:
        raise ValueError(f"应为 {lo} 至 {hi} 的整数。")
    return value


def _sequence(value, n):
    if not isinstance(value, (list, tuple)) or len(value) != n:
        raise ValueError(f"需要按原始次序提供 {n} 项。")
    return list(value)


def _lingqi(inputs):
    if "marked_faces" in inputs:
        _fields(inputs, ["marked_faces"])
        groups = inputs["marked_faces"]
        _fields(groups, ["upper", "middle", "lower"])
        recorded = [
            [_number(x, 0, 1) for x in _sequence(groups[k], 4)] for k in ("upper", "middle", "lower")
        ]
        counts = [sum(row) for row in recorded]
    else:
        _fields(inputs, ["counts_upper_middle_lower"])
        counts = [_number(x, 0, 4) for x in _sequence(inputs["counts_upper_middle_lower"], 3)]
        recorded = None
    from .lingqi_table import reading

    return {
        "reading": reading(counts),
        "counts_upper_middle_lower": counts,
        "unmarked_counts": [4 - v for v in counts],
        "recorded_marked_faces": recorded,
        "all_unmarked": sum(counts) == 0,
    }


def _taixuan(inputs):
    if "stalk_final_numbers_fang_zhou_bu_jia" in inputs:
        k = "stalk_final_numbers_fang_zhou_bu_jia"
        _fields(inputs, [k], ["praise_position", "cast_period"])
        qs = [_number(v, 7, 9) for v in _sequence(inputs[k], 4)]
        values = [v - 6 for v in qs]
    else:
        k = "lines_fang_zhou_bu_jia"
        _fields(inputs, [k], ["praise_position", "cast_period"])
        values = [_number(v, 1, 3) for v in _sequence(inputs[k], 4)]
        qs = None
    f, z, b, h = values
    index = (f - 1) * 27 + (z - 1) * 9 + (b - 1) * 3 + h

    if "praise_position" in inputs and "cast_period" in inputs:
        raise ValueError("赞位与时分应按一种方法选定")
    if "praise_position" in inputs:
        positions = [_number(inputs["praise_position"], 1, 9)]
    elif "cast_period" in inputs:
        periods = {"旦": [1, 5, 7], "夕": [3, 4, 8], "日中": [2, 6, 9], "夜中": [2, 6, 9]}
        if inputs["cast_period"] not in periods:
            raise ValueError("此版时分限旦、夕、日中、夜中")
        positions = periods[inputs["cast_period"]]
    else:
        positions = []
    return {
        "head_number": index,
        "lines_top_down": dict(zip(("方", "州", "部", "家"), values)),
        "group": ("天玄", "地玄", "人玄")[f - 1],
        "reading_positions": positions,
    }


def build(method, inputs):
    return {"taixuan_jing": _taixuan, "lingqi_jing": _lingqi}[method](inputs)
