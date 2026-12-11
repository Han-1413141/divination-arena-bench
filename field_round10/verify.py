"""Verify the tenth field edition with only public files and the standard library."""

import json
from hashlib import sha256
import subprocess
import sys

from forms import HERE, ROOT, parse_source_cases, read, schedule


def run(relative, *args):
    process = subprocess.run(
        [sys.executable, "-X", "utf8", "-B", str(HERE / relative), *args],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
    )
    if process.returncode:
        raise RuntimeError(f"{relative} failed: {process.stderr}")
    return process.stdout


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    frozen = read(HERE / "forms_manifest.json")
    rebuilt = schedule(parse_source_cases())
    require(frozen == rebuilt, "One or more baseline and reordered forms changed")
    require(frozen["native_cases"] == 46, "The tenth edition has a different source count")
    require(sum(len(row["views"]) for row in frozen["rows"]) == 49, "Incorrect method-view count")
    require(
        json.loads(run("cards/verify.py")) == {"tarot": 20, "petit_lenormand": 1},
        "Card edition count differs",
    )
    require(json.loads(run("astro/exam.py", "verify"))["events"] == 10, "Astrology count differs")
    run("astro/verify_sources.py")
    run("rare/bench.py", "verify")
    run("europe/case_cli.py", "verify")
    japanese = HERE / "japan"
    allowlist = read(japanese / "copy_allowlist.json")
    allowed = allowlist["public_files"]
    require(set(allowed) == set(allowlist["sha256"]), "Japanese source allowlist does not match")
    for path in allowed:
        require(sha256((japanese / path).read_bytes()).hexdigest() == allowlist["sha256"][path],
                f"Japanese source checksum changed: {path}")

    clusters = read(HERE / "rare_participant_clusters.json")
    case_ids = set(clusters["cases"])
    require(case_ids == {row["case_id"] for row in frozen["rows"] if row["group"] == "rare"},
            "Anonymous questioner groups differ from the rare edition case IDs")
    require(len(set(clusters["cases"].values())) == 11 and len(clusters["prior_edition_groups"]) == 2,
            "Cross-edition questioner groups differ")
    print(json.dumps({
        "modern_source_events": frozen["native_cases"],
        "methods": frozen["method_counts"],
        "baseline": 49,
        "order_controls": 49,
        "historical_card_reverse_controls": 21,
        "research_sources_checked": True,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
