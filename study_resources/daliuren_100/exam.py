"""One hundred modern original Da Liu Ren charts, one independently answerable fact each."""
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
from field_round16 import exam as old
from field_round17.exam import trial, accuracy, readback, options_for, wire, score
from field_round20 import material
from field_round6.daliuren import bench as sixth

PLAN = HERE / "manifest.json"
VERSION = "native-daliuren-100-v1"
NATIVE = "native"
COHORT = "daliuren100"
require, read = trial.require, trial.read


def once(p, data):
    if p.exists():
        require(p.read_bytes()==trial.canon(data),"Changed artifact")
    else:
        with p.open("xb") as f:
            f.write(trial.canon(data))


def rank(case):
    return trial.sha(("native-daliuren-100-v1|"+case).encode())


def papers():
    index = ROOT/"docs/modern100/registry/events.jsonl"
    registered = {}
    versions = {"v1.8.0"} | {f"field-v0.{n}.0" for n in [6,16,20,21,22]}
    for line in index.read_text("utf8").splitlines():
        meta = json.loads(line)
        if meta["release"] in versions and "daliuren" in meta["native_methods"]:
            case, = meta["case_ids"]
            require(case not in registered,"Repeated source")
            registered[case] = meta
    require(len(registered)==101,"Native eligible pool changed")
    cases = {}
    folder = ROOT/"supplements/daliuren-recorded"
    for row in read(folder/"manifest.json")["cases"]:
        path = folder/row["path"]
        require(trial.sha(path.read_bytes())==row["sha256"],"Old paper mismatch")
        source = read(path)
        q, = source["form"]["questions"]
        case = row["id"]
        require(case==source["case_id"] and q["id"]=="Q1","Invalid legacy chart")
        cases[case] = dict(case_id=case,method="daliuren",chart=source["chart"],
                           reference={"范围":source["form"]["context"]},question=q["prompt"],
                           options=dict(zip("ABCDEF"[:len(q["options"])],q["options"],strict=True)))
    items,_ = sixth.load_exam()
    for case,r in items.items():
        cases[case] = dict(case_id=case,method="daliuren",chart=r["plate"],
                           reference={"取课":"按原记录读取天地盘、四课和三传。"},
                           question=r["question"],options=r["options"])
    old_papers=old.packets()
    require(old.freeze(old_papers)==read(old.PLAN),"Old panel changed")
    for case,pair in old_papers.items():
        if case in registered:
            cases[case]=pair["baseline"]
    for n in (20,21,22):
        folder=ROOT/f"field_round{n}"
        frozen=read(folder/"manifest.json")
        charts={r["case_id"]:r for r in frozen["text_rows"] if r["track"]=="native"}
        source=read(folder/"source_index.json")
        require(frozen["source_sha256"]==trial.sha((folder/"source_index.json").read_bytes()),"Changed source")
        layouts=read(folder/"order.json")
        for row in read(folder/"cases.json"):
            case=row["case_id"]
            if case not in registered:
                continue
            # The native view precedes all optional clock transfers.
            views,_=material.rebuild(row,dict(source[case],clock_status="native_only"))
            packet={**row,**views["native"],"options":options_for(row,layouts[case],"baseline")}
            require(trial.digest(packet)==charts[case]["forms"]["baseline"]["paper_sha256"],
                    "Changed native chart "+case)
            cases[case]=packet
    require(registered.keys()==cases.keys() and len({r["event_id"] for r in registered.values()})==101,
            "Eligibility or event identity changed")
    return cases,registered


def source_grades(judge):
    base="supplements/daliuren-recorded"
    link=read(ROOT/"forms/extended_scorebook_commitments.json")["editions"][base]
    require(trial.sha((ROOT/base/"manifest.json").read_bytes())==link["manifest_sha256"], "Old edition differs")
    holder=judge/"github_release"/link["manifest_sha256"]
    raw=read(holder/"holder_key.json")
    nonce=(holder/"commitment_nonce.bin").read_bytes()
    encoded=json.dumps(raw,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
    require(raw["manifest_sha256"]==link["manifest_sha256"] and len(nonce)==32 and
            trial.sha(nonce+bytes(1)+encoded)==link["commitment"],"Legacy opening changed")
    expected={key:r["Q1"]["expected"] for key,r in raw["cases"].items()}
    folder=judge/"github_publication/field06_chinese"
    items,proof=sixth.load_exam()
    letters=read(folder/"answer_key.json")
    salt=bytes.fromhex((folder/"commitment_salt.txt").read_text("ascii"))
    value=json.dumps(letters,sort_keys=True,separators=(",",":")).encode()
    require(len(salt)==32 and trial.sha(salt+value)==proof["digest"] and letters.keys()==items.keys(),
            "Edition 6 opening differs")
    expected.update({k:items[k]["options"][v] for k,v in letters.items()})
    for n in (16,20,21,22):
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
    chosen=sorted(registered,key=rank)[:100]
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
        ordered=sorted(index,key=rank)
        self.reserve=ordered[100:]
        require(set(ordered[:100])==self.layout["order"].keys(),"Rank selection mismatch")
        for case in ordered[:100]:
            packet=cases[case]
            meta=index[case]
            choices=list(packet["options"].values())
            layout=self.layout["order"][case]
            require(len(choices)==len(set(choices)) and sorted(layout)==list(range(len(choices))) and
                    2<=len(choices)<=6 and packet["method"]=="daliuren","Choice set differs")
            forms={}
            for order in trial.VARIANTS:
                indices=layout if order=="baseline" else layout[1:]+layout[:1]
                opts={chr(65+j):choices[i] for j,i in enumerate(indices)}
                forms[order]=dict(packet,options=opts)
                trial.blind(forms[order])
                require(b"://" not in trial.canon(forms[order]),"Source in paper")
            self.packets[case]=forms
            self.cases[case]=dict(case_id=case, event_id=case, registry_event=meta["event_id"],
                view=NATIVE, track=NATIVE,method="daliuren",source_release=meta["release"],
                scope=meta.get("evidence_layer","registered_modern_chart"),cluster=(meta.get("analysis_groups") or [meta["event_id"]])[0],
                adjudication_group=COHORT,variants={o:dict(sha256=trial.digest(packet),physical_form="baseline")
                                                  for o in trial.VARIANTS})
        self.tracks={NATIVE:100}
        self.totals=Counter(r["source_release"] for r in self.cases.values())

    def paper(self,record,order):
        return self.packets[record["case_id"]][order]

    def freeze(self):
        return dict(edition=VERSION,opening_sha256=self.layout["opening_sha256"],reserve=self.reserve,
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
    reports = {NATIVE:accuracy.report_for(registered,statuses,selected,cohort)}
    return {"indexed": len(records), "scored": key is not None, "tracks": reports}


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
