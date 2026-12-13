import argparse
import hashlib
import json
from pathlib import Path

from plates import calculate, observations
from score import decode, score

ROOT = Path(__file__).resolve().parent


def read(name):
    return decode((ROOT / name).read_bytes())


def verify():
    commitment = read("commitment.json")
    for name, entry in (
        ("exam.json", "exam_sha256"),
        ("exam_swapped.json", "exam_swapped_sha256"),
        ("plate_checks.json", "plate_checks_sha256"),
    ):
        digest = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        if digest != commitment[entry]:
            raise ValueError(f"{name} 摘要错误")
    original = read("exam.json")
    swapped = read("exam_swapped.json")
    checks = read("plate_checks.json")
    ids = [row["id"] for row in original]
    if len(ids) != len(set(ids)) or ids != [row["id"] for row in swapped] or ids != [row["id"] for row in checks]:
        raise ValueError("题号重复或文件题目不对应")
    for row, alternate, check in zip(original, swapped, checks):
        options = row["options"]
        if dict(row, options={"A": options["B"], "B": options["A"]}) != alternate:
            raise ValueError(f'{row["id"]} 两卷差异超出选项换序')
        plate = calculate(row["术式"], row["input"])
        if plate != row["plate"]:
            raise ValueError(f'{row["id"]} 复算盘与冻结盘不匹配')
        fields = observations(plate)
        observed = check["原载文字盘面"]
        different = {
            key: {"原载文字": value, "程序": fields.get(key)}
            for key, value in observed.items() if value != fields.get(key)
        }
        if different != check["与程序差异"]:
            raise ValueError(f'{row["id"]} 原载差异记录有误')
    public = read("PUBLIC_FILES.json")
    expected = {
        "README.md", "PUBLIC_FILES.json", "exam.json", "exam_swapped.json",
        "plate_checks.json", "commitment.json", "plates.py", "score.py", "bench.py",
    }
    if len(public) != len(expected) or set(public) != expected or any(
        not (ROOT / name).is_file() for name in public
    ):
        raise ValueError("公开文件白名单有误")
    return {"items": len(ids), "public_files": len(public)}


def main():
    parser = argparse.ArgumentParser()
    subs = parser.add_subparsers(dest="command", required=True)
    subs.add_parser("verify")
    lookup = subs.add_parser("lookup")
    lookup.add_argument("id")
    scorer = subs.add_parser("score")
    scorer.add_argument("form", choices=("original", "swapped"))
    scorer.add_argument("answers", type=Path)
    scorer.add_argument("submissions", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "verify":
            result = verify()
        elif args.command == "lookup":
            result = next((row for row in read("exam.json") if row["id"] == args.id), None)
            if result is None:
                parser.error("未知题号")
            del result["options"]
        else:
            result = score(ROOT, args.form, args.answers, args.submissions)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
