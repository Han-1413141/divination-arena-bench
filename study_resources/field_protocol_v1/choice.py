"""Generate one independently reproducible reading of a modern case."""
import argparse
from collections import Counter
import json
from pathlib import Path

from study_resources import outcome_groups
from field_round17.exam import trial, accuracy, readback, score
from .common import require, bindings, options_for, validate_paper, protocol_hashes

NATIVE = "native"


class ChoicePanel:
    """A concrete edition provides a directory, facts adapter and fixed expected counts."""
    def __init__(self, directory, adapter, version, cohort, expected):
        self.directory = directory
        self.version = version
        self.cohort = cohort
        self.expected = expected
        self.size = expected[NATIVE]
        self.manifest = directory / "manifest.json"
        self.adapter = adapter
        self.cases = {}
        self.packets = {}
        sources = trial.read(directory / "source_index.json")
        layouts = trial.read(directory / "order.json")
        views, self.checks = adapter.all_cases()
        require(set(views) == set(sources) == set(layouts), "Unmatched records")
        require(len({s["event_id"] for s in sources.values()}) == self.size, "Repeated event")
        self.sources = sources
        for row in trial.read(directory / "cases.json"):
            case = row["case_id"]
            source = sources[case]
            require(source["case_id"] == case and source["method"] == row["method"] and
                    source["url"].startswith("https://") and source["rights"] and source["date"],
                    "Missing research metadata")
            for view, detail in views[case].items():
                identifier = case if view == NATIVE else case + "@" + view
                require(set(detail) <= {"chart", "method", "reference"}, "Changed scoring question")
                method = detail.get("method", row["method"])
                track = view
                forms = {order: {**row, "method": method, **detail,
                                 "options": options_for(row, layouts[case], order)} for order in trial.VARIANTS}
                require(identifier not in self.cases and b"://" not in trial.canon(forms), "Bad view or URL")
                self.packets[identifier] = forms
                self.cases[identifier] = dict(
                    case_id=identifier, event_id=case, view=view, track=track, method=method,
                    cluster=source["cluster"], scope=source["layer"], source_release=version,
                    site=source["site"], origin=source["origin"], respondent=source["respondent"],
                    selection=source["selection"], evidence=source["evidence"],
                    adjudication_group=cohort,
                    variants={order: dict(sha256=trial.digest(packet), physical_form=order)
                              for order, packet in forms.items()})
        self.totals = Counter(row["view"] for row in self.cases.values())
        self.tracks = Counter(row["track"] for row in self.cases.values())
        require(self.tracks == expected and len(sources) == self.size, "Incomplete source coverage")
        require(all(case in self.cases for case in sources), "A principal case is missing")

    def specific_strata(self):
        groups = {src["pool"] for src in self.sources.values()}
        return {group: {k for k,m in self.sources.items() if m["pool"] == group} for group in groups}


    def paper(self, record, order):
        packet = self.packets[record["case_id"]][order]
        trial.blind(packet)
        return packet

    def freeze(self):
        return {"edition": self.version, "protocol": protocol_hashes(),
                "files": bindings(self.directory, ("exam.py","cases.json","order.json",*self.adapter.CHOICE_BINDINGS)), "opening_sha256": trial.read(self.directory / "commitment.json")["opening_sha256"],
                "source_sha256": trial.sha((self.directory / "source_index.json").read_bytes()),
                "checks": self.checks, "counts": dict(self.totals),
                "providers": {name: list(model) for name, model in trial.MODEL_IDS.items()},
                "original_image_appendix": [],
                "text_rows": [forms_for(self,row) for row in self.cases.values()]}


def clean_request(packet, provider):
    payload = {k:v for k,v in packet.items() if k!="case_id"}
    require(set(payload) == {"chart","reference","question","options","method"}, "Unexpected blind field")
    validate_paper(payload, packet['case_id'])
    return trial.request_for(payload,provider)


def forms_for(panel, record):
    result = trial.frozen_forms(panel,record,trial.PROVIDERS)
    for order in trial.VARIANTS:
        packet = panel.paper(record,order)
        result["forms"][order]["provider_requests"] = {
            provider:trial.digest(clean_request(packet,provider)) for provider in trial.PROVIDERS}
    return result


