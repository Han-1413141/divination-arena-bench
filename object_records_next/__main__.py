import argparse
import hashlib
import json
from pathlib import Path
from .records import METHODS, build, lookup, query_record


def main():
    cli = argparse.ArgumentParser(description="读取逐次实测的器物、杯迹、米数、图像标注或录音时段")
    sub = cli.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    sub.add_parser("verify")
    for name in ("build","query","lookup"):
        cmd=sub.add_parser(name)
        cmd.add_argument("--method",required=True,choices=METHODS)
        if name != "lookup":
            cmd.add_argument("--input",required=True,type=Path)
            cmd.add_argument("--material",type=Path,help="据已登记 SHA-256 对照原件")
        if name == "lookup":
            cmd.add_argument("--section",required=True)
            cmd.add_argument("--value")
        if name == "query":
            cmd.add_argument("--field",required=True)
            cmd.add_argument("--where")
            cmd.add_argument("--equals")
    args=cli.parse_args()
    if args.command == "list":
        result = METHODS
    elif args.command == "verify":
        from .verify import verify
        result=verify()
    elif args.command == "lookup":
        result=lookup(args.method,args.section,args.value)
    else:
        inputs=json.loads(args.input.read_text(encoding="utf-8-sig"))
        if args.material is not None:
            with args.material.open("rb") as stream:
                digest = hashlib.sha256()
                for chunk in iter(lambda:stream.read(1048576),b""):digest.update(chunk)
            if digest.hexdigest() != inputs["provenance"].get("material_sha256"):
                raise ValueError("材料摘要与登记不符")
        if args.command == "build":result=build(args.method,inputs)
        else:
            if (args.where is None)!=(args.equals is None):raise ValueError("筛选字段及值须成对提供")
            result=query_record(args.method,inputs,args.field,args.where,args.equals)
    print(json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2))


if __name__=="__main__":
    try:main()
    except (ValueError,KeyError,OSError,TypeError) as exc:
        raise SystemExit(str(exc)) from None
