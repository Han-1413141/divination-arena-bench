"""Verify the release whitelist or emit one blinded Tarot question."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FILES = {"cases.json", "exam.py", "README.md"}


def read(name):
    return json.loads((ROOT / name).read_bytes())


def verify():
    recorded = read("PUBLIC_FILES.json")
    assert set(recorded) == FILES
    for name, digest in recorded.items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name
    cases = read("cases.json")["cases"]
    assert len(cases) == len({case["id"] for case in cases}) == 5
    for case in cases:
        source = case["order_variants"]["source"]
        alternate = case["order_variants"]["permuted"]
        assert [card["card_id"] for card in case["cards"]] == source
        assert set(source) == set(alternate) and len(source) == len(alternate)
        assert source != alternate
        for position, card in enumerate(case["cards"]):
            assert card["orientation"] == "未注明"
            if card["role"] == "补牌":
                assert alternate[position] == card["card_id"]
    print("5 cases; 10 frozen case/order combinations; whitelist verified")


def render(case_id, variant, assisted):
    case = next(case for case in read("cases.json")["cases"] if case["id"] == case_id)
    definitions = {card["card_id"]: card for card in case["cards"]}
    cards = []
    for card_id in case["order_variants"][variant]:
        card = definitions[card_id]
        fields = ("name_zh", "source_lexeme", "orientation", "role")
        row = {key: card[key] for key in fields}
        if assisted:
            row["traditional_keywords"] = card["traditional_keywords"]
        cards.append(row)
    return {
        "id": case_id,
        "question_zh": case["question_zh"],
        "deck": case["deck"],
        "cards": cards,
        "reply_instructions_zh": "给出一个主要判断。题目有多个子问时，逐一回答。可补充简短的牌义依据。",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--case", choices=[row["id"] for row in read("cases.json")["cases"]])
    parser.add_argument("--order", choices=("source", "permuted"), default="source")
    parser.add_argument("--assisted", action="store_true")
    options = parser.parse_args()
    if options.verify:
        verify()
    elif options.case:
        print(json.dumps(render(options.case, options.order, options.assisted), ensure_ascii=False, indent=2))
    else:
        parser.error("supply --verify or --case")
