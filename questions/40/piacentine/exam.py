"""Versioned entry point. Files inside the answer store are never needed to issue questions."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from field_round40 import plates
from study_resources.field_protocol_v1 import free
from field_round17.exam import trial

PLAN = HERE / "manifest.json"
VERSION = "field-v0.40.0-piacentine"
SIZE = 1
VIEWS = plates.VIEWS


class Panel(free.FreePanel):
    def __init__(self):
        super().__init__(HERE, plates, VERSION, SIZE)


if __name__ == "__main__":
    free.main(Panel)
