"""One hundred modern Jinkou readings with matched information controls."""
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
from field_round31.plates31 import views as expand
from urllib.parse import urlsplit
from study_resources import outcome_groups as groups
from study_resources.native_jinkou_100.legacy import legacy, private_grades

PLAN = HERE / "manifest.json"
VERSION = "native-jinkou-100-v1"
NATIVE = "native"
EXPECTED = (NATIVE, "chart_only", "question_only", "daliuren", "daliuren_inferred")
# Reasons depend on provenance or input rules, never on which answer is correct.
RESERVE = {
    "F13-JK-08": "兼用奇门，缺原载完整四柱和月将",
    "F10-JK-001": "原发布只列版面与首屏摘要",
    "F31J021": "日空原记混入天干",
    "F31J024": "日空原记混入天干，回访用爻与首篇说法不同",
    "F31J026": "原答获额外提示，原记用爻与阴阳法不合",
    "F31K005": "先有异术问卦，方位与金口诀原问归期不同",
    "F31N002": "来意只有论坛转述，留作外部核对",
}

COHORT = "jinkou100"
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
    # Explicit input-quality exclusions and a content-independent hash order.
    return sorted(index, key=lambda i:(index[i]["priority"], rank(i)))


def papers():
    catalog=read(HERE/"sources_legacy.json")
    records={r["case_id"]:r for r in legacy()}
    require(len(records)==len(catalog)==34 and records.keys()==catalog.keys(),"Legacy pool changed")
    folder=ROOT/"field_round31"
    plan=read(folder/"manifest.json")
    require(plan["source_sha256"]==trial.sha((folder/"source_index.json").read_bytes()), "Source file differs")
    sources=read(folder/"source_index.json")
    for row in read(folder/"cases.json"):
        i=row["case_id"]
        require(i not in records and sources[i]["method"]==row["method"]=="jinkoujue","Invalid case")
        records[i]=row
        catalog[i]=sources[i]
    index={}
    for line in (ROOT/"docs/modern100/registry/events.jsonl").read_text("utf8").splitlines():
        entry=json.loads(line)
        candidates=[i for i in entry["case_ids"] if i in records]
        if not candidates:
            continue
        i,=candidates
        require(i not in index and "jinkoujue" in entry["native_methods"],"Bad registry record")
        index[i]=entry
    require(index.keys()==records.keys() and len(index)>=100,"Cannot form the complete panel")
    require(len({v["event_id"] for v in index.values()})==len(records),"Repeated event")
    for i, meta in index.items():
        record = catalog[i]
        require(record["cluster"] and records[i]["question"], "Missing cluster or question")
        meta["analysis_groups"] = [record["cluster"]]
        meta["source_group"] = record.get("author_cluster") or record["cluster"]
        if meta["source_group"] == "qinhetang":
            meta["source_group"] = "QHT"
        if record["cluster"].startswith(("F27J-JX-", "F27J-HS-")):
            meta["source_group"] = record["source_cluster"]
        meta["phase"] = record.get("horizon", "旧卷按原题截止")
        meta["origin"] = "prior" if i not in sources else "new"
        meta["evidence_layer"] = record["layer"]
        meta["priority"] = 2 if i in RESERVE else 1
        task = record.get("event_type", record.get("task"))
        meta["event_type"] = {"后续反馈": "后续", "当时或既往事实": "当时或既往"}.get(task,task)
        meta["month_origin"] = "原载" if records[i]["chart"].get("month_general") else "反推"
        meta["site"] = urlsplit(record["url"]).netloc
    require(len(records) - len(RESERVE) == 100 and RESERVE.keys() <= records.keys(),
            "Selection must be explicitly updated for a different pool")
    linked = groups.components({i: ["case:" + r["analysis_groups"][0], "source:" + r["source_group"]]
                                for i, r in index.items() if i not in RESERVE})
    for i, group in linked.items():
        index[i]["linked_group"] = group
    return records,index


