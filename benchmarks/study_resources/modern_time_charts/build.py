import argparse
from collections import Counter, defaultdict
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

from context import shared_context

HERE = Path(__file__).resolve().parent
METHODS = ("daliuren", "qimen_time", "xiaoliuren", "meihua_time", "taiyi")


def load(path):
    return json.loads(path.read_bytes())


def lines(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    sys.modules[name] = result
    spec.loader.exec_module(result)
    return result


def build(workspace, repo):
    era_file = repo / "era_sets/evidence/native/events.jsonl"
    era = {case: (row["era_class"], row["event_group"], row["release"])
           for row in lines(era_file) for case in row["case_ids"]}
    index = load(repo / "paired/index.json")["methods"]
    pairs = {method: set() for method in METHODS}
    for method in METHODS:
        manifest = repo / index[method]["manifest"]
        if sha(manifest) != index[method]["sha256"]:
            raise ValueError("Frozen paired manifest did not match")
        pairs[method] = {row["event_id"] for row in load(manifest)["cases"]}
    public_era = {m: dict(Counter(era[case][0] for case in ids)) for m, ids in pairs.items()}
    annex = load(repo / "study_resources/hexagram_views_by_source/manifest.json")
    annex_views = defaultdict(set)
    for case, row in annex["cases"].items():
        for method in set(row["method_views"]) & set(METHODS):
            annex_views[method].add(case)
    public_intersection = set.intersection(*(ids for ids in pairs.values()))
    public_four = set.intersection(*(pairs[m] for m in METHODS if m != "taiyi"))
    modern = {case for case, (period, _, _) in era.items() if period == "modern"}
    local_extra = {}
    for pack in ("time_normalized", "time_new_normalized"):
        doc = load(workspace / "sources/github_publication" / pack / "manifest.json")
        local_extra[pack] = {m: sum(row["event_id"] not in pairs[m] and m in row["derived"]
                                    for row in doc["pairs"]) for m in METHODS}

    sys.path.insert(0, str(workspace))
    generator = module("time_coverage_generator", workspace / "sources/github_publication/time_new_normalized/build.py")
    native_api = module("time_coverage_native", repo / "era_sets/native.py")
    native = native_api.Native(repo)
    roster = {}
    for row in lines(repo / "era_sets/inventory.jsonl"):
        if row["primary_variant"] and row["case_id"] in modern and row["method"] in ("liuyao","daliuren_recorded"):
            if era[row["case_id"]][1:] == (row["event_group"], row["release"]):
                roster[row["case_id"]] = row

    candidates = []
    for row in lines(repo / "raw_data/field_sources/cases.jsonl"):
        case, method, release = row["case_id"], row["method"], row["release"]
        if case not in modern:
            continue
        if method == "liuyao" and release in ("field-v0.1.0", "field-v0.2.0"):
            original = row["observations"]
            if row["publisher"] == "天机六爻联赛":
                r = original["recorded"]
                clock = r["local_datetime_as_printed"]
                if clock:
                    lunar = r.get("lunar_month_day_as_printed", r.get("lunar_date_as_printed"))
                    candidates.append((case, "天机", clock, r["four_pillars"], lunar, row["observation_file"]))
            elif row["publisher"] == "destiny.to" and len(original["source_fields"]) == 1:
                f = original["source_fields"][0]["fields"]
                clock = f.get("cast_local_clock")
                if clock:
                    pillars = [f.get(k + "_ganzhi") for k in ("year", "month", "day", "hour")]
                    candidates.append((case, "DestinyNet", clock, pillars, None, row["observation_file"]))
        if method == "daliuren_recorded":
            r = row["observations"]["reported"]
            candidates.append((case, "六壬原盘", r["公历当地时刻"], r["原记四柱"], None, row["observation_file"]))

    path_f3 = "field_round3/tianji/researcher/initial_observations.json"
    for row in load(repo / path_f3):
        case, r = row["case_id"], row["recorded"]
        if case in modern and r["civil_local_as_printed"]:
            candidates.append((case, "天机", r["civil_local_as_printed"], r["four_pillars"],
                               r["lunar_date_as_printed"], path_f3))
    added = defaultdict(set)
    shared_context_case_ids = []
    proposals = []
    held = []
    out = HERE / "packets"
    for case, channel, clock, pillars, lunar, evidence in candidates:
        row = roster[case]
        try:
            boards, rejects, _ = generator.generate({"four_pillars": pillars,
                                                      "civil_datetime_as_printed": clock,
                                                      "lunar_month_day_as_printed": lunar})
        except (AssertionError, ValueError):
            held.append(dict(case=case, channel=channel, evidence=evidence,
                             reason="standard calendar parity or printed-date parser unresolved"))
            continue
        original = native.paper(row)
        if hashlib.sha256(native_api.canonical(original)).hexdigest() != row["paper_sha256"]:
            raise ValueError("Source paper differs from frozen native inventory")
        if "form" in original:
            form = {key: original["form"][key] for key in ("context", "questions", "instructions", "rationale")
                    if key in original["form"]}
        else:
            form = {"context": original["context"], "questions": [original["question"]],
                    "instructions": original["instructions"]}
        if tuple(q["id"] for q in form["questions"]) != tuple(row["question_ids"]):
            raise ValueError("Native packet IDs differ")
        form["context"], changed = shared_context(form["context"])
        if changed:
            shared_context_case_ids.append(case)
        target = {}
        for method, board in boards.items():
            if case in pairs[method] or case in annex_views[method]:
                continue
            case_dir = out / method
            case_dir.mkdir(parents=True, exist_ok=True)
            path = case_dir / (case + ".json")
            supported = "native_method_representation" if method == "daliuren" and channel == "六壬原盘" else "alternate_time_chart"
            if supported == "native_method_representation":
                continue
            derived = generator.redact_board(method, board)
            packet = dict(case_id=case, method=method, form=form, chart=derived)
            content = json.dumps(packet, ensure_ascii=False, indent=2)
            if any(value in content for value in ("http://", "https://", clock)):
                held.append(dict(case=case, method=method, channel=channel, evidence=evidence,
                                 reason="source locator or exact cast clock in recipient packet"))
                continue
            path.write_bytes((content + "\n").encode())
            added[method].add(case)
            target[method] = dict(path=path.relative_to(HERE).as_posix(), sha256=sha(path))
        proposals.append(dict(case=case, event=era[case][1], release=era[case][2], channel=channel,
                              evidence=evidence, source_manifest=row["edition_id"], question_ids=row["question_ids"],
                              source_paper_sha256=row["paper_sha256"], derived=target, rules_rejected=rejects))
    native_six = {case for case, channel, *_ in candidates if channel == "六壬原盘"}
    all_sets = {m: ((pairs[m] | annex_views[m]) & modern) | added[m] for m in METHODS}
    five_paired = set.intersection(*all_sets.values())
    five_with_native = set.intersection(*(cases | native_six if m == "daliuren" else cases
                                         for m, cases in all_sets.items()))
    four_sets = {m: v for m, v in all_sets.items() if m != "taiyi"}
    four_paired = set.intersection(*four_sets.values())
    four_with_native = set.intersection(*(cases | native_six if m == "daliuren" else cases
                                         for m, cases in four_sets.items()))
    report = dict(era_sha256=sha(era_file), public_by_era=public_era,
                  public_common_four=len(public_four & modern), public_common_five=len(public_intersection & modern),
                  local_staged_unpublished=local_extra, by_channel=dict(Counter(c[1] for c in candidates)),
                  annex_public_views={m: len(annex_views[m] & modern) for m in METHODS},
                  added={m: len(added[m]) for m in METHODS},
                  native_daliuren_separate=len(native_six),
                  modern_supported={m: len(all_sets[m]) for m in METHODS},
                  common_five_paired=sorted(five_paired),
                  common_five_including_native_recorded_six_ren=sorted(five_with_native),
                  common_four_paired=sorted(four_paired),
                  common_four_including_native_recorded_six_ren=sorted(four_with_native),
                  common_context=dict(policy="retain native facts and documented calendar; omit other method plate",
                                      adjusted_cases=sorted(shared_context_case_ids)),
                  period=proposals, held=held)
    (HERE / "coverage.json").write_bytes((json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode())
    print({k: report[k] for k in ("public_by_era", "public_common_four","public_common_five",
                                  "added", "modern_supported", "by_channel")})
    print(len(five_paired), len(five_with_native), len(held), len(native_six))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("workspace", type=Path)
    parser.add_argument("public", type=Path)
    args = parser.parse_args()
    build(args.workspace.resolve(), args.public.resolve())


