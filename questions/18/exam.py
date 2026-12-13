"""Single-event Petit Lenormand instrument with native receipts and external judgments."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "study_resources/mixed_fact_trial"))
import accuracy
import readback
import trial

PLAN = HERE / "manifest.json"
VERSION = "field-v0.18.0"
NATIVE = "native"
LETTERS = "ABCD"


def dictionary():
    cards = {}
    path = ROOT / "reference_cards/lenormand_zh.tsv"
    for line in path.read_text("utf-8-sig").splitlines():
        if not line or line.startswith("#"):
            continue
        number, name, meaning, combined = line.split("|")
        cards[str(int(number))] = dict(name_zh=name, meaning_zh=meaning, combination_zh=combined)
    trial.require(len(cards) == 36, "Missing dictionary entries")
    return cards


def options_for(row, indices, order):
    options = row["options"]
    n = len(options)
    trial.require(set(options) == set(LETTERS[:n]) and 2 <= n <= len(LETTERS), "Invalid option labels")
    trial.require(len(set(options.values())) == n and sorted(indices) == list(range(n)), "Invalid order")
    if order == "reordered":
        indices = indices[1:] + indices[:1]
    return {LETTERS[j]: options[LETTERS[index]] for j, index in enumerate(indices)}


class Panel:
    def __init__(self):
        self.cases = {}
        self.packets = {}
        cards = dictionary()
        sources = trial.read(HERE / "source_index.json")
        layouts = trial.read(HERE / "order.json")
        for row in trial.read(HERE / "cases.json"):
            case = row["case_id"]
            source = sources[case]
            trial.require(row["method"] == source["method"] == "petit_lenormand" and
                          source["case_id"] == case and source["url"].startswith("https://")
                          and source["date"] and source["rights"], "Invalid source")
            chart = row["chart"]
            groups = chart["rows"] + chart.get("auxiliary_rows", [])
            numbers = {n for group in groups for n in group} | set(chart.get("jumpers", []))
            lookup = {str(n): cards[str(n)] for n in numbers}
            trial.require(all(len(group) == 3 for group in groups) and len(chart["rows"]) == 1
                          and lookup == row["reference"]["cards"], "Different card or interpretation")
            forms = {}
            for order in trial.VARIANTS:
                options = options_for(row, layouts[case], order)
                forms[order] = {**row, "options": options}
            self.add(case, NATIVE, source, forms)
        trial.require(len(self.cases) == 12 and set(self.cases) == set(sources) == set(layouts),
                      "Unmatched roll")
        trial.require(sorted(Counter(r["cluster"] for r in sources.values()).values()) == [1, 1, 1, 1, 4, 4], "Changed source clusters")

    def add(self, case, view, source, forms):
        identifier = case
        trial.require(identifier not in self.cases and b"://" not in trial.canon(forms), "Bad view or source URL")
        self.packets[identifier] = forms
        self.cases[identifier] = dict(
            case_id=identifier, event_id=case, view=view, track="native",
            method=forms["baseline"]["method"], cluster=source["cluster"], scope=source["layer"],
            source_release=VERSION, adjudication_group="field18",
            variants={order: dict(sha256=trial.digest(packet), physical_form=order) for order, packet in forms.items()})

    def paper(self, record, order):
        packet = self.packets[record["case_id"]][order]
        trial.blind(packet)
        return packet

    def freeze(self):
        return {"edition": VERSION, "opening_sha256": trial.read(HERE / "commitment.json")["opening_sha256"],
                "source_sha256": trial.sha((HERE / "source_index.json").read_bytes()),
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


def score(packet, answer, key):
    case = packet["case_id"]
    values = packet["options"]
    content = values.get(answer.strip(), answer.strip())
    trial.require(key[case] in values.values(), "External judgment not present")
    if content in ("", "弃答"):
        status = "abstained"
    elif content not in values.values():
        status = "invalid"
    else:
        status = "correct" if key[case] == content else "incorrect"
    return {"case_id": case, "status": status}


def wire(panel, plan, identifier, order, provider):
    row, packet = trial.extract(panel, plan, identifier, order)
    request = trial.request_for(packet, provider)
    raw = trial.canon(request)
    trial.require(trial.sha(raw) == row["forms"][order]["provider_requests"][provider],
                  "Request does not match the registered bytes")
    return raw


def summarize(panel, plan, receipts, opening=None):
    cohort = "field18"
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
    for track in ("native",):
        subset = {k: v for k, v in registered.items() if v["track"] == track}
        reports[track] = accuracy.report_for(subset, statuses, selected, cohort)
    for layer in sorted({row["scope"] for row in registered.values()}):
        subset = {k: v for k, v in registered.items() if v["scope"] == layer}
        reports[layer] = accuracy.report_for(subset, statuses, selected, cohort)
    return {"indexed": len(records), "scored": key is not None, "tracks": reports}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("verify", "freeze"):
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
        result = {"native": 12, "requests_prepared": len(panel.cases) * 4,
                  "manifest_sha256": trial.sha(PLAN.read_bytes())}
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
