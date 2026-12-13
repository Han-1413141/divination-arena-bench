"""Reconstruct the field-v0.11 public papers and verify source boundaries."""

import json
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

from paper import HERE, ROOT, make_plan, read, source_index


def call(relative, *arguments):
    result = subprocess.run(
        [sys.executable, "-X", "utf8", "-B", str(HERE / relative), *arguments],
        cwd=ROOT, capture_output=True, encoding="utf-8"
    )
    if result.returncode:
        raise ValueError(f"{relative} verification failed: {result.stderr}")
    return result.stdout


def verify_japan():
    allowed = read("japan/copy_allowlist.json")
    for name in allowed["public_files"]:
        data = (HERE / "japan" / name).read_bytes()
        if sha256(data).hexdigest() != allowed["sha256"][name]:
            raise ValueError(f"The Japanese source manifest differs: {name}")
    links = read("japan/source_index.json")
    links = links["events"]
    cases = set(links) if isinstance(links, dict) else {row["case_id"] for row in links}
    if cases != {row["case_id"] for row in read("japan/public/clusters.json")["events"]}:
        raise ValueError("Japanese source index does not cover the frozen cases")


def main():
    plan = make_plan(source_index())
    if plan != read("forms_manifest.json") or (plan["cases"], plan["view_count"]) != (76, 152):
        raise ValueError("The 76 original events or 152 method views changed")
    verify_japan()
    if json.loads(call("cards/verify.py"))["tarot"] != 18:
        raise ValueError("The new tarot case count does not match the published release")
    call("rare/bench.py", "verify")
    call("europe/case_cli.py", "verify")
    call("english_yi/paper.py", "verify")
    call("astro/verify_sources.py")
    if json.loads(call("astro/exam.py", "verify"))["events"] != 10:
        raise ValueError("The horary archive is incomplete")
    media_events = 0
    for row in read("cards/public/manifest.json")["case_rows"]:
        packet = read(Path("cards/public") / row["forms"]["A"]["path"])
        media_events += bool(packet.get("mask", {}).get("asset"))
    if media_events != 1:
        raise ValueError("Expected one new reusable image stimulus")
    print(json.dumps({"native_events": 76, "physical_rotations": 152, "baseline": 152,
                      "tarot_order_controls": 18, "equivalent_image_stimuli": media_events,
                      "groups": plan["groups"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
