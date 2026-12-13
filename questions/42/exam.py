"""Versioned entry point. Files inside the answer store are never needed to issue questions."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[0]))
from field_round42 import plates
from study_resources.field_protocol_v1 import choice
from field_round17.exam import trial

PLAN = HERE / "manifest.json"
VERSION = "field-v0.42.0"
SIZE = 36
EXPECTED = {"native": 36, "recorded_only": 36, "question_time": 36, "clock_kp": 35}


class Panel(choice.ChoicePanel):
    def __init__(self):
        super().__init__(HERE, plates, VERSION, "field42", EXPECTED)


if __name__ == "__main__":
    choice.main(Panel)
