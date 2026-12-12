"""Fixed classical Western aids and a time-and-location matched Indian question chart."""
from bisect import bisect_right
from datetime import datetime, timezone
import math
from method_support import indic_charts

PLANETS = ("Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn")
BODIES = dict(zip("日月水金火木土", PLANETS, strict=True))
# From Aries to Pisces. Upper bounds are excluded. See README for Taurus.
TERMS = (
    ("木金水火土", (6,14,21,26,30)),
    ("金水木土火", (8,15,22,26,30)),
    ("水木金土火", (7,14,21,25,30)),
    ("火木水金土", (6,13,20,27,30)),
    ("土水金木火", (6,13,19,25,30)),
    ("水金木土火", (7,13,18,24,30)),
    ("土金木水火", (6,11,19,24,30)),
    ("火木金水土", (6,14,21,27,30)),
    ("木金水土火", (8,14,19,25,30)),
    ("金水木火土", (6,12,19,25,30)),
    ("土水金木火", (6,12,20,25,30)),
    ("金木水火土", (8,14,20,26,30)),
)
TRIPLICITY = ("日木","金月","土水","火火")
FACES = "火日金水月土木"


def degree_info(longitude):
    if not 0 <= longitude < 360 or not math.isfinite(longitude):
        raise ValueError("Invalid ecliptic degree")
    sign = int(longitude // 30)
    degree = longitude - 30 * sign
    rulers, ends = TERMS[sign]
    index = bisect_right(ends, degree)
    day, night = TRIPLICITY[sign % 4]
    return dict(昼三分主=BODIES[day], 夜三分主=BODIES[night],
                界主=BODIES[rulers[index]], 界度区间=[ends[index-1] if index else 0,ends[index]],
                面主=BODIES[FACES[int(longitude // 10) % 7]],
                面度区间=[int(degree//10)*10, int(degree//10)*10+10],
                映点=round((180-longitude)%360,7)%360,
                对映点=round((-longitude)%360,7)%360)


def western(packet):
    native = packet["reference"]
    planets = native["planets"]
    if set(planets) != set(PLANETS):
        raise ValueError("Missing classical planet")
    details = {}
    for name in PLANETS:
        placement = planets[name]
        entry = degree_info(placement["longitude_deg"])
        route = [name]
        while True:
            ruler = planets[route[-1]]["domicile_ruler"]
            if ruler in route:
                break
            route.append(ruler)
        entry["定位星链"] = route + [ruler]
        entry["自有尊贵"] = [label for label,owner in (
            ("入庙",placement["domicile_ruler"]), ("擢升",placement.get("exaltation_ruler")),
            ("昼三分",entry["昼三分主"]), ("夜三分",entry["夜三分主"]),
            ("界",entry["界主"]), ("面",entry["面主"])) if name==owner]
        details[name] = entry
    tables = {}
    for system, cusps in native["house_systems"].items():
        if [x["house"] for x in cusps] != list(range(1,13)):
            raise ValueError("Expected houses in order")
        tables[system] = [{"宫":x["house"], "宫主":x["domicile_ruler"],
                           "宫主所落原宫":planets[x["domicile_ruler"]]["by_house_system"][system]["house"],
                           "宫头界主":degree_info(x["longitude_deg"])["界主"],
                           "宫头面主":degree_info(x["longitude_deg"])["面主"]} for x in cusps]
    rotated = {str(base):[(base+offset-1)%12+1 for offset in range(12)] for base in range(1,13)}
    return dict(说明="按 Lilly 1647 年表。金牛土星界上限订为26度。界、面按星座内左闭右开度数。"
                     "昼、夜两列按适用时段选一。映点和对映点用全黄经度，定位星链在首次重复时停止。",
                七曜细目=details, 宫头及宫主=tables, 转宫表=rotated,
                转宫读法="键为起算的原宫号，每行从左至右为转宫第一至第十二宫对应的原宫号。")


def site(chart):
    if "起盘依据" in chart:
        b = chart["起盘依据"]
    elif "basis" in chart:
        b = chart["basis"]
        if b["mode"] == "recorded_degrees":
            return None
    else:
        c = chart["取盘"]
        if c.get("纬度") is None or c.get("经度") is None:
            return None
        b = dict(local_datetime=c["当地问事时间"], utc=c["世界时"], latitude=c["纬度"],
                 longitude=c["经度"], time_role="question")
    if b["time_role"] != "question":
        raise ValueError("Wrong time basis")
    precise = bool(b.get("local_datetime"))
    timestamp = b["local_datetime"] if precise else b["utc"]
    dt = datetime.fromisoformat(timestamp)
    if dt.tzinfo is None or dt.astimezone(timezone.utc) != datetime.fromisoformat(b["utc"]):
        raise ValueError("Invalid question timestamp")
    return (dict(datetime=timestamp, latitude=b["latitude"], longitude=b["longitude"],
                 time_role="question", mode="computed_from_time_place"),precise)


def indian(packet):
    source = site(packet["chart"])
    if not source:
        return None
    inputs, civil = source
    chart = indic_charts.build("jyotish_prashna", inputs)["chart"]
    if not civil:
        # A UT instant suffices for positions. Do not infer a local weekday.
        chart["basis"]["instant_utc"] = chart["basis"].pop("local_datetime")
        chart["panchanga"]["vara"] = None
        chart["panchanga"]["sunrise_local"] = None
    ref = dict(依据="同一制盘时刻及地点，按 Lahiri 恒星黄道、平均交点、整宫制重排。"
                   "保留原始坐标的精度，城市代表点不细化。D1、九分盘及宫主分列。",
               时间="原卷提供当地时刻和数字偏移。" if civil else "按原盘 UTC 计算，不推定地点民用偏移。星期、日出留空。")
    return {"chart":chart,"reference":ref}
