"""Position-wise card explanations independent of the hidden item and the outcome."""
import reference_cards


def notes(chart, method):
    readings = []
    for position, *sequence in chart["positions"]:
        cards = []
        for card in sequence:
            entry = reference_cards.card_entry(method,card,deck=chart["deck"])
            if not entry.get("core_meaning") or not entry.get("extended_meaning"):
                raise ValueError("Incomplete card reference for " + card)
            cards.append(entry)
        readings.append(dict(position=position, cards=cards))
    return dict(positions=readings,
                scope="以下牌义按通行牌名提供。未注明正逆位，不推定朝向。主题牌组专属图像和神话解释未另作推断。",
                use="按候选位置查看该位置的整组牌，牌序依原记录。位置编号固定，答案以选项文字为准。")
