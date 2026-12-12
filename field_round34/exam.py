"""Blind one-question evaluation of Polish rune workshops."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

from field_round17.exam import trial, readback
from field_round33.plates33 import VIEWS, paper, require, lookup
from field_round27 import open_grade
from study_resources.outcome_groups import components, summarize_groups

PLAN = HERE / "manifest.json"
VERSION = "field-v0.34.0"
SIZE = 40
GUIDE = ("请根据以下材料，直接回答这一个问题。请给一个明确结论，按题目要求说明必要细节。"
         "不列互斥备选，不需要解释过程。如决定不作答，只写“弃答”。")


def load(path):
    return json.loads(path.read_bytes(), object_pairs_hook=readback.unique_object)


def one_user_request(document, provider):
    require(provider in trial.MODEL_IDS, "Unknown provider")
    model, effort = trial.MODEL_IDS[provider]
    payload = {k: v for k, v in document.items() if k != "case_id"}
    trial.blind(payload)
    text = GUIDE + "\n" + trial.canon(payload).decode("utf8")
    if provider == "astra":
        return dict(model=model, reasoning={"effort": effort}, stream=True, store=False,
                    input=[{"role": "user", "content": [{"type": "input_text", "text": text}]}])
    return dict(model=model, reasoning_effort=effort, stream=True, stream_options={"include_usage": True},
                messages=[{"role": "user", "content": text}])


class Panel:
    def __init__(self):
        rows = load(HERE / "cases.json")
        sources = load(HERE / "source_index.json")
        self.cases = {row["case_id"]: row for row in rows}
        require(len(rows) == len(self.cases) == SIZE and self.cases.keys() == sources.keys(),
                "Case identification differs")
        require(len({s["event_id"] for s in sources.values()}) == SIZE, "Repeated event")
        self.sources = sources
        for name, row in self.cases.items():
            meta = sources[name]
            require(set(row) == {"case_id", "method", "chart", "question"} and row["method"] == "runes",
                    "Unexpected public field")
            require(set(row["chart"]) == {"system", "draw_by", "positions", "orientation", "deck"},
                    "Unexpected chart field")
            require(meta["role"] == "retrospective_exercise" and row["chart"]["system"] in
                    ("elder_futhark", "modern_runes_with_blank"),
                    "Unexpected collection")
            posted={tag:datetime.fromisoformat(meta[tag]["posted"]) for tag in ("opening","answer","reveal")}
            require(posted["opening"] <= posted["answer"] < posted["reveal"],"Post sequence differs")
            for tag in ("opening", "answer"):
                stamp = meta[tag]["last_edit"]
                if stamp:
                    require(posted[tag] <= datetime.fromisoformat(stamp) < posted["reveal"],
                            "An edit may follow disclosure")
            require(meta["answer_edit_timing"] in ("no_edit_marker", "edit_before_reveal"),
                    "Missing edit boundary")
            require(meta["cluster"] != meta["respondent"] and
                    set(meta["analysis_groups"]) == {meta["cluster"], meta["respondent"]},
                    "Independent answer or role grouping missing")
            require(len(meta["reveal"]["html_sha256"])==64,"Unrecorded evidence")
            trial.blind(row)
            require(b"://" not in trial.canon(row), "Reference link inside public question")

        prior = load(HERE / "audit.json")
        chosen = {s["topic"] for s in sources.values()}
        old, held = [{r["topic"] for r in prior[field]} for field in ("already_issued", "withheld")]
        require(not chosen & (old | held) and not old & held, "Overlapping source archive")
        require(len(chosen | old | held) == prior["topics_checked"] == 65, "Source coverage differs")
        reference = load(HERE / "human_reference.json")
        require(set(reference["included_ids"]) == {i for i,m in sources.items()
                    if m["rank_evidence"] == "winner"}, "Leaderboard denominator changed")
        require(0 <= reference["correct"] <= reference["n"] == len(reference["included_ids"]),
                "Invalid human reference")

    def freeze(self):
        rows = []
        for case, raw in self.cases.items():
            meta = self.sources[case]
            for view in VIEWS:
                instance = paper(raw, view)
                rows.append({"case_id": case, "event_id": meta["event_id"], "method": raw["method"], "view": view,
                             "cluster": meta["cluster"], "respondent": meta["respondent"],
                             "paper_sha256": trial.digest(instance),
                             "provider_requests": {p: trial.digest(one_user_request(instance, p))
                                                   for p in trial.PROVIDERS}})
        bindings=("cases.json","source_index.json","../field_round33/plates33.py","../field_round29/extensions.json","rubrics.json",
                  "../field_round27/open_grade.py","../method_support/world_charts.py",
                  "human_reference.json", "audit.json", "../study_resources/outcome_groups.py", "exam.py")
        return {"edition": VERSION, "providers": {k: list(v) for k, v in trial.MODEL_IDS.items()},
                "files": {name: trial.sha((HERE/name).read_bytes()) for name in bindings},
                **load(HERE / "commitment.json"), "rows": rows}

    def bound(self):
        plan = self.freeze()
        require(PLAN.read_bytes() == trial.canon(plan), "Request freeze changed")
        self.index = {(r["case_id"], r["view"]): r for r in plan["rows"]}
        return plan

    def issue(self, case, view):
        form = paper(self.cases[case], view)
        require(self.index[(case, view)]["paper_sha256"] == trial.digest(form), "Paper changed")
        return form

    def request(self, case, view, provider):
        raw = trial.canon(one_user_request(self.issue(case, view), provider))
        require(self.index[(case, view)]["provider_requests"][provider] == trial.sha(raw),
                "Request changed")
        return raw


def open_cases(path, panel, plan):
    require(trial.sha(path.read_bytes()) == plan["opening_sha256"], "Foreign grading file")
    book = load(path)
    records = book["cases"]
    require(book["version"] == VERSION and len(records) == SIZE and
            {r["case_id"] for r in records} == panel.cases.keys() and
            all(row["question"] == panel.cases[row["case_id"]]["question"] for row in records),
            "Wrong event, version or question")
    require(open_grade.freeze_cases(records) == plan["facts_sha256"], "Fact commitment differs")
    criteria = load(HERE/"rubrics.json")
    require({r["case_id"]:r["criterion"] for r in records} == criteria,"Public rubric differs")
    return records


def decode(panel, case, view, provider, request, response):
    require(request == panel.request(case, view, provider), "Request was not issued for this cell")
    reply = readback.decode(response, provider)
    state = reply["transport_state"]
    if state == "complete":
        slug = trial.MODEL_IDS[provider][0]
        native_id = reply.get("response_id")
        actual = reply.get("response_model")
        text = reply.get("visible_text")
        if not isinstance(native_id, str) or not native_id.strip():
            state = "missing_native_id"
        elif not isinstance(actual, str) or not re.fullmatch(re.escape(slug) + r"(?:-\d{4}-\d{2}-\d{2})?", actual):
            state = "actual_model_differs"
        elif not isinstance(text, str) or not text.strip():
            state = "no_answer"
        elif text.strip() == "弃答":
            state = "abstained"
        else:
            state = "awaiting_blind_review"
    return dict(case_id=case, view=view, provider=provider, request_sha256=trial.sha(request),
                request_bytes=len(request), **reply, state=state)


def archive_file(folder, filename):
    require(type(filename) is str and filename, "Archive filename missing")
    path = (folder / filename).resolve()
    require(path.is_relative_to(folder.resolve()) and path.is_file(), "File outside archive or absent")
    return path.read_bytes()


def recover(index, panel, provider, view):
    initial = load(index)
    require(initial["manifest_sha256"] == trial.sha(PLAN.read_bytes()), "Foreign receipt index")
    received = {}
    seen = set()
    for row in initial["rows"]:
        require((row["provider"], row["view"]) == (provider, view), "Mixed provider or view")
        case = row["case_id"]
        require(case not in received and case in panel.cases, "Repeated or unplanned case")
        item = decode(panel, case, view, provider,
                      archive_file(index.parent, row["request"]), archive_file(index.parent, row["receipt"]))
        native = item.get("response_id")
        if native:
            require(native not in seen, "Native response reused")
            seen.add(native)
        received[case] = item
    return received


def inventory(received):
    states = Counter(v["state"] for v in received.values())
    final = {"no_answer", "abstained", "awaiting_blind_review"}
    return {"planned": SIZE, "indexed": len(received), "missing": SIZE - len(received),
            "states": dict(states), "closed": len(received) == SIZE and not states.keys() - final}


def answer_id(item):
    keys = ("provider", "view", "case_id", "request_sha256", "receipt_sha256", "response_id")
    return trial.digest({k: item[k] for k in keys})


def prepare_review(received, facts):
    require(inventory(received)["closed"], "Missing or unresolved submissions")
    items = []
    # An explicitly empty answer has no predicted fact. It scores zero and
    # must not show the judges which cases were lost to transport.
    for fact in facts:
        response = received[fact["case_id"]]
        if response["state"] == "awaiting_blind_review":
            items.append(dict(fact, answer_id=answer_id(response), text=response["visible_text"]))
    require(items, "No non-empty response to pass for blind review")
    # The complete facts are verified separately against the sealed opening.
    # The reviewed subset is recomputed from the full native response index.
    frozen = open_grade.freeze_cases(items)
    return open_grade.prepare(items, frozen)


def by_source(panel, by_case):
    """Suppress the scores until the full panel has a final decision."""
    def reduce_group(cases):
        return dict(n=len(cases), hits=sum(by_case[i] for i in cases),
                    accuracy=sum(by_case[i] for i in cases) / len(cases))

    require(set(by_case) == set(panel.cases) and all(type(v) is bool for v in by_case.values()),
            "A case was not resolved")
    splits = {}
    for field in ("layer", "question_timing", "opening_edit_timing", "answer_edit_timing", "rank_evidence", "cluster", "respondent"):
        labels = {m[field] for m in panel.sources.values()}
        split = {label: reduce_group([i for i,m in panel.sources.items() if m[field] == label])
                 for label in sorted(labels)}
        if field in ("cluster","respondent"):
            splits["equally_weighted_" + field] = dict(count=len(split),
                accuracy=sum(r["accuracy"] for r in split.values()) / len(split))
        else:
            splits[field] = split
    connected = components({i: meta["analysis_groups"] for i, meta in panel.sources.items()})
    splits["linked_participants"] = summarize_groups(by_case, connected, VERSION)
    reference = load(HERE / "human_reference.json")
    splits["same_winner_items"] = reduce_group(reference["included_ids"])
    return splits


def scored(index, provider, view, opening, review, receipts, verify, expected_review_sha256):
    """Calculate the score only after independent review of the full eligible set."""
    panel = Panel()
    facts = open_cases(opening, panel, panel.bound())
    received = recover(index, panel, provider, view)
    require(inventory(received)["closed"], "Missing or unresolved submissions")
    if not any(item["state"] == "awaiting_blind_review" for item in received.values()):
        require(not receipts and not review, "Unexpected grading materials")
        return {"planned": SIZE, "reviewed": 0, "pending": 0, "empty_or_abstained": SIZE,
                "correct": 0, "accuracy": 0.0, "splits": by_source(panel, dict.fromkeys(received, False))}
    require(review["plan_sha256"] == expected_review_sha256, "Unregistered review plan")
    expected = {}
    for fact in facts:
        item = received[fact["case_id"]]
        if item["state"] == "awaiting_blind_review":
            expected[answer_id(item)] = (fact, item["visible_text"])
    require(set(received) == {r["case_id"] for r in facts} and len(facts) == SIZE, "Incomplete grading facts")
    require(open_grade.freeze_cases([v[0] for v in expected.values()]) == review["frozen_sha256"],
            "Judging subset differs")
    import unicodedata
    seen = set()
    for entry in review["entries"]:
        for aid in entry["answer_ids"]:
            require(aid in expected and aid not in seen, "Bad answer mapping")
            fact, text = expected[aid]
            normalized = " ".join(unicodedata.normalize("NFC", text).split())
            packet = {k: v for k, v in fact.items() if k != "case_id"}
            require(entry["case_id"] == fact["case_id"] and entry["packet"] == dict(packet, text=normalized),
                    "Review text or scoring definition differs from source")
            seen.add(aid)
    require(seen == set(expected), "Omitted answer")
    verdicts = open_grade.grade(review, receipts, verify)
    closed = not verdicts["pending"]
    correct = sum(v["correct"] is True for v in verdicts["results"].values()) if closed else None
    splits = None
    if closed:
        by_case = {i: (verdicts["results"][answer_id(v)]["correct"]
                       if v["state"] == "awaiting_blind_review" else False) for i,v in received.items()}
        splits = by_source(panel, by_case)
    return {"splits": splits, "planned": SIZE, "reviewed": len(expected) - verdicts["pending"],
            "pending": verdicts["pending"], "empty_or_abstained": SIZE - len(expected),
            "correct": correct, "accuracy": correct / SIZE if closed else None}


def main():
    parser = argparse.ArgumentParser(description="Issue an open-answer paper or read the archived first attempt.")
    commands = parser.add_subparsers(required=True, dest="action")
    commands.add_parser("verify")
    card = commands.add_parser("rune")
    card.add_argument("name")
    card.add_argument("--direction", choices=("unmarked", "upright", "reversed"), default="unmarked")
    for name in ("paper", "lookup", "request", "readback", "inventory", "prepare"):
        cmd = commands.add_parser(name)
        cmd.add_argument("--view", choices=VIEWS, default=VIEWS[0])
        if name in ("inventory", "prepare"):
            cmd.add_argument("--receipts", type=Path, required=True)
        else:
            cmd.add_argument("--case", required=True)
        if name not in ("paper", "lookup"):
            cmd.add_argument("--provider", required=True, choices=trial.PROVIDERS)
        if name in ("request", "prepare"):
            cmd.add_argument("--out", required=True, type=Path)
        if name == "readback":
            cmd.add_argument("--request", type=Path, required=True)
            cmd.add_argument("--receipt", type=Path, required=True)
        if name == "prepare":
            cmd.add_argument("--opening", type=Path, required=True)

    args = parser.parse_args()
    if args.action == "rune":
        result = lookup(args.name, args.direction)
    else:
        panel = Panel()
        plan = panel.bound()
        if args.action == "verify":
            result = {"events": SIZE, "forms": len(plan["rows"]), "manifest_sha256": trial.sha(PLAN.read_bytes())}
        elif args.action in ("paper", "lookup"):
            result = panel.issue(args.case, args.view)
            if args.action == "lookup":
                result = result.get("chart", {})
        elif args.action == "request":
            raw = panel.request(args.case, args.view, args.provider)
            with args.out.open("xb") as f:
                f.write(raw)
            result = {"bytes": len(raw), "sha256": trial.sha(raw)}
        elif args.action == "readback":
            result = decode(panel, args.case, args.view, args.provider,
                            args.request.read_bytes(), args.receipt.read_bytes())
        else:
            records = recover(args.receipts, panel, args.provider, args.view)
            result = inventory(records)
            if args.action == "prepare":
                schedule = prepare_review(records, open_cases(args.opening, panel, plan))
                with args.out.open("xb") as f:
                    f.write(trial.canon(schedule))
                result["plan_sha256"] = schedule["plan_sha256"]
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
