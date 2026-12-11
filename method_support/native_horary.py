"""按字段读取冻结的西洋卜问星盘。宫制、时间和容许度均沿用本案数据。"""
from __future__ import annotations

if __package__:
    from .world_charts import ASPECTS, ROLES
else:  # python method_support/world_charts.py query ...
    from world_charts import ASPECTS, ROLES


TOPICS = {
    "calendar": "起问的当地时间、UTC、时区与城市定位精度。",
    "positions": "原盘列出的星体与交点，可按中文名称或 Sun、Moon 等英文名称查询。",
    "angles": "上升、下降、天顶、天底，可用 asc、dsc、mc、ic 查询。",
    "house_cusps": "十二宫宫头。输入宫号可同时查两种宫制，指定宫制和宫号可用 Regiomontanus:7。",
    "houses": "每宫的宫头、传统守护星及按黄经落入此宫的星体和交点。支持与 house_cusps 相同的选择方式。",
    "aspect_pairs": "绝对偏差不超过 8 度的主要相位。列出角度、实际偏差和即时趋向。可按单星或两星查询，例如 Sun,Moon。",
    "fortune": "昼式与夜式福点、太阳真高度和地平线上下状态。",
}
BODY_NAMES = dict(zip(
    "Sun Moon Mercury Venus Mars Jupiter Saturn Uranus Neptune Pluto TrueNode MeanNode".split(),
    "太阳 月亮 水星 金星 火星 木星 土星 天王星 海王星 冥王星 真北交点 平均北交点".split(),
))
ANGLE_NAMES = {"asc": "上升", "dsc": "下降", "mc": "天顶", "ic": "天底"}


def chart_of(unit):
    chart = unit["chart"]
    if (unit.get("method") != "western_horary"
            or chart.get("起盘依据", {}).get("time_role") != ROLES["western_horary"]):
        raise ValueError("需要本案问事时刻的西洋卜问星盘")
    return chart


def select_dict(rows, key, aliases=None):
    if key is None:
        return rows
    key = str(key)
    key = (aliases or {}).get(key, key)
    if key not in rows:
        raise ValueError("本分区没有该字段")
    return rows[key]


def houses(chart, selector, with_bodies):
    systems = chart["分宫"]
    requested_system = None
    number = None
    if selector is not None:
        text = str(selector)
        if ":" in text:
            requested_system, number = text.split(":", 1)
        elif text in systems:
            requested_system = text
        else:
            number = text
    if requested_system is not None and requested_system not in systems:
        raise ValueError("本盘没有该宫制")
    if number is not None and number not in tuple(map(str, range(1, 13))):
        raise ValueError("宫号须为 1 至 12")
    result = {}
    for name, system in systems.items():
        if requested_system is not None and requested_system != name:
            continue
        cusps = system["宫头"]
        if with_bodies:
            cusps = {n: {"宫头": cusp, "按黄经落入本宫": [
                body for body, position in chart["天体"].items()
                if position["按黄经分宫"][name] == int(n)
            ]} for n, cusp in cusps.items()}
        result[name] = select_dict(cusps, number)
    return select_dict(result, requested_system)


def lookup(unit, section, selector=None):
    chart = chart_of(unit)
    if section == "index":
        if selector is not None:
            raise ValueError("index 不接受附加值")
        topics = TOPICS.copy()
        systems = tuple(chart["分宫"])
        if len(systems) != 2:
            example = "EqualAsc" if "EqualAsc" in systems else systems[0]
            topics["house_cusps"] = (
                "十二宫宫头。可按宫号查看本案所给宫制，或指定宫制与宫号。例如 "
                + example + ":7。本案提供 " + "、".join(systems) + "。"
            )
        return topics
    if section == "calendar":
        basis = dict(chart["起盘依据"])
        basis.update({key: chart[key] for key in ("时间含义", "地点精度", "宫制", "profile")})
        return select_dict(basis, selector)
    if section == "positions":
        return select_dict(chart["天体"], selector, BODY_NAMES)
    if section == "angles":
        return select_dict(chart["四轴"], selector, ANGLE_NAMES)
    if section in ("house_cusps", "houses"):
        return houses(chart, selector, with_bodies=section == "houses")
    if section == "aspect_pairs":
        rows = chart["主要相位_绝对偏差不超过8度"]
        if selector is None:
            return rows
        tokens = [s.strip() for s in str(selector).replace("，", ",").split(",")]
        names = {BODY_NAMES.get(token, token) for token in tokens}
        if (len(names) not in (1, 2) or len(names) != len(tokens)
                or names.difference(chart["天体"])):
            raise ValueError("相位查询须给出一个星体或两个不同星体")
        return [row for row in rows if names.issubset(row["两星"])]
    if section == "fortune":
        fields = {**chart["福点两种公式"], "太阳真高度": chart["太阳真高度"],
                  "太阳在真地平线上": chart["太阳在真地平线上"]}
        return select_dict(fields, selector)
    raise ValueError("本案没有该查询分区")


def explain(unit):
    return {
        "topics": lookup(unit, "index"),
        "起问与重排条件": lookup(unit, "calendar"),
        "分宫与落宫": lookup(unit, "houses"),
        "相位角度名称": {str(angle): name for angle, name in ASPECTS.items()},
        "相位范围": "盘面保留所列两星对中符合容许度的相位。空列表表示盘中未列该组合。",
    }
