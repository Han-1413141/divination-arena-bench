"""Check the delivered materials without a provider, and optionally validate the external opening."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from exam import PLAN, Panel, open_results, score, summarize, trial, wire
from verify_accuracy import native


def check(opening=None):
    panel = Panel()
    plan = panel.freeze()
    trial.require(trial.canon(plan) == PLAN.read_bytes(), "Altered request freeze")
    key = open_results(opening, plan) if opening else None
    slots = defaultdict(Counter)
    if key:
        longest = random = 0
        for case, entry in panel.cases.items():
            if entry["track"] != "fixed100":
                continue
            choices = list(panel.paper(entry, "baseline")["options"].values())
            winners = [c for c in choices if len(c) == max(map(len, choices))]
            longest += int(key[case] in winners) / len(winners)
            random += 1 / len(choices)
        # One hundred events. Sums express expected percentages directly.
        trial.require((round(random, 2), round(longest, 2)) == (36.58, 39.83), "Baseline changed")
    rows = []
    counts = Counter()
    with TemporaryDirectory() as temp:
        directory = Path(temp)
        for identifier, record in panel.cases.items():
            base = panel.paper(record, "baseline")
            other = panel.paper(record, "reordered")
            first = base["options"]["A"]
            case = record["case_id"]
            if key:
                position, = (k for k,v in base["options"].items() if key[case] == v)
                slots[record["track"],len(base["options"])][position] += 1
            trial.require(all(a != other["options"][k] for k, a in base["options"].items()), "Choice not rotated")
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
        for group, counts_by_letter in slots.items():
            trial.require(len(counts_by_letter) == group[1] and
                          max(counts_by_letter.values()) - min(counts_by_letter.values()) <= 1, "Unbalanced")
        path = directory / "index.json"
        index = {"manifest_sha256": trial.sha(PLAN.read_bytes()), "cohort": "lenormand116", "rows": rows}
        path.write_bytes(trial.canon(index))
        report = summarize(panel, plan, path, opening)
        for label, target in {"fixed100":100, "same_page_edit":8, "retrospective":8,
                              "new_22":22, "fixed100_without_missing_images":94}.items():
            metrics = report["tracks"][label]["accuracy_by_method"]
            trial.require(len(metrics)==4 and all(m["planned"]==target for m in metrics), "Incorrect grouping")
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
