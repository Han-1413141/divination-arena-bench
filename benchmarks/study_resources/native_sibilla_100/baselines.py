"""Summaries of the released cases and fixed-position accuracy controls."""
from collections import Counter
from pathlib import Path
import argparse
import json
from exam import Panel, open_results, trial, PLAN, papers, HERE


def audit(opening=None):
    panel=Panel()
    plan=panel.freeze()
    trial.require(PLAN.read_bytes()==trial.canon(plan),"Manifest differs")
    cases,index=papers()
    selected=set(panel.layout["order"])
    key=open_results(opening,plan) if opening else None
    n=len(selected)
    control=Counter(len(cases[i]["options"]) for i in selected)
    groups=Counter(index[i]["analysis_groups"][0] for i in selected)
    def metadata(keys):
        keys=sorted(keys)
        packets=[panel.packets[i]["baseline"] for i in keys]
        cards=[card for p in packets for card in p["reference"]["逐张对照"]]
        orientations=Counter(c["orientation"] for c in cards)
        return dict(events=len(keys),events_by_release=Counter(index[i]["release"] for i in keys),
                    recorded_positions=len(cards),orientations=orientations,matched=Counter(c["match"] for c in cards),
                    evidence=Counter(index[i]["evidence_layer"] for i in keys),adapted=sum(index[i]["adapted"] for i in keys),
                    distinct_cards=len({c["id"] for c in cards if c["id"]}),clusters=len({index[i]["analysis_groups"][0] for i in keys}),
                    arity=Counter(len(p["options"]) for p in packets))
    info=dict(selected=metadata(selected),largest_group=max(groups.values()),reserve_count=len(panel.reserve),
              priorities=Counter(index[i]["priority"] for i in selected),
              uniform_random_accuracy=sum(amount/size for size,amount in control.items())/n)
    if key:
        positions={}
        for order in trial.VARIANTS:
            counts=Counter()
            for i in selected:
                label,=(label for label,value in panel.packets[i][order]["options"].items() if key[i]==value)
                counts[label]+=1
            positions[order]=dict(sorted(counts.items()))
        info["fixed_letter_correct"]=positions
    return info


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--opening", type=Path)
    print(json.dumps(audit(parser.parse_args().opening),ensure_ascii=False,sort_keys=True))
