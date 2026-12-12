"""Deterministic task baselines for a sealed Chinese character panel."""
import argparse
from collections import Counter
from pathlib import Path
import json

from exam import PLAN, Panel, open_results, require, trial
from field_round26.characters import characters


def compute(panel, plan, key=None):
    native = [row for row in plan["text_rows"] if row["view"] == "native"]
    sizes = Counter()
    groups = Counter()
    glyphs = set()
    incidental = []
    binary = Counter()
    fixed = {order: Counter() for order in trial.VARIANTS}
    for row in native:
        event = row["event_id"]
        paper = panel.paper(row, "baseline")
        options = paper["options"]
        names = {c for _, c in characters(paper["chart"])}
        if names.intersection(paper["question"]):
            incidental.append(event)
        groups[panel.cases[event]["cluster"]] += 1
        sizes[len(options)] += 1
        glyphs.update(names)
        if key is None:
            continue
        truth = key[event]
        require(truth in options.values(), "Opening does not match task")
        if set(options.values()) == {"是", "否"}:
            binary[truth] += 1
        for order in trial.VARIANTS:
            offered = panel.paper(row, order)["options"]
            correct, = [k for k, v in offered.items() if v == truth]
            fixed[order][correct] += 1
    require(len(native) == 100 and sizes == {2: 93, 4: 7}, "Panel changed")
    report = {
        "events": len(native),
        "groups": len(groups),
        "largest_group": max(groups.values()),
        "glyphs": len(glyphs),
        "option_counts": dict(sizes),
        "ordinary_mentions": sorted(incidental),
        "uniform_expected_accuracy": sum(v / k for k, v in sizes.items()) / len(native),
    }
    if key is not None:
        require(sum(binary.values()) == 93, "Unexpected binary options")
        report["binary_always_correct_counts"] = dict(binary)
        report["fixed_letter_correct_counts"] = {o: dict(c) for o, c in fixed.items()}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--opening", type=Path)
    args = parser.parse_args()
    panel = Panel()
    plan = panel.freeze()
    require(PLAN.read_bytes() == trial.canon(plan), "Modified plan")
    key = open_results(args.opening, plan) if args.opening else None
    print(json.dumps(compute(panel, plan, key), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
