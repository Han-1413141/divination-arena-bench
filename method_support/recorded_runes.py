"""为顺序投符提供逐符资料；只有记录明示时才附上候选项关系。"""
from .world_charts import runes


def explain_unit(unit):
    reference = {}
    for question in unit["form"]["questions"]:
        key = question["id"]
        spread = unit["chart"][key]
        guide = []
        for row in spread["draws"]:
            recorded = {"name": row["name"], "orientation": row["orientation"]}
            item = runes("runes", {"draws": [recorded]})["draws"][0]
            item.update(
                position=row["position"],
                source_spelling=row.get("source_spelling"),
                source_orientation=row.get("orientation_as_recorded"),
            )
            if row.get("option") is not None:
                item["option"] = row["option"]
            guide.append(item)
        reference[key] = {"layout": spread["layout"], "draws": guide}
    return {"rune_reference_by_question": reference}
