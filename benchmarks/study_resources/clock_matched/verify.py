"""Synthetic protocol checks, with optional offline answer-file verification."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse

from compare import EDITIONS, INDEX, adjudicate, build, report, trial
from verify_accuracy import native


def check(judge):
    index, catalog = build()
    trial.require(index == trial.read(INDEX), "Comparison set differs")
    with TemporaryDirectory() as directory:
        folder = Path(directory)
        archives = {}
        envelopes = {}
        for group, module in EDITIONS.items():
            panel, plan = catalog[group]
            rows = []
            for case, item in index["events"].items():
                if item["batch"] != group:
                    continue
                for view in ["native"] + item["views"]:
                    identifier = case if view == "native" else case + "@" + view
                    for order in trial.VARIANTS:
                        for provider in trial.PROVIDERS:
                            name = group + "-" + str(len(rows))
                            body = module.wire(panel, plan, identifier, order, provider)
                            (folder / (name + ".req")).write_bytes(body)
                            original = panel.packets[case]["baseline"]["options"]["A"]
                            options = panel.packets[identifier][order]["options"]
                            letter, = [k for k, v in options.items() if v == original]
                            data = native(provider, "fixture-" + name, letter)
                            (folder / (name + ".json")).write_bytes(trial.canon(data))
                            rows.append(dict(case_id=identifier, provider=provider, order=order,
                                             request=name + ".req", receipt=name + ".json"))
            archives[group] = folder / (group + ".json")
            envelopes[group] = dict(manifest_sha256=index["source_sha256"][group], cohort=group, rows=rows)
            archives[group].write_bytes(trial.canon(envelopes[group]))
        states = adjudicate(index, catalog, archives, judge)
        trial.require(len(states) == 520, "Unexpected number of test units")
        if judge:
            trial.require(set(states.values()) == {"correct", "incorrect"}, "Missing judgments")
        else:
            trial.require(set(states.values()) == {"pending_review"}, "Premature scoring")
        control = {key: "correct" if key[2].endswith("@taiyi") else "incorrect" for key in states}
        results = report(index, control)
        trial.require(len(results) == 28, "Pooled method, order or provider")
        for row in results:
            for view, rate in row["accuracy"].items():
                trial.require(rate == int(view == "taiyi"), "Scoring denominator differs")
        del control["field17", "astra", "F17Q002@taiyi", "baseline"]
        missing = [r["group"] for r in report(index, control) if r["accuracy"] is None]
        trial.require(missing == ["five"], "Partial cohort comparison or wrong exclusions")
        first = envelopes["field17"]["rows"][0]
        duplicate = envelopes["field16"]["rows"][0]
        first["receipt"] = duplicate["receipt"]
        archives["field17"].write_bytes(trial.canon(envelopes["field17"]))
        try:
            adjudicate(index, catalog, archives, None)
        except ValueError as error:
            trial.require("Repeated provider receipt" in str(error), "Unexpected receipt error")
        else:
            raise ValueError("Repeated response ID accepted across editions")
    print("Synthetic comparison checks passed. External openings checked:", judge is not None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--judge", type=Path)
    check(parser.parse_args().judge)