def wire(panel, plan, identifier, order, provider):
    row, packet = trial.extract(panel, plan, identifier, order)
    raw = trial.canon(clean_request(packet,provider))
    require(trial.sha(raw)==row["forms"][order]["provider_requests"][provider],
            "Request does not match the registered bytes")
    return raw


def open_results(path, plan):
    raw = path.read_bytes()
    trial.require(trial.sha(raw) == plan["opening_sha256"], "Wrong external opening")
    opening = json.loads(raw, object_pairs_hook=readback.unique_object)
    trial.require(opening["version"] == plan['edition'] and
                  set(opening["results"]) == {r["event_id"] for r in plan["text_rows"]}, "Wrong scope")
    require(all(isinstance(v,str) and v.strip() for v in opening["results"].values()),"Missing answer content")
    return opening["results"]


def summarize(panel, plan, receipts, opening=None):
    cohort = panel.cohort
    registered = {(provider, row["case_id"], order): row for row in plan["text_rows"]
                  for order in trial.VARIANTS for provider in trial.PROVIDERS}
    index = json.loads(receipts.read_bytes(), object_pairs_hook=readback.unique_object)
    records = accuracy.index_rows(index, manifest=trial.sha(panel.manifest.read_bytes()), cohort=cohort,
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
    for view in panel.expected:
        subset={k:v for k,v in registered.items() if v["track"]==view}
        reports[view]=accuracy.report_for(subset,statuses,selected,cohort)
    strata={}
    for section in sorted({v["scope"] for v in registered.values()}):
        subset={k:v for k,v in registered.items() if v["scope"]==section and v["track"]==NATIVE}
        if subset:
            strata[section]=accuracy.report_for(subset,statuses,selected,cohort)
    changes=[]
    for provider in trial.PROVIDERS:
        for order in trial.VARIANTS:
            for alt in list(panel.expected)[1:]:
                pairs = {}
                for case, source in panel.cases.items():
                    if source["view"] != NATIVE or case + "@" + alt not in panel.cases:
                        continue
                    method = panel.cases[case + "@" + alt]["method"]
                    pairs.setdefault((source["method"], method), []).append(case)
                for (principal, comparison), ids in sorted(pairs.items()):
                    comparisons = Counter()
                    for case in ids:
                        first = statuses[provider, case, order]
                        second = statuses[provider, case + "@" + alt, order]
                        if first in accuracy.FINAL and second in accuracy.FINAL:
                            cell = {(True, True): "both", (False, False): "neither",
                                    (True, False): "guided_only", (False, True): "control_only"}
                            comparisons[cell[first == "correct", second == "correct"]] += 1
                    size, planned = sum(comparisons.values()), len(ids)
                    delta = (comparisons["guided_only"] - comparisons["control_only"]) / planned
                    changes.append(dict(provider=provider, order=order, control=alt, paired=size,
                                        method=principal, comparison_method=comparison, planned=planned,
                                        accuracy_delta=delta if size == planned else None,
                                        counts=dict(comparisons) if size == planned else None))
    for field in ("site","origin","selection","evidence"):
        for name in sorted({v[field] for v in registered.values()}):
            subset={k:v for k,v in registered.items() if v[field]==name and v["track"]==NATIVE}
            strata[field+"/"+name]=accuracy.report_for(subset,statuses,selected,cohort)
    extras=panel.specific_strata() if hasattr(panel, "specific_strata") else {}
    for name,eligible in extras.items():
        subset={k:v for k,v in registered.items() if v["track"]==NATIVE and v["event_id"] in eligible}
        require(len(subset)==len(eligible)*len(trial.PROVIDERS)*len(trial.VARIANTS) and subset,
                "Invalid supplemental group")
        strata[name]=accuracy.report_for(subset,statuses,selected,cohort)
    group_accuracy = []
    for method in sorted({r["method"] for r in registered.values()}):
        subset = {k:r for k,r in registered.items() if r["method"] == method}
        summary = outcome_groups.robustness(subset, statuses, accuracy.FINAL, trial.PROVIDERS,
                                            trial.VARIANTS, panel.version, ("cluster","respondent","site"))
        group_accuracy.extend(dict(row, method=method) for row in summary)
    return dict(indexed=len(records),scored=key is not None,tracks=reports,group_accuracy=group_accuracy,
                native_by_evidence=strata,guided_vs_control=changes)

def main(Panel):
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
    PLAN = panel.manifest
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
