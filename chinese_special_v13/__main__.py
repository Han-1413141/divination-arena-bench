"""离线排盘、轮相编号查询、金口诀校勘及验证。"""
import argparse
import json
from pathlib import Path
from . import METHODS,build,lookup

def main():
    p=argparse.ArgumentParser(description=__doc__)
    commands=p.add_subparsers(dest="command",required=True)
    commands.add_parser("list")
    b=commands.add_parser("build")
    b.add_argument("--method",required=True,choices=METHODS)
    b.add_argument("--input",type=Path,required=True)
    q=commands.add_parser("lookup")
    q.add_argument("--method",choices=["zhanchamulun"],default="zhanchamulun")
    q.add_argument("--number",type=int,required=True)
    commands.add_parser("compare",help="仅编者校勘金口诀古本，保留全部同异")
    commands.add_parser("verify")
    args=p.parse_args()
    if args.command=="list":result=METHODS
    elif args.command=="build":result=build(args.method,json.loads(args.input.read_text(encoding="utf-8-sig")))
    elif args.command=="lookup":result=lookup(args.method,args.number)
    elif args.command=="compare":
        from .collate import compare
        result=compare()
    else:
        from .verify import verify
        result=verify()
    print(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False))

if __name__=="__main__":
    try:main()
    except (ValueError,KeyError,OSError,TypeError) as exc:
        raise SystemExit(str(exc)) from None
