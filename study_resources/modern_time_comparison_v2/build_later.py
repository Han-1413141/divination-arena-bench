"""Rebuild the later derived charts using the existing research checkout."""
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORKSPACE = ROOT.parents[1]
sys.path.insert(0, str(HERE))
from exam import sha, styled

SOURCE = WORKSPACE / "sources/github_publication/time_new_normalized/build.py"


def main():
    spec = importlib.util.spec_from_file_location("study_clock", SOURCE)
    generator = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = generator
    spec.loader.exec_module(generator)
    evidence = json.loads((HERE / "later_sources.json").read_bytes())
    rows = {}
    for case, row in evidence.items():
        for relative, expected in row["upstream_files"].items():
            if sha((ROOT / relative).read_bytes()) != expected:
                raise ValueError(f"Source changed: {relative}")
        boards, omitted, _ = generator.generate({
            "four_pillars": row["pillars"], "civil_datetime_as_printed": row["cast"],
            "lunar_month_day_as_printed": None,
        })
        rows[case] = {
            "charts": {method: generator.redact_board(method, board) for method, board in boards.items()},
            "calendar": generator.redact_board("qimen_time", boards["qimen_time"])["calendar"], "omitted": omitted,
        }
    raw = styled(rows)
    destination = HERE / "later_charts.json"
    if destination.exists():
        if raw != destination.read_bytes():
            raise ValueError("Frozen later charts differ")
    else:
        destination.write_bytes(raw)


if __name__ == "__main__":
    main()

