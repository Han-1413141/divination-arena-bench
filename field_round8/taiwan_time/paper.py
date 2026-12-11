"""Offline paper, lookup and grading for the second group of Taiwanese timed cases."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from field_round7.taiwan_time.paper import METHODS, NATIVE, ORDERS, Taiwan, emit, require, sha


class TaiwanEight(Taiwan):
    def __init__(self):
        raw = (HERE / "index.json").read_bytes()
        self.index_sha = sha(raw)
        require(self.index_sha == (HERE / "index.sha256").read_text("ascii").strip(), "PTT 2 index digest mismatch")
        index = json.loads(raw)
        self.rows = {row["id"]: row for row in index["rows"]}
        self.native = self.load_native(index)
        self.strict_cases = {case for case, row in self.rows.items() if row["strict_comparison"]}
        require(len(index["rows"]) == len(self.rows) == 19 and len(self.strict_cases) == index["strict_comparison_total"] == 17,
                "Unexpected PTT 2 case inventory")
        self.prior_case_groups = {}
        for case, row in self.rows.items():
            require(row["era_class"] == "modern" and not row["duplicate_event_ids"]
                    and row["question_id"] == case and len(row["options"]) == len(set(row["options"])) >= 2,
                    "Invalid or repeated PTT event")
            require(set(METHODS[:4]) <= row["packets"].keys() <= set(METHODS), "Invalid PTT method inventory")
            for old_case in row["cross_release_participant_group_ids"]:
                value = self.prior_case_groups.setdefault(old_case, row["participant_group"])
                require(value == row["participant_group"], "Old case in multiple participant groups")

    def load_native(self, index):
        raw = (HERE / "native_index.json").read_bytes()
        observed = (HERE / "original_hexagrams.json").read_bytes()
        require(sha(raw) == index["native_index_sha256"] and sha(observed) == index["original_hexagrams_sha256"],
                "Original hexagram or native chart inventory changed")
        native_index = json.loads(raw)
        observed_rows = {r["case_id"]: r for r in json.loads(observed)["rows"]}
        native = {}
        for record in native_index["rows"]:
            case = record["id"]
            entry = self.rows[case]
            path = (HERE / record["path"]).resolve()
            require(path.is_relative_to(HERE / "native_packets"), "Native chart escapes public root")
            data = path.read_bytes()
            require(sha(data) == record["sha256"], "Native six-line chart digest mismatch")
            packet = json.loads(data)
            require((packet["case_id"], packet["method"], packet["question"], packet["options"]) ==
                    (case, NATIVE, entry["question"], entry["options"]), "Native statement differs")
            chart = packet["chart"]
            obs = observed_rows[case]
            require(chart["moving_positions"] == obs["printed_moving_lines_from_bottom"],
                    "Native moving lines did not match the printed observation")
            native[case] = packet
        require(len(native) == native_index["count"] == len(self.rows) == 19 and native.keys() == observed_rows.keys(),
                "Incomplete original six-line views")
        return native

    def packet(self, case, method):
        row = self.rows[case]
        reference = row["packets"][method]
        path = (HERE / reference["path"]).resolve()
        require(path.is_relative_to(HERE / "packets"), "PTT packet escapes public root")
        data = path.read_bytes()
        require(sha(data) == reference["sha256"], f"PTT packet digest mismatch: {case}/{method}")
        packet = json.loads(data)
        require(packet.keys() == {"case_id", "method", "question", "options", "chart"}, "Unexpected packet fields")
        require((packet["case_id"], packet["method"], packet["question"], packet["options"]) ==
                (case, method, row["question"], row["options"]), "Single-case packet differs from registry")
        return packet

    def verify(self):
        expected_paths = set()
        method_counts = Counter()
        for case, row in self.rows.items():
            expected_paths.update((HERE / ref["path"]).resolve() for ref in row["packets"].values())
            for method in self.methods(case):
                first, second = (self.issue(case, method, order) for order in ORDERS)
                opts = second["questions"][0]["options"]
                require(first["questions"][0]["options"] == opts[::-1], "Alternate should only reverse choices")
                opts.reverse()
                require(first == second, "Choice order changed a non-choice field")
                data = json.dumps(first, ensure_ascii=False)
                require(not any(f"{x}://" in data for x in ("http", "https", "ftp", "file")), "Research link in paper")
                method_counts[method] += 1
        actual_paths = {p.resolve() for p in (HERE / "packets").glob("*/*.json")}
        require(expected_paths == actual_paths and len(actual_paths) == 88, "Unexpected PTT 2 packet inventory")
        self.read_commitment()
        return {"cases": len(self.rows), "strict_cases": len(self.strict_cases),
                "participant_groups": len({r["participant_group"] for r in self.rows.values()}),
                "time_papers": len(actual_paths), "native_liuyao_papers": len(self.native),
                "alternate_papers": len(actual_paths) + len(self.native),
                "methods": dict(method_counts), "index_sha256": self.index_sha}

    def read_commitment(self):
        manifest_raw = (HERE / "new_case_manifest.json").read_bytes()
        commitment = json.loads((HERE / "new_case_commitment.json").read_bytes())
        require(sha(manifest_raw) == commitment["manifest_sha256"], "PTT 2 source commitment differs")
        frozen = {r["case_id"]: r for r in json.loads(manifest_raw)["cases"]}
        require(frozen.keys() == self.rows.keys() and commitment["case_count"] == len(frozen), "Wrong opening scope")
        for case, row in frozen.items():
            expected = self.rows[case]
            require(all(row[key] == expected[key] for key in ("question", "options", "packets", "strict_comparison")),
                    "Public PTT case differs from frozen commitment")
        return commitment

    def score(self, case, paper, opening_path, choice):
        commitment = self.read_commitment()
        key = json.loads(opening_path.read_bytes())
        require(key["manifest_sha256"] == commitment["manifest_sha256"], "Opening binds another edition")
        salt = bytes.fromhex(key["salt_hex"])
        values = key["answers"]
        canonical = json.dumps(values, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        require(len(salt) == 32 and sha(salt + canonical) == commitment["salted_key_sha256"] and
                values.keys() == self.rows.keys(), "Opening hash mismatch")
        options = paper["questions"][0]["options"]
        expected = values[case]
        require(expected in options, "Committed text is not in the paper")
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
    parser.add_argument("--method", choices=(*METHODS, NATIVE))
    parser.add_argument("--order", choices=ORDERS, default="original")
    parser.add_argument("--field", choices=("chart", "reference_calendar"), default="chart")
    parser.add_argument("--opening", type=Path)
    parser.add_argument("--choice")
    args = parser.parse_args()
    source = TaiwanEight()
    if args.action == "verify":
        result = source.verify()
    elif args.action == "list":
        result = {case: {"methods": source.methods(case), "strict": row["strict_comparison"]}
                  for case, row in source.rows.items()}
    else:
        require(args.case in source.rows and args.method in source.methods(args.case), "Choose an available case and method")
        paper = source.issue(args.case, args.method, args.order)
        if args.action == "score":
            require(args.opening is not None and args.choice is not None, "Score needs an external opening and a choice")
            result = source.score(args.case, paper, args.opening, args.choice.strip())
        else:
            result = paper[args.field] if args.action == "lookup" else paper
    emit(result)


if __name__ == "__main__":
    main()
