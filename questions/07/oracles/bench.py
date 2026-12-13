import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PUBLIC = {
    "exam.json", "exam_swapped.json", "commitment.json", "README.md",
    "lot_lookup.json", "LOT_SOURCES.md", "bench.py",
}

def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8-sig"))

def digest(name):
    return hashlib.sha256((ROOT / name).read_bytes()).hexdigest()

def verify():
    manifest = read("PUBLIC_FILES.json")
    assert {item["source"] for item in manifest["files"]} == PUBLIC
    assert len(manifest["files"]) == len(PUBLIC)
    for item in manifest["files"]:
        assert item["destination"] == item["source"]
        assert digest(item["source"]) == item["sha256"]
    lookup = read("lot_lookup.json")
    for filename in ("exam.json", "exam_swapped.json"):
        rows = read(filename)
        assert {row["id"] for row in rows} == lookup.keys()
        for row in rows:
            lots = lookup[row["id"]]["签文"]
            assert [lot["签号"] for lot in lots] == row["plate"]["签号（原帖刊载顺序）"]
            assert all(len(lot["原诗"]) == 4 for lot in lots)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=["case", "lookup", "verify"])
    parser.add_argument("id", nargs="?")
    parser.add_argument("--form", choices=["original", "swapped"], default="original")
    args = parser.parse_args()
    verify()
    if args.operation == "verify":
        print("6 cases with local lookup verified")
        return
    lookup = read("lot_lookup.json")
    if args.id not in lookup:
        parser.error("需要指定有效的单案 ID")
    result = lookup[args.id]
    if args.operation == "case":
        filename = "exam_swapped.json" if args.form == "swapped" else "exam.json"
        case = next(row for row in read(filename) if row["id"] == args.id)
        result = {**case, "签文查阅": result}
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
