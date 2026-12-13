import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
GROUPS = ("aeclectic", "russian", "japan", "taiwan")
EXPECTED = Counter(tarot=7, petit_lenormand=1, yizhan_recorded=1, liuyao=3)


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_script(root, filename, *args):
    return subprocess.run([sys.executable, "-B", "-X", "utf8", str(root / filename), *args],
                          cwd=root, stdout=subprocess.PIPE, check=True, encoding="utf-8").stdout


def paper(root, row, variant):
    group = row["group"]
    folder = root / group
    case = row["case_id"]
    if group == "aeclectic":
        doc = read(folder / row["papers"][variant])
    elif group == "japan":
        doc = read(folder / row["papers"][variant])
    elif group == "russian":
        order = {"original": "source", "reordered": "permuted"}[variant]
        doc = json.loads(run_script(folder, "exam.py", "--case", case, "--order", order, "--assisted"))
    else:
        order = {"original": "original", "reordered": "swapped"}[variant]
        rows = json.loads(run_script(folder, "bench.py", "render", "--order", order))
        doc = next(item for item in rows if item["id"] == case)
    check_blind(doc)
    if doc.get("case_id", doc.get("id")) != case:
        raise ValueError(f"Packet ID differs: {case}")
    return doc


def check_blind(value):
    if isinstance(value, dict):
        forbidden = {"answer", "correct_answer", "answer_key", "source_url", "source_urls",
                     "provenance", "reveal", "judge", "research"}
        if forbidden.intersection(value):
            raise ValueError("Research or grading field in model packet")
        for item in value.values():
            check_blind(item)
    elif isinstance(value, list):
        for item in value:
            check_blind(item)
    elif isinstance(value, str) and re.search(r"https?://", value, re.I):
        raise ValueError("URL in model packet")


def verify(root, registry):
    for rel, want in registry["file_sha256"].items():
        if digest(root / rel) != want:
            raise ValueError(f"Public file changed: {rel}")
    run_script(root / "aeclectic", "verify.py")
    run_script(root / "russian", "exam.py", "--verify")
    run_script(root / "taiwan", "bench.py", "verify")

    cases = registry["cases"]
    if len({row["case_id"] for row in cases}) != 12 or Counter(row["method"] for row in cases) != EXPECTED:
        raise ValueError("Case roster differs")
    for row in cases:
        original = paper(root, row, "original")
        reordered = paper(root, row, "reordered")
        if original == reordered:
            raise ValueError(f"Packet order did not change: {row['case_id']}")
        if row["group"] == "russian":
            for doc in (original, reordered):
                if not all(card.get("traditional_keywords") for card in doc["cards"]):
                    raise ValueError("Traditional keywords missing")
        elif original["chart"] != reordered["chart"]:
            raise ValueError("Reordered packet changed the chart")
    return {"cases": len(cases), "papers_verified": 2 * len(cases),
            "group_counts": dict(Counter(row["group"] for row in cases)),
            "method_counts": dict(EXPECTED), "native_verification": ["aeclectic", "russian", "taiwan"],
            "japan_verification": "frozen asset bytes and both blinded papers",
            "grading_commitments": "requires separate judge artifacts"}


def main():
    parser = argparse.ArgumentParser(description="Fourth field edition, offline group index")
    parser.add_argument("--root", type=Path, default=HERE, help="Directory containing four public groups")
    sub = parser.add_subparsers(dest="command", required=True)
    listing = sub.add_parser("list")
    listing.add_argument("--group", choices=GROUPS)
    listing.add_argument("--method", choices=tuple(EXPECTED))
    packet = sub.add_parser("paper")
    packet.add_argument("--case", required=True)
    packet.add_argument("--order", choices=("original", "reordered"), default="original")
    sub.add_parser("verify")
    sub.add_parser("human")
    opts = parser.parse_args()
    registry = read(HERE / "case_index.json")
    cases = registry["cases"]
    if opts.command == "verify":
        result = verify(opts.root.resolve(), registry)
    elif opts.command == "human":
        result = read(HERE / "human_reference.json")
    elif opts.command == "paper":
        row = next((row for row in cases if row["case_id"] == opts.case), None)
        if row is None:
            parser.error(f"Unknown case ID: {opts.case}")
        result = paper(opts.root.resolve(), row, opts.order)
    else:
        result = [dict(case_id=row["case_id"], group=row["group"], method=row["method"])
                  for row in cases if (not opts.group or opts.group == row["group"])
                  and (not opts.method or opts.method == row["method"])]
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
