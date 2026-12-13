import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def load_exam():
    exam = ROOT / "exam.json"
    commitment = read_json(ROOT / "commitment.json")
    if hashlib.sha256(exam.read_bytes()).hexdigest() != commitment["exam_sha256"]:
        raise ValueError("试卷摘要与承诺不符")
    return {card["id"]: card for card in read_json(exam)}, commitment


def presented_options(options, order):
    if order == "swapped":
        return dict(zip(options, reversed(tuple(options.values())), strict=True))
    return options


def open_key(path, cards, commitment):
    envelope = read_json(path)
    answers = envelope["answers"]
    salt = bytes.fromhex(envelope["salt_hex"])
    canonical = json.dumps(answers, sort_keys=True, separators=(",", ":")).encode("utf-8")
    if len(salt) != 32 or hashlib.sha256(salt + canonical).hexdigest() != commitment["digest"]:
        raise ValueError("答案钥匙与开盲承诺不符")
    if set(answers) != set(cards) or any(answer not in cards[key]["options"] for key, answer in answers.items()):
        raise ValueError("答案钥匙未准确覆盖试卷")
    return answers


def score(options, displayed_options, expected, response):
    return int(displayed_options[response] == options[expected])


def main():
    parser = argparse.ArgumentParser(description="现代大六壬实案离线出题与判分")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("show", "score"):
        command = commands.add_parser(name)
        command.add_argument("case_id")
        command.add_argument("--order", choices=("original", "swapped"), default="original")
        if name == "score":
            command.add_argument("response", choices=("A", "B"))
            command.add_argument("--key", type=Path, required=True)
    args = parser.parse_args()
    try:
        cards, commitment = load_exam()
        card = cards[args.case_id]
        options = presented_options(card["options"], args.order)
        if args.command == "show":
            result = {**card, "options": options, "order": args.order}
        else:
            answers = open_key(args.key, cards, commitment)
            result = {"id": args.case_id, "score": score(card["options"], options, answers[args.case_id], args.response)}
    except (KeyError, ValueError, TypeError, OSError) as error:
        parser.exit(2, f"错误：{error}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
