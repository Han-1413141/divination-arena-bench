import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def bounds(hits, total, subset):
    if not 0 <= hits <= total or not 0 <= subset <= total:
        raise ValueError("Invalid aggregate")
    return max(0, hits - (total - subset)), min(hits, subset)


def build(workspace, public):
    reg = HERE.parent / "modern100_counts/question_registry.csv"
    with reg.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    relevant = [r for r in rows if r["method"] == "liuyao" and r["comparison"] == "strict"]
    modern = {r["case_id"]: r["edition"] for r in relevant if r["era"] == "modern"}
    assert len(modern) == 102
    records = Counter(modern.values())
    all_records = Counter(r["edition"] for r in relevant)

    time_sources = read(workspace / "sources/github_publication/time_transfers/sources.json")
    aliases = {r["citations"]["source_id"]: r["source_case"] for r in time_sources
               if r["source_method"] == "liuyao" and "source_id" in r["citations"]}
    legacy = read(workspace / "public/competition100-v1/manifest.json")
    for row in legacy["cases"]:
        if row["method"] == "liuyao":
            source_id, = row["stable_source_ids"]
            assert aliases.get(source_id, row["case"]) == row["case"]
            aliases[source_id] = row["case"]

    historical = workspace / "sources/competitions"
    period_sources = read(historical / "liuyao/case_source_evidence.json")
    charts = read(public / "era_sets/evidence/native/original_chart_evidence.json")
    old_subset = defaultdict(set)
    old_totals = Counter()
    for item in period_sources:
        period = item["period_id"]
        old_totals[period] += 1
        case = aliases.get(item["source_id"])
        if modern.get(case) == ".":
            assert charts[case]["sha256"] == item["original_chart_sha256"]
            old_subset[period].add(case)
    adjudicated = workspace / "judge/competitions"
    old_scores = read(adjudicated / "liuyao/period_champion_scores.json")["groups"]
    old_hits = old_count = 0
    for report in old_scores:
        period = report["period_id"]
        assert old_totals[period] == report["questions_scored"]
        n = len(old_subset[period])
        lo, hi = bounds(report["correct"], report["questions_scored"], n)
        assert lo == hi
        old_hits += lo
        old_count += n
    assert (old_hits, old_count) == (24, 25)

    early = read(historical / "tianji2021/period_coverage.json")
    early_scores = {r["period_id"]: r for r in read(adjudicated / "tianji2021/per_period.json")}
    early_count = early_hits = 0
    for entry in early:
        period = entry["period_id"]
        slots = entry["admitted_slots"]
        if not slots:
            continue
        report = early_scores[period]
        assert len(slots) == report["covered"]
        cases = {aliases.get(f"TJL-{period}-{slot}") for slot in slots}
        n = sum(modern.get(case) == "editions/liuyao-24" for case in cases)
        lo, hi = bounds(report["correct"], report["covered"], n)
        assert lo == hi
        early_hits += lo
        early_count += n
    assert (early_hits, early_count) == (6, 6)

    public_stats = read(public / "results/human_reference.json")["by_edition"]
    known = {".": (old_hits, old_count), "editions/liuyao-24": (early_hits, early_count)}
    breakdown = []
    for edition, total in sorted(records.items()):
        if edition in public_stats:
            group = public_stats[edition]["liuyao"]
            assert group["champion_covered"] == all_records[edition]
            lo, hi = bounds(group["champion_correct"], group["champion_covered"], total)
        else:
            source, hits = {
                "field_editions/tianji": ("field_editions/tianji/README.md", 1),
                "field_followups/tianji/edition": ("field_followups/tianji/README.md", 1),
                "field_round3/tianji/edition": ("field_round3/tianji/README.md", 0),
            }[edition]
            assert (public / source).is_file()
            lo = hi = hits
        verified_hits, verified_count = (lo, total) if lo == hi else known.get(edition, (0, 0))
        breakdown.append(dict(edition=edition, strict_modern=total, verified_count=verified_count,
                              verified_hits=verified_hits, missing=total-verified_count,
                              hit_lower=lo, hit_upper=hi))

    covered = sum(row["verified_count"] for row in breakdown)
    hits = sum(row["verified_hits"] for row in breakdown)
    qimen_groups = [e["qimen"] for e in public_stats.values() if "qimen" in e]
    lenormand = public_stats["editions/lenormand-ranked"]["petit_lenormand"]
    return {
        "registry_sha256": hashlib.sha256(reg.read_bytes()).hexdigest(),
        "liuyao": dict(strict_modern=102, verified=covered, verified_hits=hits,
                       accuracy_on_verified=hits/covered, unverified=102-covered,
                       accuracy_full=None, hit_lower=sum(r["hit_lower"] for r in breakdown),
                       hit_upper=sum(r["hit_upper"] for r in breakdown), by_edition=breakdown),
        "qimen": dict(events=sum(g["cases"] for g in qimen_groups),
                      hits=sum(g["champion_correct"] for g in qimen_groups),
                      total=sum(g["champion_covered"] for g in qimen_groups)),
        "petit_lenormand": dict(events=lenormand["cases"], hits=lenormand["champion_correct"],
                                total=lenormand["champion_covered"]),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Aggregate adjudicated historical data without answer sheets")
    parser.add_argument("workspace", type=Path)
    parser.add_argument("public", type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.workspace, args.public), ensure_ascii=False, indent=2))
