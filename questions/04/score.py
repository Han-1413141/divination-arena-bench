import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from cases import HERE, GROUPS, digest, paper, read

STATES = ("correct", "incorrect", "partial", "abstain", "invalid", "unreceived")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical_sha(document):
    data = json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def summarize(states):
    counts = Counter(states)
    total = sum(counts.values())
    correct = counts["correct"]
    return {"exact_hits": correct, "total": total,
            "accuracy": None if counts["unreceived"] else correct / total,
            "confirmed_exact_over_all": correct / total,
            "states": {state: counts[state] for state in STATES}}


def validate_assets(root, group, registry):
    for relative, expected in registry["file_sha256"].items():
        if relative.startswith(group + "/"):
            require(digest(root / relative) == expected, "组内公开文件指纹不一致")


def submissions(path, group, order, roster):
    doc = read(path)
    require(isinstance(doc, dict) and doc.get("group") == group and doc.get("order") == order,
            "答卷未绑定指定组和卷序")
    records = doc.get("cases")
    require(isinstance(records, dict) and set(records) <= set(roster), "答卷含其他组题号或格式有误")
    return records


def verify_option_gold(choices, correct):
    require(isinstance(correct, str) and correct in choices, "私有答案超出版本选项")
    return correct


def grade_choice(record, options, gold):
    if record is None or record == "弃答":
        return "abstain"
    if not isinstance(record, str):
        return "invalid"
    value = record.strip()
    if value in options:
        return "correct" if value == gold else "incorrect"
    if len(value) == 1 and value.upper() in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[:len(options)]:
        choice = options[ord(value.upper()) - ord("A")]
        return "correct" if choice == gold else "incorrect"
    return "invalid"


def score_aeclectic(root, rows, answers, opening_file, order):
    folder = root / "aeclectic" / "public"
    commitment = read(folder / "commitment.json")
    opening = read(opening_file)
    require(canonical_sha(opening) == commitment["holder_opening_sha256"], "Aeclectic 开启文件指纹不一致")
    edition_sha = digest(folder / "manifest.json")
    require(edition_sha == commitment["manifest_sha256"] == opening["manifest_sha256"],
            "Aeclectic 开启文件未绑定本版清单")
    require(set(opening["rows"]) == {row["case_id"] for row in rows}, "Aeclectic 评分册题号不一致")
    states = []
    for row in rows:
        case = row["case_id"]
        options = paper(root, row, order)["question"]["options"]
        gold = verify_option_gold(options, opening["rows"][case]["gold"])
        states.append(grade_choice(answers[case], options, gold) if case in answers else "unreceived")
    return summarize(states)


def score_taiwan(root, rows, answers, key_file, order):
    folder = root / "taiwan"
    manifest = read(folder / "manifest.json")
    question_bank = read(folder / "questions.json")
    require(canonical_sha(question_bank) == manifest["questions_sha256"], "台湾原题指纹不一致")
    key = read(key_file)
    require(set(key) == {row["case_id"] for row in rows}, "台湾评分册题号不一致")
    order_key = "original" if order == "original" else "swapped"
    states = []
    for item in question_bank["questions"]:
        case = item["id"]
        official = key[case]
        require(canonical_sha(official) == manifest["answer_commitments"][case], "台湾答案承诺不一致")
        gold_id = verify_option_gold(item["options"], official["answer"])
        options = [item["options"][option_id] for option_id in item["orders"][order_key]]
        states.append(grade_choice(answers[case], options, item["options"][gold_id])
                      if case in answers else "unreceived")
    return summarize(states)


def score_japan(root, args):
    edition = root / "japan" / "public" / args.order
    commitment = read(edition / "commitment.json")
    sha = digest(edition / "manifest.json")
    require(sha == commitment["manifest_sha256"], "日本卷清单承诺不一致")
    salt = args.salt.read_bytes()
    require(len(salt) == 32 and hashlib.sha256(salt + args.key.read_bytes()).hexdigest()
            == commitment["salted_key_sha256"], "日本卷加盐答案承诺不一致")
    engine = args.bench.resolve()
    require(engine.is_file(), "找不到公开仓的 bench.py，使用 --bench 指定")
    run = subprocess.run([sys.executable, "-B", "-X", "utf8", str(engine), "--root", str(edition),
                          "score", "--key", str(args.key.resolve()), "--answers",
                          str(args.answers.resolve()), "--method", "yizhan_recorded"],
                         capture_output=True, encoding="utf-8")
    require(run.returncode == 0, "日本卷原评分程序拒绝该答卷或评分册")
    native = json.loads(run.stdout)["by_method"]["yizhan_recorded"]
    names = {"correct": "correct", "incorrect": "incorrect", "abstained": "abstain",
             "refused": "abstain", "invalid": "invalid"}
    states = [names.get(state, "unreceived")
              for state, count in native["states"].items() for _ in range(count)]
    result = summarize(states)
    result["native_states"] = native["states"]
    return result


def main():
    parser = argparse.ArgumentParser(description="Organizers-only offline grading, aggregate output")
    parser.add_argument("--root", type=Path, default=HERE)
    parser.add_argument("--group", choices=GROUPS, required=True)
    parser.add_argument("--order", choices=("original", "reordered"), required=True)
    parser.add_argument("--answers", type=Path, required=True)
    parser.add_argument("--key", type=Path, help="Aeclectic opening, Taiwan key or Japan key")
    parser.add_argument("--salt", type=Path, help="Japan only")
    parser.add_argument("--bench", type=Path, default=HERE.parent / "bench.py", help="Repository bench.py")
    args = parser.parse_args()
    root = args.root.resolve()
    registry = read(HERE / "case_index.json")
    rows = [row for row in registry["cases"] if row["group"] == args.group]
    validate_assets(root, args.group, registry)
    if args.group == "japan":
        require(args.key and args.salt, "日本卷需要 --key 和 --salt")
        result = score_japan(root, args)
    else:
        records = submissions(args.answers, args.group, args.order, [row["case_id"] for row in rows])
        if args.group == "russian":
            require(set(records) == {row["case_id"] for row in rows}, "俄语裁决须覆盖全组，可注明 unreceived")
            require(all(isinstance(value, str) and value in STATES for value in records.values()),
                    "俄语裁决须使用已登记的六种状态")
            result = summarize(records.values())
        else:
            require(args.key, "该组需要 --key")
            scorer = score_aeclectic if args.group == "aeclectic" else score_taiwan
            result = scorer(root, rows, records, args.key, args.order)
    print(json.dumps(dict(group=args.group, order=args.order, **result), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, TypeError, KeyError, IndexError, ValueError) as exc:
        message = str(exc) if type(exc) is ValueError and not isinstance(exc, json.JSONDecodeError) else "评分输入缺失或格式无效"
        sys.exit(message)
