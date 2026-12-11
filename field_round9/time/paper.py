"""Issue or score a single Yuanheng case and its frozen chart locally."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from field_round7.taiwan_time.paper import METHODS, ORDERS, Taiwan, emit, require, sha


class Yuanheng(Taiwan):
    def __init__(self):
        registry = (HERE / "new_case_manifest.json").read_bytes()
        self.commitment = json.loads((HERE / "new_case_commitment.json").read_bytes())
        require(sha(registry) == self.commitment["manifest_sha256"], "Source case manifest digest differs")
        entries = json.loads(registry)["cases"]
        self.rows = {row["case_id"]: row for row in entries}
        self.native = {}
        require(len(self.rows) == len(entries) == self.commitment["case_count"] == 4, "Case roster changed")
        require(len({row["participant_group"] for row in entries}) == len(entries), "Original participant groups changed")

    def packet(self, case, method):
        row = self.rows[case]
        locator = row["packets"][method]
        path = (HERE / locator["path"]).resolve()
        require(path.is_relative_to(HERE / "packets"), "Source paper location escapes the release")
        raw = path.read_bytes()
        require(sha(raw) == locator["sha256"], "Source paper digest differs")
        packet = json.loads(raw)
        require(set(packet) == {"case_id", "method", "question", "options", "chart"}, "Unexpected source paper fields")
        require((packet["case_id"], packet["method"], packet["question"], packet["options"]) ==
                (case, method, row["question"], row["options"]), "Source question or options changed")
        return packet

    def verify(self):
        by_method = Counter()
        five_methods = 0
        for case, row in self.rows.items():
            require(set(METHODS[:4]) <= set(row["packets"]) <= set(METHODS), "Unexpected method coverage")
            five_methods += set(row["packets"]) == set(METHODS)
            reference = self.issue(case, "qimen_time")
            for method in self.methods(case):
                original, alternate = (self.issue(case, method, order) for order in ORDERS)
                require(original["reference_calendar"] == reference["reference_calendar"]
                        and original["questions"] == reference["questions"], "Methods receive differing context")
                options = alternate["questions"][0]["options"]
                require(options == original["questions"][0]["options"][::-1] and len(set(options)) == len(options),
                        "Choice order or options differ")
                options.reverse()
                require(original == alternate, "Rotation changed a chart field")
                subject = json.dumps(original, ensure_ascii=False)
                require(not any(scheme + "://" in subject for scheme in ("https", "http", "file", "ftp")),
                        "Link found in subject paper")
                by_method[method] += 1
        require(sum(by_method.values()) == 18 and five_methods == 2, "Unexpected time coverage")
        return {"cases": len(self.rows), "timed_papers": sum(by_method.values()), "five_method_cases": five_methods,
                "by_method": dict(by_method)}

    def score(self, paper, opening, choice):
        key = json.loads(opening.read_bytes())
        require(key["manifest_sha256"] == self.commitment["manifest_sha256"], "Opening binds another edition")
        salt = bytes.fromhex(key["salt_hex"])
        answers = key["answers"]
        raw = json.dumps(answers, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        require(len(salt) == 32 and sha(salt + raw) == self.commitment["salted_key_sha256"]
                and self.rows.keys() == answers.keys(), "Answer opening mismatch")
        case = paper["case_id"]
        options = paper["questions"][0]["options"]
        expected = answers[case]
        require(expected in options, "Expected answer missing from the paper")
        if choice not in options and len(choice) == 1 and "A" <= choice <= "Z":
            position = ord(choice) - ord("A")
            choice = options[position] if position < len(options) else None
        if choice in ("", "弃答"):
            state = "abstained"
        elif choice in options:
            state = "correct" if choice == expected else "incorrect"
        else:
            state = "invalid"
        return {"case_id": case, "method": paper["method"], "state": state}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("verify", "list", "paper", "lookup", "score"))
    parser.add_argument("--case")
    parser.add_argument("--method", choices=METHODS)
    parser.add_argument("--order", choices=ORDERS, default="original")
    parser.add_argument("--field", choices=("chart", "reference_calendar"), default="chart")
    parser.add_argument("--opening", type=Path)
    parser.add_argument("--choice")
    args = parser.parse_args()
    source = Yuanheng()
    if args.action == "verify":
        result = source.verify()
    elif args.action == "list":
        result = {case: list(row["packets"]) for case, row in source.rows.items()}
    else:
        require(args.case in source.rows and args.method in source.methods(args.case), "Choose a listed case and method")
        paper = source.issue(args.case, args.method, args.order)
        if args.action == "score":
            require(args.opening is not None and args.choice is not None, "Scoring needs an opening and answer")
            result = source.score(paper, args.opening, args.choice.strip())
        else:
            result = paper[args.field] if args.action == "lookup" else paper
    emit(result)


if __name__ == "__main__":
    main()
