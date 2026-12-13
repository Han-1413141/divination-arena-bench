"""Research-side convenience lookup for a single, already-issued chart or one of its fields."""
import argparse
from importlib import import_module
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from field_round43 import exam, paired


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("case")
    parser.add_argument("--series", choices=["choice", *paired.GROUPS], default="open")
    parser.add_argument("--view", default="native")
    parser.add_argument("--field", action="append", default=[])
    args = parser.parse_args()
    if args.series == "choice":
        panel = exam.Panel()
        if panel.manifest.read_bytes() != exam.trial.canon(panel.freeze()):
            raise ValueError("Choice form changed")
        key = args.case if args.view == "native" else args.case + "@" + args.view
        form = panel.paper(panel.cases[key], "baseline")
        chart = {**form["chart"], "reference": form["reference"]}
    else:
        panel = import_module("field_round43." + args.series + ".exam").Panel()
        panel.bound()
        chart = panel.issue(args.case, args.view).get("chart", {})
    for step in args.field:
        if isinstance(chart, dict):
            chart = chart[step]
        elif isinstance(chart, list) and step.isdigit():
            chart = chart[int(step)]
        else:
            raise ValueError("No such chart field")
    print(json.dumps(chart, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
