import argparse
import hashlib
import json
from pathlib import Path

from plates import calculate
from score import decode, score

ROOT = Path(__file__).resolve().parent
PUBLIC_FILES = {"README.md", "PUBLIC_FILES.json", "exam.json", "exam_swapped.json",
                "commitment.json", "bench.py", "plates.py", "score.py"}


def read(name):
    return decode((ROOT / name).read_bytes())


def verify():
    commitment = read("commitment.json")
    for file, field in (("exam.json", "exam_sha256"), ("exam_swapped.json", "exam_swapped_sha256")):
        if hashlib.sha256((ROOT / file).read_bytes()).hexdigest() != commitment[field]:
            raise ValueError(f"{file} 与冻结摘要不符")
    original = read("exam.json")
    swapped = read("exam_swapped.json")
    ids = [row["id"] for row in original]
    if len(ids) != len(set(ids)) or ids != [row["id"] for row in swapped]:
        raise ValueError("两卷题号不一致")
    for row, other in zip(original, swapped):
        options = row["options"]
        if dict(row, options={"A": options["B"], "B": options["A"]}) != other:
            raise ValueError(f"{row['id']} 两卷差异超出选项换序")
        calculated = calculate(row["术式"], row["input"], row["原载盘"])
        if calculated != row["可独立复算字段"]:
            raise ValueError(f"{row['id']} 复算字段不匹配")
    manifest = read("PUBLIC_FILES.json")
    if len(manifest) != len(PUBLIC_FILES) or set(manifest) != PUBLIC_FILES:
        raise ValueError("公开盲卷文件白名单有误")
    if any(not (ROOT / path).is_file() for path in PUBLIC_FILES):
        raise ValueError("公开盲卷白名单有文件缺失")
    source = ROOT / "source_index.json"
    if source.exists() and [entry["id"] for entry in read(source.name)] != ids:
        raise ValueError("出处索引题号不一致")
    return {"items": len(ids), "blind_files": len(manifest)}


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("verify")
    lookup = commands.add_parser("lookup")
    lookup.add_argument("id")
    scorer = commands.add_parser("score")
    scorer.add_argument("form", choices=("original", "swapped"))
    scorer.add_argument("answers", type=Path)
    scorer.add_argument("submissions", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "verify":
            result = verify()
        elif args.command == "lookup":
            result = next((row for row in read("exam.json") if row["id"] == args.id), None)
            if not result:
                parser.error("未知题号")
            del result["options"]
        else:
            result = score(ROOT, args.form, args.answers, args.submissions)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
