"""Check modern cases, public commitments and the Japanese matched papers."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

from bench import Edition
from choices import ChoiceGroup
from taiwan_time.paper import TaiwanEight

METHOD_VIEWS = ("xiaochengtu", "yilin", "meihua_single")


def read(path):
    return json.loads(path.read_bytes())


def validate(test, detail):
    if not test:
        raise ValueError(detail)


def pairing():
    base = Edition(HERE / "japan/edition")
    base.verify()
    events = read(HERE / "japan/edition/clusters.json")
    covered = {row["case_id"] for row in events["events"]}
    validate(len(covered) == len(base.index) == 9 and covered == base.index.keys(), "Japanese cases do not map to original events")
    for method in METHOD_VIEWS:
        folders = [HERE / "japan/views" / method / order for order in ("original", "reordered")]
        editions = [Edition(folder) for folder in folders]
        for edition, folder in zip(editions, folders, strict=True):
            edition.verify()
            commitment = read(folder / "commitment.json")
            validate(commitment["manifest_sha256"] == edition.sha256, "Japan opening is not bound to its edition")
        validate(all(edition.index.keys() == covered for edition in editions), "A view changed the event roster")
        for case in covered:
            original, reordered = (edition.paper(case) for edition in editions)
            native = base.paper(case)
            original_q = dict(original["form"]["questions"][0])
            changed_q = dict(reordered["form"]["questions"][0])
            options = original_q.pop("options")
            rotated = changed_q.pop("options")
            # Original question wording and option order must remain those of the native form.
            validate(set(options) == set(rotated) and len(set(options)) == 6 and options != rotated, "Japan rotation changed the choice set")
            validate(original_q == changed_q and original_q == {k: v for k, v in native["form"]["questions"][0].items() if k != "options"}
                     and options == native["form"]["questions"][0]["options"], "Japan view changed the original question")
            validate(original["chart"] == reordered["chart"], "Japan option order altered the chart")
    item = HERE / "japan/views/yilin_assets/KR0693.png"
    validate(item.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n", "The recorded Yilin glyph is missing")
    return {"cases": len(covered), "derived_method_views": len(covered) * len(METHOD_VIEWS),
            "option_order_checks": len(covered) * len(METHOD_VIEWS), "glyph_sha256": sha256(item.read_bytes()).hexdigest()}


def main():
    reports = {group: ChoiceGroup(group).verify() for group in ("cards", "oracles")}
    reports["taiwan"] = TaiwanEight().verify()
    reports["japan"] = pairing()
    reports["astro"] = {"cases": len(read(HERE / "astro/manifest.json")["questions"])}
    reports["new_cases"] = sum(report["cases"] for report in reports.values())
    validate(reports["new_cases"] == 45, "Unexpected number of distinct eighth-edition cases")
    sys.stdout.buffer.write((json.dumps(reports, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
