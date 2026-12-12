"""Check constant semantic choices. No per-question answer leaves the scoring process."""
import argparse
from collections import Counter
from pathlib import Path
import json
from exam import Panel, PLAN, trial, open_results

# The event wording is defined without viewing the outcome.
OCCURRED={"去","见面","露面","出现","打来电话","一起过年","会见面","会","能","按计划完成","来电",
          "谈成","按时办完","批准","主动","成行","拿到了","续办原卡授权","结清","有联系"}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--opening",type=Path)
    args=parser.parse_args()
    panel=Panel()
    plan=panel.freeze()
    trial.require(trial.canon(plan)==PLAN.read_bytes(),"Manifest changed")
    cases={i:r for i,r in panel.cases.items() if r["view"]=="native"}
    positive={}
    for i in cases:
        options=set(panel.packets[i]["baseline"]["options"].values())
        yes,=options&OCCURRED
        positive[i]=yes
    report=dict(count=len(cases),uniform=.5)
    if args.opening:
        key=open_results(args.opening,plan)
        eligible=trial.read(PLAN.parent/"human_reference.json")["eligible_cases"]
        for label,subset in [("all",list(cases)),("comparable",eligible)]:
            hits=sum(key[i]==positive[i] for i in subset)
            report[label]=dict(n=len(subset),event=hits,no_event=len(subset)-hits)
    print(json.dumps(report,ensure_ascii=False))

if __name__=="__main__":
    main()
