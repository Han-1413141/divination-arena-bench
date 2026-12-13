import argparse
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent

def read(name):
    return json.loads((root / name).read_text(encoding="utf-8-sig"))

parser = argparse.ArgumentParser()
parser.add_argument("operation", choices=["case", "verify"])
parser.add_argument("id", nargs="?")
parser.add_argument("--form", choices=["original", "swapped"], default="original")
args = parser.parse_args()
original = read("exam.json")
swapped = read("exam_swapped.json")
if args.operation == "verify":
    allowed = {"bench.py", "exam.json", "exam_swapped.json", "commitment.json", "README.md"}
    manifest = read("PUBLIC_FILES.json")["files"]
    assert len(manifest) == len(allowed) and {row["source"] for row in manifest} == allowed
    for row in manifest:
        assert row["destination"] == row["source"]
        assert hashlib.sha256((root / row["source"]).read_bytes()).hexdigest() == row["sha256"]
    assert list(row["id"] for row in original) != list(row["id"] for row in swapped)
    mapped = {row["id"]: row for row in swapped}
    for case in original:
        assert mapped[case["id"]] == {**case, "options": {"A": "否", "B": "是"}}
        assert all(len(lot["传统诗句"]) == 4 for lot in case["plate"]["签文"])
    print(f"{len(original)} cases verified")
else:
    cases = swapped if args.form == "swapped" else original
    for case in cases:
        if case["id"] == args.id:
            print(json.dumps(case, ensure_ascii=False, indent=2))
            break
    else:
        parser.error("需要有效题号")
