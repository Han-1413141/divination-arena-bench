"""Offline verification in a single interpreter, including the eight derived open panels."""
import argparse
from importlib import import_module
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from field_round43 import exam, paired
from study_resources.field_protocol_v1.check_choice import check_choice
from study_resources.field_protocol_v1.check_free import check_open


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--store", type=Path, help="Local grading folder, never required by a solver")
    store = parser.parse_args().store
    check_choice(exam.Panel, store / "opening.json" if store else None)
    for group in paired.GROUPS:
        module = import_module("field_round43." + group + ".exam")
        check_open(module.Panel, store / group / "opening.json" if store else None)


if __name__ == "__main__":
    main()
