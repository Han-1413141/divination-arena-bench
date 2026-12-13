"""Generate one independently reproducible reading of a modern case."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from plates28 import all_cases, require
from field_round17.exam import trial, accuracy, readback, options_for, wire, score

PLAN = HERE / "manifest.json"
VERSION = "field-v0.28.0"
NATIVE = "native"


class Panel:
    def __init__(self):
        self.cases = {}
        self.packets = {}
        sources = trial.read(HERE / "source_index.json")
        layouts = trial.read(HERE / "order.json")
        views, self.checks = all_cases()
        require(set(views) == set(sources) == set(layouts), "Unmatched records")
        identities={(s["posts"]["reveal"]["url"] if "posts" in s else s["url"]) for s in sources.values()}
        require(len(identities)==len(sources), "Repeated event locator")
        for row in trial.read(HERE / "cases.json"):
            case = row["case_id"]
            source = sources[case]
            require(source["case_id"] == case and source["method"] == row["method"] and
                    source["url"].startswith("https://") and source["rights"] and source["date"],
                    "Missing research metadata")
            for view, detail in views[case].items():
                identifier = case if view == NATIVE else case + "@" + view
                method = row["method"] if view == NATIVE else view
                track = NATIVE
                forms = {order: {**row, "method": method, **detail,
                                 "options": options_for(row, layouts[case], order)} for order in trial.VARIANTS}
                require(identifier not in self.cases and b"://" not in trial.canon(forms), "Bad view or URL")
                self.packets[identifier] = forms
                self.cases[identifier] = dict(
                    case_id=identifier, event_id=case, view=view, track=track, method=method,
                    cluster=source["cluster"], scope=source["layer"], source_release=VERSION,
                    adjudication_group="field28",
                    variants={order: dict(sha256=trial.digest(packet), physical_form=order)
                              for order, packet in forms.items()})
        self.totals = Counter(row["view"] for row in self.cases.values())
        self.tracks = Counter(row["track"] for row in self.cases.values())
        require(self.tracks[NATIVE]==len(sources), "Incomplete source coverage")

    def paper(self, record, order):
        packet = self.packets[record["case_id"]][order]
        trial.blind(packet)
        return packet

    def freeze(self):
        return {"edition": VERSION, "opening_sha256": trial.read(HERE / "commitment.json")["opening_sha256"],
                "source_sha256": trial.sha((HERE / "source_index.json").read_bytes()),
                "checks": self.checks, "counts": dict(self.totals),
                "providers": {name: list(model) for name, model in trial.MODEL_IDS.items()},
                "original_image_appendix": [],
                "text_rows": [trial.frozen_forms(self, row, trial.PROVIDERS) for row in self.cases.values()]}


def open_results(path, plan):
    raw = path.read_bytes()
    trial.require(trial.sha(raw) == plan["opening_sha256"], "Wrong external opening")
    opening = json.loads(raw, object_pairs_hook=readback.unique_object)
    trial.require(opening["version"] == VERSION and
                  set(opening["results"]) == {r["event_id"] for r in plan["text_rows"]}, "Wrong scope")
    return opening["results"]


def summarize(panel, plan, receipts, opening=None):
    cohort = "field28"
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
    reports = {"native":accuracy.report_for(registered,statuses,selected,cohort)}
    for scope in sorted({v["scope"] for v in registered.values()}):
        subset={k:v for k,v in registered.items() if v["scope"]==scope}
        reports[scope]=accuracy.report_for(subset,statuses,selected,cohort)
    reference=trial.read(HERE/"human_reference.json")
    comparable=set(reference["eligible_cases"])
    require(trial.sha(PLAN.read_bytes())==reference["manifest_sha256"] and len(comparable)==sum(v["paired"] for v in reference["by_method"].values())
            and comparable<=set(panel.cases),"Unbound historical replies")
    subset={k:v for k,v in registered.items() if v["event_id"] in comparable}
    if subset:
        reports["forum_matched"]=accuracy.report_for(subset,statuses,selected,cohort)
    sources=trial.read(HERE/"source_index.json")
    matched={i for i in comparable if not sources[i]["adapted_scope_or_cutoff"]}
    require(matched==set(reference["same_question_cases"]),"Different response subset")
    if matched:
        reports["same_question"]=accuracy.report_for(
            {k:v for k,v in subset.items() if v["event_id"] in matched},statuses,selected,cohort)
    for name in ("unaltered_event", "at_draw", "adapted", "edited", "opinion", "partial_horizon"):
        def layer(case):
            source=sources[case]
            if source["early_followup"]:
                return "partial_horizon"
            if source["adapted_scope_or_cutoff"]:
                return "adapted"
            if source["reported_impression"]:
                return "opinion"
            if source["layer"] == "reported_condition_at_draw":
                return "at_draw"
            if source.get("prompt_edited"):
                return "edited"
            return "unaltered_event"
        block={k:v for k,v in registered.items() if layer(v["event_id"])==name}
        if block:
            reports[name]=accuracy.report_for(block,statuses,selected,cohort)
    return {"indexed": len(records), "scored": key is not None, "tracks": reports}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("verify", "freeze"):
        actions.add_parser(action)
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
    panel = Panel()
    plan = panel.freeze()
    if args.action == "freeze":
        with PLAN.open("xb") as file:
            file.write(trial.canon(plan))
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
