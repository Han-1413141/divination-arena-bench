"""One reader per independent question within the panel."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from field_round43.paired import SeriesPanel
from field_round17.exam import trial
from study_resources.field_protocol_v1 import free

PLAN = HERE / "manifest.json"


class Panel(SeriesPanel):
    def __init__(self):
        super().__init__(HERE)


if __name__ == "__main__":
    free.main(Panel)
