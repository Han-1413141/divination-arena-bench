from pathlib import Path
import argparse
import hashlib
import json

ROOT = Path(__file__).resolve().parent
KEY = ROOT / "judge" / "key.json"

def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["render", "verify", "score"])
    parser.add_argument("--order", choices=["original", "swapped"], default="original")
    parser.add_argument("--answers", type=Path)
    args = parser.parse_args()
    bundle = read(ROOT / "questions.json")
    manifest = read(ROOT / "manifest.json")
    if digest(bundle) != manifest["questions_sha256"]:
        raise SystemExit("题面摘要不一致")
    questions = bundle["questions"]
    if args.command == "render":
        rendered = []
        for item in questions:
            row = {key: value for key, value in item.items() if key not in ("orders", "options")}
            row["options"] = dict(zip(("A", "B"), [item["options"][key] for key in item["orders"][args.order]]))
            rendered.append(row)
        print(json.dumps(rendered, ensure_ascii=False, indent=2))
        return
    for item in questions:
        original = item["orders"]["original"]
        swapped = item["orders"]["swapped"]
        if len(original) != 2 or set(item["options"]) != set(original) or swapped != original[::-1]:
            raise SystemExit(f"{item['id']} 选项顺序不一致")
    if not KEY.is_file():
        if args.command == "verify":
            print("题面摘要与两套选项顺序通过。完整承诺校验需要裁判档。")
            return
        raise SystemExit("评分需要本地裁判档")
    judge = read(KEY)
    if set(judge) != {item["id"] for item in questions}:
        raise SystemExit("裁判题号不一致")
    for item in questions:
        official = judge[item["id"]]
        if official["answer"] not in item["options"] or digest(official) != manifest["answer_commitments"][item["id"]]:
            raise SystemExit(f"{item['id']} 裁判承诺不一致")
    if args.command == "verify":
        print(f"{len(questions)} 题的题面、顺序和裁判承诺通过")
        return
    if args.answers is None:
        parser.error("score 需要 --answers")
    answers = read(args.answers)
    if set(answers) != set(judge) or any(value not in ("A", "B", None) for value in answers.values()):
        raise SystemExit("答卷须含全部题号，每题值为 A、B 或 null")
    correct = 0
    for item in questions:
        result = answers[item["id"]]
        if result is not None:
            choice = item["orders"][args.order]["AB".index(result)]
            correct += choice == judge[item["id"]]["answer"]
    print(json.dumps({"correct": correct, "total": len(questions), "abstentions": sum(value is None for value in answers.values())}))

if __name__ == "__main__":
    main()
