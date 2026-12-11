"""List events with complete charts for both methods and bind the common targets to a digest."""
import argparse
import hashlib
import json
from pathlib import Path
import bench
from paired import Paired

ROOT=Path(__file__).resolve().parent

def available(method):
    if method in bench.METHODS:
        cases={}
        for spec in bench.read(ROOT/"editions.json")["editions"]:
            for case,row in bench.Edition(ROOT/spec["root"]).index.items():
                if row["method"]==method:
                    cases[case]=tuple(row["qids"])
        return cases
    return {case:tuple(row["qids"]) for case,row in Paired(method).index.items()}

def intersect(left,right):
    bench.check(left!=right,"比较需要两种不同方法")
    left_cases,right_cases=available(left),available(right)
    common=sorted(set(left_cases)&set(right_cases))
    bench.check(all(left_cases[c]==right_cases[c] for c in common),"同一事件的事实目标发生变化")
    cells=[(case,qid) for case in common for qid in left_cases[case]]
    raw=json.dumps([left,right,cells],ensure_ascii=False,separators=(",",":")).encode()
    return cells,{"methods":[left,right],"available_events":{left:len(left_cases),right:len(right_cases)},
                  "shared_events":len(common),"shared_slots":len(cells),"case_ids":common,
                  "ordered_pair_sha256":hashlib.sha256(raw).hexdigest()}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("left");p.add_argument("right")
    p.add_argument("--counts-only",action="store_true")
    args=p.parse_args()
    _,result=intersect(args.left,args.right)
    if args.counts_only:result.pop("case_ids")
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
