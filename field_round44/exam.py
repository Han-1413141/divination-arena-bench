"""Versioned entry point. Files inside the answer store are never needed to issue questions."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[0]))
from field_round44 import plates
from study_resources.field_protocol_v1 import choice
from field_round17.exam import trial

PLAN = HERE / "manifest.json"
VERSION = "field-v0.44.0"
SIZE = 60
EXPECTED = {view: SIZE for view in plates.VIEWS}


class Panel(choice.ChoicePanel):
    def __init__(self):
        super().__init__(HERE, plates, VERSION, "field44", EXPECTED)

    def specific_strata(self):
        base = super().specific_strata()
        for key in ("reduced_exposure", "new_event"):
            base[key] = {i for i,m in self.sources.items() if m[key]}
        return base


if __name__ == "__main__":
    choice.main(Panel)
