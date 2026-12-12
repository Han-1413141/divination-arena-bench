import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description="小雷诺曼与 Vera Sibilla 实占卷")
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("verify")
    commands.add_parser("list")
    paper = commands.add_parser("paper")
    paper.add_argument("case_id")
    paper.add_argument("--form", choices=("A", "B"), default="A")
    lookup = commands.add_parser("lookup")
    lookup.add_argument("card", nargs="?")
    score = commands.add_parser("score")
    score.add_argument("case_id")
    score.add_argument("--key", required=True, type=Path)
    score.add_argument("--answer", required=True)
    args = parser.parse_args()

    if args.action == "verify":
        for name, expected in read(ROOT / "manifest.json")["files"].items():
            if sha(ROOT / name) != expected:
                parser.error(f"文件摘要不匹配：{name}")
        print("试卷文件摘要一致")
        return

    if args.action == "lookup":
        result = read(ROOT / "card_reference.json")
        if args.card:
            card = args.card.removesuffix(" R.")
            if card not in result:
                parser.error("未知牌名")
            result = result[card]
    else:
        cases = read(ROOT / "papers.json")
        if args.action == "list":
            result = list(cases)
        else:
            if args.case_id not in cases:
                parser.error("未知案号")
            case = cases[args.case_id]
            forms = case.pop("forms")
            if args.action == "paper":
                result = dict(case, form=args.form, options=forms[args.form])
            else:
                if sha(args.key) != read(ROOT / "commitment.json")["sha256"]:
                    parser.error("裁判文件与公开承诺不匹配")
                answer = args.answer.strip()
                valid = answer in forms["A"]
                key = read(args.key)["answers"]
                result = {"case_id": args.case_id, "valid": valid,
                          "correct": valid and answer == key[args.case_id]}
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

