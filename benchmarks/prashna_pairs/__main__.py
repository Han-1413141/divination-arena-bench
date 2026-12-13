"""离线检查或读取已存的一份印度卜问同案卷。"""
import argparse,json
from . import CASES, METHOD, case_material, verify

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cmd=cli.add_subparsers(dest="command",required=True)
    check=cmd.add_parser("check")
    check.add_argument("--recompute",action="store_true",help="复算两盘及其时地变化范围")
    paper=cmd.add_parser("paper")
    paper.add_argument("case",choices=CASES)
    field=cmd.add_parser("lookup")
    field.add_argument("case",choices=CASES)
    field.add_argument("json_path",help="单案字段路径 JSON，例如 [\"chart\",\"lagna\"]")
    args=cli.parse_args()
    if args.command=="check":
        payload=verify(args.recompute)
    else:
        original,reference=case_material(args.case)
        payload={**original,"reference":reference}
        if args.command=="lookup":
            path=json.loads(args.json_path)
            if type(path) is not list:raise ValueError("查阅路径须为 JSON 数组")
            for key in path:
                if type(payload) is dict and type(key) is str and key in payload:payload=payload[key]
                elif type(payload) is list and type(key) is int and 0<=key<len(payload):payload=payload[key]
                else:raise ValueError("指定字段未载于本案")
    print(json.dumps(payload,ensure_ascii=False,allow_nan=False,indent=2))
if __name__=="__main__":main()

