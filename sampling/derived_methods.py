"""仅对显式请求的同案方法提供抽样视图；所有变体沿用原案计分项。"""

from pathlib import Path

from public_bank import data, digest, need, object_hash


GEOMANCY_MANIFEST = "geomancy_pairs/manifest.json"
PRASHNA_MANIFEST = "prashna_pairs/manifest.json"
GEOMANCY_METHODS = ("western_15", "islamic_16")


def register_geomancy(bank):
    root = Path(bank["root"])
    catalog = data(root / GEOMANCY_MANIFEST)
    need(
        catalog["historical_readers_observed_using_these_profiles"] == 0, "未登记派生方法的历史人答"
    )
    associations = catalog["source_associations"]
    source_manifest = "supplements/west-african-geomancy/manifest.json"
    need(
        bank["commitments"].get(source_manifest) == catalog["original_manifest_sha256"],
        "西非原地占分卷摘要不符",
    )
    for method in GEOMANCY_METHODS:
        profile = catalog["profiles"][method]
        need(set(profile["cases"]) == set(associations), "方法缺少已绑定的西非原案")
        slot_count = 0
        for cid, entry in profile["cases"].items():
            original = bank["cases"][cid]
            source = original["views"][original["base_method"]]
            need(
                original["base_method"] == "is.raml" and method not in original["views"],
                "原生方法或视图重复",
            )
            need(
                source["sha256"] == entry["original_case_sha256"]
                and original["qids"] == entry["qids"],
                "地占变体原案不符",
            )
            need(
                associations[cid]["event_group"] == original["event"]
                and set(associations[cid]["source_blocks"]).issubset(original["source_blocks"]),
                "原事件或来源组发生变化",
            )
            rel = f"sampling/geomancy_views/{method}/{cid}.json"
            view = data(root / rel)
            need(object_hash(view) == entry["paper_sha256"], "冻结地占预排盘不符")
            need(
                view["case_id"] == cid
                and view["profile"] == method
                and object_hash(view["form"]["questions"]) == source["questions_sha256"],
                "派生卦盘的原题内容或顺序不符",
            )
            original["views"][method] = {
                "method": method,
                "path": rel,
                "sha256": digest(root / rel),
                "evidence": "derived_same_event",
                "derived": True,
                "manifest": GEOMANCY_MANIFEST,
                "printed_qids": source["printed_qids"],
                "questions_sha256": source["questions_sha256"],
            }
            slot_count += len(entry["qids"])
        need(slot_count == profile["score_items"], "地占派生计分项数量不符")
    bank["commitments"][GEOMANCY_MANIFEST] = digest(root / GEOMANCY_MANIFEST)


FORUM_MANIFEST = "horary_prashna_v17/manifest.json"
FORUM_LEVELS = {
    "forum_prospective": "derived_horary_prospective_same_event",
    "forum_retrospective": "derived_horary_retrospective_same_event",
}


def register_forum_prashna(bank):
    from prashna_sampler import read_public_file

    root = Path(bank["root"])
    _, manifest, manifest_sha = read_public_file(root, FORUM_MANIFEST)
    method = "jyotish_prashna"
    need(
        manifest["method"] == method and manifest["new_events"] == 0
        and manifest["target_method_human_reference"] is None
        and manifest["target_method_champion_reference"] is None,
        "印度问盘原案、术法或人答条件不符",
    )
    counts = dict.fromkeys(FORUM_LEVELS, 0)
    for row in manifest["pairs"]:
        layer = row["layer"]
        cid = row["event_id"]
        if layer == "diagnostic_archive":
            need(cid not in bank["cases"], "普通档案意外进入常规题库")
            continue
        need(layer in FORUM_LEVELS, "未登记的印度卜问来源层")
        case = bank["cases"][cid]
        original = case["views"][case["base_method"]]
        need(
            case["base_method"] == "western_horary" and method not in case["views"]
            and row["method"] == method and case["qids"] == row["qids"]
            and cid == row["event_cluster"] == case["event"]
            and original["path"] == row["source_path"] and original["sha256"] == row["source_sha256"],
            "印度卜问与西洋原案不匹配",
        )
        _, source, _ = read_public_file(root, row["source_path"], row["source_sha256"])
        rel = (Path(FORUM_MANIFEST).parent / row["path"]).as_posix()
        _, packet, sha = read_public_file(root, rel, row["sha256"])
        essential = [cid, source["form"], source["chart"]["取盘"], source["chart"]["起盘依据"]]
        need(
            object_hash(essential) == row["source_material_sha256"] and packet["case_id"] == cid
            and packet["method"] == method and source["form"] == packet["form"]
            and object_hash(packet["form"]) == row["form_sha256"]
            and packet["chart"]["site_time_sensitivity"]["scenario_count"] == 27,
            "问卜时间、题干、盘面精度或原题顺序不符",
        )
        case["views"][method] = {
            "method": method,
            "path": rel,
            "sha256": sha,
            "evidence": FORUM_LEVELS[layer],
            "derived": True,
            "manifest": FORUM_MANIFEST,
            "printed_qids": original["printed_qids"],
            "questions_sha256": original["questions_sha256"],
        }
        counts[layer] += len(row["qids"])
    need(all(counts[k] == manifest["strata"][k] for k in counts), "印度卜问论坛分层题数不符")
    bank["commitments"][FORUM_MANIFEST] = manifest_sha


def extend(bank, names):
    names = set(names)
    need(names <= {"geomancy", "prashna"}, "未知同案视图集")
    if "geomancy" in names:
        register_geomancy(bank)
    if "prashna" in names:
        from prashna_sampler import add_prashna

        add_prashna(bank)
        if bank["version"] in {"1.7.0", "1.8.0"}:
            register_forum_prashna(bank)
    if names:
        bank["commitments"]["@reader/derived_methods.py"] = digest(Path(__file__))
    return bank


def requested_by_paper(paper):
    digests = paper["contract"]["public_metadata_sha256"]
    return [
        name
        for key, name in [(GEOMANCY_MANIFEST, "geomancy"), (PRASHNA_MANIFEST, "prashna")]
        if key in digests
    ]
