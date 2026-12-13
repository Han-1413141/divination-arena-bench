"""Single-event Petit Lenormand instrument with native receipts and external judgments."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
from sources import collect, cohort, trial
from field_round18.exam import options_for, score, readback, accuracy

PLAN = HERE / "manifest.json"
VERSION = "native-lenormand-v1"


class Panel:
    def __init__(self):
        self.cases = {}
        self.packets = {}
        papers, registry = collect()
        layouts = trial.read(HERE / "order.json")
        catalog = trial.read(HERE / "catalog.json")
        expected = {case: dict(row, cohort=cohort(row)) for case, row in registry.items()}
        trial.require(expected == catalog and set(papers) == set(layouts), "Changed case set")
        trial.require(Counter(r["cohort"] for r in catalog.values()) ==
                      {"fixed100":100, "same_page_edit":8, "retrospective":8}, "Cohort changed")
        for case, row in papers.items():
            info = catalog[case]
            forms = {order: dict(row, options=options_for(row, layouts[case], order)) for order in trial.VARIANTS}
            self.packets[case] = forms
            self.cases[case] = dict(
                case_id=case, event_id=info["event"], view="native", track=info["cohort"],
                method=row["method"], cluster=info["groups"] or [info["event"]], scope=info["layer"],
                source_release=info["release"], adjudication_group="lenormand116",
                variants={order: dict(sha256=trial.digest(packet), physical_form=order)
                          for order, packet in forms.items()})
            if case.startswith("F19") and info["cohort"] == "fixed100":
                trial.require(len(set(map(len,row["options"].values()))) == 1, "Lengths differ")

    def paper(self, record, order):
        packet = self.packets[record["case_id"]][order]
        trial.blind(packet)
        return packet

    def freeze(self):
        return {"edition": VERSION, "opening_sha256": trial.read(HERE / "commitment.json")["opening_sha256"],
                "source_sha256": trial.sha((HERE / "catalog.json").read_bytes()),
                "providers": {name: list(model) for name, model in trial.MODEL_IDS.items()},
                "original_image_appendix": [],
                "text_rows": [trial.frozen_forms(self, row, trial.PROVIDERS) for row in self.cases.values()]}


def open_results(path, plan):
    raw = path.read_bytes()
    trial.require(trial.sha(raw) == plan["opening_sha256"], "Wrong external opening")
    opening = json.loads(raw, object_pairs_hook=readback.unique_object)
    trial.require(opening["version"] == VERSION and
                  set(opening["results"]) == {r["case_id"] for r in plan["text_rows"]}, "Wrong scope")
    return opening["results"]


def wire(panel, plan, identifier, order, provider):
    row, packet = trial.extract(panel, plan, identifier, order)
    request = trial.request_for(packet, provider)
    raw = trial.canon(request)
    trial.require(trial.sha(raw) == row["forms"][order]["provider_requests"][provider],
                  "Request does not match the registered bytes")
    return raw


def summarize(panel, plan, receipts, opening=None):
    cohort = "lenormand116"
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
            trial.require((receipts.parent / files[field]).resolve().is_relative_to(receipts.parent.resolve()),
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
    reports = {}
    for track in ("fixed100", "same_page_edit", "retrospective"):
        subset = {k: v for k, v in registered.items() if v["track"] == track}
        reports[track] = accuracy.report_for(subset, statuses, selected, cohort)
    for size in (2,3,4):
        subset = {k:v for k,v in registered.items() if v["track"] == "fixed100"
                  and len(panel.packets[k[1]][k[2]]["options"]) == size}
        reports["fixed100_choices_" + str(size)] = accuracy.report_for(subset, statuses, selected, cohort)
    for label, test in {
        "fixed100_without_missing_images": lambda case: not case.startswith(("AC4-", "FC8-", "FC10-", "RV-")),
        "new_22": lambda case: case.startswith("F19"),
    }.items():
        subset = {k:v for k,v in registered.items() if v["track"] == "fixed100" and test(k[1])}
        reports[label] = accuracy.report_for(subset, statuses, selected, cohort)
    for layer in sorted({row["scope"] for row in registered.values()}):
        subset = {k: v for k, v in registered.items() if v["scope"] == layer}
        reports["source_" + layer] = accuracy.report_for(subset, statuses, selected, cohort)
    return {"indexed": len(records), "scored": key is not None, "tracks": reports}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("verify", "freeze", "list"):
        actions.add_parser(action)
    for action in ("paper", "lookup", "score", "request", "readback"):
        command = actions.add_parser(action)
        command.add_argument("--case", required=True)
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
        result = {"fixed100": 100, "additional": 16, "requests_prepared": len(panel.cases) * 4,
                  "manifest_sha256": trial.sha(PLAN.read_bytes())}
    elif args.action == "list":
        result = {group: sorted(k for k,r in panel.cases.items() if r["track"]==group)
                  for group in ("fixed100", "same_page_edit", "retrospective")}
    elif args.action == "summary":
        result = summarize(panel, plan, args.receipts, args.opening)
    else:
        identifier = args.case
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
