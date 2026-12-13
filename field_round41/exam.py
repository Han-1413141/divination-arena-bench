"""Versioned entry point. Files inside the answer store are never needed to issue questions."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[0]))
from field_round41 import plates
from study_resources.field_protocol_v1 import choice
from field_round17.exam import trial

PLAN = HERE / "manifest.json"
VERSION = "field-v0.41.0"
SIZE = 8
EXPECTED = {"native": 8, "recorded_only": 8, "question_only": 8}


class Panel(choice.ChoicePanel):
    def __init__(self):
        super().__init__(HERE, plates, VERSION, "field41", EXPECTED)


if __name__ == "__main__":
    choice.main(Panel)
