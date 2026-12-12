"""Issue a frozen single-case modern paper or its chart-only reference."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent / "study_resources/horary_field_support")]
from structural import western

EDITION = "field-v0.14.0"
PLAN = HERE / "forms_manifest.json"
SEED = EDITION + "-option-order-1"


def read(path):
    return json.loads((HERE / path).read_bytes())


def encoded(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False,
                       separators=(",", ":")) + "\n").encode("utf-8")


def digest(obj):
    return sha256(encoded(obj)).hexdigest()


class Papers:
    def __init__(self):
        self.cases = {}
        forms = read("astro/manifest.json")["questions"]
        sources = read("astro/source_index.json")["cases"]
        if forms.keys() != sources.keys():
            raise ValueError("Astrology sources and questions differ")
        for case, spec in forms.items():
            raw = (HERE / "astro/papers" / f"{case}.json").read_bytes()
            original = json.loads(raw)
            if sha256(raw).hexdigest() != spec["sha256"] or original["case_id"] != case:
                raise ValueError(f"Chart differs from source freeze: {case}")
            if original["method"] != "western_horary":
                raise ValueError(f"Unregistered astrological method: {case}")
            reference, _ = western(original["chart"])
            form = original["form"]
            self.cases[case] = ({"case_id": case, "method": original["method"], "question": form["stem"],
                                 "context": form["context"], "chart": original["chart"],
                                 "reference": reference},
                                {"A": form["options"], "B": form["options"][::-1]})
        deck = read("europe/papers.json")
        if deck.keys() != read("europe/source_index.json").keys():
            raise ValueError("Lenormand sources and questions differ")
        meanings = read("europe/card_reference.json")
        for case, original in deck.items():
            if case in self.cases or original["case_id"] != case or original["deck"] != "小雷诺曼":
                raise ValueError(f"Unregistered or repeated deck case: {case}")
            chart = {name: original[name] for name in ("cards_left_to_right", "card_groups", "orientation")
                     if name in original}
            groups = (chart["card_groups"].values() if "card_groups" in chart
                      else (chart["cards_left_to_right"],))
            cards = {card for group in groups for card in group}
            reference = {card: meanings[card] for card in sorted(cards)}
            self.cases[case] = ({"case_id": case, "method": "petit_lenormand",
                                 "question": original["question_zh"], "chart": chart,
                                 "reference": reference}, original["forms"])

    def render(self, case, order):
        common, forms = self.cases[case]
        options = forms[order]
        if not 2 <= len(options) <= 26 or len(set(options)) != len(options):
            raise ValueError(f"Invalid options: {case}")
        form = {**common, "options": dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", options))}
        if re.search(r"https?://", encoded(form).decode("utf-8")):
            raise ValueError(f"Research links appeared in subject material: {case}")
        return form

    def freeze(self):
        rows = {}
        counts = Counter()
        turn = Counter()
        ranked = sorted(self.cases, key=lambda case: sha256(f"{SEED}:{case}".encode()).digest())
        for case in ranked:
            primary = self.render(case, "A")
            alternate = self.render(case, "B")
            if set(primary.pop("options").values()) != set(alternate.pop("options").values()):
                raise ValueError(f"Option content changes on reorder: {case}")
            if primary != alternate or self.render(case, "A") == self.render(case, "B"):
                raise ValueError(f"Invalid alternate ordering: {case}")
            method = primary["method"]
            physicals = ("A", "B") if turn[method] % 2 == 0 else ("B", "A")
            turn[method] += 1
            counts[method] += 1
            rows[case] = {"method": method, "forms": {
                order: {"physical_form": physical, "sha256": digest(self.render(case, physical))}
                for order, physical in zip(("baseline", "reordered"), physicals, strict=True)
            }}
        return {"edition": EDITION, "era": "modern", "order_seed": SEED,
                "native_methods": dict(counts), "rows": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("freeze", "list", "verify"):
        actions.add_parser(action)
    for action in ("paper", "lookup"):
        args = actions.add_parser(action)
        args.add_argument("--case", required=True)
        args.add_argument("--form", choices=("baseline", "reordered"), default="baseline")
    args = parser.parse_args()
    papers = Papers()
    if args.action == "freeze":
        payload = encoded(papers.freeze())
        with PLAN.open("xb") as file:
            file.write(payload)
    plan = read(PLAN.name)
    if args.action in {"freeze", "verify"}:
        if plan != papers.freeze():
            raise ValueError("Paper changed after freezing")
        output = {"modern_cases": len(plan["rows"]), "alternate_checks": len(plan["rows"]),
                  "methods": plan["native_methods"]}
    elif args.action == "list":
        output = plan
    else:
        spec = plan["rows"][args.case]["forms"][args.form]
        output = papers.render(args.case, spec["physical_form"])
        if digest(output) != spec["sha256"]:
            raise ValueError("Single-case fingerprint differs")
        if args.action == "lookup":
            output = {key: output[key] for key in ("case_id", "method", "chart", "reference")}
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
