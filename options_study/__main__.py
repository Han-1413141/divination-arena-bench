"""出卷和判分均在本地进行。"""
import argparse
import json
from pathlib import Path

import bench
from .position import ROOT, describe, freeze, grade, inventory, open_plan, render, verify_key


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("inventory", help="列出该发行版每种术数实际可换序的题量")
    create = commands.add_parser("freeze", help="生成新的本地计划文件")
    create.add_argument("--edition", required=True, type=Path)
    create.add_argument("--case", action="append", dest="cases")
    create.add_argument("--out", required=True, type=Path)
    for name in ("describe", "template", "paper", "score"):
        sub = commands.add_parser(name)
        sub.add_argument("--plan", required=True, type=Path)
        if name == "paper":
            sub.add_argument("--run", required=True)
        elif name == "score":
            sub.add_argument("--responses", required=True, type=Path)
            sub.add_argument("--key", required=True, type=Path)
            sub.add_argument("--nonce", type=Path)
    args = parser.parse_args()
    if args.action == "inventory":
        result = inventory()
    elif args.action == "freeze":
        folder = (ROOT / args.edition).resolve()
        bench.check(folder.is_relative_to(ROOT), "请选择仓库内的发行分卷")
        plan = freeze(bench.Edition(folder), args.cases)
        with args.out.open("x", encoding="utf8", newline="\n") as stream:
            json.dump(plan, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        result = {"plan_sha256": bench.digest(plan), "by_method": describe(plan)}
    else:
        plan, edition = open_plan(args.plan)
        if args.action == "paper":
            result = render(plan, edition, args.run)
        elif args.action == "describe":
            result = {"plan_sha256": bench.digest(plan), "by_method": describe(plan)}
        elif args.action == "template":
            result = {"plan_sha256": bench.digest(plan), "runs": {
                run: {"paper_sha256": spec["paper_sha256"], "status": "unsubmitted", "answers": {}}
                for run, spec in plan["runs"].items()}}
        else:
            key = verify_key(edition, args.key, args.nonce or args.key.with_name("scorebook_nonce.bin"))
            result = grade(plan, edition, bench.read(args.responses), key)
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
