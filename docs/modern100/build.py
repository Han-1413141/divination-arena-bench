import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path

EVENTS = "era_sets/evidence/native/events.jsonl"
EVENT_SHA = "a41777cea848052394913cedc2a7c6e0bb0111c50213fa00e64fa380b08c4711"
ALIASES = {"yizhan_recorded": "yizhan", "daliuren_recorded": "daliuren"}


def load(path):
    return json.loads(path.read_bytes())


def read_lines(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def comparison(row):
    edition, tier = row["edition_id"], row["evidence_tier"]
    if tier == "赛事主卷":
        return "strict"
    if edition == "field_editions/tianji":
        return "strict" if tier == "same_round_native_first_prize" else "rank_linkage"
    if edition in ("field_followups/tianji/edition", "field_round3/tianji/edition"):
        return "strict"
    if edition == "supplements/liuyao-first-question":
        return "question_subset"
    if edition in ("supplements/contest-overall-winner", "supplements/contest-joint-winner",
                   "supplements/tarot-disc-round"):
        return "image_or_context_changed"
    return "no_strict_reference_recorded"


def write_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def build(repo, out):
    if hashlib.sha256((repo / EVENTS).read_bytes()).hexdigest() != EVENT_SHA:
        raise ValueError("Frozen event index digest differs")
    events = read_lines(repo / EVENTS)
    if Counter(e["era_class"] for e in events) != {"modern": 366, "undated": 45}:
        raise ValueError("Frozen event totals differ")

    by_key = defaultdict(list)
    for row in read_lines(repo / "era_sets/inventory.jsonl"):
        if row["primary_variant"]:
            by_key[row["release"], row["event_group"], row["method"]].append(row)

    detail = []
    event_stats = defaultdict(Counter)
    question_sets = defaultdict(lambda: defaultdict(set))
    unmatched = []
    for event in events:
        release, group, era = (event[k] for k in ("release", "event_group", "era_class"))
        for raw_method in event["methods"]:
            method = ALIASES.get(raw_method, raw_method)
            event_stats[method][era] += 1
            rows = [r for r in by_key[release, group, raw_method] if r["case_id"] in event["case_ids"]]
            if not rows:
                unmatched.append([release, group, raw_method])
            for row in rows:
                category = comparison(row)
                for question in row["question_ids"]:
                    detail.append(dict(release=release, event_group=group, era=era,
                                       method=method, source_method=raw_method, case_id=row["case_id"],
                                       question_id=question, edition=row["edition_id"],
                                       comparison=category, evidence_tier=row["evidence_tier"]))
                    if era == "modern":
                        key = (release, group, question)
                        question_sets[method]["scored"].add(key)
                        question_sets[method][category].add(key)

    methods = []
    for method, count in sorted(event_stats.items(), key=lambda item: (-item[1]["modern"], item[0])):
        qs = question_sets[method]
        methods.append(dict(method=method, modern_events=count["modern"], undated_events=count["undated"],
                            modern_scoreable_questions=len(qs["scored"]),
                            strict_champion_questions=len(qs["strict"]),
                            rank_linkage_questions=len(qs["rank_linkage"]),
                            question_subset=len(qs["question_subset"]),
                            image_or_context_changed=len(qs["image_or_context_changed"]),
                            native_event_gap=max(100-count["modern"], 0),
                            strict_question_gap=max(100-len(qs["strict"]), 0)))

    catalog = load(repo / "method_support/catalog.json")["entries"]
    known = {r["method"]: r["modern_events"] for r in methods}
    catalog_rows = []
    for entry in catalog:
        links = sorted(set(entry.get("public_interface_ids", [])) & set(known))
        if entry["id"] in known:
            links = sorted(set(links) | {entry["id"]})
        catalog_rows.append(dict(id=entry["id"], name=entry["name"], entry_class=entry["entry_class"],
                                 kind=entry["kind"], support_level=entry["support_level"],
                                 possible_interface_links="|".join(links), entry_source_count=len(entry["sources"])))
    paired = load(repo / "era_sets/paired_charts_validation.json")["by_era"]["modern"]
    paired_rows = []
    modern = {e["event_group"]: e for e in events if e["era_class"] == "modern"}
    for method, record in load(repo / "paired/index.json")["methods"].items():
        for item in load(repo / record["manifest"])["cases"]:
            event_id = item["event_id"]
            if event_id in modern:
                paired_rows.append(dict(source="paired/index.json", method=method, event=event_id,
                                        questions=len(item["qids"])))
    for row in read_lines(repo / "era_sets/inventory.jsonl"):
        event = modern.get(row["event_group"])
        if (event and row["release"] == event["release"] and row["primary_variant"]
                and row["evidence_tier"] == "原卦重排"):
            paired_rows.append(dict(source="era_sets/inventory.jsonl", method=row["method"],
                                    event=row["event_group"], questions=len(row["question_ids"])))
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "paired_core_views.csv", paired_rows)
    write_csv(out / "methods.csv", methods)
    write_csv(out / "question_registry.csv", detail)
    write_csv(out / "catalog_entries.csv", catalog_rows)
    result = dict(event_index_sha256=EVENT_SHA, total_modern_events=366, total_undated_events=45,
                  catalog_classes=dict(Counter(e["entry_class"] for e in catalog)),
                  unmatched_native_links=unmatched, methods=methods,
                  supplementary_paired_by_era=paired)
    (out / "summary.json").write_bytes((json.dumps(result, ensure_ascii=False, indent=2)+"\n").encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Rebuild the modern native-case count from public inputs")
    parser.add_argument("repo", type=Path)
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    build(args.repo, args.out)

