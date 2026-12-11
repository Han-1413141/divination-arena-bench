"""俄语练习原牌。保留具体牌组、牌位及未报朝向；只有可确认的牌制才附版本释义。"""
from __future__ import annotations

from . import card_entry, explain_chart, resolve_method

EDITIONS = {
    "russian-v16-physical-targets", "russian-v16-missing-object-image", "russian-v15-image-identification",
}


def _named_tarot(draw, deck):
    result = []
    for item in draw:
        entry = card_entry("tarot", item["card"], item.get("orientation_as_reported"), deck)
        # 各版同名牌的画面、构图和罗马编号均可能不同。
        card = {k: entry[k] for k in ("source_card", "orientation", "name_zh", "name_en") if k in entry}
        card["position_as_recorded"] = item.get("position")
        result.append(card)
    return {"deck_as_recorded": deck, "scope": "按原答牌名、原位与朝向。该具体印本的图面和解读未核定。", "cards": result}


def _groups(tradition, chart):
    deck = chart["deck"]
    draw = chart["cards_in_source_order"]
    if tradition != "tarot":
        return explain_chart(tradition, chart)
    if "Tarot Illuminati" in deck and "韦特" in deck:
        waite, illuminati = [], []
        for item in draw:
            position = item["position"]
            if position.startswith("韦特牌组"):
                waite.append(item)
            elif position.startswith("光明启示塔罗"):
                illuminati.append(item)
            else:
                raise ValueError("原牌未注明属于哪副牌")
        if not waite or not illuminati:
            raise ValueError("此盘记录两副牌，各自应有原始抽牌")
        first = explain_chart("tarot", {"deck": "莱德–韦特塔罗", "cards_in_source_order": waite})
        return [*first, _named_tarot(illuminati, "Tarot Illuminati")]
    return [_named_tarot(draw, deck)]


def explain_unit(unit):
    tradition = resolve_method(unit["method"])
    rows = {}
    for question in unit["form"]["questions"]:
        qid = question["id"]
        chart = unit["chart"]["by_question"][qid]
        rows[qid] = _groups(tradition, chart)
    return {
        "version": "forum-recorded-cards-1.6",
        "method": tradition,
        "position_guide": "按原记录的牌位和先后次序。未注明的朝向保持未知。两问各用自己的一组牌。",
        "by_question": rows,
    }
