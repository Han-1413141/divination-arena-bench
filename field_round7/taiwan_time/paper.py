"""Issue a single PTT question with a precomputed chart and common calendar."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
METHODS = ("daliuren", "qimen_time", "xiaoliuren", "meihua_time", "taiyi")
ORDERS = ("original", "alternate")
NATIVE = "liuyao"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def emit(value):
    sys.stdout.buffer.write((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


class Taiwan:
    def __init__(self):
        raw = (HERE / "index.json").read_bytes()
        self.index_sha = sha(raw)
        require(self.index_sha == (HERE / "index.sha256").read_text("ascii").strip(), "PTT index digest mismatch")
        index = json.loads(raw)
        native_raw = (HERE / "original_observations.json").read_bytes()
        require(sha(native_raw) == (HERE / "original_observations.sha256").read_text("ascii").strip()
                == index["original_observations_sha256"], "PTT original observations digest mismatch")
        self.native = json.loads(native_raw)
        rows = index["rows"]
        self.rows = {row["id"]: row for row in rows}
        require(len(rows) == len(self.rows) == 5, "Unexpected PTT inventory")
        for case, row in self.rows.items():
            require(row["era_class"] == "modern" and row["question_id"] == case, "PTT question identity differs")
            require(set(METHODS[:4]) <= set(row["packets"]) <= set(METHODS), "PTT method inventory differs")
            options = row["options"]
            require(len(set(options)) == len(options) == 2, "Invalid PTT choice options")
            require(set(row.get("frozen_options", options)) == set(options), "Choice content changed")

    def methods(self, case):
        methods = tuple(self.rows[case]["packets"])
        return methods + (NATIVE,) if case in self.native else methods

    def packet(self, case, method):
        row = self.rows[case]
        item = row["packets"][method]
        path = (HERE / item["path"]).resolve()
        require(any(path.is_relative_to(HERE / part) for part in ("packets", "draft_packets")),
                "PTT packet path escapes the public archive")
        raw = path.read_bytes()
        require(sha(raw) == item["sha256"], f"PTT packet digest mismatch: {case}/{method}")
        packet = json.loads(raw)
        require(packet.keys() == {"case_id", "method", "question", "options", "chart"}, "Unrecognized packet fields")
        require(packet["case_id"] == case and packet["method"] == method, "PTT packet identity differs")
        require(packet["question"] == row["question"] and packet["options"] == row["options"], "PTT prompt changed")
        return packet

    def issue(self, case, method, order="original"):
        require(order in ORDERS, "Unknown PTT exam order")
        row = self.rows[case]
        base = self.packet(case, "qimen_time")
        if method == NATIVE:
            chart = self.native[case]["chart"]
        else:
            chart = base["chart"] if method == "qimen_time" else self.packet(case, method)["chart"]
        options = row.get("frozen_options", row["options"])
        return {
            "case_id": case, "method": method, "context": "",
            "questions": [{"id": row["question_id"], "stem": row["question"],
                           "options": options if order == "original" else options[::-1]}],
            "chart": chart,
            "reference_calendar": base["chart"]["calendar"],
        }

    def verify(self):
        registered_paths = set()
        for case, row in self.rows.items():
            registered_paths.update((HERE / item["path"]).resolve() for item in row["packets"].values())
            for method in self.methods(case):
                original, alternate = [self.issue(case, method, order) for order in ORDERS]
                require(original["questions"][0]["options"] == alternate["questions"][0]["options"][::-1],
                        "Alternate must reverse exactly the two choices")
                alternate["questions"][0]["options"].reverse()
                require(original == alternate, "Option order changed the study context")
                encoded = json.dumps(original, ensure_ascii=False)
                require(not any(f"{scheme}://" in encoded for scheme in ("http", "https", "file", "ftp")),
                        "Research link in subject packet")
        actual_paths = {p.resolve() for folder in ("packets", "draft_packets") for p in (HERE / folder).glob("*/*.json")}
        require(registered_paths == actual_paths and len(registered_paths) == 21, "PTT packets missing or not registered")
        require(set(self.native) == {case for case in self.rows if case.startswith("F07-PTT-")},
                "Native chart inventory differs")
        for case, observation in self.native.items():
            board = observation["chart"]
            baseline = self.packet(case, "qimen_time")["chart"]
            require(board["four_pillars"] == baseline["ganzhi"] and
                    "".join(board["void_branches"]) == baseline["void_by_pillar"][2],
                    "Native chart and generated calendar differ")
            lines = board["lines_from_bottom"]
            require([line["position"] for line in lines] == list(range(1, 7)), "Expected six ordered lines")
            require([line["position"] for line in lines if line["moving"]] ==
                    [line["position"] for line in lines if line["original"]["polarity"] != line["changed"]["polarity"]]
                    == board["moving_lines_from_bottom"], "Native moving lines differ from the two recorded hexagrams")
        return {"cases": len(self.rows), "native_liuyao_papers": len(self.native), "participant_groups": len({r["participant_group"] for r in self.rows.values()}),
                "primary_papers": len(registered_paths), "alternate_papers": len(registered_paths),
                "index_sha256": self.index_sha}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("verify", "list", "paper", "lookup"))
    parser.add_argument("--case")
    parser.add_argument("--method", choices=(*METHODS, NATIVE))
    parser.add_argument("--order", choices=ORDERS, default="original")
    parser.add_argument("--field", choices=("chart", "reference_calendar"), default="chart")
    args = parser.parse_args()
    source = Taiwan()
    if args.action == "verify":
        result = source.verify()
    elif args.action == "list":
        result = {case: source.methods(case) for case in source.rows}
    else:
        require(args.case in source.rows and args.method in source.methods(args.case),
                "Select a listed case and one of its available methods")
        paper = source.issue(args.case, args.method, args.order)
        result = paper[args.field] if args.action == "lookup" else paper
    emit(result)


if __name__ == "__main__":
    main()
