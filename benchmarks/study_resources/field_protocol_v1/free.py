"""Isolated open-answer event grading with signed, independent review."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import re
from field_round17.exam import trial, readback
from field_round27 import open_grade
from .common import require, bindings, validate_paper, protocol_hashes

GUIDE = ("请根据以下材料，直接回答这一个问题。请给一个明确结论，按题目要求说明必要细节。"
         "不列互斥备选，不需要解释过程。如决定不作答，只写“弃答”。")


def load(path):
    return json.loads(path.read_bytes(), object_pairs_hook=readback.unique_object)


def one_user_request(document, provider):
    require(provider in trial.MODEL_IDS, "Unknown provider")
    model, effort = trial.MODEL_IDS[provider]
    payload = {k: v for k, v in document.items() if k != "case_id"}
    validate_paper(payload, document['case_id'])
    text = GUIDE + "\n" + trial.canon(payload).decode("utf8")
    if provider == "astra":
        return dict(model=model, reasoning={"effort": effort}, stream=True, store=False,
                    input=[{"role": "user", "content": [{"type": "input_text", "text": text}]}])
    return dict(model=model, reasoning_effort=effort, stream=True, stream_options={"include_usage": True},
                messages=[{"role": "user", "content": text}])


class FreePanel:
    def __init__(self, directory, adapter, version, size):
        self.directory = directory
        self.adapter = adapter
        self.version, self.size = version, size
        self.manifest = directory / "manifest.json"
        self.views = adapter.VIEWS
        rows = load(directory / "cases.json")
        sources = load(directory / "source_index.json")
        self.cases = {row["case_id"]: row for row in rows}
        require(len(rows) == len(self.cases) == size and self.cases.keys() == sources.keys(),
                "Case identification differs")
        require(len({s["event_id"] for s in sources.values()}) == size, "Repeated event")
        self.sources = sources
        for name, row in self.cases.items():
            meta = sources[name]
            require(set(row) == {"case_id", "method", "chart", "question"} and row["method"] in adapter.METHODS,
                    "Unexpected public field")
            require(meta["case_id"]==name and meta["cluster"] and meta["rights"] and
                    meta["method"]==row["method"],"Incomplete source")
            require(row["chart"]["system"]==row["method"],"Unrecognized chart")
            start,stop=[datetime.fromisoformat(meta[k]["posted"]) for k in ("opening","feedback")]
            require(start<stop and (not meta.get("edit") or datetime.fromisoformat(meta["edit"])<stop),
                    "Feedback or edit timestamp conflict")
            require(all(len(meta[k]["html_sha256"])==64 for k in ("opening","feedback")),
                    "Unrecorded evidence")
            trial.blind(row)
            require(b"://" not in trial.canon(row), "Reference link inside public question")
        require(len({r["method"] for r in rows}) == 1, "Use separate panels for each open method")

    def freeze(self):
        rows = []
        for case, raw in self.cases.items():
            meta = self.sources[case]
            for view in self.views:
                instance = self.adapter.paper(raw, view)
                rows.append({"case_id": case, "event_id": meta["event_id"], "method": raw["method"], "view": view,
                             "cluster": meta["cluster"], "respondent": meta["respondent"],
                             "paper_sha256": trial.digest(instance),
                             "provider_requests": {p: trial.digest(one_user_request(instance, p))
                                                   for p in trial.PROVIDERS}})
        names = ("cases.json", "source_index.json", "rubrics.json", "exam.py", "grade_signed.py",
                 "../../field_round27/open_grade.py", *self.adapter.OPEN_BINDINGS)
        return {"edition": self.version, "providers": {k: list(v) for k, v in trial.MODEL_IDS.items()},
                "files": bindings(self.directory, names), "protocol": protocol_hashes(),
                **load(self.directory / "commitment.json"), "rows": rows}

    def bound(self):
        plan = self.freeze()
        require(self.manifest.read_bytes() == trial.canon(plan), "Request freeze changed")
        self.index = {(r["case_id"], r["view"]): r for r in plan["rows"]}
        return plan

    def issue(self, case, view):
        form = self.adapter.paper(self.cases[case], view)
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
    require(book["version"] == panel.version and len(records) == panel.size and
            {r["case_id"] for r in records} == panel.cases.keys() and
            all(row["question"] == panel.cases[row["case_id"]]["question"] for row in records),
            "Wrong event, version or question")
    open_grade.freeze_cases(records)  # Validate rows. Only the salted file digest is public.
    criteria = load(panel.directory/"rubrics.json")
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
    require(initial["manifest_sha256"] == trial.sha(panel.manifest.read_bytes()), "Foreign receipt index")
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


def inventory(received, size):
    states = Counter(v["state"] for v in received.values())
    final = {"no_answer", "abstained", "awaiting_blind_review"}
    return {"planned": size, "indexed": len(received), "missing": size - len(received),
            "states": dict(states), "closed": len(received) == size and not states.keys() - final}


def answer_id(item):
    keys = ("provider", "view", "case_id", "request_sha256", "receipt_sha256", "response_id")
    return trial.digest({k: item[k] for k in keys})


def prepare_review(received, facts):
    require(inventory(received, len(facts))["closed"], "Missing or unresolved submissions")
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
    for field in ("method", "layer", "site", "answer_edit_timing", "origin", "cluster","respondent"):
        labels = {m[field] for m in panel.sources.values()}
        split = {label: reduce_group([i for i,m in panel.sources.items() if m[field] == label])
                 for label in sorted(labels)}
        if field in ("cluster","respondent"):
            splits["equally_weighted_" + field] = dict(count=len(split),
                accuracy=sum(r["accuracy"] for r in split.values()) / len(split))
        else:
            splits[field] = split
    return splits


def scored(panel, index, provider, view, opening, review, receipts, verify, expected_review_sha256):
    """Calculate the score only after independent review of the full eligible set."""
    size = panel.size
    facts = open_cases(opening, panel, panel.bound())
    received = recover(index, panel, provider, view)
    require(inventory(received, size)["closed"], "Missing or unresolved submissions")
    if not any(item["state"] == "awaiting_blind_review" for item in received.values()):
        require(not receipts and not review, "Unexpected grading materials")
        return {"planned": size, "reviewed": 0, "pending": 0, "empty_or_abstained": size,
                "correct": 0, "accuracy": 0.0, "splits": by_source(panel, dict.fromkeys(received, False))}
    require(review["plan_sha256"] == expected_review_sha256, "Unregistered review plan")
    expected = {}
    for fact in facts:
        item = received[fact["case_id"]]
        if item["state"] == "awaiting_blind_review":
            expected[answer_id(item)] = (fact, item["visible_text"])
    require(set(received) == {r["case_id"] for r in facts} and len(facts) == size, "Incomplete grading facts")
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
        deterministic = getattr(panel.adapter, "exact", lambda fact, text: None)
        for fact in facts:
            case = fact["case_id"]
            response = received[case]
            if response["state"] == "awaiting_blind_review":
                forced = deterministic(fact, response["visible_text"])
                require(forced is None or forced is by_case[case], "Signed votes contradict exact answer rule")
        splits = by_source(panel, by_case)
    return {"splits": splits, "planned": size, "reviewed": len(expected) - verdicts["pending"],
            "pending": verdicts["pending"], "empty_or_abstained": size - len(expected),
            "correct": correct, "accuracy": correct / size if closed else None}


def main(Panel):
    panel = Panel()
    VIEWS = panel.views
    parser = argparse.ArgumentParser(description="Issue an open-answer paper or read the archived first attempt.")
    commands = parser.add_subparsers(required=True, dest="action")
    commands.add_parser("verify")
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
    plan = panel.bound()
    if args.action == "verify":
        result = {"events": panel.size, "forms": len(plan["rows"]), "manifest_sha256": trial.sha(panel.manifest.read_bytes())}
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
        result = inventory(records, panel.size)
        if args.action == "prepare":
            schedule = prepare_review(records, open_cases(args.opening, panel, plan))
            with args.out.open("xb") as f:
                f.write(trial.canon(schedule))
            result["plan_sha256"] = schedule["plan_sha256"]
    print(json.dumps(result, ensure_ascii=False, indent=2))
