"""研究包的离线命令。"""
import argparse
import json
import sys
from pathlib import Path
if __package__:
    from . import build, METHODS
else:
    # 支持在任意路径保存完整目录后直接执行 __main__.py。
    import importlib
    package_path = Path(__file__).resolve().parent
    sys.path.insert(0,str(package_path.parent))
    __package__ = package_path.name
    api = importlib.import_module(__package__)
    build, METHODS = api.build, api.METHODS

HERE = Path(__file__).resolve().parent

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def main():
    parser = argparse.ArgumentParser(description="查中国历史术数原有条目、盘式或观测条件")
    commands = parser.add_subparsers(dest="command",required=True)
    info = commands.add_parser("list",help="列出可用术数与资料")
    info.add_argument("--method",choices=METHODS)
    run = commands.add_parser("build",help="生成结构化盘面")
    run.add_argument("--method",required=True,choices=METHODS)
    source = run.add_mutually_exclusive_group(required=True)
    source.add_argument("--input",type=Path,help="UTF-8 JSON 事前输入")
    source.add_argument("--stdin",action="store_true",help="读取标准输入的 JSON 对象")
    source.add_argument("--example",action="store_true",help="使用示例表中该方法的输入")
    run.add_argument("--field",help="只返回所指定的顶层盘面字段")
    commands.add_parser("verify",help="检查离线规则与资料，不向模型发题")
    args = parser.parse_args()
    try:
        if args.command == "verify":
            from .verify import verify
            result = verify()
        elif args.command == "list":
            catalog = read_json(HERE / "integration.json")["methods"]
            result = catalog[args.method] if args.method else [{"method":key,"title":catalog[key]["title"],"level":catalog[key]["level"]} for key in METHODS]
        else:
            if args.stdin:
                inputs = json.load(sys.stdin)
            elif args.example:
                inputs = read_json(HERE / "examples.json")[args.method]
            else:
                inputs = read_json(args.input)
            result = build(args.method,inputs)
            if args.field:
                if args.field not in result:
                    raise ValueError("盘面字段不存在，可查 " + "、".join(result))
                result = result[args.field]
        print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    except (KeyError,TypeError,ValueError,OSError) as error:
        parser.exit(2, f"无法完成查询。{error}\n")

if __name__ == "__main__":
    main()
