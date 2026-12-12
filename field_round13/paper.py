"""Issue a frozen single-case paper from modern field thirteen."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "study_resources/horary_field_support"))
sys.path.insert(0, str(ROOT))
from structural import numbered_kp, western

SEED = "field-v0.13.0-option-order-1"
PLAN = HERE / "forms_manifest.json"
DECK_METHODS = {"小雷诺曼": "petit_lenormand", "Vera Sibilla": "vera_sibilla"}
RARE_METHODS = {"时家奇门": "qimen", "梅花易数": "meihua", "金口诀": "jinkoujue"}
SYMBOL_METHODS = {"elder_futhark": "runes", "omikuji": "lot_oracle", "symbolon": "symbolon"}


def read(path):
    return json.loads((HERE / path).read_bytes())


def canonical(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


def card_names(value):
    if isinstance(value, str):
        return {value}
    if isinstance(value, dict):
        named = value.get("card", value.get("name"))
        return card_names(named) if named is not None else set()
    if isinstance(value, list):
        return set().union(*(card_names(card) for card in value))
    return set()


class Papers:
    def __init__(self):
        self.index = {}
        self.chart_cache = {}
        self.chart_checks = {}
        for case, row in read("astro/manifest.json")["questions"].items():
            self.index[case] = ("astro", row["method"], row)
        for case, row in read("europe/papers.json").items():
            self.index[case] = ("europe", DECK_METHODS[row["deck"]], row)
        for row in read("rare/exam.json"):
            self.index[row["id"]] = ("rare", RARE_METHODS[row["术式"]], row)
        contest = read("contests/original.json")
        self.index[contest["id"]] = ("contests", "daliuren", contest)
        if (HERE / "minority/public/research/source_index.json").is_file():
            for row in read("minority/public/research/source_index.json")["rows"]:
                if row["era"] == "modern":
                    self.index[row["id"]] = ("minority", SYMBOL_METHODS.get(row["method"], row["method"]), row)
        self.rare_swapped = {row["id"]: row for row in read("rare/exam_swapped.json")}
        self.reference_cards = read("europe/card_reference.json")

    def render(self, case, physical):
        group, method, original = self.index[case]
        context = None
        reference = None
        if group == "astro":
            if case not in self.chart_cache:
                raw = (HERE / "astro/papers" / f"{case}.json").read_bytes()
                if sha256(raw).hexdigest() != original["sha256"]:
                    raise ValueError(f"Original horary fingerprint differs: {case}")
                data = json.loads(raw)
                calculate = western if method == "western_horary" else numbered_kp
                aid, check = calculate(data["chart"])
                self.chart_cache[case] = (data, aid)
                self.chart_checks[case] = check
            data, reference = self.chart_cache[case]
            form = data["form"]
            question, context = form["stem"], form.get("context")
            chart = data["chart"]
            options = form["options"] if physical == "A" else form["options"][::-1]
        elif group == "europe":
            question = original["question_zh"]
            cards = original["cards_left_to_right"]
            chart = {"cards_left_to_right": cards, "orientation": original["orientation"]}
            options = original["forms"][physical]
            names = card_names(cards)
            reference = {name: meanings for name, meanings in self.reference_cards.items() if name in names}
        elif group == "rare":
            data = original if physical == "A" else self.rare_swapped[case]
            question, options = data["prompt"], data["options"]
            chart = {"原起盘输入": data["input"], "原载盘": data["原载盘"], "可独立复算字段": data["可独立复算字段"]}
        elif group == "contests":
            data = original if physical == "A" else read("contests/shuffled.json")
            question, options, chart = data["question"], data["options"], data["chart"]
        else:
            data = read(f"minority/public/forms/{physical}/{case}.json")
            question, options = data["question"], data["options"]
            chart, context = data["chart"], data.get("context")
        ordered = [options[key] for key in sorted(options)] if isinstance(options, dict) else options
        if len(ordered) < 2 or any(not isinstance(option, str) for option in ordered) or len(set(ordered)) != len(ordered):
            raise ValueError(f"Invalid choices in {case}")
        output = {
            "case_id": case, "method": method, "question": question, "chart": chart,
            "options": dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", ordered)),
        }
        if context:
            output["context"] = context
        if reference:
            output["reference"] = reference
        return output


def make_plan(papers):
    by_method = defaultdict(list)
    for case, (_, method, _) in papers.index.items():
        by_method[method].append(case)
    rows = {}
    for method, cases in sorted(by_method.items()):
        stable = sorted(cases, key=lambda case: sha256(f"{SEED}:{case}".encode()).digest())
        for i, case in enumerate(stable):
            order = ("A", "B") if i % 2 == 0 else ("B", "A")
            primary, rotated = [papers.render(case, form) for form in order]
            before, after = primary.pop("options"), rotated.pop("options")
            if primary != rotated or before == after or set(before.values()) != set(after.values()):
                raise ValueError(f"Option rotation altered the original content in {case}")
            rows[case] = {
                "era": "modern",
                "method": method, "group": papers.index[case][0],
                "baseline": {"physical_form": order[0], "sha256": sha256(canonical({**primary, "options": before})).hexdigest()},
                "reordered": {"physical_form": order[1], "sha256": sha256(canonical({**rotated, "options": after})).hexdigest()},
            }
    return {
        "edition": "field-v0.13.0", "order_seed": SEED,
        "counts_by_era": dict(Counter(row["era"] for row in rows.values())),
        "rows": dict(sorted(rows.items())),
        "horary_checks": papers.chart_checks,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("freeze", "verify", "list"):
        sub.add_parser(name)
    for name in ("paper", "lookup"):
        q = sub.add_parser(name)
        q.add_argument("--case", required=True)
        q.add_argument("--form", choices=("baseline", "reordered"), default="baseline")
    args = parser.parse_args()
    papers = Papers()
    if args.command in ("freeze", "verify"):
        frozen = make_plan(papers)
        if args.command == "freeze":
            with PLAN.open("x", encoding="utf-8", newline="\n") as f:
                json.dump(frozen, f, ensure_ascii=False, indent=2, sort_keys=True)
                f.write("\n")
        if read(PLAN.name) != frozen:
            parser.error("本地单案材料与冻结版不符")
        output = {"edition": frozen["edition"], "cases": frozen["counts_by_era"], "alternate_checks": len(frozen["rows"])}
    else:
        frozen = read(PLAN.name)
        if args.command == "list":
            output = frozen
        else:
            row = frozen["rows"].get(args.case)
            if row is None:
                parser.error("未知案号")
            spec = row[args.form]
            output = papers.render(args.case, spec["physical_form"])
            if sha256(canonical(output)).hexdigest() != spec["sha256"]:
                parser.error("题面或盘面与冻结版不符")
            if args.command == "lookup":
                output = {k: v for k, v in output.items() if k in ("case_id", "method", "chart", "reference")}
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
