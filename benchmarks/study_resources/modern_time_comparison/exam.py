"""Issue one time-anchored method view of a frozen modern factual question."""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HOME = Path(__file__).resolve().parent
ROOT = HOME.parents[1]
ERA = ROOT / "era_sets"
SUPPLEMENT = ROOT / "study_resources/modern_time_charts"
MANIFEST = HOME / "manifest.json"
CHECKSUM = HOME / "manifest.sha256"

FOUR = ("daliuren", "qimen_time", "xiaoliuren", "meihua_time")
FIVE = FOUR + ("taiyi",)
COHORTS = {
    "four-derived": ("common_four_paired", FOUR, 100),
    "five-derived": ("common_five_paired", FIVE, 52),
    "four-with-recorded": ("common_four_including_native_recorded_six_ren", FOUR, 108),
    "five-with-recorded": ("common_five_including_native_recorded_six_ren", FIVE, 56),
}
STATES = {"correct", "incorrect", "partial", "abstained", "invalid", "not_received", "pending_review"}

sys.path[:0] = [str(ERA), str(ROOT)]
from build_inventory import check_subject
from deliver import lookup, open_scope, render
from field_round7.taiwan_time.paper import Taiwan
from field_round8.taiwan_time.paper import TaiwanEight
from native import Native
from paired import Paired
from paired_charts import EraCharts


