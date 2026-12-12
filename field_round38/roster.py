"""Build an answer-blind roster. Diagnose position and training-fold majority using an external opening."""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import argparse
import json
from exam import HERE, PLAN, Panel, open_results, trial
from plates38 import tables

require=trial.require
read=trial.read
FILES=("cases.json","source_index.json","open/cases.json","open/source_index.json",
       "pair.json","reference/guide.json","reference/sources.json","open/rubrics.json",
       "manifest.json","open/manifest.json","new/source_index.json","supplement/cases.json",
       "supplement/source_index.json","supplement/commitment.json")


def cohort():
    sources=read(HERE/"source_index.json")
    open_sources=read(HERE/"open/source_index.json")
    require(sources.keys().isdisjoint(open_sources) and (len(sources),len(open_sources))==(66,34),
            "Choice and open rosters must be disjoint")
    active={**sources,**open_sources}
    fresh=read(HERE/"new/source_index.json")
    extra=read(HERE/"supplement/source_index.json")
    old={"RG-784","RG-319","RG-417","RG-361","RG-592"}
    require(len(extra)==2 and not extra.keys()&active.keys() and len(fresh)==97 and
            fresh=={k:v for k,v in (active|extra).items() if k not in old},"New case register differs")
    require(set(active)-set(fresh)==old and
            all(v["original_release"]=="field-v0.2.0" for k,v in active.items() if k in old),"Legacy mismatch")
    seen=set()
    groups=defaultdict(list)
    authors={}
    spreads=set()
    slots=Counter()
    cases=read(HERE/"cases.json")+read(HERE/"open/cases.json")
    require(len(cases)==100 and {q["case_id"]for q in cases}==set(active),"Repeated input")
    for row in cases:
        case=row["case_id"]
        meta=active[case]
        record,feedback=(meta[role]for role in ("opening","feedback"))
        require(meta["pool"]=="scheduled100" and meta["event_id"] not in seen,"Ineligible or duplicate event")
        require(record["posted"]<feedback["posted"] and
                (not meta["edit"] or meta["edit"]<feedback["posted"]),"Evidence order")
        require(record["url"]!=feedback["url"] and len(record["html_sha256"])==len(feedback["html_sha256"])==64,
                "Missing evidence binding")
        if meta["recorder"]!=meta["respondent"]:
            earlier=meta.get("question_record",meta.get("prior_asker_comment"))
            require(earlier and int(earlier["comment"])<int(feedback["comment"]),"No recorded participation")
        seen.add(meta["event_id"])
        group=meta["cluster"]
        groups[group].append(case)
        for author in meta["analysis_groups"]:
            require(authors.setdefault(author,group)==group,"Account in two clusters")
        chart=row["chart"]
        tables(chart)
        hand=tuple(name for part in chart["positions"] for name in part[1:])
        require(len(hand)==len(set(hand)) and (meta["site"],record["comment"]) not in spreads,"Duplicate card or post")
        spreads.add((meta["site"],record["comment"]))
        for row_flags in chart["orientation"]:
            slots.update(row_flags)
    require(len(groups)==32 and sum(slots.values())==541,"Grouping or card transcription changed")
    # Fit folds by group size alone, before seeing labels. Keep a full site holdout separately.
    folds=[[] for _ in range(5)]
    first=[]
    for group,cases in sorted(groups.items(),key=lambda pair:(-len(pair[1]),pair[0])):
        batch=sorted(cases,key=lambda c:(active[c]["opening"]["posted"],active[c]["opening"]["comment"],c))
        first.append(batch[0])
        min(folds,key=len).extend(batch)
    sites={site:sorted(k for k,v in active.items() if v["site"]==site)for site in sorted({s["site"] for s in active.values()})}
    require(all(len({active[k]["site"]for k in g})==1 for g in groups.values()),"Spanning sites")
    return dict(version="field-v0.38.0",primary={"choice":sorted(sources),"open":sorted(open_sources)},
                card_slots=dict(slots),first_per_cluster=sorted(first),group_folds=folds,site_holdout=sites,
                eligible_history=sorted(old),alternative_chart=read(HERE/"pair.json")["case_id"],
                file_sha256={name:sha256((HERE/name).read_bytes()).hexdigest()for name in FILES})


def baselines(roster,keyfile):
    panel=Panel()
    answers=open_results(keyfile,panel.freeze())
    ids=set(roster["primary"]["choice"])
    require(answers.keys()==ids,"Scope error")
    def crossfit(folds):
        hits=0
        covered=set()
        for test in folds:
            subset=set(test)&ids
            require(not subset&covered and ids-subset,"Overlap or empty train pool")
            freq=Counter(answers[k] for k in ids-subset)
            # Stable UTF-8 tie-break, independent of display order.
            decision=min(freq,key=lambda s:(-freq[s],s))
            hits+=sum(answers[k]==decision for k in subset)
            covered|=subset
        require(covered==ids,"Incomplete holdout")
        return hits
    pos=Counter()
    for case in ids:
        paper=panel.packets[case]["baseline"]
        letter,=(k for k,v in paper["options"].items() if v==answers[case])
        pos[letter]+=1
    require(pos=={"A":33,"B":33},"Order imbalance")
    return dict(n=len(ids),positions=dict(pos),largest_class=max(Counter(answers.values()).values()),
                majority_excluding_group_fold=crossfit(roster["group_folds"]),
                majority_excluding_site=crossfit(roster["site_holdout"].values()))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true")
    parser.add_argument("--opening",type=Path)
    args=parser.parse_args()
    roster=cohort()
    raw=trial.canon(roster)
    target=HERE/"roster100.json"
    if args.write:
        with target.open("xb") as f:
            f.write(raw)
    require(target.read_bytes()==raw,"Roster drift")
    print("100 cases, group-fold sizes",list(map(len,roster["group_folds"])), "archive sites",
          {k:len(v) for k,v in roster["site_holdout"].items()},"roster SHA256",sha256(raw).hexdigest())
    if args.opening:print(json.dumps(baselines(roster,args.opening),ensure_ascii=False))
