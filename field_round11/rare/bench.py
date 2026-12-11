import argparse
import hashlib
import json
from pathlib import Path

from score import score

ROOT = Path(__file__).resolve().parent
PUBLIC = {"bench.py", "score.py", "README.md", "exam.json", "exam_swapped.json", "commitment.json", "taiyi_check.json", "glyph_lookup.json", "source_index.json", "IDS-LICENSE.txt", "UNICODE-LICENSE.txt"}


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8-sig"))


def glyph_characters(case):
    plate = case["plate"]
    return [plate[field] for field in ("原字", "另一所学校所用字") if field in plate]


def verify():
    manifest = read("PUBLIC_FILES.json")["files"]
    assert len(manifest) == len(PUBLIC) and {row["source"] for row in manifest} == PUBLIC
    for row in manifest:
        assert row["destination"] == row["source"]
        data = (ROOT / row["source"]).read_bytes()
        assert hashlib.sha256(data).hexdigest() == row["sha256"]
    original = read("exam.json")
    swapped = read("exam_swapped.json")
    indexed = {case["id"]: case for case in swapped}
    assert len(indexed) == len(swapped) == len(original)
    assert list(indexed) != [case["id"] for case in original]
    for case in original:
        assert indexed[case["id"]] == {**case, "options": {"A": "否", "B": "是"}}
    checks = read("taiyi_check.json")["cases"]
    assert set(checks) == {case["id"] for case in original if case["method"] == "太乙时计"}
    assert all(all(row["match"].values()) for row in checks.values())
    glyphs = read("glyph_lookup.json")["characters"]
    assert set(glyphs) == {character for case in original for character in glyph_characters(case)}
    for character, row in glyphs.items():
        assert row["字"] == character and row["Unicode"] == f"U+{ord(character):04X}"
    source_cases = read("source_index.json")["cases"]
    assert source_cases.keys() == indexed.keys()
    for case in original:
        source = source_cases[case["id"]]
        if case["method"] == "测字":
            assert set(source) == {"type", "board", "board_url", "question_year", "source_first_page_sha256", "verification"}
            assert source["board_url"] == "https://destiny.to/ubbthreads/ubbthreads.php/forums/6"
            digest = source["source_first_page_sha256"]
            assert len(digest) == 64 and all(char in "0123456789abcdef" for char in digest)
    print(f"{len(original)} cases, {len(checks)} Taiyi comparisons, {len(glyphs)} characters and source index verified")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=["verify", "case", "score", "lookup"])
    parser.add_argument("id", nargs="?")
    parser.add_argument("--form", choices=["original", "swapped"], default="original")
    parser.add_argument("--answers")
    parser.add_argument("--submissions")
    args = parser.parse_args()
    if args.operation == "verify":
        verify()
        return
    if args.operation == "lookup":
        result = read("glyph_lookup.json")["characters"].get(args.id)
        if result is None:
            parser.error("请输入已收录的原字")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    if args.operation == "score":
        if args.id or not args.answers or not args.submissions:
            parser.error("score 需要 --answers 和 --submissions")
        try:
            result = score(ROOT, args.form, args.answers, args.submissions)
        except (OSError, ValueError, KeyError) as error:
            parser.error(f"计分未执行：{error}")
    else:
        name = "exam.json" if args.form == "original" else "exam_swapped.json"
        result = next((case for case in read(name) if case["id"] == args.id), None)
        if result is None:
            parser.error("请指定有效的单案题号")
        if result["method"] == "测字":
            glyphs = read("glyph_lookup.json")["characters"]
            result = {**result, "字形查阅": [glyphs[character] for character in glyph_characters(result)]}
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

