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
    data=trial.read(HERE/"sources.json")
    rows,index=papers()
    trial.require(rows.keys()==data.keys() and len(rows)==131,"Pool size changed")
    selected={r["event_id"] for r in panel.cases.values()}
    trial.require(sum(bool(row["paper"]) for row in data.values())==100,"Incorrect panel count")
    for case,entry in data.items():
        trial.require((case in selected)==entry["paper"] and entry["source_sha256"]==trial.digest(rows[case])
                      and entry["release"]==index[case]["release"] and entry["layer"]==index[case]["evidence_layer"]
                      and entry["adapted"]==index[case]["adapted"]
                      and entry["question_url"].startswith("https://") and entry["report_url"].startswith("https://"),
                      "Changed candidate record")
    overlaps=trial.read(HERE/"overlap.json")
    other=trial.read(ROOT/"field_round25"/"manifest.json")
    lookup={}
    for manifest in (plan,other):
        for row in manifest["text_rows"]:
            for order,form in row["forms"].items():
                lookup.setdefault(form["paper_sha256"],[]).append(dict(
                    edition=manifest["edition"],case_id=row["event_id"],view=row["view"],
                    order=order,requests=form["provider_requests"]))
    duplicated={k:sorted(v,key=lambda x:x["edition"]) for k,v in lookup.items() if len(v)>1}
    trial.require(duplicated==overlaps["duplicate_papers"] and
                  len(lookup)==overlaps["distinct_body_count_per_provider"]==775 and
                  sorted(selected & {r["event_id"] for r in other["text_rows"]})==overlaps["matching_event_ids"],
                  "Changed cross-release overlap")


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
                trial.require(not base["chart"] and "签文对照" not in base["reference"], "Chart in control")
            if record["track"]=="verse_only":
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
        index = {"manifest_sha256": trial.sha(PLAN.read_bytes()), "cohort": "lots100", "rows": rows}
        path.write_bytes(trial.canon(index))
        report = summarize(panel, plan, path, opening)
        trial.require(len(report["guided_vs_control"])==8 and all(
            diff["accuracy_delta"]==(0 if key else None) for diff in report["guided_vs_control"]),
            "Mismatched controls")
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
