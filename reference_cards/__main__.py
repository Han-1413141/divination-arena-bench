"""python -m reference_cards list|card|unit。"""
import argparse
import json
from pathlib import Path
import sys
from . import card_entry, explain_unit, inventory, resolve_method, marseille, thoth, MOON_WORDS


def main():
    parser=argparse.ArgumentParser(description="逐张查牌或解释单个已成牌阵。")
    cmds=parser.add_subparsers(required=True,dest="cmd")
    listing=cmds.add_parser("list")
    listing.add_argument("method")
    listing.add_argument("--deck")
    card=cmds.add_parser("card")
    card.add_argument("method")
    card.add_argument("name")
    card.add_argument("--orientation",choices=("upright","reversed","not_recorded","not_used","not marked reversed"),default="not_recorded")
    card.add_argument("--deck")
    unit=cmds.add_parser("unit")
    unit.add_argument("file",help="已核单案 JSON，或 - 从标准输入读取")
    unit.add_argument("--question")
    args=parser.parse_args()
    if args.cmd=="list":
        system=resolve_method(args.method)
        if system == "tarot" and marseille.deck_family(args.deck) == "thoth":
            result = thoth.list_cards()
        else:
            result=list(MOON_WORDS) if system=="moon_oracle" else [r["name_zh"] for r in inventory()[0][system].values()]
    elif args.cmd=="card":
        result=card_entry(args.method,args.name,args.orientation,args.deck)
    else:
        supplied=json.load(sys.stdin) if args.file=="-" else json.loads(Path(args.file).read_bytes())
        result=explain_unit(supplied)
        if args.question:
            result["by_question"]={args.question:result["by_question"][args.question]}
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