def check(condition, message):
    if not condition:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def canonical(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def styled(data):
    return (json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def supplement_library():
    spec = importlib.util.spec_from_file_location("modern_time_supplement", SUPPLEMENT / "paper.py")
    check(spec is not None and spec.loader is not None, "Missing frozen time-chart reader")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Loader:
    def __init__(self):
        self.supplement = supplement_library()
        self.coverage, self.extra, self.coverage_sha = self.supplement.read_index()
        era_bytes = (ERA / "evidence/native/events.jsonl").read_bytes()
        check(sha(era_bytes) == self.coverage["era_sha256"], "Modern event chronology changed")
        self.events = {}
        for line in era_bytes.splitlines():
            event = json.loads(line)
            if event["era_class"] != "modern":
                continue
            for case in event["case_ids"]:
                check(case not in self.events, f"Ambiguous contemporary case: {case}")
                self.events[case] = (event["release"], event["event_group"], event["era_evidence_level"])
        self.taiwan_7, self.taiwan_8 = Taiwan(), TaiwanEight()
        self.taiwan = {}
        for source, included in ((self.taiwan_7, self.taiwan_7.rows), (self.taiwan_8, self.taiwan_8.strict_cases)):
            for case in included:
                row = source.rows[case]
                check(case not in self.events, f"PTT case already registered: {case}")
                self.taiwan[case] = source
                cluster = self.taiwan_8.prior_case_groups.get(case, row["participant_group"])
                self.events[case] = (row["release"], cluster, row.get("evidence_layer", "documented_cast_and_feedback"))
        check(set(self.taiwan_8.prior_case_groups) <= self.taiwan_7.rows.keys(), "Unregistered older participant case")
        self.legacy = {method: Paired(method) for method in FIVE}
        self.scope, rows = open_scope(ERA, "modern")
        self.recorded = {r["case_id"]: r for r in rows if r["method"] == "daliuren_recorded" and r["primary_variant"]}
        self.pilot_cases = {r["case"] for r in read(ROOT / "forms/pilot100.json")["cases"]}
        self.native = Native(ROOT)
        self.annex = EraCharts(ROOT, ERA)
        self.annex_rows = {row["case_id"]: row for row in self.annex.rows("modern")
                           if row["status"] == "available"}

    def choose(self, case, method, allow_recorded):
        if case in self.taiwan:
            provider = self.taiwan[case]
            row = provider.rows[case]
            doc = provider.issue(case, method)
            source = {"form": {"context": doc["context"], "questions": doc["questions"]},
                      "chart": doc["chart"], "calendar": doc["reference_calendar"]}
            return self.pack(source, [row["question_id"]], "ptt_dated", row["packets"][method]["sha256"])
        key = (case, method)
        old = self.legacy[method]
        if case in old.index:
            entry = old.index[case]
            unit = old.unit(case)
            primary = old.paper(case)
            return self.pack(primary, entry["qids"], "paired", entry["sha256"], unit.get("rule_version"))
        if key in self.extra:
            entry, locator = self.extra[key]
            packet = self.supplement.read_packet(key, (entry, locator))
            return self.pack(packet, entry["question_ids"], "time_supplement", locator["sha256"])
        if case in self.annex_rows and method in self.annex_rows[case]["method_views"]:
            entry = self.annex_rows[case]
            variant = "source"
            check(variant in entry["permitted_variants"], f"Missing source-order annex: {case}")
            doc = self.annex.issue("modern", case, method, variant)
            check(len(entry["source_question_ids"]) == 1, "Do not merge multiple annex charts")
            qid = entry["source_question_ids"][0]
            wrapped = {"case_id": case, "form": {"questions": doc["questions"], "context": doc["context"]},
                       "chart": doc["charts"][qid]}
            expected = self.annex.forms[case][method][variant]
            check(sha(canonical(doc)) == expected, f"Annex source digest differs: {case}")
            return self.pack(wrapped, entry["source_question_ids"], "dated_annex", expected)
        if method == "daliuren" and allow_recorded and case in self.recorded:
            entry = self.recorded[case]
            original = json.loads(render(self.native, entry))
            chart = dict(original["chart"])
            chart.pop("公历当地时刻", None)
            original["chart"] = chart
            return self.pack(original, entry["question_ids"], "recorded_daliuren", entry["paper_sha256"],
                             "原观测大六壬盘，保留可核四柱与课传")
        raise ValueError(f"No eligible modern method view: {case}/{method}")

    @staticmethod
    def pack(doc, qids, source, binding, rule=None):
        form = doc["form"]
        check("context" in form and "questions" in form and qids, "Source form is incomplete")
        return {
            "form": form, "calendar": doc.get("calendar"), "chart": doc["chart"], "question_ids": list(qids),
            "rule": rule, "origin": source, "upstream_sha256": binding,
        }

    def instance(self, case, methods):
        check(case in self.events, f"Unclassified modern case: {case}")
        release, cluster, chronology = self.events[case]
        allow_recorded = case not in self.coverage["common_four_paired"] and case not in self.taiwan
        views = {method: self.choose(case, method, allow_recorded) for method in methods}
        baseline = views["qimen_time"]
        references = baseline["form"]["questions"]
        qids = baseline["question_ids"]
        context = baseline["form"]["context"]
        calendar = baseline["calendar"]
        check(len(set(qids)) == len(qids), f"Repeated scored slot: {case}")
        check("【六爻排盘】" not in context, f"Foreign chart in shared context: {case}")
        papers = {}
        for method, view in views.items():
            check(view["form"]["questions"] == references and view["question_ids"] == qids,
                  f"Source question or options differ: {case}/{method}")
            # The time supplement uses the same question plus its calendar tail for the one dated annex.
            if view["origin"] == "dated_annex":
                check(case == "TC0E7BBA1F89D3" and context.split("\n", 1)[0] == view["form"]["context"],
                      f"Unresolved annex context change: {case}")
            else:
                check(view["form"]["context"] == context, f"Source context differs: {case}/{method}")
            check(view["calendar"] == calendar, f"Shared calendar differs: {case}/{method}")
            paper = {"case_id": case, "method": method, "context": context, "questions": references,
                     "chart": view["chart"]}
            if calendar is not None:
                paper["reference_calendar"] = calendar
            if view["rule"]:
                paper["rule_version"] = view["rule"]
            check_subject(paper)
            check("公历当地时刻" not in paper["chart"], "Source clock field exposed in recorded chart")
            rotated = rotate(paper)
            papers[method] = {
                "original": paper, "alternate": rotated, "origin": view["origin"],
                "upstream_sha256": view["upstream_sha256"],
            }
        return {
            "case_id": case, "event_group": cluster, "source_release": release, "era_evidence": chronology,
            "question_ids": qids, "cohort_can_use_recorded_chart": allow_recorded,
            "included_in_published_fixed100_plan": case in self.pilot_cases,
            "shared_stimulus_sha256": sha(canonical({"questions": references, "context": context, "calendar": calendar})),
            "papers": papers,
        }


def rotate(packet):
    order = deepcopy(packet)
    count = 0
    for q in order["questions"]:
        options = q.get("options")
        if not isinstance(options, list) or len(options) < 2:
            continue
        check(len({canonical(value) for value in options}) == len(options), "Duplicate option content")
        q["options"] = options[1:] + options[:1]
        count += 1
    return order if count else None


def build(loader):
    loader.taiwan_7.verify()
    loader.taiwan_8.verify()
    cohorts = {}
    all_cases = {}
    for name, (key, methods, expected) in COHORTS.items():
        ptt_cases = [case for case, provider in loader.taiwan.items()
                     if set(methods) <= set(provider.rows[case]["packets"])]
        cases = sorted([*loader.coverage[key], *ptt_cases])
        check(len(set(cases)) == len(cases) == expected, f"Cohort changed: {name}")
        cohorts[name] = {"cases": cases, "methods": methods}
        for case in cases:
            all_cases.setdefault(case, set()).update(methods)
    rows = {}
    for case, registered in sorted(all_cases.items()):
        entry = loader.instance(case, tuple(m for m in FIVE if m in registered))
        row = {k: v for k, v in entry.items() if k != "papers"}
        row["papers"] = {}
        for method, packet in entry["papers"].items():
            row["papers"][method] = {
                "origin": packet["origin"], "upstream_sha256": packet["upstream_sha256"],
                "original": sha(canonical(packet["original"])),
                "alternate": sha(canonical(packet["alternate"])) if packet["alternate"] is not None else None,
            }
        rows[case] = row
    cluster_members = {}
    for case, row in rows.items():
        cluster_members.setdefault(row["event_group"], []).append(case)
    repeated = {group: members for group, members in cluster_members.items() if len(members) > 1}
    check(all(set(members) <= loader.taiwan.keys() for members in repeated.values()), "Unexpected repeated event")
    check(repeated.get("TW-KUA-B") == ["TW-KUA-02", "TW-KUA-03"], "The recorded older participant split")
    return {"schema": "divination.modern-time-comparison.v2", "time_coverage_sha256": loader.coverage_sha,
            "ptt_index_sha256": loader.taiwan_7.index_sha, "later_ptt_index_sha256": loader.taiwan_8.index_sha,
            "modern_scope": loader.scope["scope_id"], "cohorts": cohorts, "rows": rows}


def distribution(manifest):
    rows = manifest["rows"]
    cohorts = {}
    for name, cohort in manifest["cohorts"].items():
        chosen = [rows[case] for case in cohort["cases"]]
        cohorts[name] = {"cases": len(chosen), "question_slots": sum(len(r["question_ids"]) for r in chosen),
                         "event_clusters": len({r["event_group"] for r in chosen}), "methods": cohort["methods"],
                         "also_in_published_fixed100_plan": sum(r["included_in_published_fixed100_plan"] for r in chosen),
                         "has_alternate": sum(bool(r["papers"]["qimen_time"]["alternate"]) for r in chosen)}
    return {"manifest_sha256": sha(MANIFEST.read_bytes()), "cohorts": cohorts, "distinct_cases": len(rows),
            "event_clusters": len({r["event_group"] for r in rows.values()}),
            "primary_papers": sum(len(r["papers"]) for r in rows.values()),
            "alternate_papers": sum(bool(p["alternate"]) for r in rows.values() for p in r["papers"].values())}


def score_summary(manifest, result):
    check(result.get("manifest_sha256") == sha(MANIFEST.read_bytes()), "Another edition was scored")
    group, method, order = result["cohort"], result["method"], result["order"]
    cohort = manifest["cohorts"][group]
    check(method in cohort["methods"] and order in {"original", "alternate"}, "Unsupported comparison condition")
    cases = {case: manifest["rows"][case] for case in cohort["cases"]
             if manifest["rows"][case]["papers"][method][order]}
    judgments = result["judgments"]
    check(isinstance(judgments, dict) and set(judgments) <= set(cases), "Additional case in judgment file")
    counts = Counter()
    for case, row in cases.items():
        states = judgments.get(case, {})
        check(isinstance(states, dict) and set(states) <= set(row["question_ids"]), "Question not in source form")
        check(all(state in STATES for state in states.values()), "Unregistered judgment state")
        counts.update(states.get(qid, "not_received") for qid in row["question_ids"])
    total = sum(counts.values())
    is_final = not (counts["pending_review"] or counts["not_received"])
    return {"cohort": group, "method": method, "order": order, "cases": len(cases), "question_slots": total,
            "event_clusters": len({r["event_group"] for r in cases.values()}),
            "states": dict(counts), "fixed_denominator_accuracy": counts["correct"] / total if is_final and total else None}


def load():
    raw = MANIFEST.read_bytes()
    check(sha(raw) == CHECKSUM.read_text(encoding="ascii").strip(), "Manifest digest differs")
    return json.loads(raw)


def choose_paper(manifest, case, group, method, order):
    cohort = manifest["cohorts"][group]
    check(case in cohort["cases"] and method in cohort["methods"], "Case or method outside specified cohort")
    row = manifest["rows"][case]
    expected = row["papers"][method][order]
    check(expected is not None, "Original open-response question has no option-order alternative")
    loader = Loader()
    check(loader.coverage_sha == manifest["time_coverage_sha256"] and
          loader.taiwan_7.index_sha == manifest["ptt_index_sha256"] and
          loader.taiwan_8.index_sha == manifest["later_ptt_index_sha256"] and
          loader.scope["scope_id"] == manifest["modern_scope"], "Source collection changed")
    available = tuple(m for m in FIVE if m in row["papers"])
    packet = loader.instance(case, available)["papers"][method][order]
    check(sha(canonical(packet)) == expected, "Output differs from frozen paper")
    return packet


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("freeze")
    actions.add_parser("verify")
    group_list = actions.add_parser("list")
    group_list.add_argument("--cohort", choices=COHORTS, required=True)
    for name in ("paper", "lookup", "choice-content"):
        p = actions.add_parser(name)
        p.add_argument("--case", required=True)
        p.add_argument("--cohort", choices=COHORTS, required=True)
        p.add_argument("--method", choices=FIVE, required=True)
        p.add_argument("--order", choices=("original", "alternate"), default="original")
        if name == "lookup":
            p.add_argument("--pointer", required=True)
        if name == "choice-content":
            p.add_argument("--question", required=True)
            p.add_argument("--position", type=int, required=True)
    score = actions.add_parser("score-summary")
    score.add_argument("--judgments", type=Path, required=True)
    args = parser.parse_args()
    if args.action in ("freeze", "verify"):
        rebuilt = build(Loader())
        data = styled(rebuilt)
        if args.action == "freeze" and not MANIFEST.exists() and not CHECKSUM.exists():
            MANIFEST.write_bytes(data)
            CHECKSUM.write_bytes((sha(data) + "\n").encode("ascii"))
        check(MANIFEST.read_bytes() == data and CHECKSUM.read_text("ascii").strip() == sha(data),
              "Frozen comparison differs")
        value = distribution(rebuilt)
    else:
        manifest = load()
        if args.action == "list":
            value = manifest["cohorts"][args.cohort]
        elif args.action == "score-summary":
            value = score_summary(manifest, read(args.judgments))
        else:
            value = choose_paper(manifest, args.case, args.cohort, args.method, args.order)
            if args.action == "lookup":
                value = lookup(value, args.pointer)
            elif args.action == "choice-content":
                question = next((q for q in value["questions"] if q["id"] == args.question), None)
                options = question.get("options") if question else None
                check(isinstance(options, list) and 1 <= args.position <= len(options),
                      "Choice position not in the requested question")
                value = {"case_id": args.case, "question_id": args.question, "content": options[args.position - 1]}
    sys.stdout.buffer.write(styled(value))


if __name__ == "__main__":
    main()
