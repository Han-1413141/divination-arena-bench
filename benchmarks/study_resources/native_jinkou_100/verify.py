"""Check the delivered materials without a provider, and optionally validate the external opening."""
import argparse
import json
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from exam import PLAN, Panel, open_results, score, summarize, trial, wire
from verify_accuracy import native


def check_catalog(panel, plan):
    from exam import HERE, ROOT, papers
    from field_round31.plates31 import inverse_month, original_matches, views
    from field_round31.rules31 import jinkou
    from chart_plugins import liuren as lr
    rows, index = papers()
    selected = {r["event_id"] for r in panel.cases.values()}
    trial.require(len(selected) == 100 and set(rows) - selected == set(panel.reserve), "Incorrect panel")
    for hour in lr.BRANCHES:
        for earth in lr.BRANCHES:
            for month in lr.BRANCHES:
                branch = jinkou("甲子", hour, month, earth)["four_positions"][2]["value"]
                trial.require(inverse_month(branch, earth, hour) == month, "Inversion failure")
    from study_resources import outcome_groups as groups
    trial.require(groups.components({"b":["x","y"],"c":["z","y"],"a":["x"]}) ==
                  {"a":"a","b":"a","c":"a"}, "Missing transitive relation")
    samples = {"a":"A","b":"A","c":"B"}
    full = groups.summarize_groups({"a":0,"b":0,"c":1}, samples, "test")
    partial = groups.summarize_groups({"a":0,"b":None,"c":1}, samples, "test")
    trial.require(full["one_per_group_accuracy"]==full["group_macro_accuracy"]==0.5 and
                  partial["one_per_group_accuracy"] is partial["group_macro_accuracy"] is None, "Grouping failed")
    sample = plan["one_per_linked_group"]
    trial.require(len(sample)==len({index[i]["linked_group"] for i in sample})==
                  len({index[i]["linked_group"] for i in selected}), "Repeated source")
    origins = Counter()
    observed = set()
    for i in sorted(selected):
        native = panel.packets[i]["baseline"]
        clean = panel.packets[i + "@question_only"]["baseline"]
        raw = panel.packets[i + "@chart_only"]["baseline"]
        chart = rows[i]["chart"]
        ref = native["reference"]
        trial.require(native["chart"] == raw["chart"] == chart and not clean["chart"] and
                      not clean["reference"] and not raw["reference"], "Control contaminated")
        trial.require(original_matches(ref["四位对照"], chart) and len(ref["四位生克"]) == 6,
                      "Unsupported positions")
        signature = tuple(chart["pillars"][k] for k in ("year","month","day","hour")) + (chart["earth_branch"],)
        trial.require(signature not in observed, "Repeated chart")
        observed.add(signature)
        track = "daliuren" if chart.get("month_general") else "daliuren_inferred"
        origins[track] += 1
        other = panel.packets[i + "@" + track]["baseline"]
        board = other["chart"]
        trial.require(other["method"] == "daliuren" and board["day_gz"] == chart["pillars"]["day"] and
                      board["hour_branch"] == chart["pillars"]["hour"][1], "Wrong transfer basis")
        trial.require("earth_branch" not in other["reference"] and "noble_spirit" not in board and
                      "四位对照" not in other["reference"], "Original method leaked")
        mapping = {x["earth"]: x["heaven"] for x in board["heaven_earth"]}
        trial.require(set(mapping.values()) == set(lr.BRANCHES) and len(mapping) == 12 and
                      mapping[chart["earth_branch"]] == chart["general_spirit"]["pillar"][1] and
                      mapping[board["hour_branch"]] == board["month_general"], "Offset differs")
        # Only chart inputs may affect either method.
        trial.require(views({"chart": chart, "reference": rows[i]["reference"]}) == views(rows[i]),
                      "Packet depends on non-chart inputs")
    trial.require(origins == dict(daliuren=65, daliuren_inferred=35), "Transfer denominator")
    aliases=trial.read(HERE/"overlap.json")
    observed={}
    for other in (trial.read(ROOT/"field_round31"/"manifest.json"),plan):
        for r in other["text_rows"]:
            for order,form in r["forms"].items():
                observed.setdefault(form["paper_sha256"],[]).append(dict(edition=other["edition"],
                    case_id=r["event_id"],view=r["view"],order=order,requests=form["provider_requests"]))
    trial.require({k:v for k,v in observed.items() if len(v)>1}==aliases["duplicate_papers"]
                  and len(observed)==aliases["distinct_body_count_per_provider"],"Incorrect overlap")


def check(opening=None):
    panel = Panel()
    plan = panel.freeze()
    check_catalog(panel,plan)
    trial.require(trial.canon(plan) == PLAN.read_bytes(), "Altered request freeze")
    key = open_results(opening, plan) if opening else None
    if key:
        from exam import source_grades
        expected=source_grades(opening.resolve().parents[1])
        trial.require(key=={k:expected[k] for k in {r["event_id"] for r in panel.cases.values()}},"Judgments disagree with sources")
        groups = {}
        for identifier, record in panel.cases.items():
            if record["track"] != "native":
                continue
            choices = panel.paper(record, "baseline")["options"]
            counts = groups.setdefault((record["method"], len(choices)), dict.fromkeys(choices, 0))
            correct, = (letter for letter, text in choices.items() if text == key[identifier])
            counts[correct] += 1
            strata = groups.setdefault((record["month_origin"], len(choices)), dict.fromkeys(choices, 0))
            strata[correct] += 1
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
            if record["track"]=="chart_only":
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
        index = {"manifest_sha256": trial.sha(PLAN.read_bytes()), "cohort": "jinkou100", "rows": rows}
        path.write_bytes(trial.canon(index))
        report = summarize(panel, plan, path, opening)
        trial.require(len(report["guided_vs_control"])==16 and all(
            diff["accuracy_delta"]==(0 if key else None) for diff in report["guided_vs_control"]),
            "Mismatched controls")
        trial.require(len(report["group_accuracy"]) == 60 and all(
            (r["group_macro_accuracy"] is None) == (key is None) for r in report["group_accuracy"]),
            "Incomplete sensitivity check")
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
