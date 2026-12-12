"""One hundred modern Chinese character readings with matched information controls."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import random
import secrets
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(ROOT))
from field_round17.exam import trial, accuracy, readback, options_for, wire, score
from field_round26.characters import annotate, remove_glyphs
from study_resources.native_wordtell_100.legacy import legacy, private_grades

PLAN = HERE / "manifest.json"
VERSION = "native-wordtell-100-v1"
NATIVE = "native"
EXPECTED = (NATIVE,"glyph_only","question_only")
COHORT = "wordtell100"
require, read = trial.require, trial.read


def once(p, data):
    if p.exists():
        require(p.read_bytes()==trial.canon(data),"Changed artifact")
    else:
        with p.open("xb") as f:
            f.write(trial.canon(data))


def rank(case):
    return trial.sha((VERSION+"|"+case).encode())


def cohort_order(index):
    # Keep the fifty existing cases. Of the new ones, hold out the three
    # changed endpoints. Identities and outcomes are frozen separately.
    return sorted(index, key=lambda i:(index[i]["reserve"],rank(i)))


def papers():
    catalog=read(HERE/"sources_legacy.json")
    records={r["case_id"]:r for r in legacy()}
    index={}
    path=ROOT/"docs/modern100/registry/events.jsonl"
    for line in path.read_text("utf8").splitlines():
        entry=json.loads(line)
        if "wordtell" not in entry["native_methods"] or entry["release"] not in {
               f"field-v0.{n}.0" for n in (9,10,11,25,26)}:
            continue
        case,=entry["case_ids"]
        require(case not in index,"Duplicate case in registry")
        index[case]=entry
    require(len(records)==len(catalog)==25 and records.keys()==catalog.keys(),"Legacy pool changed")
    for n in (25,26):
        folder=ROOT/f"field_round{n}"
        plan=read(folder/"manifest.json")
        require(plan["source_sha256"]==trial.sha((folder/"source_index.json").read_bytes()),
                "Unmatched source file")
        sources=read(folder/"source_index.json")
        for row in read(folder/"cases.json"):
            if row["method"]!="wordtell":
                continue
            i=row["case_id"]
            require(i not in records and sources[i]["method"]==row["method"],"Invalid case")
            if i=="F25Z006":
                # Keep the two original glyphs in their designated fields only.
                row["question"]=("一名男子准备离开当地，分别用两个字问能否与两位心仪对象交往。"
                                 "第一个字来自第一人说的一句玩笑，第二个字与第二人对他的好感有关。"
                                 "此后他与哪位开始交往？")
            records[i]=row
            catalog[i]=sources[i]
    require(index.keys()==records.keys() and len({v["event_id"] for v in index.values()})==103,
            "Word pool changed")
    for i,meta in index.items():
        src=catalog[i]
        require(src["cluster"] in meta["analysis_groups"] and len(records[i]["chart"]["原字"])==1,
                "Unexpected character or cluster "+i)
        meta["analysis_groups"]=[src["cluster"]]
        meta["evidence_layer"]=src["layer"]
        meta["adapted"]=src.get("adapted_scope_or_cutoff",False)
        meta["reserve"]=i.startswith("F26Z") and meta["adapted"]
    return records,index


def source_grades(judge):
    expected=private_grades(judge)
    for n in (25,26):
        frozen=read(ROOT/f"field_round{n}"/"manifest.json")
        raw=(judge/f"field{n}"/"opening.json").read_bytes()
        require(frozen["opening_sha256"]==trial.sha(raw),"Opening differs")
        book=json.loads(raw)
        require(book["version"]==f"field-v0.{n}.0","Wrong opening")
        require(not set(expected).intersection(book["results"]),"Overlapping identifier")
        expected.update(book["results"])
    return expected


def freeze_layout(judge):
    cases,registered=papers()
    expected=source_grades(judge)
    chosen=cohort_order(registered)[:100]
    targets={k:expected[k] for k in chosen}
    location=judge/COHORT/"opening.json"
    location.parent.mkdir(exist_ok=True)
    salt=read(location)["salt"] if location.exists() else secrets.token_hex(32)
    rng=random.Random(salt)
    buckets=defaultdict(list)
    for k in chosen:
        buckets[len(cases[k]["options"])].append(k)
    positions={}
    for n,group in sorted(buckets.items()):
        rng.shuffle(group)
        slots=list(range(n))
        rng.shuffle(slots)
        for j,k in enumerate(group):
            source=list(cases[k]["options"].values())
            truth=source.index(targets[k])
            other=[v for v in range(n) if v!=truth]
            rng.shuffle(other)
            other.insert(slots[j%n],truth)
            positions[k]=other
    once(location,dict(version=VERSION,salt=salt,results=targets))
    once(HERE/"layout.json",dict(order=positions,opening_sha256=trial.sha(location.read_bytes())))


class Panel:
    def __init__(self):
        self.layout=read(HERE/"layout.json")
        self.cases,self.packets={},{}
        cases,index=papers()
        ordered=cohort_order(index)
        self.reserve=ordered[100:]
        require(set(ordered[:100])==self.layout["order"].keys(),"Rank selection mismatch")
        for case in ordered[:100]:
            raw=cases[case]
            meta=index[case]
            ref=annotate(raw)
            views={NATIVE:dict(raw,reference=ref),"glyph_only":raw,
                   "question_only":dict(raw,chart=remove_glyphs(raw["chart"]))}
            for view,packet in views.items():
                identifier=case if view==NATIVE else case+"@"+view
                forms={}
                for order in trial.VARIANTS:
                    options=options_for(raw,self.layout["order"][case],order)
                    forms[order]=dict(packet,options=options)
                    trial.blind(forms[order])
                    require(b"://" not in trial.canon(forms[order]),"Source in paper")
                self.packets[identifier]=forms
                self.cases[identifier]=dict(case_id=identifier,event_id=case,registry_event=meta["event_id"],
                    view=view,track=view,method="wordtell",source_release=meta["release"],
                    scope="adapted" if meta["adapted"] else meta["evidence_layer"],
                    cluster=(meta.get("analysis_groups") or [meta["event_id"]])[0],
                    adjudication_group=COHORT,variants={o:dict(sha256=trial.digest(forms[o]),physical_form=o)
                                                      for o in trial.VARIANTS})
        self.tracks=Counter(r["track"] for r in self.cases.values())
        self.totals=Counter(r["view"] for r in self.cases.values())
        require(self.totals=={method:100 for method in EXPECTED},"Coverage mismatch")

    def paper(self,record,order):
        return self.packets[record["case_id"]][order]

    def freeze(self):
        return dict(edition=VERSION,guide_sha256=trial.sha((ROOT/"field_round26/glyphs.json").read_bytes()),
                    opening_sha256=self.layout["opening_sha256"],reserve=self.reserve,
                    providers={name:list(model) for name,model in trial.MODEL_IDS.items()},
                    original_image_appendix=[],text_rows=[trial.frozen_forms(self,r,trial.PROVIDERS)
                                                          for r in self.cases.values()])


def open_results(path, plan):
    raw = path.read_bytes()
    trial.require(trial.sha(raw) == plan["opening_sha256"], "Wrong external opening")
    opening = json.loads(raw, object_pairs_hook=readback.unique_object)
    trial.require(opening["version"] == VERSION and
                  set(opening["results"]) == {r["event_id"] for r in plan["text_rows"]}, "Wrong scope")
    return opening["results"]


def summarize(panel, plan, receipts, opening=None):
    cohort = COHORT
    registered = {(provider, row["case_id"], order): row for row in plan["text_rows"]
                  for order in trial.VARIANTS for provider in trial.PROVIDERS}
    index = json.loads(receipts.read_bytes(), object_pairs_hook=readback.unique_object)
    records = accuracy.index_rows(index, manifest=trial.sha(PLAN.read_bytes()), cohort=cohort,
                                  registered=registered, fields={"provider", "case_id", "order", "request", "receipt"})
    seen, statuses, selected = set(), {}, {}
    key = open_results(opening, plan) if opening else None
    for unit, record in registered.items():
        if unit not in records:
            statuses[unit] = "not_received"
            continue
        provider, identifier, order = unit
        files = records[unit]
        for field in ("request", "receipt"):
            require((receipts.parent / files[field]).resolve().is_relative_to(receipts.parent.resolve()),
                    "Path outside archive")
        raw = (receipts.parent / files["receipt"]).read_bytes()
        request = (receipts.parent / files["request"]).read_bytes()
        result = readback.normalize(raw, request, panel, plan, identifier, order, provider)
        if result.get("response_id"):
            identity = (provider, result["response_id"])
            trial.require(identity not in seen, "Repeated native response ID")
            seen.add(identity)
        state = result["state"]
        statuses[unit] = accuracy.value(state, result, None)
        if state == "selected":
            selected[unit] = result["option_content"]
        if key is not None and statuses[unit] == "pending_review":
            if state == "selected":
                packet = panel.paper(record, order)
                statuses[unit] = score(packet, selected[unit], key)["status"]
            else:
                statuses[unit] = accuracy.ANSWER_STATES[state]
    reports={}
    for view in EXPECTED:
        subset={k:v for k,v in registered.items() if v["track"]==view}
        reports[view]=accuracy.report_for(subset,statuses,selected,cohort)
    strata={}
    for section in ("prospective","retrospective","adapted"):
        subset={k:v for k,v in registered.items() if v["scope"].startswith(section) and v["track"]==NATIVE}
        if subset:
            strata[section]=accuracy.report_for(subset,statuses,selected,cohort)
    changes=[]
    for provider in trial.PROVIDERS:
        for order in trial.VARIANTS:
            for alt in EXPECTED[1:]:
                comparisons=Counter()
                for case in panel.layout["order"]:
                    first=statuses[provider,case,order]
                    second=statuses[provider,case+"@"+alt,order]
                    if first in accuracy.FINAL and second in accuracy.FINAL:
                        comparisons[{(True,True):"both",(False,False):"neither",
                                     (True,False):"guided_only",(False,True):"control_only"}
                                    [first=="correct",second=="correct"]]+=1
                size=sum(comparisons.values())
                delta=(comparisons["guided_only"]-comparisons["control_only"])/100 if size==100 else None
                changes.append(dict(provider=provider,order=order,control=alt,paired=size,
                                    accuracy_delta=delta,counts=dict(comparisons) if size==100 else None))
    references=read(HERE/"historical.json")
    paired=set(references["eligible_cases"])
    require(paired <= panel.layout["order"].keys() and references["manifest_sha256"]==trial.sha(PLAN.read_bytes()),
            "Unbound comparison")
    history={k:v for k,v in registered.items() if v["track"]==NATIVE and v["event_id"] in paired}
    strata["published_reply_subset"]=accuracy.report_for(history,statuses,selected,cohort)
    return dict(indexed=len(records),scored=key is not None,tracks=reports,
                native_by_evidence=strata,guided_vs_control=changes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("verify", "freeze"):
        setup=actions.add_parser(action)
        if action=="freeze":
            setup.add_argument("--judge",type=Path,required=True)
    for action in ("paper", "lookup", "score", "request", "readback"):
        command = actions.add_parser(action)
        command.add_argument("--case", required=True)
        command.add_argument("--view", default=NATIVE)
        command.add_argument("--order", choices=trial.VARIANTS, default="baseline")
        if action == "score":
            command.add_argument("--answer", required=True)
            command.add_argument("--opening", type=Path, required=True)
        if action in ("request", "readback"):
            command.add_argument("--provider", choices=trial.PROVIDERS, required=True)
        if action == "request":
            command.add_argument("--out", type=Path, required=True)
        if action == "readback":
            command.add_argument("--request", type=Path, required=True)
            command.add_argument("--receipt", type=Path, required=True)
    summary = actions.add_parser("summary")
    summary.add_argument("--receipts", type=Path, required=True)
    summary.add_argument("--opening", type=Path)
    args = parser.parse_args()
    if args.action=="freeze":
        require(args.judge,"Supply a local judge directory")
        freeze_layout(args.judge)
    panel = Panel()
    plan = panel.freeze()
    if args.action == "freeze":
        once(PLAN,plan)
    trial.require(PLAN.read_bytes() == trial.canon(plan), "Frozen panel differs")
    if args.action in ("freeze", "verify"):
        result = {"tracks": panel.tracks, "views": panel.totals, "requests_prepared": len(panel.cases) * 4,
                  "manifest_sha256": trial.sha(PLAN.read_bytes())}
    elif args.action == "summary":
        result = summarize(panel, plan, args.receipts, args.opening)
    else:
        identifier = args.case if args.view == NATIVE else args.case + "@" + args.view
        if identifier not in panel.cases:
            parser.error("Case and view combination unavailable")
        if args.action in ("paper", "lookup", "score"):
            _, result = trial.extract(panel, plan, identifier, args.order)
            if args.action == "lookup":
                result = {k: result[k] for k in ("case_id", "method", "chart", "reference")}
            elif args.action == "score":
                result = score(result, args.answer, open_results(args.opening, plan))
        elif args.action == "request":
            raw = wire(panel, plan, identifier, args.order, args.provider)
            with args.out.open("xb") as file:
                file.write(raw)
            result = {"bytes": len(raw), "sha256": trial.sha(raw)}
        else:
            result = readback.normalize(args.receipt.read_bytes(), args.request.read_bytes(),
                                        panel, plan, identifier, args.order, args.provider)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
