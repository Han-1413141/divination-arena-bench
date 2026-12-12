"""Single-case chart comparisons and offline direct-API request / receipt checks."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "study_resources/mixed_fact_trial")]
import exam
import trial
import readback
import accuracy

PLAN = HERE / "panel.json"
CLOCK = HERE / "time"
NATIVE = "native"


class Panel:
    def __init__(self):
        original = exam.packets()
        public = exam.freeze(original)
        exam.require(public == exam.read(exam.PLAN), "Different original forms")
        clocks = exam.read(CLOCK / "validation.json")
        self.cases = {}
        self.packets = {}
        for case, forms in original.items():
            row = public["rows"][case]
            self.add(case, NATIVE, row, forms)
            if case not in clocks["cases"]:
                continue
            info = clocks["cases"][case]
            raw = (CLOCK / info["chart_path"]).read_bytes()
            trial.require(trial.sha(raw) == info["chart_sha256"], "Changed comparison chart")
            charts = json.loads(raw)
            trial.require(charts["cohort"] == "under_assumed_utc08" and charts["case_id"] == case,
                          "Invalid time cohort")
            for method, chart in charts["charts"].items():
                variants = {}
                for order, form in forms.items():
                    reference = {"rule": clocks["rule_versions"][method],
                                 "zone_note": "按东八区换算，原始地点时区未获确认。",
                                 "pillars": form["chart"]["pillars"]}
                    variants[order] = {**form, "method": method, "chart": chart, "reference": reference}
                self.add(case, method, row, variants)
        trial.require(len(self.cases) == 69 and len(original) == 26, "Changed transfer coverage")

    def add(self, case, view, row, variants):
        # The lookup identifier includes the chart view. The real event ID never changes.
        identifier = case if view == NATIVE else case + "@" + view
        trial.require(identifier not in self.cases, "Duplicate view")
        track = "native" if view == NATIVE else "under_assumed_utc08"
        self.cases[identifier] = {
            "case_id": identifier, "event_id": case, "method": variants["baseline"]["method"],
            "track": track, "view": view, "cluster": row["cluster"], "scope": row["scope"],
            "source_release": exam.VERSION, "adjudication_group": "field16",
            "variants": {order: {"sha256": trial.digest(packet), "physical_form": order}
                         for order, packet in variants.items()}}
        self.packets[identifier] = variants

    def paper(self, record, order):
        result = self.packets[record["case_id"]][order]
        trial.blind(result)
        return result

    def freeze(self):
        return {"edition": exam.VERSION, "source_manifest": trial.sha(exam.PLAN.read_bytes()),
                "providers": {key: list(v) for key, v in trial.MODEL_IDS.items()},
                "original_image_appendix": [],
                "text_rows": [trial.frozen_forms(self, record, trial.PROVIDERS)
                              for record in self.cases.values()]}


def wire(panel, plan, identifier, order, provider):
    row, packet = trial.extract(panel, plan, identifier, order)
    request = trial.request_for(packet, provider)
    raw = trial.canon(request)
    trial.require(trial.sha(raw) == row["forms"][order]["provider_requests"][provider],
                  "Request does not match the registered bytes")
    return raw


def summarize(panel, plan, receipts, opening=None):
    cohort = "field16"
    registered = {(provider, row["case_id"], order): row for row in plan["text_rows"]
                  for order in trial.VARIANTS for provider in trial.PROVIDERS}
    index = json.loads(receipts.read_bytes(), object_pairs_hook=readback.unique_object)
    records = accuracy.index_rows(index, manifest=trial.sha(PLAN.read_bytes()), cohort=cohort,
                                  registered=registered, fields={"provider", "case_id", "order", "request", "receipt"})
    seen, statuses, selected = set(), {}, {}
    key = exam.open_results(opening, exam.read(exam.PLAN)) if opening else None
    for unit, record in registered.items():
        if unit not in records:
            statuses[unit] = "not_received"
            continue
        provider, identifier, order = unit
        files = records[unit]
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
                statuses[unit] = exam.score(packet, selected[unit], key)["status"]
            else:
                statuses[unit] = accuracy.ANSWER_STATES[state]
    reports = {}
    for track in ("native", "under_assumed_utc08"):
        subset = {k: v for k, v in registered.items() if v["track"] == track}
        reports[track] = accuracy.report_for(subset, statuses, selected, cohort)
    return {"indexed": len(records), "scored": key is not None, "tracks": reports}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("verify", "freeze"):
        actions.add_parser(action)
    for action in ("paper", "request", "readback"):
        command = actions.add_parser(action)
        command.add_argument("--case", required=True)
        command.add_argument("--view", default=NATIVE)
        command.add_argument("--order", choices=trial.VARIANTS, default="baseline")
        if action != "paper":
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
        result = {"native": 26, "time_comparisons": 43, "requests_prepared": len(panel.cases) * 4,
                  "manifest_sha256": trial.sha(PLAN.read_bytes())}
    elif args.action == "summary":
        result = summarize(panel, plan, args.receipts, args.opening)
    else:
        identifier = args.case if args.view == NATIVE else args.case + "@" + args.view
        if identifier not in panel.cases:
            parser.error("Case and view combination unavailable")
        if args.action == "paper":
            _, result = trial.extract(panel, plan, identifier, args.order)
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
