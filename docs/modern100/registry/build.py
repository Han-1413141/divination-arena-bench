"""Rebuild the public index of modern fact cases from the release manifests."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

OUTPUT = Path(__file__).resolve().parent
REPO = OUTPUT.parents[2]
BASE_EVENTS = "era_sets/evidence/native/events.jsonl"
BASE_QUESTIONS = "docs/modern100/question_registry.csv"

METHOD_NAMES = {
    "daliuren_recorded": "daliuren",
    "yizhan_recorded": "yizhan",
    "大六壬": "daliuren",
    "测字": "wordtell",
    "签占": "lot_oracle",
    "金口诀": "jinkoujue",
    "大六壬金口诀": "jinkoujue",
    "太乙时计": "taiyi_hourly",
    "小六壬扩展六宫": "xiaoliuren_extended_six_palaces",
    "江氏小六壬": "xiaoliuren_jiang",
    "elder_futhark": "runes",
    "omikuji": "lot_oracle",
    "小雷诺曼": "petit_lenormand",
    "Vera Sibilla": "vera_sibilla",
}
HISTORICAL_RELEASE_COUNTS = {
    "v1.8.0": 202,
    "field-v0.1.0": 42,
    "field-v0.2.0": 90,
    "field-v0.3.0": 32,
    "field-v0.4.0": 12,
    "field-v0.5.0": 5,
    "field-v0.6.0": 16,
    "field-v0.7.0": 23,
    "field-v0.8.0": 45,
    "field-v0.9.0": 40,
    "field-v0.10.0": 46,
    "field-v0.11.0": 76,
    "field-v0.12.0": 37,
    "field-v0.13.0": 44,
    "field-v0.14.0": 17,
    "field-v0.15.0": 16,
    "field-v0.16.0": 26,
    "field-v0.17.0": 52,
    "field-v0.18.0": 12,
    "field-v0.19.0": 38,
    "field-v0.20.0": 44,
    "field-v0.21.0": 129,
    "field-v0.22.0": 85,
    "field-v0.23.0": 71,
    "field-v0.24.0": 72,
    "field-v0.25.0": 125,
    "field-v0.26.0": 53,
    "field-v0.27.0": 100,
    "field-v0.28.0": 36,
    "field-v0.29.0": 28,
    "field-v0.30.0": 100,
    "field-v0.31.0": 73,
    "field-v0.32.0": 31,
    "field-v0.33.0": 52,
    "field-v0.34.0": 40,
    "field-v0.35.0": 13,
    "field-v0.36.0": 21,
    "field-v0.37.0": 61,
    "field-v0.38.0": 97,
    "field-v0.39.0": 10,
    "field-v0.40.0": 8,
    "field-v0.41.0": 11,
    "field-v0.42.0": 62,
    "field-v0.43.0": 18,
    "field-v0.44.0": 3,
}


def read(path: str) -> Any:
    return json.loads((REPO / path).read_text(encoding="utf-8-sig"))


def event(
    release: str,
    event_id: str,
    cases: list[str],
    methods: list[str],
    record_file: str,
    **details: Any,
) -> dict[str, Any]:
    return {
        "release": release,
        "event_id": event_id,
        "case_ids": sorted(set(cases)),
        "native_methods": sorted({METHOD_NAMES.get(method, method) for method in methods}),
        "source_method_labels": sorted(set(methods)),
        "record_file": record_file,
        **details,
    }


def base_events() -> tuple[list[dict[str, Any]], Counter[str]]:
    source = (REPO / BASE_EVENTS).read_text(encoding="utf-8-sig")
    chronology: Counter[str] = Counter()
    questions = defaultdict(list)
    with (REPO / BASE_QUESTIONS).open(encoding="utf-8-sig", newline="") as handle:
        for question in csv.DictReader(handle):
            questions[question["event_group"]].append(question)

    events = []
    for line_number, line in enumerate(source.splitlines(), 1):
        row = json.loads(line)
        chronology[row["era_class"]] += 1
        if row["era_class"] != "modern":
            continue
        event_id = row["event_group"]
        strict = {
            f"{q['case_id']}:{q['question_id']}"
            for q in questions[event_id]
            if q["comparison"] == "strict"
        }
        events.append(event(
            row["release"], event_id, row["case_ids"], row["methods"], BASE_EVENTS,
            record_position=f"line:{line_number}", evidence_layer=row["era_evidence_level"],
            strict_champion_question_ids=sorted(strict),
        ))
    return events, chronology


def western_and_indian(folder: str, release: str) -> list[dict[str, Any]]:
    path = f"{folder}/manifest.json"
    result = []
    for case_id, entry in read(path)["questions"].items():
        method = entry["method"]
        extra = {}
        if case_id == "H06B4F15":
            # The sixth edition traces this to a KP source and supplies a Western chart only.
            method = "jyotish_prashna"
            extra["published_chart_methods"] = [entry["method"]]
        result.append(event(
            release, entry["event_group"], [case_id], [method], path,
            evidence_layer=entry["source_layer"], **extra,
        ))
    return result


def cards(folder: str, release: str) -> list[dict[str, Any]]:
    path = f"{folder}/manifest.json"
    return [
        event(release, row.get("event_id", row["case_id"]), [row["case_id"]], [row["method"]],
              path, evidence_layer=row.get("evidence_tier", "see_edition_source"),
              **({"analysis_groups": ["competition:10tarot:oko_saurona"],
                   "human_reference": "same_fact_ranked_competition_modified_input"}
                 if "tarot_competition" in folder else {}))
        for row in read(path)["case_rows"]
    ]


def japan(folder: str, release: str, clusters_path: str | None = None) -> list[dict[str, Any]]:
    path = f"{folder}/manifest.json"
    clusters = {row["case_id"]: row for row in read(clusters_path or f"{folder}/clusters.json")["events"]}
    result = []
    for row in read(path)["cases"]:
        case_id = row["id"]
        cluster = clusters[case_id]
        result.append(event(
            release, cluster["event_id"], [case_id], [row["method"]], path,
            evidence_layer="published_original_hexagram_and_reveal",
            analysis_groups=[f"session:{release}:{cluster['session_group']}",
                             "respondent:tokyo-yizhan:R01"],
        ))
    return result


def time_cases(number: int, part: str, method: str) -> list[dict[str, Any]]:
    folder = f"field_round{number}/{part}"
    manifest = f"{folder}/new_case_manifest.json"
    index = read(f"{folder}/index.json")["rows"]
    indexed = {row.get("case_id", row.get("id")): row for row in index}
    result = []
    for case in read(manifest)["cases"]:
        case_id = case["case_id"]
        provenance = indexed[case_id]
        if provenance.get("duplicate_event_ids"):
            raise ValueError(f"{case_id} repeats an earlier event")
        aliases = provenance.get("cross_release_participant_group_ids", [])
        if len(aliases) > 1:
            raise ValueError(f"{case_id} requires an explicit cross-release participant mapping")
        source_platform = "ptt" if part == "taiwan_time" else "yuanheng"
        participant = aliases[0] if aliases else provenance["participant_group"]
        result.append(event(
            f"field-v0.{number}.0", case_id, [case_id], [method], manifest,
            evidence_layer=provenance.get("evidence_layer", "opening_and_later_feedback"),
            analysis_groups=[f"participant:{source_platform}:{participant}"],
        ))
    return result


def source_exam(folder: str, release: str, *, clusters: str | None = None) -> list[dict[str, Any]]:
    path = f"{folder}/exam.json"
    cluster_by_id = read(clusters)["cases"] if clusters else {}
    return [
        event(release, row["id"], [row["id"]], [row["method"]], path,
              **({"analysis_groups": [f"participant:destinynet:{cluster_by_id[row['id']]}"]}
                 if row["id"] in cluster_by_id else {}))
        for row in read(path)
    ]


def collect() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    rows, chronology = base_events()
    folder = "field_round4"
    path = f"{folder}/case_index.json"
    ptt_groups = {row["id"]: row["participant_group"]
                  for row in read("field_round7/taiwan_time/index.json")["rows"]
                  if row["release"] == "field-v0.4.0"}
    for row in read(path)["cases"]:
        case_id = row["case_id"]
        groups = [f"participant:ptt:{ptt_groups[case_id]}"] if case_id in ptt_groups else []
        rows.append(event(
            "field-v0.4.0", case_id, [case_id], [row["method"]], path,
            evidence_layer=row["source_layer"], analysis_groups=groups,
        ))

    rows.extend(cards("field_round5/public", "field-v0.5.0"))
    rows.extend(cards("field_round6/cards/public", "field-v0.6.0"))
    rows.extend(western_and_indian("field_round6/western_horary", "field-v0.6.0"))
    rows.extend(source_exam("field_round6/daliuren", "field-v0.6.0"))
    for number in (7, 8):
        release = f"field-v0.{number}.0"
        folder = f"field_round{number}"
        rows.extend(cards(f"{folder}/cards/public", release))
        rows.extend(western_and_indian(f"{folder}/astro", release))
        rows.extend(source_exam(f"{folder}/oracles", release))
        rows.extend(time_cases(number, "taiwan_time", "liuyao"))
    rows.extend(japan("field_round8/japan/edition", "field-v0.8.0"))
    rows.extend(japan("field_round9/japan/edition", "field-v0.9.0"))
    rows.extend(cards("field_round9/tarot_competition", "field-v0.9.0"))
    rows.extend(western_and_indian("field_round9/astro", "field-v0.9.0"))
    rows.extend(source_exam("field_round9/wordtell", "field-v0.9.0",
                            clusters="field_round9/wordtell/participant_clusters.json"))
    rows.extend(time_cases(9, "time", "qimen"))
    release = "field-v0.10.0"
    rows.extend(cards("field_round10/cards/public", release))
    rows.extend(japan(
        "field_round10/japan/public/yizhan/original", release,
        clusters_path="field_round10/japan/public/clusters.json",
    ))
    rows.extend(western_and_indian("field_round10/astro", release))
    rows.extend(source_exam("field_round10/rare", release,
                            clusters="field_round10/rare_participant_clusters.json"))
    europe_path = "field_round10/europe/paper.json"
    europe = read(europe_path)
    rows.append(event(release, europe["case_id"], [europe["case_id"]], [europe["method"]],
                      europe_path, evidence_layer="public_reader_then_outcome"))

    release = "field-v0.11.0"
    folder = "field_round11"
    for card in cards(f"{folder}/cards/public", release):
        if "FC11-FDA48B0CE1" in card["case_ids"]:
            card["human_reference"] = "same_fact_ranked_competition_modified_input"
        rows.append(card)
    rows.extend(western_and_indian(f"{folder}/astro", release))
    rows.extend(source_exam(f"{folder}/rare", release, clusters=f"{folder}/rare_clusters.json"))
    jp_manifest = f"{folder}/japan/public/yizhan/original/manifest.json"
    jp_clusters = {r["case_id"]: r for r in read(f"{folder}/japan/public/clusters.json")["events"]}
    for case in read(jp_manifest)["cases"]:
        cluster = jp_clusters[case["id"]]
        groups = [f"session:5ch-iching:{cluster['session_group']}"]
        for dimension in ("respondent_group", "host_group"):
            if cluster.get(dimension):
                groups.append(f"{dimension}:5ch-iching:{cluster[dimension]}")
        rows.append(event(release, cluster["event_id"], [case["id"]], [case["method"]], jp_manifest,
                          evidence_layer=cluster["chart_timing"], analysis_groups=groups))
    community_cases = f"{folder}/english_yi/manifest.json"
    for case in read(community_cases)["case_rows"]:
        rows.append(event(release, case["event_id"], [case["case_id"]], case["native_methods"],
                          community_cases, evidence_layer=case["evidence_layer"]))
    dal = f"{folder}/contests/original.json"
    case = read(dal)
    rows.append(event(release, case["id"], [case["id"]], ["daliuren"], dal,
                      evidence_layer="opening_and_later_self_report"))
    french = f"{folder}/europe/papers.json"
    for case_id in read(french):
        rows.append(event(release, case_id, [case_id], ["french_cartomancy"], french,
                          evidence_layer="public_reader_or_querent_then_outcome"))

    release = "field-v0.12.0"
    folder = "field_round12"
    rows.extend(western_and_indian(f"{folder}/astro", release))
    rows.extend(western_and_indian(f"{folder}/astro/supplement", release))
    french = f"{folder}/europe/papers.json"
    for case_id, case in read(french).items():
        rows.append(event(release, case_id, [case_id], [case["deck"]], french,
                          evidence_layer="public_reader_or_querent_then_outcome"))
    rare = f"{folder}/rare/exam.json"
    for case in read(rare):
        if case["id"] == "F12-XLR-12":
            # The date attached to the surviving reprint is not the date of the event.
            continue
        rows.append(event(release, case["id"], [case["id"]], [case["术式"]], rare,
                          evidence_layer="author_retrospective",
                          analysis_groups=["source_author:jiang-small-liuren:field12"]))
    uncommon = f"{folder}/minority/public/research/source_index.json"
    for case in read(uncommon)["rows"]:
        if case["era"] == "modern":
            rows.append(event(release, case["id"], [case["id"]], [case["method"]], uncommon,
                              evidence_layer=case["evidence"]))

    release = "field-v0.13.0"
    folder = "field_round13"
    rows.extend(western_and_indian(f"{folder}/astro", release))
    europe = f"{folder}/europe/papers.json"
    for case_id in read(europe):
        rows.append(event(release, case_id, [case_id], ["petit_lenormand"], europe,
                          evidence_layer="public_reader_and_later_outcome"))
    rare = f"{folder}/rare/exam.json"
    method_ids = {"时家奇门": "qimen", "梅花易数": "meihua", "金口诀": "jinkoujue"}
    for case in read(rare):
        rows.append(event(release, case["id"], [case["id"]], [method_ids[case["术式"]]], rare,
                          evidence_layer=case["证据层"], analysis_groups=[case["来源簇"]]))
    dal = f"{folder}/contests/original.json"
    case = read(dal)
    rows.append(event(release, case["id"], [case["id"]], ["daliuren"], dal,
                      evidence_layer="public_readers_and_later_report"))
    minority = f"{folder}/minority/public/research/source_index.json"
    for case in read(minority)["rows"]:
        if case["era"] == "modern":
            rows.append(event(release, case["id"], [case["id"]], [case["method"]], minority,
                              evidence_layer=case["evidence"]))

    for edition in (14, 15):
        release = f"field-v0.{edition}.0"
        folder = f"field_round{edition}"
        astronomy = f"{folder}/astro/source_index.json"
        astro_rows = read(astronomy)["cases"]
        for row in western_and_indian(f"{folder}/astro", release):
            case_id = row["case_ids"][0]
            publication = astro_rows[case_id]["source"]["publication"]
            row["analysis_groups"] = [f"practice_archive:{publication}"]
            rows.append(row)
        if edition == 14:
            europe = f"{folder}/europe/source_index.json"
            for case_id in read(europe):
                rows.append(event(release, case_id, [case_id], ["petit_lenormand"], europe,
                                  evidence_layer="public_reader_and_later_outcome"))
        else:
            europe = f"{folder}/europe/cases.jsonl"
            for line in (REPO / europe).read_text(encoding="utf-8-sig").splitlines():
                case = json.loads(line)
                case_id = case["case_id"]
                rows.append(event(release, case_id, [case_id], [METHOD_NAMES[case["method"]]], europe,
                                  evidence_layer="public_reader_and_later_outcome"))

    index = "field_round16/source_index.json"
    for case_id, record in read(index).items():
        rows.append(event("field-v0.16.0", case_id, [case_id], [record["method"]], index,
                          evidence_layer=record["layer"], analysis_groups=[record["cluster"]],
                          task_group=record["scope"]))

    index = "field_round17/source_index.json"
    for case_id, record in read(index).items():
        rows.append(event("field-v0.17.0", case_id, [case_id], [record["method"]], index,
                          evidence_layer=record["layer"], analysis_groups=[record["cluster"]]))

    index = "field_round18/source_index.json"
    for case_id, record in read(index).items():
        rows.append(event("field-v0.18.0", case_id, [case_id], [record["method"]], index,
                          evidence_layer=record["layer"], analysis_groups=[record["cluster"]]))

    index = "field_round19/source_index.json"
    for case_id, record in read(index).items():
        rows.append(event("field-v0.19.0", case_id, [case_id], [record["method"]], index,
                          evidence_layer=record["layer"], analysis_groups=[record["cluster"]]))

    index = "field_round20/source_index.json"
    for case_id, record in read(index).items():
        rows.append(event("field-v0.20.0", case_id, [case_id], [record["method"]], index,
                          evidence_layer=record["layer"], analysis_groups=[record["cluster"]]))

    index = "field_round21/source_index.json"
    for case_id, record in read(index).items():
        rows.append(event("field-v0.21.0", case_id, [case_id], [record["method"]], index,
                          evidence_layer=record["layer"], analysis_groups=[record["cluster"]]))

    index = "field_round22/source_index.json"
    for case_id, record in read(index).items():
        rows.append(event("field-v0.22.0", case_id, [case_id], [record["method"]], index,
                          evidence_layer=record["layer"], analysis_groups=[record["cluster"]]))

    index = "field_round23/source_index.json"
    for case_id, record in read(index).items():
        rows.append(event("field-v0.23.0", case_id, [case_id], [record["method"]], index,
                          evidence_layer=record["layer"], analysis_groups=[record["cluster"]]))

    index = "field_round23/plum/source_index.json"
    for case_id, record in read(index).items():
        rows.append(event("field-v0.23.0", case_id, [case_id], ["meihua"], index,
                          evidence_layer=record["layer"], analysis_groups=[record["cluster"]]))

    index = "field_round24/source_index.json"
    for case_id, record in read(index).items():
        rows.append(event("field-v0.24.0", case_id, [case_id], [record["method"]], index,
                          evidence_layer=record["layer"], analysis_groups=[record["cluster"]]))

    index = "field_round25/source_index.json"
    for case_id, record in read(index).items():
        rows.append(event("field-v0.25.0", case_id, [case_id], [record["method"]], index,
                          evidence_layer=record["layer"], analysis_groups=record.get("analysis_groups",[record["cluster"]]),
                          adapted_scope_or_cutoff=record["adapted_scope_or_cutoff"]))

    index = "field_round26/source_index.json"
    for case_id, record in read(index).items():
        rows.append(event("field-v0.26.0", case_id, [case_id], [record["method"]], index,
                          evidence_layer=record["layer"], analysis_groups=record.get("analysis_groups",[record["cluster"]]),
                          adapted_scope_or_cutoff=record["adapted_scope_or_cutoff"]))

    index = "field_round27/source_index.json"
    for case_id, record in read(index).items():
        rows.append(event("field-v0.27.0", record["event_id"], [case_id], ["tarot"], index,
                          evidence_layer=record["layer"], analysis_groups=record["analysis_groups"],
                          workshop_rank=record["ranking"], answer_format="open"))

    index = "field_round28/source_index.json"
    for case_id, record in read(index).items():
        rows.append(event("field-v0.28.0", case_id, [case_id], [record["method"]], index,
                          evidence_layer=record["layer"], analysis_groups=record.get("analysis_groups",[record["cluster"]]),
                          adapted_scope_or_cutoff=record["adapted_scope_or_cutoff"]))

    for index in ("field_round29/source_index.json","field_round29/open/source_index.json"):
        for case_id, record in read(index).items():
            rows.append(event("field-v0.29.0", record["event_id"], [case_id], [record["method"]], index,
                              evidence_layer=record["layer"], analysis_groups=record["analysis_groups"],
                              answer_format=record["answer_format"]))

    index = "field_round30/source_index.json"
    for case_id, record in read(index).items():
        rows.append(event("field-v0.30.0", case_id, [case_id], [record["method"]], index,
                          evidence_layer=record["layer"], analysis_groups=record["analysis_groups"],
                          adapted_scope_or_cutoff=record["adapted_scope_or_cutoff"]))

    for index in ('field_round31/source_index.json',):
        for case_id, record in read(index).items():
            rows.append(event("field-v0.31.0", record.get("event_id", case_id), [case_id],
                              [record["method"]], index, evidence_layer=record["layer"],
                              analysis_groups=record["analysis_groups"],
                              answer_format=record.get("answer_format", "choice"),
                              adapted_scope_or_cutoff=record.get("adapted_scope_or_cutoff", False)))

    for index in ('field_round32/source_index.json',):
        for case_id, record in read(index).items():
            rows.append(event("field-v0.32.0", record.get("event_id", case_id), [case_id],
                              [record["method"]], index, evidence_layer=record["layer"],
                              analysis_groups=record["analysis_groups"],
                              answer_format=record.get("answer_format", "choice"),
                              adapted_scope_or_cutoff=record.get("adapted_scope_or_cutoff", False)))

    for index in ('field_round33/source_index.json', 'field_round33/open/source_index.json'):
        for case_id, record in read(index).items():
            rows.append(event("field-v0.33.0", record.get("event_id", case_id), [case_id],
                              [record["method"]], index, evidence_layer=record["layer"],
                              analysis_groups=record["analysis_groups"],
                              answer_format=record.get("answer_format", "choice"),
                              adapted_scope_or_cutoff=record.get("adapted_scope_or_cutoff", False)))

    for index in ('field_round34/source_index.json',):
        for case_id, record in read(index).items():
            rows.append(event("field-v0.34.0", record.get("event_id", case_id), [case_id],
                              [record["method"]], index, evidence_layer=record["layer"],
                              analysis_groups=record["analysis_groups"],
                              answer_format=record.get("answer_format", "choice"),
                              adapted_scope_or_cutoff=record.get("adapted_scope_or_cutoff", False)))

    for index in ('field_round35/source_index.json',):
        for case_id, record in read(index).items():
            rows.append(event("field-v0.35.0", record.get("event_id", case_id), [case_id],
                              [record["method"]], index, evidence_layer=record["layer"],
                              analysis_groups=record["analysis_groups"],
                              answer_format=record.get("answer_format", "choice"),
                              adapted_scope_or_cutoff=record.get("adapted_scope_or_cutoff", False)))

    for index in ('field_round36/source_index.json', 'field_round36/timing/source_index.json'):
        for case_id, record in read(index).items():
            rows.append(event("field-v0.36.0", record.get("event_id", case_id), [case_id],
                              [record["method"]], index, evidence_layer=record["layer"],
                              analysis_groups=record["analysis_groups"],
                              answer_format=record.get("answer_format", "choice"),
                              adapted_scope_or_cutoff=record.get("adapted_scope_or_cutoff", False)))

    for index in ('field_round37/source_index.json',):
        for case_id, record in read(index).items():
            rows.append(event("field-v0.37.0", record.get("event_id", case_id), [case_id],
                              [record["method"]], index, evidence_layer=record["layer"],
                              analysis_groups=record["analysis_groups"],
                              answer_format=record.get("answer_format", "choice"),
                              adapted_scope_or_cutoff=record.get("adapted_scope_or_cutoff", False)))

    for index in ('field_round38/new/source_index.json',):
        for case_id, record in read(index).items():
            rows.append(event("field-v0.38.0", record.get("event_id", case_id), [case_id],
                              [record["method"], *record.get("additional_original_methods", [])], index, evidence_layer=record["layer"],
                              analysis_groups=record["analysis_groups"],
                              answer_format=record.get("answer_format", "choice"),
                              adapted_scope_or_cutoff=record.get("adapted_scope_or_cutoff", False)))

    for index in ('field_round39/source_index.json', 'field_round39/open/source_index.json'):
        for case_id, record in read(index).items():
            rows.append(event("field-v0.39.0", record.get("event_id", case_id), [case_id],
                              [record["method"], *record.get("additional_original_methods", [])], index, evidence_layer=record["layer"],
                              analysis_groups=record["analysis_groups"],
                              answer_format=record.get("answer_format", "choice"),
                              adapted_scope_or_cutoff=record.get("adapted_scope_or_cutoff", False)))

    for index in ('field_round40/source_index.json', 'field_round40/open/source_index.json', 'field_round40/piacentine/source_index.json'):
        for case_id, record in read(index).items():
            rows.append(event("field-v0.40.0", record.get("event_id", case_id), [case_id],
                              [record["method"], *record.get("additional_original_methods", [])], index, evidence_layer=record["layer"],
                              analysis_groups=record["analysis_groups"],
                              answer_format=record.get("answer_format", "choice"),
                              adapted_scope_or_cutoff=record.get("adapted_scope_or_cutoff", False)))

    for index in ('field_round41/source_index.json', 'field_round41/open/source_index.json'):
        for case_id, record in read(index).items():
            rows.append(event("field-v0.41.0", record.get("event_id", case_id), [case_id],
                              [record["method"], *record.get("additional_original_methods", [])], index, evidence_layer=record["layer"],
                              analysis_groups=record["analysis_groups"],
                              answer_format=record.get("answer_format", "choice"),
                              adapted_scope_or_cutoff=record.get("adapted_scope_or_cutoff", False)))

    for index in ('field_round42/new/source_index.json',):
        for case_id, record in read(index).items():
            rows.append(event("field-v0.42.0", record.get("event_id", case_id), [case_id],
                              [record["method"], *record.get("additional_original_methods", [])], index, evidence_layer=record["layer"],
                              analysis_groups=record["analysis_groups"],
                              answer_format=record.get("answer_format", "choice"),
                              adapted_scope_or_cutoff=record.get("adapted_scope_or_cutoff", False)))

    for index in ('field_round43/source_index.json', 'field_round43/open/source_index.json'):
        for case_id, record in read(index).items():
            rows.append(event("field-v0.43.0", record.get("event_id", case_id), [case_id],
                              [record["method"], *record.get("additional_original_methods", [])], index, evidence_layer=record["layer"],
                              analysis_groups=record["analysis_groups"],
                              answer_format=record.get("answer_format", "choice"),
                              adapted_scope_or_cutoff=record.get("adapted_scope_or_cutoff", False)))

    for index in ('field_round44/new/source_index.json',):
        for case_id, record in read(index).items():
            rows.append(event("field-v0.44.0", record.get("event_id", case_id), [case_id],
                              [record["method"], *record.get("additional_original_methods", [])], index, evidence_layer=record["layer"],
                              analysis_groups=record["analysis_groups"],
                              answer_format=record.get("answer_format", "choice"),
                              adapted_scope_or_cutoff=record.get("adapted_scope_or_cutoff", False)))

    events_seen = set()
    cases_seen: dict[str, str] = {}
    for row in rows:
        event_id = row["event_id"]
        if event_id in events_seen:
            raise ValueError(f"Repeated event ID {event_id}")
        events_seen.add(event_id)
        for case_id in row["case_ids"]:
            previous = cases_seen.setdefault(case_id, event_id)
            if previous != event_id:
                raise ValueError(f"Case ID {case_id} links to both {previous} and {event_id}")
        if not (REPO / row["record_file"]).is_file():
            raise ValueError(f"Missing source index for {event_id}")
    release_counts = Counter(row["release"] for row in rows)
    for release, count in HISTORICAL_RELEASE_COUNTS.items():
        if count != release_counts[release]:
            raise ValueError(f"{release} has {release_counts[release]} registered events, expected {count}")
    methods = Counter(method for row in rows for method in row["native_methods"])
    summary = {
        "schema": 1,
        "modern_events": len(rows),
        "base_era_counts": dict(sorted(chronology.items())),
        "later_undated_cases_outside_this_registry": [
            {"case_id": "F12-XLR-12", "record_file": "field_round12/rare/source_index.json"}
        ],
        "events_by_release": dict(release_counts),
        "events_by_native_method": dict(sorted(methods.items())),
        "gap_to_100_by_native_method": {name: max(0, 100-count) for name, count in sorted(methods.items())},
        "events_documented_in_multiple_native_methods": sum(len(row["native_methods"]) > 1 for row in rows),
        "base_strict_champion_question_count": sum(len(row.get("strict_champion_question_ids", [])) for row in rows),
    }
    return sorted(rows, key=lambda row: (row["release"], row["event_id"])), summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="write the rebuilt JSON and JSONL")
    args = parser.parse_args()
    rows, summary = collect()
    outputs = {
        "events.jsonl": "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows),
        "counts.json": json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
    }
    for filename, content in outputs.items():
        path = OUTPUT / filename
        if args.write:
            path.write_text(content, encoding="utf-8", newline="\n")
        elif path.read_text(encoding="utf-8") != content:
            raise SystemExit(f"{path.name} differs from the known release manifests.")
    print(f"Verified {summary['modern_events']} modern events and {len(summary['events_by_native_method'])} native method labels.")


if __name__ == "__main__":
    main()
