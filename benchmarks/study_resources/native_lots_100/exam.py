"""One hundred modern Chinese temple-lot inquiries with matched information controls."""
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
from field_round25.lots import annotate

PLAN = HERE / "manifest.json"
VERSION = "native-lots-100-v1"
NATIVE = "native"
EXPECTED = (NATIVE,"verse_only","question_only")
COHORT = "lots100"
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
    def quality(i):
        meta=index[i]
        if meta["adapted"]:
            return 2
        return 0 if meta["evidence_layer"].startswith("prospective") else 1
    return sorted(index, key=lambda i:(quality(i),rank(i)))


def legacy(n):
    folder = ROOT/f"field_round{n}"/"oracles"
    proof = read(folder/"commitment.json")
    require(proof["exam_sha256"]==trial.sha((folder/"exam.json").read_bytes()),"Legacy exam changed")
    records = read(folder/"exam.json")
    lookup = {}
    if n==7:
        lookup_file=folder/"lot_lookup.json"
        expected,=(r["sha256"] for r in read(folder/"PUBLIC_FILES.json")["files"] if r["source"]==lookup_file.name)
        require(trial.sha(lookup_file.read_bytes())==expected,"Legacy lots differ")
        lookup=read(lookup_file)
    for item in records:
        case=item["id"]
        original=item["plate"]
        system=original["签系"]
        detail=lookup.get(case,original)
        lots=[]
        for x in detail["签文"]:
            printed=x.get("干支",x.get("标识"))
            if case=="F08-OR-006":
                name="雷雨师关帝百签"
            elif case=="F08-OR-005" and printed=="亥宮":
                name="观音百签"
            else:
                name="六十甲子签"
            lots.append(dict(lot_number=x["签号"],lot_system=name,stem_branch=printed,
                             verse=x.get("原诗",x.get("传统诗句"))))
        ref=detail.get("版本说明","以所列传统签诗为准。")
        if case=="F08-OR-001":
            ref="原帖记有签号，诗句为同签系通行对照，未逐字核清原图。"
        if case=="F08-OR-006":
            ref="按行天宫版本对照。"
        yield dict(case_id=case,method="lot_oracle",question=item["question"],options=item["options"],
                   chart=dict(lots=lots,channel_as_recorded=system),reference=ref)


def papers():
    index=ROOT/"docs/modern100/registry/events.jsonl"
    editions=(7,8,17,21,24,25)
    registered={}
    for line in index.read_text("utf8").splitlines():
        meta=json.loads(line)
        if (meta["release"] in {f"field-v0.{n}.0" for n in editions}
                and "lot_oracle" in meta["native_methods"]
                and "omikuji" not in meta["source_method_labels"]):
            case,=meta["case_ids"]
            require(case not in registered,"Repeated source")
            registered[case]=meta
    cases={}
    for n in editions:
        if n<=8:
            records=list(legacy(n))
            sources={}
        else:
            folder=ROOT/f"field_round{n}"
            proof=read(folder/"manifest.json")
            require(trial.sha((folder/"source_index.json").read_bytes())==proof["source_sha256"],"Changed sources")
            sources=read(folder/"source_index.json")
            records=read(folder/("oracle.json" if n==17 else "cases.json"))
        for row in records:
            if row["method"]!="lot_oracle":
                continue
            case=row["case_id"]
            require(case in registered and case not in cases and registered[case]["release"]==f"field-v0.{n}.0",
                    "Incorrect registry entry")
            meta=registered[case]
            if n<=8:
                early=case in ("F07-OR-001","F08-OR-001","F08-OR-002")
                meta["evidence_layer"]="prospective_updated_post" if early else "retrospective_first_person"
            else:
                require(meta["evidence_layer"]==sources[case]["layer"],"Wrong evidence")
            meta["adapted"]=sources.get(case,{}).get("adapted_scope_or_cutoff",False)
            require(len(row["chart"]["lots"])>0 and
                    all(len(x["verse"])==4 for x in row["chart"]["lots"]),"No full Chinese poem")
            cases[case]=row
    require(cases.keys()==registered.keys() and len({r["event_id"] for r in registered.values()})==
            len(cases)>=100,"Missing events")
    return cases,registered


def source_grades(judge):
    expected={}
    for n in (7,8):
        src=judge.parent/f"sources/github_publication/field{n:02}_rare/judge/key.json"
        book=read(src)
        original=book["answers" if n==7 else "outcomes"]
        raw=json.dumps(original,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
        proof=read(ROOT/f"field_round{n}/oracles/commitment.json")
        require(trial.sha(bytes.fromhex(book["salt"])+raw)==proof["digest"],"Legacy judge differs")
        for packet in legacy(n):
            case=packet["case_id"]
            expected[case]=packet["options"][original[case]["original"]] if n==7 else original[case]
    for n in (17,21,24,25):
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
            ref=annotate(raw["chart"]["lots"],raw["reference"])
            views={NATIVE:dict(raw,reference=ref), "verse_only":raw,
                   "question_only":dict(raw,chart={},reference="仅根据所给问题与选项作答。")}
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
                    view=view,track=view,method="lot_oracle",source_release=meta["release"],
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
        return dict(edition=VERSION,guide_sha256=trial.sha((ROOT/"field_round25/lines.json").read_bytes()),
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
