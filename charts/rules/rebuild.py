"""按原卦重排以及按农历时间起卦。命令输出 JSON，可从任何目录运行。"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from verify_release import ROOT, verify
from yi_rules import civil_time, from_line_values, from_positions, lunar_time, rebuild, rebuild_native

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest="command",required=True)
    native=commands.add_parser("case",help="读取发行包内的单案原六爻 JSON，检查六行并重排")
    native.add_argument("file",type=Path)
    pair=commands.add_parser("pair",help="从简体卦名或六位二进制卦画重排，初爻在左")
    pair.add_argument("base")
    change=pair.add_mutually_exclusive_group(required=True)
    change.add_argument("--changed",help="之卦名称或六位卦画")
    change.add_argument("--moving",nargs="*",type=int,help="明确记录的动位；不跟数字时表示明载静卦")
    pair.add_argument("--month-branch",help="原月建，供单动爻体用的月气")
    lines=commands.add_parser("lines",help="从初爻向上的六个整数爻值重排")
    lines.add_argument("values",nargs=6,type=int)
    lines.add_argument("--month-branch")
    lunar=commands.add_parser("lunar",help="从农历年支、月、日和时支排时间梅花与小六壬")
    lunar.add_argument("--year-branch",required=True,help="以春节换年的农历年支")
    lunar.add_argument("--month",required=True,type=int)
    lunar.add_argument("--day",required=True,type=int)
    lunar.add_argument("--hour-branch",required=True)
    lunar.add_argument("--leap",action="store_true",help="闰月取同名月份的序数")
    civil=commands.add_parser("civil",help="从带+08:00的公历时刻排两种时间盘，需要 lunar_python==1.4.8")
    civil.add_argument("datetime")
    check=commands.add_parser("verify",help="读取仓库公开原盘及登记视图，核对全部适用案例")
    check.add_argument("--root",type=Path,default=ROOT)
    check.add_argument("--civil",action="store_true",help="另启用已公布公历时刻换算")
    check.add_argument("--details",action="store_true",help="同时输出逐案核验状态")
    args=parser.parse_args(argv)
    if args.command=="case":
        result=rebuild_native(json.loads(args.file.read_bytes()))
    elif args.command=="pair":
        before,after=from_positions(args.base,args.moving) if args.changed is None else (args.base,args.changed)
        result=rebuild(before,after,args.month_branch)
    elif args.command=="lines":
        result=rebuild(*from_line_values(args.values),month_branch=args.month_branch)
    elif args.command=="lunar":
        result=lunar_time(args.year_branch,args.month,args.day,args.hour_branch,args.leap)
    elif args.command=="civil":
        result=civil_time(args.datetime)
    else:
        result=verify(args.root,args.civil)
        if not args.details: result.pop("case_results")
    print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))

if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,KeyError,IndexError,TypeError) as exc:
        print("排盘输入或对照数据有误："+str(exc),file=sys.stderr)
        raise SystemExit(2)
