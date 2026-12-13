"""检索占卜题库、查看来源，离线运行预排盘和评分程序。"""
from __future__ import annotations

import argparse
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
from evaluation import layout, overview


def run_script(script, parameters, directory):
    supplied = Path(script)
    if supplied.is_absolute() or ".." in supplied.parts or supplied.suffix != ".py":
        raise ValueError("请输入仓库内的 Python 脚本路径")
    literal = supplied.as_posix()
    if literal in ("overview.py", "evaluation/overview.py"):
        return subprocess.call([sys.executable, "-B","-X","utf8",
                                str(layout.ROOT/"evaluation/overview.py"), *parameters])
    name = layout.legacy_path(literal) or literal
    current = layout.ROOT/layout.public_path(name)
    if not current.is_file() or not current.resolve().is_relative_to(layout.ROOT):
        raise ValueError(f"找不到对应的公开脚本 {script}")
    home = layout.ready(directory)
    if not (home/name).is_file():
        raise ValueError(f"脚本未列入可运行的分卷 {script}")
    return subprocess.call([sys.executable, "-B","-X","utf8",str(home/name),*parameters], cwd=home)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime",type=Path,default=layout.CACHE,help="指定空目录保存兼容副本")
    commands=parser.add_subparsers(dest="command")
    commands.add_parser("list",help="按术数列出现代实占案例数量")
    find=commands.add_parser("find",help="按术数、事件号或题号检索实占案例和知识题")
    find.add_argument("keyword")
    find.add_argument("--limit",type=int,help="限制展示条数")
    find.add_argument("--track",choices=overview.TRACKS,help="选择检索范围，默认先查实占，未命中再查知识卷")
    commands.add_parser("verify",help="核对两套题库的索引、题量和本地链接")
    prepare=commands.add_parser("prepare",help="按冻结路径准备旧版运行目录")
    prepare.add_argument("--refresh",action="store_true",help="从公开文件重新生成已有副本")
    run=commands.add_parser("run",help="离线调用一个分卷的脚本")
    run.add_argument("script")
    run.add_argument("parameters",nargs=argparse.REMAINDER)
    where=commands.add_parser("where",help="把原卷中的相对路径换成当前仓库路径")
    where.add_argument("original")
    args=parser.parse_args()
    try:
        if args.command=="list":
            counts=overview.read(overview.REGISTRY/"counts.json")["events_by_native_method"]
            print("现代实占案例数\t术数\t检索名")
            for key,n in sorted(counts.items(),key=lambda v:(-v[1],v[0])):
                print(f"{n}\t{overview.NAMES[key]}\t{key}")
        elif args.command=="find":
            overview.query(args.keyword,args.limit,args.track)
        elif args.command=="where":
            path=layout.public_path(args.original)
            if not (layout.ROOT/path).exists():
                raise ValueError(f"未收录的路径 {args.original}")
            print(path)
        elif args.command=="verify":
            from evaluation.check_links import check
            print(overview.build())
            check()
        elif args.command=="prepare":
            print(layout.prepare(args.runtime,refresh=args.refresh))
        elif args.command=="run":
            return run_script(args.script,args.parameters,args.runtime)
        else:
            parser.print_help()
    except (ValueError, FileNotFoundError) as exc:
        parser.error(str(exc))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
