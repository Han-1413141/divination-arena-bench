"""Offline scoring for the native Western 100. Keep the returned rules private."""

import json
from pathlib import Path

from study_resources.native_western_100 import routes
from study_resources.horary_field_support.exam import digest, read, require


def _choice_rule(judge, db, case, paper, row, options):
    if "source_key_commitment" in row:
        edition = Path(row["source_index"]).parent
        number = int(edition.parts[0].removeprefix("field_round"))
        folder = judge.parent / "sources/github_publication" / f"field{number:02d}_astro"
        if edition.name == "supplement":
            folder /= "supplement"
        key = folder / "_private/answers.json"

        def score(value):
            return routes.horary.score(paper, row, key, value)["status"]
    else:
        group = db.cases[case]["legacy_row"]["native_group"]
        folder = judge / "horary_field03"
        key = folder / f"{group}_key.json"
        nonce = folder / f"{group}_nonce.bin"

        def score(value):
            return routes.grade_legacy_choice(db, case, value, key, nonce)["status"]

    # Ask the original scorer about each printed option, never an A/B position.
    states = [score(option) for option in options]
    require(sorted(states) == ["correct", "incorrect"], f"{case}: inconsistent choice key")
    return {"content": options[states.index("correct")]}


def _open_book(judge, info):
    edition = info["edition_id"]
    if info["engine_path"] == "bench.py":
        record = read(routes.ROOT / "forms/extended_scorebook_commitments.json")["editions"][edition]
        folder = judge / "github_release" / record["manifest_sha256"]
        book = read(folder / "holder_key.json")
        nonce_file = "scorebook_nonce.bin" if "astroland" in edition else "commitment_nonce.bin"
        nonce = (folder / nonce_file).read_bytes()
        commitment = record["commitment"]
    else:
        require(info["engine_path"] == "field_editions/horary/arena_core.py", "Unknown native scorer")
        group = Path(edition).name
        record = read(routes.ROOT / "field_editions/horary/validation.json")["editions"][group]
        folder = judge / "github_publication/horary_contests_after_v18"
        book = read(folder / f"{group}_key.json")
        nonce = (folder / f"{group}_nonce.bin").read_bytes()
        commitment = record["scorebook_commitment_sha256"]

    manifest = (routes.ROOT / edition / "manifest.json").read_bytes()
    require(digest(manifest) == record["manifest_sha256"] == book["manifest_sha256"],
            f"{edition}: scorebook belongs to another edition")
    canonical = json.dumps(book, ensure_ascii=False, allow_nan=False, sort_keys=True,
                           separators=(",", ":")).encode("utf-8")
    require(len(nonce) == 32 and digest(nonce + b"\0" + canonical) == commitment,
            f"{edition}: scorebook commitment mismatch")
    roster = {row["id"]: row["qids"] for row in json.loads(manifest)["cases"]}
    require(roster.keys() == book["cases"].keys() and
            all(list(book["cases"][case]) == slots for case, slots in roster.items()),
            f"{edition}: scorebook roster mismatch")
    return book


def read_rules(judge, db):
    """Read the original committed scorebooks from a local judge directory."""
    judge = Path(judge)
    rows = read(routes.PLAN)["rows"]
    require(len(rows) == 100 and set(rows) == {
        case for case, source in db.cases.items() if source["native_method"] == "western_horary"
    }, "Unexpected Western cohort")
    rules = {}
    books = {}
    for case, row in rows.items():
        source = db.cases[case]
        paper = db.source_paper(case)
        question = routes.source_question(paper)
        slot = question.get("id", question.get("question_id"))
        require(slot == row["original_question_id"] and
                all(row.get(k) == source.get(k) for k in
                    ("event_id", "source_index", "source_sha256", "source_key_commitment")),
                f"{case}: paper or scorebook reference changed")
        if "options" in question:
            rules[case] = _choice_rule(judge, db, case, paper, row, question["options"])
            continue

        info = routes.original_edition(db, case)
        edition = info["edition_id"]
        if edition not in books:
            books[edition] = _open_book(judge, info)
        book = books[edition]
        require(list(book["cases"][case]) == [slot], f"{case}: expected a single scored slot")
        rule = dict(book["cases"][case][slot])
        rule.setdefault("field", slot)
        require(rule["field"] == slot and not rule.get("requires_correct_slots"),
                f"{case}: unsupported dependent slot")
        rules[case] = {"engine": info["engine_path"], "manifest_sha256": book["manifest_sha256"],
                       "question": question, "rule": rule}
    require(sum("content" in rule for rule in rules.values()) == 84, "Unexpected choice count")
    return rules


def grade(rules, case, value, decisions=None):
    """Grade one valid response. Decisions use the original edition's review format."""
    entry = rules[case]
    if "content" in entry:
        return "correct" if isinstance(value, str) and value.strip() == entry["content"] else "incorrect"

    if entry["engine"] == "bench.py":
        import bench as engine
    else:
        from field_editions.horary import arena_core as engine

    slot = entry["question"]["id"]
    answer = {slot: value}
    if decisions is not None:
        require(decisions["manifest_sha256"] == entry["manifest_sha256"],
                f"{case}: review belongs to another edition")
    hit = engine.grade_slot(entry["rule"], answer, {slot: entry["question"]})
    if hit is None and decisions:
        hit = engine.adjudicate(decisions, None, case, slot, answer, entry["rule"])
    if hit is None:
        return "pending_review"
    return "correct" if hit else "incorrect"
