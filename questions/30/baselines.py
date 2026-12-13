"""Report control accuracies without exposing any event-level outcome."""
import argparse
from collections import Counter,defaultdict
import json
from pathlib import Path
from exam import Panel, PLAN, trial, open_results


def control(panel,key,subset):
    source=trial.read(PLAN.parent/"source_index.json")
    count=Counter()
    group=defaultdict(list)
    for i in subset:
        if set(panel.packets[i]["baseline"]["options"].values())=={"是","否"}:
            count[key[i]]+=1
            group[source[i]["cluster"]].append(int(key[i]=="是"))
    n=sum(count.values())
    return dict(events=n,always_yes=count["是"],always_no=count["否"],
                accounts=len(group),equal_account_yes=sum(sum(v)/len(v) for v in group.values())/len(group) if n else None)


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("--opening",type=Path)
    args=cli.parse_args()
    panel=Panel()
    plan=panel.freeze()
    trial.require(trial.canon(plan)==PLAN.read_bytes(),"Manifest changed")
    units=[r["event_id"] for r in plan["text_rows"] if r["track"]=="native"]
    arity=Counter(len(panel.packets[i]["baseline"]["options"]) for i in units)
    report=dict(arity=dict(arity),random_choice=sum(n/k for k,n in arity.items())/len(units))
    checks=plan["checks"]
    report["own_table"]=dict(any_card=sum(c["with_own_reference"]>0 for c in checks.values()),
                          every_card_at_least_one=sum(c["with_own_reference"]==c["cards"] for c in checks.values()),
                          every_school_at_every_card=sum(c["with_all_own_references"]==c["cards"] for c in checks.values()),
                          positions=sum(c["with_own_reference"] for c in checks.values()))
    if args.opening:
        key=open_results(args.opening,plan)
        matches=trial.read(PLAN.parent/"human_reference.json")["eligible_cases"]
        report["yes_no_only"]=control(panel,key,units)
        report["yes_no_historical_subset"]=control(panel,key,matches)
        report["by_position"]={order:dict(Counter(k for i in units
                for k,v in panel.packets[i][order]["options"].items() if key[i]==v))
                for order in trial.VARIANTS}
    print(json.dumps(report,ensure_ascii=False))


if __name__=="__main__":
    main()
