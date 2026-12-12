"""Summarize a frozen trial from retained native receipts and adjudicated choices."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re

import readback
import trial


COHORTS = ("first24", "text100", "image")
FINAL = {"correct", "incorrect", "invalid", "abstained", "refused"}
ANSWER_STATES = {
    "no_answer": "invalid",
    "invalid_format": "invalid",
    "invalid_choice": "invalid",
    "ambiguous_choice": "invalid",
    "abstained": "abstained",
    "refused": "refused",
}


def cases_for(plan, cohort):
    if cohort == "image":
        return plan["original_image_appendix"]
    if cohort == "first24":
        first = set(plan["first_tranche"])
        return [row for row in plan["text_rows"] if row["case_id"] in first]
    return plan["text_rows"]


def index_rows(document, *, manifest, cohort, registered, fields):
    if type(document) is not dict or set(document) != {"manifest_sha256", "cohort", "rows"}:
        raise ValueError("Invalid index envelope")
    if document["manifest_sha256"] != manifest or document["cohort"] != cohort:
        raise ValueError("Archive or adjudication belongs to a different freeze")
    if not isinstance(document["rows"], list):
        raise ValueError("Expected an indexed row list")
    index = {}
    for row in document["rows"]:
        if type(row) is not dict or set(row) != fields:
            raise ValueError("Unexpected row fields")
        key = (row["provider"], row["case_id"], row["order"])
        if key not in registered or key in index:
            raise ValueError("Unknown or repeated trial unit")
        index[key] = row
    return index


def value(entry, receipt, judgment):
    option = receipt.get("option_content")
    if entry in ANSWER_STATES:
        model, _ = trial.MODEL_IDS[receipt["provider"]]
        actual = receipt.get("response_model")
        native_id = receipt.get("response_id")
        if not native_id or not isinstance(actual, str):
            entry = "missing_native_identity"
        elif not re.fullmatch(re.escape(model) + r"(?:-\d{4}-\d{2}-\d{2})?", actual):
            entry = "actual_model_differs"
    eligible = entry == "selected" or entry in ANSWER_STATES
    if not eligible:
        if judgment is not None:
            raise ValueError("Unscorable receipt has a judgment")
        return entry
    if judgment is None:
        return "pending_review"
    if judgment["receipt_sha256"] != receipt["receipt_sha256"]:
        raise ValueError("Judgment is for different receipt bytes")
    if judgment["option_content"] != option:
        raise ValueError("Judged option differs from the original response content")
    allowed = {"correct", "incorrect"} if entry == "selected" else {ANSWER_STATES[entry]}
    if judgment["status"] not in allowed:
        raise ValueError("Judgment contradicts the archived response")
    return judgment["status"]


def report_for(registered, statuses, selected, cohort):
    groups = defaultdict(list)
    pairs = defaultdict(list)
    orders = defaultdict(list)
    for key, row in registered.items():
        provider, case, order = key
        groups[provider, row["method"], order].append(key)
        if cohort != "image" and provider == "astra":
            pairs[row["method"], order].append(case)
        if order == "baseline":
            orders[provider, row["method"]].append(case)
    metrics = []
    for (provider, method, order), keys in sorted(groups.items()):
        counts = Counter(statuses[key] for key in keys)
        final = sum(counts[status] for status in FINAL)
        metrics.append({
            "provider": provider, "method": method, "order": order, "planned": len(keys),
            "finalized": final, "states": dict(sorted(counts.items())),
            "accuracy": counts["correct"] / len(keys) if final == len(keys) else None,
        })
    matching = []
    for (method, order), cases in sorted(pairs.items()):
        both = [case for case in cases if all(
            statuses[provider, case, order] in FINAL for provider in trial.PROVIDERS)]
        outcomes = {(True, True): "both_correct", (False, False): "neither",
                    (True, False): "astra_only", (False, True): "step_only"}
        paired_states = Counter(outcomes[
            statuses["astra", case, order] == "correct",
            statuses["step", case, order] == "correct",
        ] for case in both)
        matching.append({
            "method": method, "order": order, "planned": len(cases), "both_finalized": len(both),
            "outcomes": dict(sorted(paired_states.items())) if len(both) == len(cases) else None,
        })
    rotations = []
    for (provider, method), cases in sorted(orders.items()):
        both = [(selected[provider, case, "baseline"], selected[provider, case, "reordered"])
                for case in cases if all((provider, case, order) in selected for order in trial.VARIANTS)]
        rotations.append({"provider": provider, "method": method, "planned": len(cases),
                          "both_selected": len(both), "same_option_content": sum(a == b for a, b in both)})
    return {"accuracy_by_method": metrics, "matched_same_order": matching, "option_order_check": rotations}


def summarize(receipts_path, judgments_path, cohort):
    corpus = trial.AvailablePapers()
    raw = trial.PLAN.read_bytes()
    plan = json.loads(raw, object_pairs_hook=readback.unique_object)
    sha = trial.sha(raw)
    registered = {}
    for row in cases_for(plan, cohort):
        for order, form in row["forms"].items():
            for provider in form["provider_requests"]:
                registered[provider, row["case_id"], order] = row

    def load(path, fields):
        data = json.loads(path.read_bytes(), object_pairs_hook=readback.unique_object)
        return index_rows(data, manifest=sha, cohort=cohort, registered=registered, fields=fields)

    receipts = load(receipts_path, {"provider", "case_id", "order", "request", "receipt"})
    judgments = load(judgments_path, {"provider", "case_id", "order", "receipt_sha256",
                                      "option_content", "status"}) if judgments_path else {}
    if judgments.keys() - receipts.keys():
        raise ValueError("Judgment has no retained native reply")
    statuses, selected, native = {}, {}, set()
    by_choice, accepted = {}, {}
    for key in registered:
        if key not in receipts:
            statuses[key] = "not_received"
            continue
        provider, case, order = key
        row = receipts[key]
        wire = receipts_path.parent / row["request"]
        receipt = receipts_path.parent / row["receipt"]
        result = readback.normalize(receipt.read_bytes(), wire.read_bytes(), corpus, plan, case, order, provider)
        if result.get("response_id"):
            identity = (provider, result["response_id"])
            if identity in native:
                raise ValueError("Native response has been reused across units")
            native.add(identity)
        statuses[key] = value(result["state"], result, judgments.get(key))
        if result["state"] == "selected":
            option = result["option_content"]
            selected[key] = option
            if key in judgments:
                if by_choice.setdefault((case, option), statuses[key]) != statuses[key]:
                    raise ValueError("Same option content received conflicting judgments")
                if statuses[key] == "correct" and accepted.setdefault(case, option) != option:
                    raise ValueError("More than one correct option for a single-choice case")
    return {"manifest_sha256": sha, "cohort": cohort, "archive_indexed": len(receipts),
            "judgments_indexed": len(judgments), **report_for(registered, statuses, selected, cohort)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cohort", choices=COHORTS, required=True)
    parser.add_argument("--receipts", type=Path, required=True)
    parser.add_argument("--judgments", type=Path)
    args = parser.parse_args()
    try:
        report = summarize(args.receipts, args.judgments, args.cohort)
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.exit(1, f"Cannot summarize: {error}\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
