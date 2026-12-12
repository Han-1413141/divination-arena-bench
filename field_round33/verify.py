"""Check the delivered materials without a provider, and optionally validate the external opening."""
import argparse
import json
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from exam import PLAN, Panel, open_results, score, summarize, trial, wire
from verify_accuracy import native


def check_catalog(panel, plan):
    from plates33 import lookup,table
    blank=lookup("Wyrd","unmarked")
    trial.require(blank["现代占读参考"]["符序"] is None and "Wyrd" not in table(),
                  "Blank treated as a historical rune")
    for name in table():
        for direction in ("unmarked","upright","reversed","not_used"):
            result=lookup(name,direction)
            trial.require(result["orientation_as_recorded"]==direction and result["现代占读参考"]["延伸"],
                          "Orientation mismatch")
    for case,entry in panel.cases.items():
        if entry["view"]!="native":
            continue
        native=panel.packets[case]["baseline"]
        clean=panel.packets[case+"@question_only"]["baseline"]
        raw=panel.packets[case+"@draw_only"]["baseline"]
        trial.require(native["chart"]==raw["chart"] and not clean["chart"] and
                      not clean["reference"] and not raw["reference"],"Control contaminated")
        for pos,ori,record in zip(native["chart"]["positions"],native["chart"]["orientation"],
                                  native["reference"]["逐位资料"],strict=True):
            marks=record["逐符对照"]
            trial.require(pos==[record["原位置"]]+[k["name_as_recorded"] for k in marks] and
                          ori==[k["orientation_as_recorded"] for k in marks],"Different sequence")


def check(opening=None):
    panel = Panel()
    plan = panel.freeze()
    check_catalog(panel,plan)
    trial.require(trial.canon(plan) == PLAN.read_bytes(), "Altered request freeze")
    key = open_results(opening, plan) if opening else None
    if key:
        groups = {}
        for identifier, record in panel.cases.items():
            if record["track"] != "native":
                continue
            choices = panel.paper(record, "baseline")["options"]
            counts = groups.setdefault((record["method"], len(choices)), dict.fromkeys(choices, 0))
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
            if record["track"]=="draw_only":
                trial.require(base["chart"]==panel.packets[case]["baseline"]["chart"], "Different draw")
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
                    trial.require([m["role"] for m in messages] == ["user"] and
                                  not ({"tools", "instructions", "previous_response_id"} & body.keys()),
                                  "Not an isolated one-turn input")
                    request.write_bytes(payload)
                    response.write_bytes(trial.canon(native(provider, "fixture-" + number, letter)))
                    rows.append(dict(provider=provider, case_id=identifier, order=order,
                                     request=request.name, receipt=response.name))
                    counts[provider] += 1
        path = directory / "index.json"
        index = {"manifest_sha256": trial.sha(PLAN.read_bytes()), "cohort": "field33", "rows": rows}
        path.write_bytes(trial.canon(index))
        report = summarize(panel, plan, path, opening)
        trial.require(len(report["guided_vs_control"])==8 and all(
            diff["accuracy_delta"]==(0 if key else None) for diff in report["guided_vs_control"]),
            "Mismatched controls")
        trial.require(len(report["group_accuracy"]) == 36 and all(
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--opening", type=Path)
    check(parser.parse_args().opening)
