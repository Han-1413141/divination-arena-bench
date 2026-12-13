import argparse
import hashlib
import json
import re
from pathlib import Path

from score import score

root = Path(__file__).resolve().parent

def read(name):
    return json.loads((root / name).read_text(encoding="utf-8-sig"))

parser = argparse.ArgumentParser()
parser.add_argument("operation", choices=["case", "lookup", "verify", "score"])
parser.add_argument("id", nargs="?")
parser.add_argument("--form", choices=["original", "swapped"], default="original")
parser.add_argument("--answers")
parser.add_argument("--submissions")
args = parser.parse_args()
if args.operation == "score":
    if args.id or not args.answers or not args.submissions:
        parser.error("score 需要 --answers 和 --submissions")
    try:
        result = score(root, args.form, args.answers, args.submissions)
    except (OSError, ValueError, KeyError) as error:
        parser.error(f"计分未执行：{error}")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0)

original = read("exam.json")
swapped = read("exam_swapped.json")
glyphs = read("glyph_lookup.json")["characters"]
if args.operation == "verify":
    allowed = {"bench.py", "score.py", "exam.json", "exam_swapped.json", "commitment.json", "README.md", "glyph_lookup.json", "IDS-LICENSE.txt", "UNICODE-LICENSE.txt", "source_index.json", "jinkou_check.json"}
    manifest = read("PUBLIC_FILES.json")["files"]
    assert len(manifest) == len(allowed) and {row["source"] for row in manifest} == allowed
    for row in manifest:
        assert row["destination"] == row["source"]
        assert hashlib.sha256((root / row["source"]).read_bytes()).hexdigest() == row["sha256"]
    assert list(row["id"] for row in original) != list(row["id"] for row in swapped)
    mapped = {row["id"]: row for row in swapped}
    for case in original:
        assert mapped[case["id"]] == {**case, "options": {"A": "否", "B": "是"}}
        if case["method"] == "测字":
            assert len(case["plate"]["原字"]) == 1
    expected_glyphs = {
        plate["原字"]
        for case in original if case["method"] == "测字"
        for plate in (case["plate"], case["plate"].get("同帖对照问题", case["plate"]))
    }
    assert glyphs.keys() == expected_glyphs
    for character, entry in glyphs.items():
        assert entry["Unicode"] == f"U+{ord(character):04X}"
        assert entry["字"] == character
    sources = read("source_index.json")["cases"]
    assert sources.keys() == mapped.keys()
    for source in sources.values():
        assert set(source) == {"board", "board_url", "question_year", "source_first_page_sha256", "verification"}
        assert re.fullmatch(r"[0-9a-f]{64}", source["source_first_page_sha256"])
        assert source["board_url"] in {
            "https://destiny.to/ubbthreads/ubbthreads.php/forums/6",
            "https://destiny.to/ubbthreads/ubbthreads.php/forums/58",
        }
    proof = read("jinkou_check.json")
    assert all(proof["matches_original"].values())
    assert all(mapped[proof["case_id"]]["plate"][field] == value for field, value in proof["recomputed"].items())
    print(f"{len(original)} cases, {len(glyphs)} characters, source index and chart comparison verified")
elif args.operation == "lookup":
    if args.id not in glyphs:
        parser.error("输入已收录的原字")
    print(json.dumps(glyphs[args.id], ensure_ascii=False, indent=2))
else:
    cases = swapped if args.form == "swapped" else original
    for case in cases:
        if case["id"] == args.id:
            if case["method"] == "测字":
                plate = case["plate"]
                lookup = [glyphs[plate["原字"]]]
                if "同帖对照问题" in plate:
                    lookup.append(glyphs[plate["同帖对照问题"]["原字"]])
                case = {**case, "字形查阅": lookup}
            print(json.dumps(case, ensure_ascii=False, indent=2))
            break
    else:
        parser.error("需要有效题号")




