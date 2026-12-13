"""Check the delivered materials without a provider, and optionally validate the external opening."""
import json
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from .choice import open_results, score, summarize, trial, wire
from verify_accuracy import native

def check_choice(Panel, opening=None):
    panel = Panel()
    plan = panel.freeze()
    PLAN = panel.manifest
    EXPECTED = panel.expected
    panel.adapter.check_catalog(panel, plan)
    trial.require(trial.canon(plan) == PLAN.read_bytes(), "Altered request freeze")
    key = open_results(opening, plan) if opening else None
    if key:
        groups = {}
        for identifier, record in panel.cases.items():
            if record["track"] != "native":
                continue
            choices = panel.paper(record, "baseline")["options"]
            counts = groups.setdefault((record["method"], len(choices), panel.sources[identifier]["pool"]), dict.fromkeys(choices, 0))
            correct, = (letter for letter, text in choices.items() if text == key[identifier])
            counts[correct] += 1
        for group in groups.values():
            trial.require(max(group.values()) - min(group.values()) <= 1, "Unbalanced positions")
    rows = []
    counts = Counter()
    with TemporaryDirectory() as temp:
        directory = Path(temp)
        for identifier, record in panel.cases.items():
            base = panel.paper(record, "baseline")
            other = panel.paper(record, "reordered")
            first = base["options"]["A"]
            case = record["event_id"]
            trial.require(all(a != other["options"][k] for k, a in base["options"].items()), "Choice not rotated")
            if record["track"] != "native":
                for order in trial.VARIANTS:
                    source = panel.packets[case][order]
                    view = panel.paper(record, order)
                    trial.require(all(view[k] == source[k] for k in ("question", "case_id", "options")),
                                  "Different fact or options")
            if record["track"]=="question_only":
                trial.require(not base["chart"] and not base["reference"], "Chart in control")
            if record["track"]=="recorded_only":
                trial.require(base["chart"]==panel.packets[case]["baseline"]["chart"], "Different recorded chart")
            for order in trial.VARIANTS:
                paper = panel.paper(record, order)
                if key:
                    labels = {text: score(paper, letter, key)["status"]
                              for letter, text in paper["options"].items()}
                    trial.require(list(labels.values()).count("correct") == 1 and
                                  all(score(paper, value, key)["status"] == status
                                      for value, status in labels.items()), "Content grading differs")
                for provider in trial.PROVIDERS:
                    options = paper["options"]
                    letter, = (pos for pos, content in options.items() if content == first)
                    number = str(len(rows))
                    request = directory / (number + ".request")
                    response = directory / (number + ".response")
                    payload = wire(panel, plan, identifier, order, provider)
                    body = json.loads(payload)
                    messages = body.get("input", body.get("messages"))
                    trial.require(case.encode() not in payload and b"://" not in payload, "Public ID in blind request")
                    trial.require([m["role"] for m in messages] == ["user"] and
                                  not ({"tools", "instructions", "previous_response_id"} & body.keys()),
                                  "Not an isolated one-turn input")
                    request.write_bytes(payload)
                    response.write_bytes(trial.canon(native(provider, "fixture-" + number, letter)))
                    rows.append(dict(provider=provider, case_id=identifier, order=order,
                                     request=request.name, receipt=response.name))
                    counts[provider] += 1
        path = directory / "index.json"
        index = {"manifest_sha256": trial.sha(PLAN.read_bytes()), "cohort": panel.cohort, "rows": rows}
        path.write_bytes(trial.canon(index))
        report = summarize(panel, plan, path, opening)
        comparisons = {(panel.cases[r["event_id"]]["method"], r["method"], r["view"])
                       for r in panel.cases.values() if r["view"] != "native"}
        strata = {(r["method"],r["view"]) for r in panel.cases.values()}
        trial.require(len(report["guided_vs_control"]) == 4*len(comparisons) and all(
            diff["accuracy_delta"]==(0 if key else None) for diff in report["guided_vs_control"]),
            "Mismatched controls")
        trial.require(len(report["group_accuracy"]) == len(strata)*12 and all(
            (r["group_macro_accuracy"] is None) == (key is None) for r in report["group_accuracy"]),
            "Grouping failed")
        for group in report["tracks"].values():
            for check in group["option_order_check"]:
                trial.require(check["both_selected"] == check["same_option_content"] == check["planned"],
                              "Synthetic option normalization failed")
            for result in group["accuracy_by_method"]:
                trial.require((result["accuracy"] is None) == (key is None), "Wrong status for synthetic data")
        # The fixture must be rejected even when the two intended answers have identical text.
        rows[1]["receipt"] = rows[3]["receipt"]
        path.write_bytes(trial.canon(index))
        try:
            summarize(panel, plan, path)
        except ValueError as error:
            trial.require("Repeated native response ID" in str(error), "Unexpected rejection")
        else:
            raise ValueError("Repeated synthetic receipt accepted")
    print("Protocol fixtures only", dict(counts), "checked external opening", key is not None)
