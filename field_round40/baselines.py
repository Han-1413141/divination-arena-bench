"""Stratify Italian binary results by label, evidence and historical comparison set."""
from collections import Counter
from pathlib import Path
import argparse
import json

from exam import HERE, PLAN, Panel, trial, choice

require=trial.require
LABELS=("是","否")


def stats(key, observed, cases):
    cells=sorted(cases)
    require(len(cells)==len(set(cells)) and set(cells)<=key.keys(),"Unrecognized case")
    complete=all(i in observed for i in cells)
    rates={}
    for label in LABELS:
        group=[i for i in cells if key[i]==label]
        count=sum(observed.get(i)==label for i in group)
        rates[label]={"n":len(group),"correct":count if complete else None,
                      "accuracy":count/len(group) if complete and group else None}
    correct=sum(observed.get(i)==key[i] for i in cells)
    both=all(g["n"] for g in rates.values())
    return {"n":len(cells),"available":sum(i in observed for i in cells),
            "correct":correct if complete else None,
            "accuracy":correct/len(cells) if complete and cells else None,
            "by_class":rates,"balanced_accuracy":sum(r["accuracy"] for r in rates.values())/2
            if complete and both else None}


def subsets(panel, participants):
    sources=panel.sources
    return {"all":list(sources),
            "reported_outcome":[i for i,r in sources.items() if r["layer"]=="reported_outcome"],
            "direct_support_for_deck":[i for i,r in sources.items() if r["selection"]=="deck_A"],
            "author_subset":list(participants["self"]),"other_reader_subset":list(participants["other"])}


def archived(path, panel, plan, opening, provider, order):
    # Complete validation includes duplicate IDs and the hashes of all receipt requests.
    choice.summarize(panel, plan, path, opening)
    data=json.loads(path.read_bytes(),object_pairs_hook=choice.readback.unique_object)
    values={}
    for item in data["rows"]:
        case=item["case_id"]
        if case not in panel.sources or item["provider"]!=provider or item["order"]!=order:
            continue
        def raw(name):
            p=(path.parent/item[name]).resolve()
            require(p.is_relative_to(path.parent.resolve()),"Path outside receipt store")
            return p.read_bytes()
        row=choice.readback.normalize(raw("receipt"),raw("request"),panel,plan,case,order,provider)
        status=choice.accuracy.value(row["state"],row,None)
        if status=="pending_review":
            values[case]=row.get("option_content") if row["state"]=="selected" else None
    return values


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--opening",type=Path)
    parser.add_argument("--receipts",type=Path)
    parser.add_argument("--provider",choices=trial.PROVIDERS)
    parser.add_argument("--order",choices=trial.VARIANTS,default="baseline")
    args=parser.parse_args()
    panel=Panel()
    plan=panel.freeze()
    require(trial.canon(plan)==PLAN.read_bytes(),"Different paper")
    meta=trial.read(HERE/"participants.json")
    groups=subsets(panel,meta["eligible_replies"])
    require([len(g)for g in groups.values()]==[6,5,5,4,2],"Roster changed")
    require(all(k in groups["reported_outcome"] for group in ("author_subset","other_reader_subset")
                for k in groups[group]),"Answer-defined label in human benchmark")
    require(len(meta["past"])==2 and "F38IT19095" in meta["past"]["F39IT008"]["prior_ids"],
            "Historic linkage missing")
    # High raw accuracy is possible with no class discrimination.
    demo={str(i):LABELS[int(i>0)] for i in range(6)}
    fixed={i:"否" for i in demo}
    ref=stats(demo,fixed,demo)
    require(ref["accuracy"]==5/6 and ref["balanced_accuracy"]==0.5 and
            stats(demo,{},demo)["accuracy"] is None and
            stats(demo,fixed,["1","3"])["balanced_accuracy"] is None, "Bad denominator handling")
    if not args.opening:
        require(not args.receipts,"A bound key is required for scoring")
        print("Offline grouped controls verified. No participant scores opened.")
        return
    key=choice.open_results(args.opening,plan)
    require(set(key.values())==set(LABELS),"Missing outcome")
    outputs={}
    for name,values in [("always_"+label,{i:label for i in key})for label in LABELS]:
        outputs[name]={group:stats(key,values,indices)for group,indices in groups.items()}
    for name in "AB":
        values={i:panel.packets[i][args.order]["options"][name]for i in key}
        outputs["position_"+name]=stats(key,values,key)
    if args.receipts:
        require(args.provider in trial.PROVIDERS,"Select a provider")
        values=archived(args.receipts,panel,plan,args.opening,args.provider,args.order)
        outputs[args.provider]={group:stats(key,values,indices)for group,indices in groups.items()}
    print(json.dumps(outputs,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
