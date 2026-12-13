"""Run the archived protocol without network access."""
import argparse
from pathlib import Path

from exam import Panel
from study_resources.field_protocol_v1.check_choice import check_choice


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--opening", type=Path)
    check_choice(Panel, parser.parse_args().opening)
