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
            if row["name"] == "Wyrd":
                item = {
                    "name_as_recorded": row["name"],
                    "orientation_as_recorded": row["orientation"],
                    "note_zh": "原帖另列 Wyrd。此名不在古弗萨克二十四符内。原帖没有记载符形或单独释义。",
                }
            else:
                item = runes("runes", {"draws": [recorded]})["draws"][0]
            if "role" in row:
                item["role"] = row["role"]
            item.update(
                position=row["position"],
                source_spelling=row.get("source_spelling"),
                source_orientation=row.get("orientation_as_recorded", row.get("orientation_in_source")),
            )
            if row.get("option") is not None:
                item["option"] = row["option"]
            guide.append(item)
        reference[key] = {"layout": spread["layout"], "draws": guide}
    return {"rune_reference_by_question": reference}