def source_grades(judge):
    expected=private_grades(judge)
    frozen=read(ROOT/"field_round31"/"manifest.json")
    raw=(judge/"field31"/"opening.json").read_bytes()
    require(frozen["opening_sha256"]==trial.sha(raw),"Opening differs")
    book=json.loads(raw)
    require(book["version"]=="field-v0.31.0","Wrong opening")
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
        # Assign positions cyclically across the sorted strata and across the overall panel.
        group.sort(key=lambda i:registered[i]['month_origin'])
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
            views=expand(raw)
            for view,packet in views.items():
                identifier=case if view==NATIVE else case+"@"+view
                method = 'daliuren' if view.startswith('daliuren') else raw['method']
                forms={}
                for order in trial.VARIANTS:
                    options=options_for(raw,self.layout["order"][case],order)
                    forms[order]=dict(case_id=case,method=method,question=raw["question"],**packet,options=options)
                    trial.blind(forms[order])
                    require(b"://" not in trial.canon(forms[order]),"Source in paper")
                self.packets[identifier]=forms
                self.cases[identifier]=dict(case_id=identifier,event_id=case,registry_event=meta["event_id"],
                    view=view,track=view,method=method,source_release=meta["release"],
                    scope=meta["evidence_layer"], event_type=meta["event_type"],
                    site=meta["site"], month_origin=meta["month_origin"],
                    linked_group=meta["linked_group"], phase=meta["phase"], origin=meta["origin"],
                    cluster=(meta.get("analysis_groups") or [meta["event_id"]])[0],
                    adjudication_group=COHORT,variants={o:dict(sha256=trial.digest(forms[o]),physical_form=o)
                                                      for o in trial.VARIANTS})
        self.tracks=Counter(r["track"] for r in self.cases.values())
        self.totals=Counter(r["view"] for r in self.cases.values())
        require(self.totals==dict(native=100,chart_only=100,question_only=100,daliuren=65,daliuren_inferred=35),"Coverage mismatch")

    def paper(self,record,order):
        return self.packets[record["case_id"]][order]

    def freeze(self):
        first = {r["event_id"]:r["linked_group"] for r in self.cases.values() if r["view"] == NATIVE}
        return dict(edition=VERSION,one_per_linked_group=groups.one_per_group(first, VERSION),sources_sha256=trial.sha((HERE/"sources_legacy.json").read_bytes()),
                    field_manifest_sha256=trial.sha((ROOT/"field_round31/manifest.json").read_bytes()),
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
    strata = {}
    for field in ("scope", "event_type", "month_origin", "site", "phase", "origin"):
        for section in sorted({v[field] for v in registered.values()}):
            block = {k:v for k,v in registered.items() if v[field] == section and v["track"] == NATIVE}
            if block:
                strata[field + "/" + section] = accuracy.report_for(block, statuses, selected, cohort)
    changes = []
    for provider in trial.PROVIDERS:
        for order in trial.VARIANTS:
            for alt in EXPECTED[1:]:
                comparisons = Counter()
                pairs = [i for i in panel.layout["order"] if i + "@" + alt in panel.cases]
                for case in pairs:
                    first = statuses[provider, case, order]
                    second = statuses[provider, case + "@" + alt, order]
                    if first in accuracy.FINAL and second in accuracy.FINAL:
                        label = {(True, True): "both", (False, False): "neither",
                                 (True, False): "native_only", (False, True): "other_only"}
                        comparisons[label[first == "correct", second == "correct"]] += 1
                size = sum(comparisons.values())
                done = size == len(pairs)
                delta = (comparisons["native_only"] - comparisons["other_only"]) / size if done else None
                changes.append(dict(provider=provider, order=order, control=alt, paired=size,
                                    planned=len(pairs), accuracy_delta=delta,
                                    counts=dict(comparisons) if done else None))
    sensitivity = groups.robustness(registered, statuses, accuracy.FINAL, trial.PROVIDERS,
                                    trial.VARIANTS, VERSION, ("cluster", "linked_group", "site"))
    return dict(indexed=len(records),scored=key is not None,tracks=reports,group_accuracy=sensitivity,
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
