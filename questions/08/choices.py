"""Issue and grade one modern card or temple-lot paper without external services."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from field_round7.taiwan_time.paper import emit, require, sha

ORDERS = ("original", "alternate", "reverse_chart")
CARD_FORMS = dict(zip(ORDERS, ("A", "B", "C")))
LOT_PROSPECTIVE = {"F08-OR-001", "F08-OR-002"}


def read(path):
    return json.loads(path.read_bytes())


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


class ChoiceGroup:
    def __init__(self, group):
        self.group = group
        self.root = HERE / group
        if group == "cards":
            self.root = self.root / "public"
            self.commitment = read(self.root / "commitment.json")
            raw = (self.root / "manifest.json").read_bytes()
            require(sha(raw) == self.commitment["manifest_sha256"], "Cards manifest changed")
            manifest = json.loads(raw)
            self.rows = {row["case_id"]: row for row in manifest["case_rows"]}
            require(len(self.rows) == manifest["case_count"] == 7, "Cards inventory changed")
        else:
            self.commitment = read(self.root / "commitment.json")
            self.forms = {}
            for order, file, key in (("original", "exam.json", "exam_sha256"),
                                     ("alternate", "exam_swapped.json", "exam_swapped_sha256")):
                raw = (self.root / file).read_bytes()
                require(sha(raw) == self.commitment[key], "Oracle paper changed")
                rows = json.loads(raw)
                self.forms[order] = {row["id"]: row for row in rows}
                require(len(rows) == len(self.forms[order]) == 6, "Oracle inventory changed")
            require(self.forms["original"].keys() == self.forms["alternate"].keys(), "Oracle order differs by case ID")
            self.rows = self.forms["original"]

    def paper(self, case, order):
        require(case in self.rows, "Unknown case")
        if self.group == "cards":
            reference = self.rows[case]["forms"][CARD_FORMS[order]]
            path = (self.root / reference["path"]).resolve()
            require(path.is_relative_to(self.root / "forms"), "Paper path escapes the release")
            raw = path.read_bytes()
            require(sha(raw) == reference["sha256"], "Card paper changed")
            packet = json.loads(raw)
            require(packet["case_id"] == case and packet["method"] == self.rows[case]["method"], "Card paper has wrong case")
            return packet
        require(order != "reverse_chart", "Reversing the chart is a card-only control")
        row = self.forms[order][case]
        return {"case_id": case, "method": "oracle_lots", "chart": row["plate"],
                "question": {"id": case, "prompt": row["question"], "options": [row["options"][x] for x in ("A", "B")]}}

    def answers(self, opening):
        document = read(opening)
        if self.group == "cards":
            require(sha(canonical(document)) == self.commitment["holder_opening_sha256"] and
                    document["manifest_sha256"] == self.commitment["manifest_sha256"], "Card opening changed")
            answers = {case: row["gold"] for case, row in document["rows"].items()}
        else:
            answers = document["outcomes"]
            salt = bytes.fromhex(document["salt"])
            require(len(salt) == 32 and sha(salt + canonical(answers)) == self.commitment["digest"], "Oracle opening changed")
        require(answers.keys() == self.rows.keys(), "Opening case inventory changed")
        return answers

    def verify(self):
        methods = Counter()
        changed_charts = 0
        for case in self.rows:
            base, alternate = (self.paper(case, mode) for mode in ORDERS[:2])
            opts = base["question"].pop("options")
            switched = alternate["question"].pop("options")
            require(len(set(opts)) == len(opts) and opts != switched and set(opts) == set(switched),
                    "Alternate must only permute choices")
            require(base == alternate, "A non-choice field differs after rotation")
            if self.group == "cards":
                reversed_chart = self.paper(case, "reverse_chart")
                before = [p["source_name"] for p in base["chart"]]
                after = [p["source_name"] for p in reversed_chart["chart"]]
                require(reversed_chart["question"]["options"] == opts and after == before[::-1], "Card control differs")
                changed_charts += before != after
            methods[base["method"]] += 1
        return {"cases": len(self.rows), "methods": dict(methods), "choice_order_checks": len(self.rows),
                "effective_reverse_chart_controls": changed_charts}

    def score(self, opening, responses, order):
        expected = self.answers(opening)
        require(isinstance(responses, dict) and responses.keys() <= self.rows.keys(), "Unknown cases in submissions")
        by_layer = defaultdict(Counter)
        for case in self.rows:
            packet = self.paper(case, order)
            options = packet["question"]["options"]
            require(expected[case] in options, "Committed answer is not a printed choice")
            if case not in responses:
                status = "not_received"
            else:
                chosen = responses[case]
                if isinstance(chosen, str):
                    chosen = chosen.strip()
                    if chosen not in options and len(chosen) == 1 and "A" <= chosen <= "Z":
                        position = ord(chosen) - ord("A")
                        chosen = options[position] if position < len(options) else "不在题面的选项"
                if chosen in (None, "", "弃答"):
                    status = "abstained"
                elif chosen in options:
                    status = "correct" if chosen == expected[case] else "incorrect"
                else:
                    status = "invalid"
            if self.group == "cards":
                layer = self.rows[case]["evidence_tier"]
            else:
                layer = "posted_then_updated" if case in LOT_PROSPECTIVE else "retrospective"
            chart_condition = "source_chart"
            if order == "reverse_chart":
                original = self.paper(case, "original")["chart"]
                base_names = [card["source_name"] for card in original]
                reversed_names = [card["source_name"] for card in packet["chart"]]
                chart_condition = "unchanged_by_reversal" if base_names == reversed_names else "reverse_chart"
            by_layer[(packet["method"], layer, chart_condition)][status] += 1
        return [{"method": method, "evidence_layer": layer, "chart_condition": condition, "states": dict(states),
                 "accuracy": states["correct"] / sum(states.values()) if not states["not_received"] else None}
                for (method, layer, condition), states in sorted(by_layer.items())]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("verify", "list", "paper", "lookup", "score"))
    parser.add_argument("--group", choices=("cards", "oracles"), required=True)
    parser.add_argument("--case")
    parser.add_argument("--order", choices=ORDERS, default="original")
    parser.add_argument("--opening", type=Path)
    parser.add_argument("--submissions", type=Path)
    args = parser.parse_args()
    data = ChoiceGroup(args.group)
    if args.action == "verify":
        result = data.verify()
    elif args.action == "list":
        result = sorted(data.rows)
    elif args.action == "score":
        require(args.opening is not None and args.submissions is not None, "Score needs an external opening and a response map")
        result = data.score(args.opening, read(args.submissions), args.order)
    else:
        require(args.case is not None, "Choose a case")
        packet = data.paper(args.case, args.order)
        result = packet["chart"] if args.action == "lookup" else packet
    emit(result)


if __name__ == "__main__":
    main()
