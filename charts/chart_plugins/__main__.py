import argparse
import json
import sys
from pathlib import Path
from . import build, registry


def main():
    parser = argparse.ArgumentParser(description="公开排盘工具")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list")
    work = commands.add_parser("build")
    work.add_argument("--method", required=True)
    work.add_argument("--input", type=Path, help="单例 JSON 输入文件，忽略时从标准输入读取")
    commands.add_parser("verify")
    args = parser.parse_args()
    if args.command == "list":
        result = registry()
    elif args.command == "verify":
        from .verify import verify

        result = verify()
    else:
        raw = args.input.read_bytes() if args.input is not None else sys.stdin.buffer.read()
        result = build(args.method, json.loads(raw.decode("utf-8-sig")))
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, ImportError, OSError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(2)
