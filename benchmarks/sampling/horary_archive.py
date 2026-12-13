"""在独立档案中以印度盘出十二项固定诊断卷。常规抽卷和评分不读取此卷。"""

import argparse
import json
from pathlib import Path
import sys

from public_bank import data, digest, need, object_hash
from sampler import write_new

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from horary_prashna_v17 import case_material


def make_paper(seed):
    bundle = ROOT / "horary_prashna_v17"
    original_manifest = ROOT / "archives/western-horary-retrospective/manifest.json"
    role_manifest = ROOT / "forms/v17_horary_source_roles.json"
    archive = data(original_manifest)
    source_rows = {row["id"]: row for row in archive["cases"]}
    roles = data(role_manifest)["blocks"]
    manifest = data(bundle / "manifest.json")
    rows = []
    editors = set()
    for row in manifest["pairs"]:
        if row["layer"] != "diagnostic_archive":
            continue
        cid = row["event_id"]
        source = source_rows[cid]
        packet, _ = case_material(cid)
        editors.add(roles[cid]["editor_group"])
        need(
            row["event_cluster"] == roles[cid]["event_cluster"] == cid
            and row["source_sha256"] == source["sha256"] and row["qids"] == source["qids"]
            and packet["chart"]["site_time_sensitivity"]["scenario_count"] == 27,
            "档案盘与已绑定的原案或时地精度不符",
        )
        rows.append({
            "case": cid, "event_id": cid, "qids": row["qids"], "method": row["method"],
            "holder_group": roles[cid]["holder_of_question_time"],
            "path": "horary_prashna_v17/" + row["path"], "sha256": row["sha256"],
            "source_sha256": row["source_sha256"], "form_sha256": row["form_sha256"],
        })
    need(
        len(rows) == len(source_rows) == manifest["strata"]["diagnostic_archive"]
        and {r["case"] for r in rows} == set(source_rows)
        and len(editors) == 1, "独立档案的范围或编辑来源组不符",
    )
    rows.sort(key=lambda row: (object_hash([seed, row["case"]]), row["case"]))
    paper = {
        "edition": "horary-prashna-archive/1", "source_layer": "diagnostic_archive",
        "seed": seed, "method": "jyotish_prashna", "case_packets": len(rows),
        "scored_slots": sum(len(row["qids"]) for row in rows),
        "included_in_regular_or_champion_denominator": False,
        "new_independent_events": 0, "editor_groups": sorted(editors),
        "commitments": {name.relative_to(ROOT).as_posix(): digest(name) for name in (
            original_manifest, role_manifest, bundle / "manifest.json", Path(__file__).resolve(),
        )},
        "cases": rows,
    }
    paper["paper_sha256"] = object_hash(paper)
    return paper


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    make = commands.add_parser("sample")
    make.add_argument("--seed", required=True)
    make.add_argument("--out", type=Path, required=True)
    check = commands.add_parser("verify")
    check.add_argument("--paper", type=Path, required=True)
    args = parser.parse_args()
    if args.action == "sample":
        paper = make_paper(args.seed)
        write_new(args.out, paper)
    else:
        loaded = data(args.paper)
        paper = make_paper(loaded["seed"])
        need(loaded == paper, "档案试卷与固定来源或顺序不一致")
    fields = ("case_packets", "scored_slots", "source_layer", "paper_sha256")
    print(json.dumps({k: paper[k] for k in fields}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
