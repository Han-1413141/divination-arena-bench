"""Separate order check for binary cases. Never replaces the primary paper."""
import argparse
import hashlib
import json
from pilot import Pilot
from bench import check

def variant(case, order):
    pilot=Pilot()
    check(case in pilot.index, "案例不在首测卷")
    paper=pilot.owners[case].paper(case)
    qs=paper["form"]["questions"]
    check(len(qs)==1 and qs[0].get("kind")=="binary","仅适用于二元事实题")
    values=["是","否"] if order=="yes-first" else ["否","是"]
    qs[0]["options"]=values
    paper["form"]["instructions"]="按是非选项回答。"
    return paper,values

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case",required=True)
    p.add_argument("--order",choices=["yes-first","no-first"],required=True)
    p.add_argument("--decode",choices=["A","B","是","否"])
    args=p.parse_args()
    paper,values=variant(args.case,args.order)
    obj=paper
    if args.decode:
        obj={"content":values[ord(args.decode)-65] if args.decode in ("A","B") else args.decode}
    print(json.dumps(obj,ensure_ascii=False,indent=2))
