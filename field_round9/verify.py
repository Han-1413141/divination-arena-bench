"""Validate the modern field release and its matched chart views."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "field_round9"
sys.path.insert(0, str(ROOT))
from bench import Edition

VIEWS = ("xiaochengtu", "yilin", "meihua_single")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def cli(relative, *args):
    process = subprocess.run([sys.executable, "-B", "-X", "utf8", str(HERE / relative), *args],
                             cwd=ROOT, capture_output=True, encoding="utf-8", check=True)
    return json.loads(process.stdout)


def paper_question(edition, case):
    document = edition.paper(case)
    question = dict(document["form"]["questions"][0])
    options = question.pop("options")
    return question, options, document["chart"]


def japanese():
    source = Edition(HERE / "japan/edition")
    native = source.verify()
    clusters = read(HERE / "japan/edition/clusters.json")
    covered = set(source.index)
    check(len(covered) == 23 and {x["case_id"] for x in clusters["events"]} == covered, "Unexpected Japanese question count")
    check((clusters["session_clusters"], clusters["respondent_clusters"]) == (12, 1), "Japan source clusters differ")
    for view in VIEWS:
        directory = HERE / "japan/views" / view
        base, alternate = (Edition(directory / order) for order in ("original", "reordered"))
        for edition in (base, alternate):
            edition.verify()
            commitment = read(edition.root / "commitment.json")
            check(edition.index.keys() == covered and commitment["manifest_sha256"] == edition.sha256,
                  "Changed background or commitments in an auxiliary view")
        for case in covered:
            figure, source_choices, _ = paper_question(source, case)
            original, choices, chart = paper_question(base, case)
            variant, changed, alternate_chart = paper_question(alternate, case)
            check(figure == original == variant and source_choices == choices and chart == alternate_chart
                  and len(set(choices)) == 6 and choices != changed and set(choices) == set(changed),
                  f"Auxiliary view changed the question or chart under rotation: {case}")
    return {"cases": len(covered), "sessions": clusters["session_clusters"],
            "respondents": clusters["respondent_clusters"], "views": len(covered) * len(VIEWS),
            "rotated_views": len(covered) * len(VIEWS), "native_counts": native["counts"]}


def main():
    results = {
        "wordtell": cli("wordtell/glyphs.py", "verify"),
        "time": cli("time/paper.py", "verify"),
        "astro": cli("astro/exam.py", "verify"),
        "tarot_competition": cli("tarot_competition/material.py", "verify"),
        "japan": japanese(),
    }
    total = results["astro"]["events"] + sum(result["cases"] for name, result in results.items() if name != "astro")
    check(total == 40, "V0.9 source event count differs")
    print(json.dumps({"original_cases": total, "by_group": results}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
