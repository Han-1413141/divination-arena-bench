"""Separate order check for binary cases. Never replaces the primary paper."""
import argparse
from pathlib import Path
import json
from pilot import Pilot
from bench import Edition, check, digest

def variant(case, order):
    pilot=Pilot()
    check(case in pilot.index, "案例不在首测卷")
    paper=pilot.owners[case].paper(case)
    qs=paper["form"]["questions"]
    check(len(qs)==1 and qs[0].get("kind")=="binary","仅适用于二元事实题")
    values=["是","否"] if order=="yes-first" else ["否","是"]
    qs[0]["options"]=values
    paper["form"]["instructions"]="按是非选项回答。"
    return paper,values

def rotated_question(edition, case, qid):
    """将指定问的第一个选项移至末尾，其余材料和原卷均保留。"""
    paper = edition.paper(case)
    question = next((q for q in paper["form"]["questions"] if q["id"] == qid), None)
    check(question is not None, "所选问题不在本案中")
    options = question.get("options")
    if options is None and question.get("kind") == "binary":
        options = ["是", "否"]
    check(isinstance(options, list) and len(options) >= 2, "所选问题没有可换序的选项")
    question["options"] = options[1:] + options[:1]
    return {"primary_manifest_sha256": edition.sha256, "variant_sha256": digest(paper), "paper": paper}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True)
    parser.add_argument("--order", choices=["yes-first", "no-first", "rotate"], required=True)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--question")
    parser.add_argument("--decode")
    args = parser.parse_args()
    if args.order == "rotate":
        if args.root is None or args.question is None:
            parser.error("rotate 需要 --root 和 --question")
        result = rotated_question(Edition(args.root), args.case, args.question)
        if args.decode:
            options = next(q["options"] for q in result["paper"]["form"]["questions"] if q["id"] == args.question)
            label = args.decode
            check(len(label) == 1 and "A" <= label <= "Z" and ord(label) - ord("A") < len(options),
                  "请指定本问显示的有效选项字母")
            result["content"] = options[ord(label) - ord("A")]
        return result
    if args.root is not None or args.question is not None:
        parser.error("首测百题的固定换序使用 --case 和 --order，附卷用 rotate")
    paper, values = variant(args.case, args.order)
    if args.decode:
        check(args.decode in ("A", "B", "是", "否"), "无效选项")
        return {"content": values[ord(args.decode) - 65] if args.decode in ("A", "B") else args.decode}
    return paper


if __name__ == "__main__":
    print(json.dumps(main(), ensure_ascii=False, indent=2))
