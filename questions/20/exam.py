"""Generate one independently reproducible reading of a modern case."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from material import all_cases, require
from field_round17.exam import trial, accuracy, readback, options_for, wire, score

PLAN = HERE / "manifest.json"
VERSION = "field-v0.20.0"
NATIVE = "native"
TIME = "under_assumed_utc08"
RECORDED = "recorded_hexagram"
COVERAGE = {
    "native": 44, "daliuren": 41, "meihua_time": 41, "qimen_time": 41, "xiaoliuren": 41,
    "najia_time_hexagram": 41, "xiaochengtu_time_hexagram": 41, "taiyi": 24,
    "najia_recorded_hexagram": 12, "xiaochengtu_recorded_hexagram": 12,
}


class Panel:
    def __init__(self):
        self.cases = {}
        self.packets = {}
        sources = trial.read(HERE / "source_index.json")
        layouts = trial.read(HERE / "order.json")
        views, self.checks = all_cases()
        require(set(views) == set(sources) == set(layouts), "Unmatched records")
        require(len({s["url"] for s in sources.values()}) == 44, "Repeated thread")
        for row in trial.read(HERE / "cases.json"):
            case = row["case_id"]
            source = sources[case]
            require(source["case_id"] == case and source["method"] == row["method"] and
                    source["url"].startswith("https://") and source["rights"] and source["date"],
                    "Missing research metadata")
            require((len(views[case]) > 1) == (source["clock_status"] == "utc08_assumed"),
                    "Unexpected transfer")
            for view, detail in views[case].items():
                identifier = case if view == NATIVE else case + "@" + view
                method = row["method"] if view == NATIVE else view
                track = NATIVE if view == NATIVE else RECORDED if view.endswith("_recorded_hexagram") else TIME
                forms = {order: {**row, "method": method, **detail,
                                 "options": options_for(row, layouts[case], order)} for order in trial.VARIANTS}
                require(identifier not in self.cases and b"://" not in trial.canon(forms), "Bad view or URL")
                self.packets[identifier] = forms
                self.cases[identifier] = dict(
                    case_id=identifier, event_id=case, view=view, track=track, method=method,
                    cluster=source["cluster"], scope=source["layer"], source_release=VERSION,
                    adjudication_group="field20",
                    variants={order: dict(sha256=trial.digest(packet), physical_form=order)
                              for order, packet in forms.items()})
        require(Counter(r["view"] for r in self.cases.values()) == COVERAGE, "Changed view population")
        require(all(r.get("same_transmission_branches", True) for r in self.checks.values()),
                "Unexpected transmission branches")
        require({c for c,r in self.checks.items() if r.get("same_ju") is False} == {"F20Q006","F20Q020"},
                "Changed qimen comparison")
        require(sum(r.get("same_hexagram_pair", False) for r in self.checks.values()) == 7,
                "Changed hexagram comparison")

    def paper(self, record, order):
        packet = self.packets[record["case_id"]][order]
        trial.blind(packet)
        return packet

    def freeze(self):
        return {"edition": VERSION, "opening_sha256": trial.read(HERE / "commitment.json")["opening_sha256"],
                "source_sha256": trial.sha((HERE / "source_index.json").read_bytes()),
                "checks": self.checks,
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
    cohort = "field20"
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
    reports = {}
    for track in (NATIVE, RECORDED, TIME):
        subset = {k: v for k, v in registered.items() if v["track"] == track}
        reports[track] = accuracy.report_for(subset, statuses, selected, cohort)
    matched = {row["event_id"] for row in plan["text_rows"] if row["view"] == "taiyi"}
    subset = {k:v for k,v in registered.items() if v["track"] == TIME and v["event_id"] in matched}
    reports["seven_common"] = accuracy.report_for(subset, statuses, selected, cohort)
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
        result = {"native": 44, "recorded_hexagram": 24, "time_comparisons": 270, "requests_prepared": len(panel.cases) * 4,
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
