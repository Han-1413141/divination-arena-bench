"""Versioned entry point. Files inside the answer store are never needed to issue questions."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[0]))
from field_round39 import plates
from study_resources.field_protocol_v1 import choice
from field_round17.exam import trial

PLAN = HERE / "manifest.json"
VERSION = "field-v0.39.0"
SIZE = 6
EXPECTED = {"native": 6, "recorded_only": 6, "question_only": 6, "qimen_recorded": 2}


class Panel(choice.ChoicePanel):
    def __init__(self):
        super().__init__(HERE, plates, VERSION, "field39", EXPECTED)


if __name__ == "__main__":
    choice.main(Panel)
