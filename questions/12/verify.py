"""Verify the field twelve frozen modern and undated releases using only public files."""

import json
from pathlib import Path
import subprocess
import sys


HERE = Path(__file__).resolve().parent


def run(file, *args):
    process = subprocess.run(
        [sys.executable, "-B", "-X", "utf8", str(HERE / file), *args],
        cwd=HERE.parent, capture_output=True, encoding="utf-8",
    )
    if process.returncode:
        raise ValueError(f"{file} verification failed: {process.stderr}")
    return process.stdout


def main():
    result = json.loads(run("paper.py", "verify"))
    if result["cases"] != {"modern": 37, "undated": 1} or result["alternate_checks"] != 38:
        raise ValueError("The frozen modern and the undated counts differ")
    for group, expected in (("astro", 7), ("astro/supplement", 3)):
        if json.loads(run(f"{group}/exam.py", "verify"))["events"] != expected:
            raise ValueError(f"{group}: incomplete source cases")
        src = json.loads(run(f"{group}/verify_sources.py"))
        if src["public_source_cases"] != expected:
            raise ValueError(f"{group}: source index case count differs")
    run("europe/case_cli.py", "verify")
    run("rare/bench.py", "verify")
    run("minority/bench.py", "verify")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
