"""Matched case-by-case clock study. Frozen original requests are reused unchanged."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(ROOT))
from field_round16 import panel as f16
from field_round17 import exam as f17
from field_round20 import exam as f20
from field_round21 import exam as f21
from field_round21.plates21 import supplement
from study_resources.timed_hexagrams.exam import boards, require
from study_resources.clock_matched.compare import file_bytes
import trial
import readback
import accuracy

MODULES={"field16":f16,"field17":f17,"field20":f20,"field21":f21}
PLAN=HERE/"manifest.json"
BASE=("daliuren","xiaoliuren","qimen_time","meihua_time")
EXTENSIONS=("najia_time_hexagram","xiaochengtu_time_hexagram","zhouyi_time_line","jiaoshi_time_pair")
EIGHT=BASE+EXTENSIONS
NINE=EIGHT+("taiyi",)
SEED="modern-clock-v2-primary-2026-12-12"


def supplement_missing(packets, native):
    plc=packets["meihua_time"]["baseline"]
    chart=plc["chart"]
    base, changed=(chart["hexagrams"][k]["name"] for k in ("base","changed"))
    moving=chart["moving_line"]
    general={k:v for k,v in plc["reference"].items() if k not in ("rule","依据")}
    pillars=general.get("pillars",general.get("钟时四柱按年月日时"))
    if isinstance(pillars,dict):
        pillars=[pillars[k] for k in ("year","month","day","hour")]
    require(pillars and len(pillars)==4, "Missing pillars")
    plates=supplement(base,changed,moving,general,False)
    for key,board in boards(base,changed,moving,pillars).items():
        rule="按年月日时取一爻动卦。" + ("依月日装纳甲。" if key.startswith("najia") else "本、变及各自互卦排入八宫。")
        plates[key]=dict(chart=board,reference=dict(general,本卦=base,动爻=moving,变卦=changed,取法=rule))
    for view,detail in plates.items():
        if view in packets:
            require(trial.canon(packets[view]["baseline"]["chart"])==trial.canon(detail["chart"]),
                    "Original plate and independent calculation differ")
        else:
            packets[view]={order:{**source,**detail,"method":view} for order,source in native.items()}


def rank(case):
    return sha256((SEED+"|"+case).encode()).hexdigest()


def choose(events,methods):
    eligible=[case for case,row in events.items() if case!="F17Q002" and set(methods)<=set(row["views"])]
    by_cluster={}
    for case in sorted(eligible,key=rank):
        by_cluster.setdefault(events[case]["cluster"],case)
    return sorted(by_cluster.values(),key=rank)


class Panel:
    def __init__(self):
        self.packets={}
        self.cases={}
        self.editions={}
        self.events={}
        self.originals={}
        for edition,module in MODULES.items():
            panel=module.Panel()
            manifest=panel.freeze()
            require(trial.canon(manifest)==module.PLAN.read_bytes(), "Original freeze differs")
            self.editions[edition]=trial.sha(module.PLAN.read_bytes())
            frozen={row["case_id"]:row for row in manifest["text_rows"]}
            for row in panel.cases.values():
                if row["view"]!="meihua_time":
                    continue
                case=row["event_id"]
                require(case not in self.events,"Repeated source case")
                native=panel.packets[case]
                packets={view:panel.packets[case+"@"+view] for view in NINE if case+"@"+view in panel.packets}
                original=set(packets)
                supplement_missing(packets,native)
                require(set(BASE)<=set(packets),"Incomplete comparison")
                if panel.cases[case]["method"]=="qimen":
                    packets["qimen"]=native
                    original.add("qimen")
                self.events[case]=dict(edition=edition,cluster=row["cluster"],native=panel.cases[case]["method"],
                                       views=sorted(packets))
                for view,forms in packets.items():
                    identifier=case if view=="qimen" else case+"@"+view
                    for order,paper in forms.items():
                        require(all(paper[k]==native[order][k] for k in ("case_id","question","options")),
                                "Different underlying case")
                        require(paper["method"]==view and b"://" not in trial.canon(paper),"Invalid recipient")
                    self.packets[identifier]=forms
                    self.cases[identifier]=dict(case_id=identifier,event_id=case,view=view,method=view,
                        cluster=row["cluster"],batch=edition,reused=view in original,
                        source_release=row["source_release"],adjudication_group=row["adjudication_group"],
                        variants={order:dict(physical_form=order,sha256=trial.digest(form))
                                  for order,form in forms.items()})
                    if view in original:
                        self.originals[identifier]=frozen[identifier]["forms"]
        eight=choose(self.events,EIGHT)
        nine=choose(self.events,NINE)
        require(len(eight)>=100, "Not enough independent groups for a hundred")
        originals=sorted(case for case,item in self.events.items() if item["native"]=="qimen")
        require(len(originals)==100, "Native qimen count differs")
        self.cohorts={"native_qimen100":dict(events=originals,methods=("qimen",)),
                      "qimen_replay100":dict(events=originals,methods=("qimen","qimen_time")),
                      "fixed100":dict(events=eight[:100],methods=EIGHT),
                      "eight_all_clusters":dict(events=eight,methods=EIGHT),
                      "nine_with_taiyi":dict(events=nine,methods=NINE)}

    def paper(self,record,order):
        packet=self.packets[record["case_id"]][order]
        trial.blind(packet)
        return packet

    def freeze(self):
        rows=[]
        for key in sorted(self.cases):
            item=trial.frozen_forms(self,self.cases[key],trial.PROVIDERS)
            if key in self.originals:
                for order,record in self.originals[key].items():
                    form=item["forms"][order]
                    require(all(form[k]==record[k] for k in ("paper_sha256","provider_requests")),
                            "Prior case must reuse the exact original bytes")
            rows.append(item)
        return dict(edition="clock-matched-v2",seed=SEED,source_manifests=self.editions,
                    providers=trial.MODEL_IDS,events=self.events,cohorts=self.cohorts,text_rows=rows,
                    original_image_appendix=[])


def get_keys(folder):
    results={}
    for edition,module in MODULES.items():
        scorer=f16.exam if module is f16 else module
        book=scorer.open_results(folder/edition/"opening.json",trial.read(scorer.PLAN))
        require(not (results.keys() & book.keys()), "Keys from different editions overlap")
        results.update(book)
    return results


def summarize(panel,plan,archive,judge=None):
    lookup={row["case_id"]:row for row in plan["text_rows"]}
    units={(p,key,o):row for key,row in lookup.items() for o in trial.VARIANTS for p in trial.PROVIDERS}
    records=accuracy.index_rows(json.loads(archive.read_bytes(),object_pairs_hook=readback.unique_object),
            manifest=trial.sha(PLAN.read_bytes()),cohort="clock-matched-v2",registered=units,
            fields={"provider","case_id","order","request","receipt"})
    keys=get_keys(judge) if judge else None
    statuses={key:"not_received" for key in units}
    identities=set()
    selected={}
    for unit,record in records.items():
        provider,key,order=unit
        raw=file_bytes(archive.parent,record["receipt"])
        request=file_bytes(archive.parent,record["request"])
        result=readback.normalize(raw,request,panel,plan,key,order,provider)
        if result.get("response_id"):
            rid=provider,result["response_id"]
            require(rid not in identities,"Repeated native response ID")
            identities.add(rid)
        state=result["state"]
        statuses[unit]=accuracy.value(state,result,None)
        if state=="selected":
            selected[unit]=result["option_content"]
        if keys and statuses[unit]=="pending_review":
            statuses[unit]=f17.score(panel.paper(lookup[key],order),selected[unit],keys)["status"] if state=="selected" else accuracy.ANSWER_STATES[state]
    reports={}
    for label,cohort in plan["cohorts"].items():
        subset={k:r for k,r in units.items() if r["event_id"] in cohort["events"] and r["view"] in cohort["methods"]}
        reports[label]=accuracy.report_for(subset,statuses,selected,label)
    return dict(indexed=len(records),results=reports)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("freeze","verify","list","paper","lookup","request","summary"))
    cli.add_argument("--cohort",choices=("native_qimen100","qimen_replay100","fixed100","eight_all_clusters","nine_with_taiyi"),default="fixed100")
    cli.add_argument("--case")
    cli.add_argument("--method",choices=NINE+("qimen",))
    cli.add_argument("--order",choices=trial.VARIANTS,default="baseline")
    cli.add_argument("--provider",choices=trial.PROVIDERS)
    cli.add_argument("--out",type=Path)
    cli.add_argument("--judge",type=Path)
    cli.add_argument("--receipts",type=Path)
    args=cli.parse_args()
    panel=Panel()
    plan=panel.freeze()
    raw=trial.canon(plan)
    if args.action=="freeze":
        with PLAN.open("xb") as file:
            file.write(raw)
    require(PLAN.read_bytes()==raw,"Matched plan changed")
    cohort=plan["cohorts"][args.cohort]
    if args.action in ("verify","freeze"):
        result={"events":len(panel.events),"reused":len(panel.originals),"all":len(panel.cases),
                "manifest_sha256":trial.sha(raw),"cohorts":{k:len(v["events"]) for k,v in panel.cohorts.items()}}
        if args.judge:
            keys=get_keys(args.judge)
            for forms in panel.packets.values():
                for paper in forms.values():
                    require(sum(f17.score(paper,c,keys)["status"]=="correct" for c in paper["options"])==1,
                            "Non-unique answer")
            result["checked_answer_forms"]=len(panel.packets)*2
    elif args.action=="list":
        result=cohort
    elif args.action=="summary":
        if not args.receipts:
            cli.error("Specify the receipt index")
        result=summarize(panel,plan,args.receipts,args.judge)
    else:
        if args.case not in cohort["events"] or args.method not in cohort["methods"]:
            cli.error("Case or method outside selected cohort")
        key=args.case if args.method=="qimen" else args.case+"@"+args.method
        if args.action=="request":
            if not args.provider or not args.out:
                cli.error("Specify provider and output path")
            payload=f17.wire(panel,plan,key,args.order,args.provider)
            with args.out.open("xb") as f:
                f.write(payload)
            result={"sha256":trial.sha(payload),"reused":key in panel.originals}
        else:
            _,result=trial.extract(panel,plan,key,args.order)
            if args.action=="lookup":
                result={k:result[k] for k in ("case_id","method","chart","reference")}
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
