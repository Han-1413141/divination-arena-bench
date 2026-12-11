import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description="Vera Sibilla 单案离线试卷")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("verify")
    paper = commands.add_parser("paper")
    paper.add_argument("form", choices=["A", "B"])
    lookup = commands.add_parser("lookup")
    lookup.add_argument("card", nargs="?")
    score = commands.add_parser("score")
    score.add_argument("--key", type=Path, required=True)
    score.add_argument("--answer", required=True)
    args = parser.parse_args()

    manifest = load(ROOT / "manifest.json")
    if args.command == "verify":
        for filename, expected in manifest["files"].items():
            if digest(ROOT / filename) != expected:
                parser.error(f"文件摘要不匹配：{filename}")
        print("试卷文件摘要一致")
        return
    if args.command == "paper":
        case = load(ROOT / "paper.json")
        case["options"] = case.pop("forms")[args.form]
        case["form"] = args.form
        print(json.dumps(case, ensure_ascii=False, indent=2))
        return
    if args.command == "lookup":
        reference = load(ROOT / "card_reference.json")
        if args.card is not None:
            if args.card not in reference:
                parser.error("未知牌名，请运行 lookup 查看可查牌名")
            reference = reference[args.card]
        print(json.dumps(reference, ensure_ascii=False, indent=2))
        return

    commitment = load(ROOT / "commitment.json")
    if digest(args.key) != commitment["sha256"]:
        parser.error("裁判文件与公开承诺不匹配")
    key = load(args.key)
    case = load(ROOT / "paper.json")
    if key["case_id"] != case["case_id"]:
        parser.error("裁判文件中的案号不匹配")
    answer = args.answer.strip()
    result = {
        "case_id": case["case_id"],
        "valid": answer in case["forms"]["A"],
        "correct": answer == key["answer"],
    }
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
