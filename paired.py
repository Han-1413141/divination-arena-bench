"""Select only one case and one method. No cross-case tools or hidden outcomes are returned."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import bench

ROOT=Path(__file__).resolve().parent

class Paired:
    def __init__(self,method):
        all_methods=bench.read(ROOT/"paired/index.json")["methods"]
        bench.check(method in all_methods,"未知方法")
        self.method=method
        spec=all_methods[method]
        raw=(ROOT/spec["manifest"]).read_bytes()
        self.sha256=hashlib.sha256(raw).hexdigest()
        bench.check(self.sha256==spec["sha256"],"分卷清单摘要不符")
        self.index={}
        for row in json.loads(raw)["cases"]:
            case=row["event_id"]
            bench.check(case not in self.index and row["method"]==method,"同法重复案件")
            self.index[case]=row
    def unit(self,case):
        row=self.index[case]
        path=(ROOT/row["path"]).resolve()
        bench.check(path.is_relative_to((ROOT/"paired"/self.method).resolve()),"盘路径越界")
        raw=path.read_bytes()
        bench.check(hashlib.sha256(raw).hexdigest()==row["sha256"],"盘摘要不符")
        doc=json.loads(raw)
        bench.check(doc["case_id"]==case and doc["method"]==self.method,"题目或方法不一致")
        return doc
    def paper(self,case):
        doc=self.unit(case)
        report={k:doc[k] for k in ("case_id","method","form","casting","calendar","chart") if k in doc}
        if isinstance(report["form"],dict):
            report["form"]={k:report["form"][k] for k in ("context","instructions","questions") if k in report["form"]}
        bench.public_only(report)
        return report

def verify():
    idx=bench.read(ROOT/"paired/index.json");events=set();counts={}
    originals={}
    registered = bench.read(ROOT/"editions.json")["editions"] + bench.read(ROOT/"supplements.json")["editions"]
    for ed in registered:
        edition=bench.Edition(ROOT/ed["root"])
        for case,row in edition.index.items():
            originals[case]=(row,edition.unit(case)["form"]["questions"])
    for method in idx["methods"]:
        group=Paired(method);qcount=0
        for case,row in group.index.items():
            paper=group.paper(case);base,source_questions=originals[case]
            bench.check(row["source_sha256"]==base["sha256"] and row["qids"]==base["qids"],"原事件、源盘或计分项不匹配")
            bench.check(paper["form"]["questions"]==source_questions,"原问正文、选项或顺序发生变化")
            shown={q["id"] for q in paper["form"]["questions"]}
            bench.check(all(q in shown or (q=="Q_BRANCH" and {"Q5","Q6"}<=shown) for q in row["qids"]),"转盘后漏问")
            events.add(case);qcount+=len(row["qids"])
        spec=idx["methods"][method]
        bench.check((len(group.index),qcount)==(spec["cases"],spec["scored_slots"]),"分卷总题数不符")
        listed={(ROOT/r["path"]).resolve() for r in group.index.values()}
        actual={p.resolve() for p in (ROOT/"paired"/method).glob("*.json") if p.name!="manifest.json"}
        bench.check(listed==actual,"方法目录与登记的案件不符")
        counts[method]={"unique_events":len(group.index),"opportunities":qcount}
    return {"distinct_source_events":len(events),"new_independent_events":0,"per_method":counts}

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="action",required=True)
    sub.add_parser("verify")
    for name in ("list","paper","lookup","score"):
        cmd=sub.add_parser(name);cmd.add_argument("--method",required=True)
        if name in ("paper","lookup"):cmd.add_argument("--case",required=True)
        if name=="lookup":cmd.add_argument("--section",default="all");cmd.add_argument("--value")
        if name=="score":
            cmd.add_argument("--answers",type=Path,required=True);cmd.add_argument("--key",type=Path,required=True)
            cmd.add_argument("--decisions",type=Path)
    args=p.parse_args()
    if args.action=="verify":out=verify()
    else:
        group=Paired(args.method)
        if args.action=="list":out=list(group.index)
        elif args.action=="score":
            out=bench.score(group,bench.read(args.answers),bench.read(args.key),bench.read(args.decisions) if args.decisions else None,
                            method=args.method,scored_methods=(args.method,))
        else:
            paper=group.paper(args.case)
            if args.action=="paper":out=paper
            elif args.section=="all":out=paper["chart"]
            elif args.section=="ten_gods":
                from shared_pillars import by_id
                out=by_id(args.case)["chart"]
            elif args.section in ("calendar","casting") and args.section in paper:out=paper[args.section]
            else:out=paper["chart"][args.section]
            if args.action=="lookup" and args.value is not None:
                out=out[int(args.value)] if isinstance(out,list) else out[args.value]
    print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=="__main__":
    main()
