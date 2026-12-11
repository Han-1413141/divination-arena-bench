"""Build a hash-bound collection of original question-packet outputs, with no dates inferred by the renderer."""

import argparse, json, re
from collections import Counter
from pathlib import Path
from native import Native, discover, canonical, sha, read, inside, require, engine_digest

BASE = Path(__file__).resolve().parent


def check_subject(o):
    deny = {
        "gold",
        "official_answer",
        "official_key",
        "correct_answer",
        "answer_key",
        "answers",
        "expected",
        "ground_truth",
        "actual_outcome",
        "champion_answer",
        "feedback_url",
        "source_url",
        "reveal_url",
        "researcher_source",
        "key_commitment_private",
    }
    if isinstance(o, dict):
        for k, v in o.items():
            require(k not in deny, "ineligible subject field " + k)
            check_subject(v)
    elif isinstance(o, list):
        for v in o:
            check_subject(v)
    elif isinstance(o, str):
        require(
            not re.search(r"(?:https?|ftp|file)://", o, re.I),
            "subject packet contains navigation",
        )


def build(repo):
    api = Native(repo)
    rows = discover(repo)
    idx = [
        json.loads(l)
        for l in (repo / "raw_data/field_sources/cases.jsonl")
        .read_text(encoding="utf8")
        .splitlines()
    ]
    prior = {(x["release"], x["case_id"], x["method"]): x for x in idx}
    for r in rows:
        if r["release"] == "v1.8.0":
            x = prior[r["release"], r["case_id"], r["method"]]
            r["evidence_tier"] = x["stratum"]
        obj = api.paper(r)
        check_subject(obj)
        data = canonical(obj)
        r["paper_sha256"] = sha(data)
        r["paper_bytes"] = len(data)
        tables = api.lookup_tables(r)
        if tables:
            check_subject(tables)
            r["lookup_sha256"] = sha(canonical(tables))
            r["lookup_sections"] = sorted(tables)
        if r["engine_path"]:
            r["engine_sha256"] = engine_digest(inside(repo, r["engine_path"]))
        r["primary_variant"] = r["variant"] in ("main", "paper_A", "reported")
    return sorted(
        rows,
        key=lambda x: (
            x["release"],
            x["edition_id"],
            x["case_id"],
            x["method"],
            x["variant"],
        ),
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repository", type=Path, default=BASE.parent)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    rows = build(a.repository.resolve())
    body = b"".join(map(canonical, rows))
    dest = BASE / "inventory.jsonl"
    if a.check:
        require(dest.read_bytes() == body, "original issuer or inventory changed")
    else:
        dest.write_bytes(body)
    print(
        json.dumps(
            {
                "packets_and_variants": len(rows),
                "release_counts": dict(Counter(r["release"] for r in rows)),
                "inventory_sha256": sha(body),
                "model_requests": 0,
            }
        )
    )


if __name__ == "__main__":
    main()
