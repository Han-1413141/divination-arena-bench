"""Freeze one manifest per era from separately audited case and evidence tables. No ambiguous fallback."""

import argparse
from collections import defaultdict
from pathlib import Path
import json
from native import canonical, sha, require, ERA

BASE = Path(__file__).resolve().parent


def read_rows(path):
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8-sig").splitlines()
        if line.strip()
    ]


def write_rows(path, rows):
    path.write_bytes(b"".join(canonical(x) for x in rows))


def bind(inventory, events, archives):
    by_pair = {}
    by_case = defaultdict(list)
    for x in events:
        require(x["era_class"] in ERA, "unknown era " + str(x["era_class"]))
        key = (x["release"], x["event_group"])
        require(key not in by_pair, "duplicate source event " + str(key))
        by_pair[key] = x
        for cid in x["case_ids"]:
            by_case[cid].append(x)
    by_arch = {
        (x["subject_path"] or x["origin_path"], x["case_id"]): x for x in archives
    }
    rows = {e: [] for e in ERA}
    lookup = {e: [] for e in ERA}
    missing = []
    for x in inventory:
        c = x["case_id"]
        key = (x["origin_path"], c)
        arch = by_arch.get(key)
        if x["release"] == "archive":
            if arch is None:
                missing.append([x["packet_id"], x["release"], c, x["origin_path"]])
                continue
            era = arch["era"]
            allow = arch["subject_mode"] == "one_case"
            tier = arch["record_type"]
            basis = arch["allow_pool"]
        else:
            a = by_pair.get((x["release"], x["event_group"]))
            if a is None:
                candidates = [
                    v for v in by_case[c] if v["event_group"] == x["event_group"]
                ]
                unique = {v["era_class"] for v in candidates}
                require(len(unique) <= 1, "same event has conflicting eras")
                if not candidates:
                    missing.append([x["packet_id"], x["release"], c, x["event_group"]])
                    continue
                a = candidates[0]
            require(
                c in a["case_ids"], "source classification does not list this case " + c
            )
            era = a["era_class"]
            allow = True
            tier = x["evidence_tier"]
            basis = a.get("era_evidence_level") or "source_event"
        require(era in ERA, "unrecognized era")
        # Catalogue registration and formal deliverability are separate. A missing image never becomes a model question.
        if not allow:
            continue
        if era not in ("modern", "classical"):
            lookup[era].append(
                {
                    "case_id": c,
                    "era_class": era,
                    "method": x["method"],
                    "packet_id": x["packet_id"],
                    "variant": x["variant"],
                    "origin_path": x["origin_path"],
                    "release": x["release"],
                    "event_group": x["event_group"],
                    "evidence_tier": tier,
                    "era_evidence": basis,
                    "status": "reference_only",
                }
            )
            continue
        r = dict(x, era_class=era, evidence_tier=tier, source_assessment=basis)
        rows[era].append(r)
    for a in archives:
        if a["subject_mode"] == "one_case":
            continue
        e = a["era"]
        lookup[e].append(
            {
                "case_id": a["case_id"],
                "era_class": e,
                "method": a.get("method"),
                "origin_path": a["origin_path"],
                "origin_pointer": a.get("origin_pointer", ""),
                "evidence_tier": a.get("record_type"),
                "use": a["allow_pool"],
                "status": "reference_only",
            }
        )
    return rows, lookup, missing


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--events", required=True, type=Path)
    p.add_argument("--archives", required=True, type=Path)
    p.add_argument("--root", type=Path, default=BASE)
    a = p.parse_args()
    root = a.root.resolve()
    inv = root / "inventory.jsonl"
    rows, look, missing = bind(
        read_rows(inv), read_rows(a.events), read_rows(a.archives)
    )
    if missing:
        raise ValueError(
            "Unclassified issue origins "
            + json.dumps(missing[:8], ensure_ascii=False)
            + "; total="
            + str(len(missing))
        )
    index = {
        "schema": "era.delivery.v1",
        "inventory_sha256": sha(inv.read_bytes()),
        "event_classification_sha256": sha(a.events.read_bytes()),
        "archive_classification_sha256": sha(a.archives.read_bytes()),
        "eras": {},
    }
    for era in ERA:
        d = root / "sets" / era
        d.mkdir(parents=True, exist_ok=True)
        man = d / "manifest.jsonl"
        obs = d / "reference_index.jsonl"
        write_rows(man, rows[era])
        write_rows(obs, look[era])
        h = sha(man.read_bytes())
        index["eras"][era] = {
            "scope_id": era + "/" + h,
            "manifest_sha256": h,
            "reference_index_sha256": sha(obs.read_bytes()),
            "packet_variants": len(rows[era]),
            "reference_only": len(look[era]),
            "formal_scoring": era in ("modern", "classical"),
        }
    (root / "scope_index.json").write_bytes(canonical(index))
    print(json.dumps(index, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
