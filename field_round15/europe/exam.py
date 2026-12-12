"""Issue or grade one Italian card reading from the fifteenth field edition."""

import argparse
from hashlib import sha256
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
PLAN = HERE / "manifest.json"
CASES = HERE / "cases.jsonl"
SEED = "field-v0.15.0-sibilla-1"


def digest(raw):
    return sha256(raw).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def papers():
    source = [json.loads(s) for s in CASES.read_text(encoding="utf-8-sig").splitlines()]
    sources = read(HERE / "source_index.json")
    meanings = read(HERE / "card_meanings.json")
    identifiers = {row["case_id"] for row in source}
    if len(source) != len(identifiers) or identifiers != {row["case_id"] for row in sources}:
        raise ValueError("Missing or repeated source")
    if len(sources) != len({row["topic"] for row in sources}) or len(sources) != 5:
        raise ValueError("Repeated or missing forum topic")
    for row in sources:
        if not row["human_posts"] or not all(
                row["prompt_post"] < post < row["feedback_post"] for post in row["human_posts"]):
            raise ValueError("Historical reader timing is unavailable")
    result = {}
    counts = {2: 0, 3: 0}
    for row in sorted(source, key=lambda item: digest((SEED + item["case_id"]).encode())):
        case = row["case_id"]
        options = row["options"]
        n = len(options)
        if len(set(options)) != n or n not in counts:
            raise ValueError("Invalid choice set")
        chart = {k: row[k] for k in ("cut_cards", "cards") if k in row}
        cards = set(row["cards"] + row.get("cut_cards", []))
        reference = {name: meanings["cards"][name] for name in sorted(cards)}
        packet = {"case_id": case, "method": "vera_sibilla", "question": row["question_zh"],
                  "chart": chart, "reference": reference, "reading_order": meanings["usage_zh"]}
        result[case] = {}
        for offset, order in enumerate(("baseline", "reordered")):
            rotation = (counts[n] + offset) % n
            texts = options[rotation:] + options[:rotation]
            result[case][order] = {**packet, "options": dict(zip("ABC"[:n], texts, strict=True))}
        counts[n] += 1
        if b"://" in encoded(result[case]):
            raise ValueError("External URL in issued materials")
    return result


def freeze(data):
    return {"edition": SEED, "source_sha256": digest(CASES.read_bytes()),
            "opening_sha256": read(HERE / "commitment.json")["opening_sha256"],
            "rows": {case: {order: digest(encoded(paper)) for order, paper in forms.items()}
                     for case, forms in data.items()}}


def score(case, paper, answer, opening_path, key_path):
    opening_bytes = opening_path.read_bytes()
    if digest(opening_bytes) != read(PLAN)["opening_sha256"]:
        raise ValueError("Unrecognized external opening")
    opening = json.loads(opening_bytes)
    raw = key_path.read_bytes()
    if opening["score_sha256"] != digest(raw) or opening["input_sha256"] != digest(CASES.read_bytes()):
        raise ValueError("Source or external key differs")
    expected = json.loads(raw)["cases"][case]["answer"]
    choices = paper["options"]
    if expected not in choices.values():
        raise ValueError("External judgment is outside this choice set")
    selected = choices.get(answer, answer)
    if selected in ("", "弃答"):
        status = "abstained"
    elif selected not in choices.values():
        status = "invalid"
    else:
        status = "correct" if selected == expected else "incorrect"
    return {"case_id": case, "status": status}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("freeze", "verify", "list"):
        commands.add_parser(action)
    for action in ("paper", "lookup", "score"):
        sub = commands.add_parser(action)
        sub.add_argument("--case", required=True)
        sub.add_argument("--order", choices=("baseline", "reordered"), default="baseline")
        if action == "score":
            sub.add_argument("--opening", type=Path, required=True)
            sub.add_argument("--key", type=Path, required=True)
            sub.add_argument("--answer", required=True)
    args = parser.parse_args()
    data = papers()
    plan = freeze(data)
    if args.action == "freeze":
        with PLAN.open("xb") as file:
            file.write(encoded(plan))
    if read(PLAN) != plan:
        raise ValueError("Frozen card materials changed")
    if args.action in ("freeze", "verify"):
        result = {"events": len(data), "alternate_checks": len(data)}
    elif args.action == "list":
        result = plan
    else:
        if args.case not in data:
            parser.error("Unknown case")
        result = data[args.case][args.order]
        if args.action == "lookup":
            result = {k: result[k] for k in ("case_id", "method", "chart", "reference", "reading_order")}
        elif args.action == "score":
            result = score(args.case, result, args.answer.strip(), args.opening, args.key)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
