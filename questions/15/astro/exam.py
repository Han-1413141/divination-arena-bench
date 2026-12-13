"""Read one anonymized, frozen event in its base or reversed option order."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load_manifest():
    raw = (ROOT / "manifest.json").read_bytes()
    require(digest(raw) == (ROOT / "manifest.sha256").read_text().strip(), "清单摘要不符")
    return json.loads(raw)


def paper(manifest, case, variant):
    require(case in manifest["questions"], "案号不在题卷")
    row = manifest["questions"][case]
    raw = (ROOT / "papers" / (case + ".json")).read_bytes()
    require(digest(raw) == row["sha256"], "单案文件摘要不符")
    output = json.loads(raw)
    require(output["case_id"] == case and output["form"]["question_id"] == row["question_id"], "案号或题号不符")
    if variant == "rotate":
        output["form"]["options"].reverse()
    output["option_order"] = variant
    return output


def verify(manifest):
    rows = manifest["questions"]
    require(len(rows) == len({row["event_group"] for row in rows.values()}), "重复事件")
    require(len(rows) == len({row["question_id"] for row in rows.values()}), "重复事实题")
    require(set(rows) == {item.stem for item in (ROOT / "papers").glob("*.json")}, "单案目录与冻结清单不符")
    for case in rows:
        base = paper(manifest, case, "base")
        reverse = paper(manifest, case, "rotate")
        opts = base["form"].pop("options")
        rotated = reverse["form"].pop("options")
        base.pop("option_order")
        reverse.pop("option_order")
        require(len(opts) == len(set(opts)) == 2 and opts[::-1] == rotated and base == reverse, "换序改变了题意")
    return {"events":len(rows),"option_order_variants":len(rows)*2,"answer_commitment":manifest["answer_commitment"]}


def score(manifest, key_path, case, variant, answer):
    shown = paper(manifest, case, variant)
    raw = key_path.read_bytes()
    require(digest(raw) == manifest["answer_commitment"], "评分册承诺不符")
    key = json.loads(raw)["answers"][case]
    require(key["question_id"] == shown["form"]["question_id"], "评分册题号不符")
    options = shown["form"]["options"]
    if answer in ("A", "B"):
        selected_index = ("A", "B").index(answer)
    else:
        normalized = answer.strip()
        require(normalized in options, "作答须为 A、B 或当前题面的完整选项文字")
        selected_index = options.index(normalized)
    base_index = 1 - selected_index if variant == "rotate" else selected_index
    return {"case_id":case,"question_id":key["question_id"],"option_order":variant,
            "correct":key["correct_base_option"] == base_index}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("verify")
    for action in ("paper", "score"):
        cmd = commands.add_parser(action)
        cmd.add_argument("--case", required=True)
        cmd.add_argument("--variant", choices=("base","rotate"), default="base")
        if action == "score":
            cmd.add_argument("--key", type=Path, required=True)
            cmd.add_argument("--answer", required=True, help="A、B 或完整选项文字")
    args = parser.parse_args()
    manifest = load_manifest()
    if args.command == "verify":
        result = verify(manifest)
    elif args.command == "score":
        result = score(manifest, args.key, args.case, args.variant, args.answer)
    else:
        result = paper(manifest, args.case, args.variant)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
