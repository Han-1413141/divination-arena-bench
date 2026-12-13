"""Issue native Western horary questions with their precomputed chart evidence."""

import argparse
from collections import Counter
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(HERE.parent / "horary_field_support")]
from study_resources.horary_field_support import exam as horary
from study_resources.native_yi_100.routes import check_blind

PLAN = HERE / "manifest.json"
SEED = "western-horary-modern-100-v1"
ORDERS = ("baseline", "reordered")


def source_question(body):
    form = body["form"]
    if "questions" in form:
        question, = form["questions"]
        return question
    return form


def render(body, reverse):
    question = source_question(body)
    paper = {"case_id": body["case_id"], "method": "western_horary",
             "context": body["form"]["context"], "question": question.get("prompt", question.get("stem")),
             "chart": body["chart"], "reference": body["structured_assistance"]}
    if "time_local" in body:
        paper["time_local"] = body["time_local"]
    if "response_format" in question:
        paper["response_format"] = question["response_format"]
    if "options" in question:
        options = question["options"]
        horary.require(len(set(options)) == len(options) == 2, "Expected two distinct choices")
        paper["options"] = dict(zip("AB", options[::-1] if reverse else options, strict=True))
    elif reverse:
        raise ValueError("An open question has no option rotation")
    horary.require(bool(paper["question"]), "Empty prompt")
    check_blind(paper)
    return paper


def build(db):
    registry = {case: row for row in horary.lines(ROOT / "docs/modern100/registry/events.jsonl")
                for case in row["case_ids"]}
    native = [case for case, row in db.cases.items() if row["native_method"] == "western_horary"]
    sequence = sorted(native, key=lambda case: horary.digest(f"{SEED}:{case}".encode()))
    rows = {}
    positions = Counter()
    for case in sequence:
        source = db.cases[case]
        body, _, checks = db.render(case)
        question = source_question(body)
        entry = registry[case]
        horary.require(entry["event_id"] == source["event_id"], "Event-to-paper binding changed")
        legacy = source.get("legacy_row")
        record = {
            "event_id": source["event_id"], "source_release": source["origin_release"],
            "source_index": source["source_index"], "source_sha256": source["source_sha256"],
            "original_question_id": question.get("id", question.get("question_id")),
            "evidence": entry["evidence_layer"], "analysis_groups": entry.get("analysis_groups", []),
            "scorer": legacy["engine_path"] if legacy else str(Path(source["source_index"]).with_name("exam.py").as_posix()),
            "verification": checks, "forms": {},
        }
        if not legacy:
            record["source_key_commitment"] = source["source_key_commitment"]
        if "options" in question:
            reverse = positions["source"] > positions["reverse"]
            positions["reverse" if reverse else "source"] += 1
            orders = {"baseline": reverse, "reordered": not reverse}
        else:
            orders = {"baseline": False}
        for order, reverse in orders.items():
            paper = render(body, reverse)
            record["forms"][order] = {"reverse": reverse, "sha256": horary.digest(horary.encoded(paper))}
        rows[case] = record
    horary.require(len(rows) == len({row["event_id"] for row in rows.values()}) == 100,
                   "Native Western event coverage differs")
    horary.require(positions == {"source": 42, "reverse": 42}, "Source-order allocation changed")
    return {"edition": SEED, "selection": "all native modern Western horary through field-v0.15.0",
            "primary_order_counts": dict(positions), "rows": rows}


def issue(db, row, case, order):
    form = row["forms"].get(order)
    horary.require(form is not None, "Open questions are issued only once")
    body = db.render(case)[0]
    paper = render(body, form["reverse"])
    horary.require(horary.digest(horary.encoded(paper)) == form["sha256"], "Frozen paper differs")
    return paper


def original_edition(db, case):
    legacy = db.cases[case].get("legacy_row")
    horary.require(legacy is not None, "Not a legacy case")
    result = {name: legacy[name] for name in ("case_id", "edition_id", "engine_path", "engine_sha256")}
    engine = (ROOT / result["engine_path"]).read_bytes().replace(b"\r\n", b"\n")
    horary.require(horary.digest(engine) == result["engine_sha256"],
                   "Original scorer differs")
    if "native_group" in legacy:
        group = legacy["native_group"]
        folder = ROOT / result["edition_id"]
        edition = horary.read(folder.parent / "editions.json")["groups"][group]
        horary.require(horary.digest((folder / "manifest.json").read_bytes()) == edition["manifest_sha256"],
                       "Original edition differs")
        result.update(native_group=group, manifest_sha256=edition["manifest_sha256"],
                      scorebook_commitment=edition["scorebook_commitment"])
    return result


def grade_legacy_choice(db, case, content, key, nonce):
    from field_round3.horary import exam as legacy_exam
    info = original_edition(db, case)
    horary.require(nonce is not None, "This original edition requires --nonce")
    raw = key.read_bytes()
    horary.require(horary.digest(nonce.read_bytes() + bytes(1) + raw) == info["scorebook_commitment"],
                   "Unrecognized original scorebook")
    submission = {"manifest_sha256": info["manifest_sha256"],
                  "cases": {case: {"status": "completed", "answers": {"Q1": content}}}}
    report = legacy_exam.score(info["native_group"], submission, json.loads(raw))
    status = "abstained" if content == "弃答" else report["details"][case]
    return {"case_id": case, "status": status}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("freeze", "verify", "list", "legacy-index"):
        actions.add_parser(action)
    for action in ("paper", "lookup", "score", "choice-content"):
        command = actions.add_parser(action)
        command.add_argument("--case", required=True)
        command.add_argument("--order", choices=ORDERS, default="baseline")
        if action in ("score", "choice-content"):
            command.add_argument("--answer", required=True)
        if action == "score":
            command.add_argument("--key", type=Path, required=True)
            command.add_argument("--nonce", type=Path)
    args = parser.parse_args()
    db = horary.Catalogue(15)
    if args.action in ("freeze", "verify"):
        plan = build(db)
        if args.action == "freeze":
            payload = (json.dumps(plan, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()
            with PLAN.open("xb") as file:
                file.write(payload)
        horary.require(plan == horary.read(PLAN), "Frozen horary plan differs")
        result = {"events": len(plan["rows"]), "choice": sum(plan["primary_order_counts"].values()),
                  "without_option_letters": sum(len(row["forms"]) == 1 for row in plan["rows"].values()),
                  "manifest_sha256": horary.digest(PLAN.read_bytes())}
    elif args.action == "legacy-index":
        result = {case: original_edition(db, case) for case, row in horary.read(PLAN)["rows"].items()
                  if "source_key_commitment" not in row}
    elif args.action == "list":
        result = horary.read(PLAN)
    else:
        row = horary.read(PLAN)["rows"].get(args.case)
        if row is None:
            parser.error("Case outside this cohort")
        result = issue(db, row, args.case, args.order)
        if args.action == "lookup":
            result = {k: result[k] for k in ("case_id", "method", "chart", "reference")}
        elif args.action in ("score", "choice-content"):
            options = result.get("options", {})
            if not options:
                parser.error("Use the original edition scorer for open responses")
            answer = args.answer.strip()
            content = options.get(answer, answer)
            if args.action == "choice-content":
                horary.require(content in options.values(), "Unrecognized choice")
                result = {"case_id": args.case, "content": content}
            elif "source_key_commitment" in row:
                result = horary.score(db.source_paper(args.case), row, args.key, content)
            else:
                result = grade_legacy_choice(db, args.case, content, args.key, args.nonce)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
