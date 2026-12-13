"""六爻、易占、梅花、小成图与易林索引，复用公开的易学规则。"""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from . import najia

_rules_path = Path(__file__).resolve().parents[1] / "rules" / "yi_rules.py"
_rules_spec = spec_from_file_location("arena_public_yi_rules", _rules_path)
yi_rules = module_from_spec(_rules_spec)
_rules_spec.loader.exec_module(yi_rules)


def build(method, data):
    if method == "liuyao":
        if not set(data) <= {"base", "changed", "month", "day", "year", "hour"} or not data.get("base"):
            raise ValueError("六爻至少须有本卦，月、日等项按原始资料提供")
        return najia.plate(
            data["base"],
            data.get("changed"),
            data.get("month"),
            data.get("day"),
            year=data.get("year"),
            hour=data.get("hour"),
        )
    if method == "meihua" and set(data) in (
        {"year_branch", "lunar_month", "lunar_day", "hour_branch"},
        {"year_branch", "lunar_month", "lunar_day", "hour_branch", "leap"},
    ):
        return yi_rules.lunar_time(**data)["meihua_time"]
    if set(data) == {"civil_time"} and method == "meihua":
        return yi_rules.civil_time(data["civil_time"])["meihua_time"]
    if set(data) == {"line_values"}:
        pair = yi_rules.from_line_values(data["line_values"])
    elif set(data) == {"base", "moving_positions"}:
        pair = yi_rules.from_positions(data["base"], data["moving_positions"])
    elif set(data) == {"base", "changed"}:
        pair = (data["base"], data["changed"])
    else:
        raise ValueError("须给六个爻值、本卦与明示动位，或本变两卦")
    result = yi_rules.rebuild(*pair)
    if method == "meihua":
        if result["meihua_single"] is None:
            raise ValueError("此体用法限原记录有且仅有一个动爻")
        return result["meihua_single"]
    if method == "jiaoshi_yilin":
        return {"yilin_pair": result["yilin_pair"], "yilin_location": result["yilin_location"]}
    if method == "xiaochengtu":
        return result["xiaochengtu"]
    return {
        key: result[key]
        for key in (
            "base",
            "changed",
            "nuclear",
            "complement",
            "reversed",
            "line_values",
            "moving_positions",
        )
    }
