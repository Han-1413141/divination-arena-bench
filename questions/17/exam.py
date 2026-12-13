"""Offline native and alternative chart papers for the seventeenth modern edition."""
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
VERSION = "field-v0.17.0"
NATIVE = "native"
SECTIONS = {"qimen": 14, "kipper": 13, "oracle": 13, "dice": 12}
TIMED = {"daliuren": 14, "meihua_time": 14, "xiaoliuren": 14, "qimen_time": 14, "taiyi": 8}
LETTERS = "ABCDE"
RULES = trial.read(ROOT / "field_round16/time/validation.json")["rule_versions"]


def options_for(row, indices, order):
    options = row["options"]
    n = len(options)
    trial.require(set(options) == set(LETTERS[:n]) and 2 <= n <= len(LETTERS), "Invalid option labels")
    trial.require(len(set(options.values())) == n and sorted(indices) == list(range(n)), "Invalid order")
    if order == "reordered":
        indices = indices[1:] + indices[:1]
    return {LETTERS[j]: options[LETTERS[index]] for j, index in enumerate(indices)}


def assist(row):
    chart = row["chart"]
    method = row["method"]
    reference = row["reference"]
    if method == "kipper":
        numbers = {n for group in chart["rows"] for n in group} | set(chart["qs"])
        trial.require(numbers == set(map(int, reference["cards"])), "Missing card reference")
    elif method == "qimen":
        palaces = chart["九宫"]
        trial.require(sorted(p["宫数"] for p in palaces) == list(range(1, 10)), "Incomplete chart")
        index = {}
        for field in ("门", "星", "神", "天盘神", "地盘神", "天盘干", "地盘干"):
            lookup = {}
            for palace in palaces:
                value = palace.get(field)
                for label in (value if isinstance(value, list) else [value]):
                    if label:
                        lookup.setdefault(label, []).append(palace["宫数"])
            if lookup:
                index[field] = lookup
        reference = {**reference, "原列标记所在宫数": index,
                     "方位": dict(zip("123456789", ["北", "西南", "东", "东南", "中", "西北", "西", "东北", "南"]))}
    elif method == "lot_oracle":
        trial.require(all(lot.get("lot_number") and lot["lot_system"] and len(lot["verse"]) == 4
                          for lot in chart["lots"]), "Incomplete lot")
    elif method == "ximo_star_marker_shefu":
        trial.require(len(chart["fixed_groups"]) == 2 and len(chart["changed_pair"]) == 2, "Incomplete markers")
    else:
        raise ValueError("Unknown original method")
    return reference


class Panel:
    def __init__(self):
        self.cases = {}
        self.packets = {}
        sources = trial.read(HERE / "source_index.json")
        clocks = trial.read(HERE / "clock.json")
        layouts = trial.read(HERE / "order.json")
        originals = set()
        for group, count in SECTIONS.items():
            rows = trial.read(HERE / (group + ".json"))
            trial.require(len(rows) == count, "Changed group size")
            for row in rows:
                case = row["case_id"]
                source = sources[case]
                trial.require(source["case_id"] == case and source["file"] == group + ".json"
                              and source["method"] == row["method"] and case not in originals,
                              "Repeated case or broken provenance")
                originals.add(case)
                trial.require(source["url"].startswith("https://") and source["date"] and source["rights"],
                              "Missing source metadata")
                forms = {order: {**row, "options": options_for(row, layouts[case], order),
                                 "reference": assist(row)} for order in trial.VARIANTS}
                self.add(case, NATIVE, source, forms)
                if row["method"] == "qimen":
                    transfer = clocks[case]
                    trial.require(transfer["pillars"] == [row["chart"]["四柱"][k] for k in "年月日时"],
                                  "Pillars differ")
                    for method, chart in transfer["charts"].items():
                        aids = {**row["reference"], "rule": RULES[method], "pillars": transfer["pillars"],
                                "time_basis": "按东八区标准时排盘，原帖未明示地点时区。"}
                        view = {order: {**paper, "method": method, "chart": chart, "reference": aids}
                                for order, paper in forms.items()}
                        self.add(case, method, source, view)
        trial.require(originals == set(sources) == set(layouts) and len(originals) == 52,
                      "Unmatched research records")
        trial.require(Counter(r["view"] for r in self.cases.values() if r["view"] != NATIVE) == TIMED,
                      "Clock coverage changed")

    def add(self, case, view, source, forms):
        identifier = case if view == NATIVE else case + "@" + view
        trial.require(identifier not in self.cases and b"://" not in trial.canon(forms), "Bad view or source URL")
        self.packets[identifier] = forms
        self.cases[identifier] = dict(
            case_id=identifier, event_id=case, view=view, track="native" if view == NATIVE else "under_assumed_utc08",
            method=forms["baseline"]["method"], cluster=source["cluster"], scope=source["layer"],
            source_release=VERSION, adjudication_group="field17",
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
    cohort = "field17"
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
    for track in ("native", "under_assumed_utc08"):
        subset = {k: v for k, v in registered.items() if v["track"] == track}
        reports[track] = accuracy.report_for(subset, statuses, selected, cohort)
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
        result = {"native": 52, "time_comparisons": 64, "requests_prepared": len(panel.cases) * 4,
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
