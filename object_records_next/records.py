"""可携带的术数观察材料读取器。仅使用 Python 标准库。"""
from collections import Counter
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import re

BASE = Path(__file__).resolve().parent


def read_json(name):
    return json.loads((BASE / name).read_text(encoding="utf-8"))


METHODS = read_json("methods.json")
PLATES = read_json("medicine_plates.json")
SOURCES = read_json("sources.json")


def fields(item, required, optional=()):
    if not isinstance(item, dict):
        raise ValueError("输入应为 JSON 对象")
    missing = set(required) - item.keys()
    extra = item.keys() - set(required) - set(optional)
    if missing or extra:
        raise ValueError(f"缺少字段 {sorted(missing)}；不支持的字段 {sorted(extra)}")


def word(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 400:
        raise ValueError("标注应为非空短文本")
    return value


def numeric(value, low=0, high=None, integer=False):
    if type(value) not in (int, float) or not math.isfinite(value) or value < low or (high is not None and value > high) or (integer and type(value) is not int):
        raise ValueError("测量值或数量超出范围")
    return value


def options(value, allowed):
    if value not in allowed:
        raise ValueError(f"取值应为 {sorted(allowed)}")
    return value


def rows(value, minimum=1):
    if not isinstance(value, list) or len(value) < minimum:
        raise ValueError("观察记录数量不足")
    return value


def provenance(p):
    fields(p, ("kind", "material_ref", "rights"), ("material_sha256", "recorded_at"))
    kind = options(p["kind"], ("published_example", "museum_catalogue", "test_fixture", "observed_before_outcome"))
    for k in ("material_ref", "rights"):
        word(p[k])
    if kind == "observed_before_outcome" and not {"recorded_at", "material_sha256"} <= p.keys():
        raise ValueError("实观察须提供事前时间和实际材料摘要")
    if "material_sha256" in p and not re.fullmatch("[0-9a-f]{64}", p["material_sha256"]):
        raise ValueError("材料 SHA-256 无效")
    if "recorded_at" in p:
        stamp = datetime.fromisoformat(p["recorded_at"].replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            raise ValueError("材料记录时间须含时区")
    return dict(p)


TRIGRAMS = ("乾", "兑", "离", "震", "巽", "坎", "艮", "坤")
LINES = ("111", "110", "101", "100", "011", "010", "001", "000")
HEXAGRAMS = [s.split() for s in (
    "乾 履 同人 无妄 姤 讼 遁 否", "夬 兑 革 随 大过 困 咸 萃",
    "大有 睽 离 噬嗑 鼎 未济 旅 晋", "大壮 归妹 丰 震 恒 解 小过 豫",
    "小畜 中孚 家人 益 巽 涣 渐 观", "需 节 既济 屯 井 坎 蹇 比",
    "大畜 损 贲 颐 蛊 蒙 艮 剥", "泰 临 明夷 复 升 师 谦 坤")]


def hexagram(bits):
    lower, upper = LINES.index(bits[:3]), LINES.index(bits[3:])
    return {"name": HEXAGRAMS[upper][lower], "upper": TRIGRAMS[upper], "lower": TRIGRAMS[lower],
            "lines_bottom_up": [int(bit) for bit in bits]}


def rice(data):
    fields(data, ("edition", "counts"), ("dishes",))
    edition = options(data["edition"], ("kunde", "living_yi", "wu_yutang", "th_892"))
    counts = [numeric(n, low=1, integer=True) for n in rows(data["counts"])]
    if len(counts) != 3:
        raise ValueError("须录入依序实取的三把米数")
    result = {"edition": edition, "counts_in_draw_order": counts, "draw_total": sum(counts)}
    if "dishes" in data:
        labels = [word(x) for x in rows(data["dishes"])]
        if len(labels) != 3 or len(set(labels)) != 3:
            raise ValueError("须逐把对应三个可区分的盘位")
        result["dishes_in_draw_order"] = labels
    if edition == "th_892":
        if sum(counts) > 1080:
            raise ValueError("按此版米数超过原始总量")
        result["original_pool"] = 1080
        result["remaining"] = 1080 - sum(counts)
        return result
    first, second, third = counts
    lower, upper = (second, first) if edition == "wu_yutang" else (first, first + second if edition == "kunde" else second)
    active = (third - 1) % 6
    bits = LINES[(lower-1) % 8] + LINES[(upper-1) % 8]
    changed = bits[:active] + ("0" if bits[active] == "1" else "1") + bits[active+1:]
    return {**result, "base": hexagram(bits), "changing_line": active+1, "changed": hexagram(changed)}


def medicine(data):
    fields(data, ("plate_id", "lot_number"))
    plate = data["plate_id"]
    if plate not in PLATES["plates"]:
        raise ValueError("馆藏版号未登记")
    number = numeric(data["lot_number"], low=1, integer=True)
    if number not in PLATES["plates"][plate]:
        raise ValueError("馆方部件目录未列此版号和签号组合")
    return {"plate_id": plate, "lot_number": number}


def bird(data):
    fields(data, ("edition", "ordered_picks"), ("replacement",))
    options(data["edition"], ("9789867864321",))
    replace = options(data.get("replacement", "unrecorded"), ("unrecorded", "yes", "no"))
    picks = [numeric(n, 1, 24, True) for n in rows(data["ordered_picks"])]
    if replace == "no" and len(picks) != len(set(picks)):
        raise ValueError("无放回记录含同号重复")
    return {"edition": data["edition"], "replacement": replace, "draws":
            [{"pick": i, "card_number": n} for i, n in enumerate(picks, 1)]}


def cup(data):
    fields(data, ("edition", "surface", "marks"), ("handle_clock_deg", "inversion_recorded"))
    edition = options(data["edition"], ("highland_seer", "turkish_coffee"))
    surface = options(data["surface"], ("cup",) if edition == "highland_seer" else ("cup", "saucer"))
    if "inversion_recorded" in data and type(data["inversion_recorded"]) is not bool:
        raise ValueError("倒扣标记仅能用布尔值")
    handle = data.get("handle_clock_deg")
    if handle is not None:
        numeric(handle, 0, 359.9999999999)
    result = []
    for m in rows(data["marks"]):
        fields(m, ("symbol", "zone"), ("clock_deg", "relation"))
        zone = options(m["zone"], ("rim", "side", "bottom", "unrecorded") if surface == "cup" else ("centre", "edge", "unrecorded"))
        row = {"symbol": word(m["symbol"]), "zone": zone}
        if "relation" in m:
            row["relation_as_observed"] = word(m["relation"])
        if "clock_deg" in m:
            angle = numeric(m["clock_deg"], 0, 359.9999999999)
            row["clock_deg"] = angle
            if handle is not None:
                rel = (angle-handle) % 360
                row["clockwise_from_handle_deg"] = rel
                if edition == "highland_seer":
                    row["book_compass_bearing_deg"] = (180+rel) % 360
        if edition == "highland_seer" and zone != "unrecorded":
            row["book_relative_time"] = {"rim":"近", "side":"中", "bottom":"远"}[zone]
        result.append(row)
    return {"edition":edition, "surface":surface, "handle_clock_deg":handle,
            "inversion_as_recorded":data.get("inversion_recorded"), "marks":result}


def pendulum(data):
    fields(data, ("instrument", "trials"), ("predeclared_labels",))
    motion = ("clockwise", "counterclockwise", "linear", "stationary", "unclear")
    calibration = data.get("predeclared_labels", {})
    if not isinstance(calibration, dict) or not set(calibration) <= set(motion):
        raise ValueError("未知动作编码")
    for label in calibration.values():
        options(label, ("yes", "no", "undetermined"))
    result = []
    for trial in rows(data["trials"], 0):
        fields(trial, ("observed_motion",), ("closed_points_xy",))
        row = {"observed_motion":options(trial["observed_motion"], motion)}
        if "closed_points_xy" in trial:
            pts = rows(trial["closed_points_xy"], 4)
            for pt in pts:
                if not isinstance(pt, list) or len(pt) != 2:
                    raise ValueError("每帧应为同轴系的两维定位")
                for v in pt: numeric(v, -1e9, 1e9)
            if pts[0] != pts[-1]:
                raise ValueError("测定回转方向须提供闭合轨迹")
            signed = sum(x*v-u*y for (x,y),(u,v) in zip(pts, pts[1:]))/2
            row["signed_area_in_image_units"] = signed
            row["net_orientation_y_down"] = "clockwise" if signed > 0 else "counterclockwise" if signed < 0 else "indeterminate"
        if row["observed_motion"] in calibration:
            row["operator_code_under_predeclared_labels"] = calibration[row["observed_motion"]]
        result.append(row)
    return {"instrument":word(data["instrument"]), "trials":result, "predeclared_labels":calibration}


def crystal(data):
    fields(data, ("material", "setting", "reports"))
    result = []
    last = 0
    for i, m in enumerate(rows(data["reports"], 0), 1):
        fields(m, ("observed",), ("location", "elapsed_seconds"))
        row = {"sequence":i, "reported_observation":word(m["observed"])}
        if "location" in m:
            row["location_as_reported"] = word(m["location"])
        if "elapsed_seconds" in m:
            value = numeric(m["elapsed_seconds"])
            if value < last: raise ValueError("观察时序倒置")
            row["elapsed_seconds"], last = value, value
        result.append(row)
    return {"material":word(data["material"]), "setting":word(data["setting"]), "reports":result}


def artifact(data):
    fields(data, ("record_id", "material", "observations"), ("dimensions",))
    marks = []
    for m in rows(data["observations"]):
        fields(m, ("part", "feature"))
        marks.append({key:word(v) for key,v in m.items()})
    result = {"record_id":word(data["record_id"]), "material":word(data["material"]), "observations":marks}
    if "dimensions" in data:
        dimensions = []
        for d in rows(data["dimensions"]):
            fields(d, ("axis", "value", "unit"))
            unit = options(d["unit"], ("mm", "cm", "in"))
            n = numeric(d["value"])
            dimensions.append({"axis":word(d["axis"]), "original_value":n, "original_unit":unit, "millimetres":round(n*{"mm":1,"cm":10,"in":25.4}[unit],8)})
        result["dimensions"] = dimensions
    return result


def drawing(method, data):
    extra = {"cn.body":("pose",),"cn.boneface":("figure_id",),"cn.mole":("diagram_id",)}[method]
    fields(data, ("view", "annotations"),extra)
    view = options(data["view"], ("front", "back", "left_profile", "right_profile", "diagram", "text"))
    result = []
    for i,m in enumerate(rows(data["annotations"]),1):
        local = {"cn.body":("frame",),"cn.boneface":("outline_xy",),"cn.mole":("side_as_marked","printed_number")}[method]
        fields(m, ("region", "mark"), ("xy",*local))
        mark = dict(region=word(m["region"]), mark=word(m["mark"]))
        if method == "cn.body" and "frame" in m:
            mark["frame"] = numeric(m["frame"],integer=True)
        if method == "cn.mole":
            mark["annotation_id"] = i
            if "side_as_marked" in m:
                mark["side_as_marked"] = options(m["side_as_marked"],("left","right","midline","unspecified"))
            if "printed_number" in m: mark["printed_number"] = word(m["printed_number"])
        if method == "cn.boneface" and "outline_xy" in m:
            points = rows(m["outline_xy"],2)
            if any(not isinstance(pt,list) or len(pt)!=2 for pt in points):raise ValueError("轮廓各点须为二维坐标")
            mark["outline_xy"] = [[numeric(v,0,1) for v in pt] for pt in points]
            mark["outline_vertices"] = len(points)
        if "xy" in m:
            pt = m["xy"]
            if not isinstance(pt,list) or len(pt)!=2: raise ValueError("二维标注需录入 x、y")
            mark["xy"] = [numeric(v, 0, 1) for v in pt]
        result.append(mark)
    out = {"view":view, "observation_type":method, "coordinate_frame":"图像左上为原点；x向右、y向下，比例0至1",
           "annotations":result, "region_counts":dict(Counter(m["region"] for m in result))}
    if method == "cn.body" and "pose" in data: out["pose"] = options(data["pose"],("walking","standing","sitting","lying","other","unrecorded"))
    for key in ("figure_id","diagram_id"):
        if key in data:out[key] = word(data[key])
    return out


def voice(data):
    fields(data, ("material", "segments"))
    segments = []
    end = 0
    for m in rows(data["segments"]):
        fields(m, ("start_ms", "end_ms", "label"))
        start, stop = (numeric(m[k], integer=True) for k in ("start_ms","end_ms"))
        if start < end or stop <= start: raise ValueError("标注时段须递增且不重叠")
        end = stop
        segments.append({"start_ms":start, "end_ms":end, "duration_ms":stop-start,
                         "label":options(m["label"], ("sound", "pause", "rising", "falling", "level", "unclassified"))})
    return {"material":word(data["material"]), "segments":segments, "annotated_duration_ms":sum(m["duration_ms"] for m in segments),
            "pause_ms":sum(m["duration_ms"] for m in segments if m["label"]=="pause")}


RUNNERS = {"cn.rice":rice,"cn.medicine_lot":medicine,"cn.birdlot":bird,"eu.tea":cup,"eu.pendulum":pendulum,
           "eu.scry":crystal,"cn.object":artifact,"cn.voice":voice}


def build(method, inputs):
    if method not in METHODS: raise ValueError("未登记方法")
    fields(inputs, ("provenance","observation"))
    src = provenance(inputs["provenance"])
    run = RUNNERS.get(method)
    result = run(inputs["observation"]) if run else drawing(method,inputs["observation"])
    if method == "eu.pendulum" and not result["trials"] and src["kind"] != "museum_catalogue":
        raise ValueError("只有器物目录允许无实测动作")
    raw = json.dumps(inputs, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":")).encode()
    return {"method":method,"scope":METHODS[method]["scope"],"provenance":src,"canonical_input_sha256":hashlib.sha256(raw).hexdigest(),
            "observation":result,"rules_sources":METHODS[method]["sources"]}


def lookup(method, section, value=None):
    if method not in METHODS: raise ValueError("未登记方法")
    if section == "sources":return {k:SOURCES[k] for k in METHODS[method]["sources"]}
    if section == "method":return METHODS[method]
    if method == "cn.medicine_lot":
        if section == "plate" and value in PLATES["plates"]:return {"plate_id":value,"lot_numbers":PLATES["plates"][value]}
        if section == "number" and str(value).isdecimal():
            return {"lot_number":int(value),"plate_ids":[p for p,ns in PLATES["plates"].items() if int(value) in ns]}
    if section == "references":
        return [r for r in read_json("reference_records.json") if r["method"] == method and (value is None or r["id"] == value)]
    raise ValueError("查询类型或版号无效")


def query_record(method, inputs, field, filter_field=None, filter_value=None):
    result = build(method,inputs)["observation"]
    if field not in result:
        if field == "net_orientation_y_down" and method == "eu.pendulum":
            return [trial[field] for trial in result["trials"] if field in trial]
        if field in ("book_compass_bearing_deg","book_relative_time") and method == "eu.tea":
            return [m[field] for m in result["marks"] if field in m]
        raise ValueError("当前材料没有所查询字段")
    section = result[field]
    if filter_field is None: return section
    if not isinstance(section,list) or any(not isinstance(r,dict) for r in section):
        raise ValueError("只有逐项记录可以按字段筛选")
    return [r for r in section if r.get(filter_field) == filter_value]
