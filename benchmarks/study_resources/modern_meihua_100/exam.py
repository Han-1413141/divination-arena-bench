"""Issue one frozen modern case with a precomputed single-moving-line Plum Blossom chart."""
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
METHOD = "meihua_single"
MANIFEST = HOME / "manifest.json"
CHECKSUM = HOME / "manifest.sha256"

sys.path[:0] = [str(ERA), str(ROOT)]
from build_inventory import check_subject
from deliver import lookup, open_scope, render
from native import Native
from paired import Paired
from paired_charts import EraCharts
from bench import Edition

STATUSES = {"correct", "incorrect", "abstained", "invalid", "partial", "pending_review", "not_received"}


def read(path):
    return json.loads(path.read_bytes())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def write(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def verify(condition, message):
    if not condition:
        raise ValueError(message)


def jsonl(path):
    with path.open(encoding="utf-8-sig") as f:
        return [json.loads(line) for line in f if line.strip()]


def selected(questions, qid):
    matches = [q for q in questions if q["id"] == qid]
    verify(len(matches) == 1, f"Missing or repeated question in source form: {qid}")
    return matches[0]


class Library:
    def __init__(self):
        self.old = Paired(METHOD)
        self.native = Native(ROOT)
        self.scope, editions = open_scope(ERA, "modern")
        self.community = {r["case_id"]: r for r in editions if r["primary_variant"] and r["method"] == METHOD
                          and r["edition_id"] == "community_cases" and r["evidence_tier"] == "原卦重排"}
        self.views = EraCharts(ROOT, ERA)
        self.japan = ROOT / "field_round4/japan/public/original"
        self.originals = jsonl(ERA / "evidence/native/events.jsonl")

    def register(self):
        old_sources = {}
        for source in self.originals:
            if source["release"] == "v1.8.0" and source["era_class"] == "modern":
                for case in source["case_ids"]:
                    verify(case not in old_sources, f"Repeated native case: {case}")
                    old_sources[case] = source

        registered = []
        for case, entry in self.old.index.items():
            if case in old_sources:
                source = old_sources[case]
                registered.append(self.record("tianji", case, source["event_group"], "v1.8.0", entry["qids"]))
        for case, entry in self.community.items():
            registered.append(self.record("community", case, entry["event_group"],
                                          entry["release"], entry["question_ids"]))
        for entry in self.views.rows("modern"):
            if METHOD not in entry["method_views"] or entry["status"] != "available":
                continue
            variant = "A" if "A" in entry["permitted_variants"] else "source"
            registered.append(self.record("japan_archive", entry["case_id"], entry["event_group"],
                                          entry["source_release"], entry["source_question_ids"], variant))

        original = Edition(self.japan)
        intro = read(ROOT / "field_round4/case_index.json")
        case = "YZ-K804F2"
        verify(list(original.index) == [case], "Unexpected original Japanese paper")
        current = next(r for r in intro["cases"] if r["case_id"] == case)
        native_path = "japan/" + current["papers"]["original"]
        verify(sha((ROOT / "field_round4" / native_path).read_bytes()) == intro["file_sha256"][native_path],
               "Japanese archive differs from the frozen original")
        registered.append(self.record("japan_live", case, "YP-390D6AFF", "field-v0.4.0",
                                      original.index[case]["qids"], "original"))

        totals = Counter(r["source_group"] for r in registered)
        verify(totals == {"tianji": 43, "community": 35, "japan_archive": 21, "japan_live": 1},
               f"Unexpected coverage: {dict(totals)}")
        verify(len({r["event_group"] for r in registered}) == len({r["case_id"] for r in registered}) == 100,
               "Equivalent events or case IDs must remain one benchmark unit")
        return sorted(registered, key=lambda r: (r["source_group"], r["case_id"]))

    @staticmethod
    def record(group, case, event, release, questions, variant=None):
        verify(bool(questions) and len(set(questions)) == len(questions), "An original form has no unique question")
        return {"source_group": group, "case_id": case, "event_group": event, "source_release": release,
                "original_question_ids": questions, "question_id": questions[0], "source_variant": variant}

    def paper(self, row):
        case, qid, group = (row["case_id"], row["question_id"], row["source_group"])
        if group == "tianji":
            native = self.old.paper(case)
            question = selected(native["form"]["questions"], qid)
            chart = native["chart"]
            context = native["form"]["context"]
            casting = {k: native[k] for k in ("casting", "calendar") if k in native}
        elif group == "community":
            native = json.loads(render(self.native, self.community[case]))
            question = selected([native["question"]], qid)
            verify(len(native["charts"]) == len(native["casting_inputs"]) == 1, "Unexpected native reader split")
            chart = native["charts"][0]["facts"]
            context = native["context"]
            casting = native["casting_inputs"][0]
        elif group == "japan_archive":
            native = self.views.issue("modern", case, METHOD, row["source_variant"])
            question = selected(native["questions"], qid)
            chart = native["charts"][qid]
            context = native["context"]
            casting = native["pre_event_casts"][qid]
        else:
            verify(group == "japan_live" and case == "YZ-K804F2", "Foreign source edition")
            native = read(self.japan / "paper.json")
            question = selected(native["form"]["questions"], qid)
            context = native["form"]["context"]
            board = native["chart"]
            casting = board["observed"]
            spec = importlib.util.spec_from_file_location("meihua_source_rules", self.views.pair_root / "engine/yi_rules.py")
            rules = importlib.util.module_from_spec(spec)
            verify(spec.loader is not None, "Missing public rule module")
            self.views.paired_file("engine/yi_rules.py")
            spec.loader.exec_module(rules)
            changed = board["computed"]["changed"]["bits_bottom_up"]
            recorded_base = board["computed"]["base"]["bits_bottom_up"]
            chart = rules.rebuild(recorded_base, changed)["meihua_single"]
            verify(chart and chart["base"]["full_name"] == casting["base"]
                   and chart["moving_position"] == casting["moving_line"], "Original moving line differs")
        verify(type(chart["moving_position"]) is int and 1 <= chart["moving_position"] <= 6,
               f"Not a single moving line: {case}")
        verify({"base", "changed", "roles", "mutual"} <= chart.keys(), f"Chart fields absent: {case}")
        result = {"case_id": case, "method": METHOD, "context": context, "question": question,
                  "casting": casting, "chart": chart}
        check_subject(result)
        return result


def alternate(paper):
    options = paper["question"].get("options")
    if not isinstance(options, list) or len(options) < 2:
        return None
    verify(len({canonical(o) for o in options}) == len(options), "Choice options duplicate content")
    changed = deepcopy(paper)
    changed["question"]["options"] = options[1:] + options[:1]
    return changed


def build(library):
    rows = library.register()
    for row in rows:
        paper = library.paper(row)
        rotated = alternate(paper)
        row["paper_sha256"] = sha(canonical(paper))
        row["alternate_sha256"] = sha(canonical(rotated)) if rotated else None
    return {"schema": "divination.modern-meihua-100.v1", "method": METHOD, "primary_cases": len(rows),
            "source_question_slots": sum(len(r["original_question_ids"]) for r in rows),
            "alternate_cases": sum(r["alternate_sha256"] is not None for r in rows),
            "source_counts": dict(Counter(r["source_group"] for r in rows)),
            "era_scope_id": library.scope["scope_id"], "rows": rows}


def score_summary(manifest, grading):
    verify(grading.get("manifest_sha256") == sha(MANIFEST.read_bytes()), "Score input is bound to a different edition")
    order = grading.get("order")
    verify(order in {"original", "alternate"}, "Specify the frozen order")
    roster = [r for r in manifest["rows"] if order == "original" or r["alternate_sha256"]]
    index = {r["case_id"]: r["source_group"] for r in roster}
    states = grading["case_states"]
    verify(isinstance(states, dict) and set(states) <= set(index), "Foreign case in scores")
    verify(all(state in STATUSES for state in states.values()), "Invalid case state")
    breakdown = {}
    for case, source in index.items():
        group = breakdown.setdefault(source, Counter())
        group[states.get(case, "not_received")] += 1
    all_states = sum(breakdown.values(), Counter())
    def report(c):
        total = sum(c.values())
        hits = c["correct"]
        complete = not (c["not_received"] or c["pending_review"])
        return {"cases": total, "correct": hits, "states": dict(c), "complete": complete,
                "fixed_denominator_accuracy": hits / total if total and complete else None,
                "confirmed_correct_fraction": hits / total if total else None}
    return {"order": order, "method": manifest["method"], "full_form": report(all_states),
            "source_groups": {key: report(c) for key, c in breakdown.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("freeze")
    actions.add_parser("verify")
    actions.add_parser("list")
    for name in ("paper", "lookup", "choice-content"):
        action = actions.add_parser(name)
        action.add_argument("--case", required=True)
        action.add_argument("--order", choices=("original", "alternate"), default="original")
        if name == "lookup":
            action.add_argument("--pointer", required=True)
        if name == "choice-content":
            action.add_argument("--position", type=int, required=True)
    scores = actions.add_parser("score-summary")
    scores.add_argument("--judgments", type=Path, required=True)
    args = parser.parse_args()

    if args.action in {"freeze", "verify"}:
        manifest = build(Library())
        expected = write(manifest)
        stamp = sha(expected)
        if args.action == "freeze":
            if not MANIFEST.exists():
                MANIFEST.write_bytes(expected)
            if MANIFEST.read_bytes() == expected and not CHECKSUM.exists():
                CHECKSUM.write_bytes((stamp + "\n").encode("ascii"))
        verify(MANIFEST.read_bytes() == expected and CHECKSUM.read_text("ascii").strip() == stamp,
               "The frozen exam manifest changed")
        result = {k: v for k, v in manifest.items() if k != "rows"}
        result["manifest_sha256"] = sha(expected)
    else:
        content = MANIFEST.read_bytes()
        verify(sha(content) == CHECKSUM.read_text("ascii").strip(), "Manifest checksum differs")
        manifest = json.loads(content)
        verify(manifest["schema"] == "divination.modern-meihua-100.v1", "Unsupported manifest")
        if args.action == "list":
            result = {"rows": [{k: r[k] for k in ("case_id", "source_group", "question_id")} for r in manifest["rows"]]}
        elif args.action == "score-summary":
            result = score_summary(manifest, read(args.judgments))
        else:
            row = next((r for r in manifest["rows"] if r["case_id"] == args.case), None)
            verify(row is not None, "Case not in this modern edition")
            paper = Library().paper(row)
            if args.order == "alternate":
                paper = alternate(paper)
                expected = row["alternate_sha256"]
            else:
                expected = row["paper_sha256"]
            verify(paper is not None and sha(canonical(paper)) == expected, "Requested paper or order differs")
            if args.action == "lookup":
                result = lookup(paper, args.pointer)
            elif args.action == "choice-content":
                choices = paper["question"].get("options")
                verify(isinstance(choices, list) and 1 <= args.position <= len(choices), "Choice position invalid")
                result = {"case_id": args.case, "question_id": row["question_id"], "content": choices[args.position - 1]}
            else:
                result = paper
    sys.stdout.buffer.write(write(result))


if __name__ == "__main__":
    main()
