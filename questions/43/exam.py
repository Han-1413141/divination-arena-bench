"""Versioned entry point. Files inside the answer store are never needed to issue questions."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[0]))
from field_round43 import plates
from study_resources.field_protocol_v1 import choice
from field_round17.exam import trial

PLAN = HERE / "manifest.json"
VERSION = "field-v0.43.0"
SIZE = 1
EXPECTED = {"native": 1, "recorded_only": 1, "question_only": 1, "second_reader": 1, "xiaochengtu": 1, "jiaoshi_yilin": 1, "meihua": 1}


class Panel(choice.ChoicePanel):
    def __init__(self):
        super().__init__(HERE, plates, VERSION, "field43", EXPECTED)


if __name__ == "__main__":
    choice.main(Panel)
