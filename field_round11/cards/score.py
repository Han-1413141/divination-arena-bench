"""Offline closed-choice scoring for the answer holder."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from verify import BASE, PUBLIC, read, require, main as verify


def main():
    parser = argparse.ArgumentParser(description="从本地答案承诺按实际选择内容判分")
    parser.add_argument("answers", type=Path, help="JSON 对象，键为 case_id，值为题面的选项文字")
    parser.add_argument("--key", type=Path, default=BASE / "holder" / "answer_opening.json",
                        help="已隔离且与公开承诺匹配的答案开启文件")
    parser.add_argument("--method", choices=("petit_lenormand", "tarot"))
    parser.add_argument("--evidence", choices=("public_reader_then_outcome", "same_comment_edited", "feedback_only"))
    args = parser.parse_args()
    if not args.key.is_file():
        parser.error("请用 --key 指定裁判答案开启文件")
    verify(args.key, emit=False)
    key = read(args.key)["rows"]
    manifest = read(PUBLIC / "manifest.json")["case_rows"]
    submitted = read(args.answers)
    require(isinstance(submitted, dict), "答卷须为 JSON 对象")
    require(set(submitted) <= set(key), "答卷含未知题号")
    counts = defaultdict(Counter)
    for row in manifest:
        method = row["method"]
        if args.method and args.method != method:
            continue
        if args.evidence and row["evidence_tier"] != args.evidence:
            continue
        case = row["case_id"]
        packet = read(PUBLIC / row["forms"]["A"]["path"])
        choice = submitted.get(case)
        if choice is None or isinstance(choice, str) and choice.strip() in ("", "弃答"):
            verdict = "abstention"
        elif not isinstance(choice, str) or choice.strip() not in packet["question"]["options"]:
            verdict = "invalid"
        else:
            verdict = "correct" if choice.strip() == key[case]["gold"] else "wrong"
        counts[method][verdict] += 1
    print(json.dumps(counts, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
