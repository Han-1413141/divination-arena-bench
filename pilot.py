"""Use or grade the fixed 100-question paper. The case reader never loads an answer key."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
from bench import Edition, check, read, lookup, score

ROOT = Path(__file__).resolve().parent

class Pilot:
    def __init__(self):
        path = ROOT / "forms/pilot100.json"
        plan = read(path)
        self.sha256 = hashlib.sha256(path.read_bytes()).hexdigest()
        self.index, self.owners = {}, {}
        editions = {}
        for record in plan["cases"]:
            case, folder = record["case"], record["root"]
            location = (ROOT / folder).resolve()
            check(location.is_relative_to(ROOT), "分卷路径越界")
            if folder not in editions:
                editions[folder] = Edition(location)
            src = editions[folder]
            check(case in src.index and case not in self.index, "案号不符或重复")
            original = src.index[case]
            check(all(record[k] == original[k] for k in ("method","sha256","qids")), "冻结案与分卷不符")
            self.index[case] = original
            self.owners[case] = src
        check(sum(len(v["qids"]) for v in self.index.values()) == 100, "百题分母改变")

    def unit(self, case):
        check(case in self.index, "该案不在百题内")
        return self.owners[case].unit(case)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest="command",required=True)
    commands.add_parser("verify")
    for name in ("paper","lookup"):
        cmd=commands.add_parser(name)
        cmd.add_argument("--case",required=True)
        if name=="lookup":
            cmd.add_argument("--section",required=True)
            cmd.add_argument("--value")
    grading=commands.add_parser("score")
    grading.add_argument("--answers",type=Path,required=True)
    grading.add_argument("--key",type=Path,required=True)
    grading.add_argument("--decisions",type=Path)
    args=parser.parse_args()
    pilot=Pilot()
    if args.command=="verify":
        groups={}
        for case,r in pilot.index.items():
            pilot.unit(case)
            g=groups.setdefault(r["method"],{"events":0,"questions":0});g["events"]+=1;g["questions"]+=len(r["qids"])
        result={"manifest_sha256":pilot.sha256,"by_method":groups}
    elif args.command=="paper":
        pilot.unit(args.case);result=pilot.owners[args.case].paper(args.case)
    elif args.command=="lookup":
        result=lookup(pilot.unit(args.case),args.section,args.value)
    else:
        result=score(pilot,read(args.answers),read(args.key),read(args.decisions) if args.decisions else None)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
