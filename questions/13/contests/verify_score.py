"""Verify the answer opening or score a submitted choice without network access."""
import argparse
import hashlib
import hmac
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent
FORMS = ("original", "shuffled")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify(opening_path):
    opening = load(opening_path)
    commitment = load(ROOT / "commitment.json")
    if opening.get("format") != "liuren-field13-opening-v1":
        raise ValueError("未知答案开启格式")
    if not re.fullmatch(r"[0-9a-f]{64}", opening.get("salt", "")):
        raise ValueError("随机盐无效")
    if (commitment.get("algorithm"), commitment.get("canonicalization")) != (
        "sha256", "python-json-ascii-sorted-compact"
    ):
        raise ValueError("未知承诺格式")
    canonical = json.dumps(
        opening, ensure_ascii=True, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    if not hmac.compare_digest(hashlib.sha256(canonical).hexdigest(), commitment["digest"]):
        raise ValueError("答案开启与承诺不匹配")
    chosen_text = set()
    for form in FORMS:
        form_path = ROOT / f"{form}.json"
        paper = load(form_path)
        if hashlib.sha256(form_path.read_bytes()).hexdigest() != opening["form_sha256"][form]:
            raise ValueError(f"{form} 卷文件已变化")
        if paper["id"] != opening["item_id"] or paper["form"] != form:
            raise ValueError(f"{form} 卷标识不匹配")
        chosen_text.add(paper["options"][opening["answers"][form]])
    if len(chosen_text) != 1:
        raise ValueError("两套卷对应的答案含义不一致")
    return opening


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("verify", "score"))
    parser.add_argument("opening", type=Path)
    parser.add_argument("--form", choices=FORMS)
    parser.add_argument("--choice", choices=("A", "B"))
    args = parser.parse_args()
    if args.command == "score" and (args.form is None or args.choice is None):
        parser.error("score 需要 --form 和 --choice")
    try:
        opening = verify(args.opening)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"校验失败：{error}\n")
    if args.command == "verify":
        print("承诺、卷面与答案映射校验通过")
        return
    points = int(args.choice == opening["answers"][args.form])
    print(json.dumps({"item_id": opening["item_id"], "points": points, "max_points": 1}))


if __name__ == "__main__":
    main()


