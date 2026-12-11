"""从公开分卷取题，不打开评分册、模型答卷或结果。"""

from collections import defaultdict
import hashlib
import json
from pathlib import Path


def data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(obj):
    return json.dumps(
        obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()


def object_hash(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def need(ok, message):
    if not ok:
        raise ValueError(message)


def register(root, *, extra_views=()):
    """校对同一发行版的两份目录、分卷摘要和题包，将变体归回其原案。"""
    root = Path(root).resolve()
    commits = {}

    def checked(rel, expected=None):
        path = (root / rel).resolve()
        need(path.is_relative_to(root) and path.is_file(), "缺少或越界的公开文件 " + str(rel))
        h = digest(path)
        need(expected is None or h == expected, "公开文件摘要不符 " + str(rel))
        return path, h

    def metadata(rel, expected=None):
        p, h = checked(rel, expected)
        commits[p.relative_to(root).as_posix()] = h
        return data(p)

    original = metadata("editions.json")
    supplemental = metadata("supplements.json")
    need(
        original["version"] == supplemental["version"],
        "editions.json 和 supplements.json 版本不一致",
    )
    supported_versions = {"1.3.0", "1.4.0", "1.5.0", "1.6.0", "1.7.0"}
    need(original["version"] in supported_versions, "仅接受 v1.3.0 至 v1.7.0 的已登记目录")
    eventmap = metadata("forms/supplement_clusters.json")
    sourceblocks = {}
    current_minor = int(original["version"].split(".")[1])
    for minor in range(3, current_minor + 1):
        relative = f"forms/v1{minor}_source_blocks.json"
        if minor == 3 or (root / relative).is_file():
            for label, members in metadata(relative)["blocks"].items():
                if label in sourceblocks:
                    need(
                        sorted(sourceblocks[label]) == sorted(members),
                        "跨版本关联组的内容冲突 " + label,
                    )
                sourceblocks[label] = members
    cases = {}

    def add_view(case, method, path, sha, level, transferred, origin_manifest):
        packet, h = checked(path, sha)
        doc = data(packet)
        need(
            doc.get("case_id") == case["id"] and doc.get("method") == method,
            "题包标识不一致 " + case["id"],
        )
        questions = doc["form"]["questions"]
        ids = [q["id"] for q in questions]
        need(
            ids and len(ids) == len(set(ids)), "题包有重复印刷题号"
        )  # LC12 的 Q5/Q6 分支共同计一个 Q_BRANCH。
        need(method not in case["views"], "同一事件方法重复")
        case["views"][method] = {
            "method": method,
            "path": packet.relative_to(root).as_posix(),
            "sha256": h,
            "evidence": level,
            "derived": transferred,
            "manifest": str(origin_manifest),
            "printed_qids": ids,
            "questions_sha256": object_hash(questions),
        }

    for cat, entries in [
        ("original", original["editions"]),
        ("supplement", supplemental["editions"]),
    ]:
        for edition in entries:
            sub = Path(edition["root"])
            rel = (sub / "manifest.json").as_posix()
            m = metadata(rel, edition["manifest_sha256"])
            need(
                sum(len(r["qids"]) for r in m["cases"]) == edition["scored_targets"]
                and len(m["cases"]) == edition["cases"],
                "分卷计数不一致",
            )
            for r in m["cases"]:
                cid = r["id"]
                need(
                    cid not in cases and r["qids"] and len(set(r["qids"])) == len(r["qids"]),
                    "重复案号或计分项",
                )
                case = {
                    "id": cid,
                    "event": eventmap[cid] if cat == "supplement" else cid,
                    "qids": r["qids"],
                    "source_blocks": [],
                    "views": {},
                    "base_method": r["method"],
                }
                cases[cid] = case
                add_view(
                    case,
                    r["method"],
                    sub / r["path"],
                    r["sha256"],
                    edition.get("level", "ranked_original"),
                    False,
                    rel,
                )
    for block, ids in sourceblocks.items():
        need(len(ids) == len(set(ids)) and set(ids) <= cases.keys(), "有未识别的关联案号")
        for cid in ids:
            cases[cid]["source_blocks"].append(block)

    if original["version"] == "1.7.0":
        roles = metadata("forms/v17_horary_source_roles.json")
        for holder, members in roles["cross_stratum_exclusion_blocks"].items():
            need(
                members and len(members) == len(set(members)) and set(members) <= cases.keys(),
                "跨层发帖人排除组含无效案号 " + holder,
            )
            for cid in members:
                cases[cid].setdefault("exclusion_holders", []).append(holder)

    def add_derived(cid, method, rel, h, manifest, qids):
        c = cases[cid]
        need(qids == c["qids"], "迁移盘的计分项发生变化")
        add_view(c, method, rel, h, "derived_same_event", True, manifest)
        need(
            c["views"][method]["questions_sha256"]
            == c["views"][c["base_method"]]["questions_sha256"],
            "同案视图改写原问题",
        )

    for method, ref in metadata("paired/index.json")["methods"].items():
        m = metadata(ref["manifest"], ref["sha256"])
        for r in m["cases"]:
            c = cases[r["event_id"]]
            need(r["source_sha256"] == c["views"][c["base_method"]]["sha256"], "转盘未绑定原案")
            add_derived(c["id"], method, r["path"], r["sha256"], ref["manifest"], r["qids"])
    for r in metadata("jp_views/manifest.json")["pairs"]:
        for method, v in r["derived"].items():
            add_derived(
                r["event_id"],
                method,
                "jp_views/" + v["path"],
                v["sha256"],
                "jp_views/manifest.json",
                r["qids"],
            )
    bank = {
        "root": str(root),
        "version": original["version"],
        "commitments": commits,
        "cases": cases,
    }
    if extra_views:
        from derived_methods import extend

        return extend(bank, extra_views)
    return bank


def connected(cases, *, include_holders=False):
    """合并间接相关的事件及来源组。排除已用样本时亦可合并跨层的同发帖人。"""
    parents = {c: c for c in cases}

    def root(x):
        while x != parents[x]:
            parents[x] = parents[parents[x]]
            x = parents[x]
        return x

    labels = {}
    for cid, row in sorted(cases.items()):
        groups = [("event", row["event"])]
        groups.extend(("source", block) for block in row["source_blocks"])
        if include_holders:
            groups.extend(("holder", holder) for holder in row.get("exclusion_holders", ()))
        for label in groups:
            if label in labels:
                parents[root(cid)] = root(labels[label])
            else:
                labels[label] = cid
    out = defaultdict(list)
    for cid in sorted(cases):
        out[root(cid)].append(cid)
    return sorted(out.values())


def excluded_ids(paths):
    excluded = set()
    for f in paths:
        d = data(Path(f))
        if isinstance(d, dict):
            d = d.get("cases", d.get("exclude"))
        need(isinstance(d, list), "排除清单应为案号列表或含 cases 的已发行清单")
        for r in d:
            cid = r if isinstance(r, str) else r.get("case", r.get("case_id", r.get("id")))
            need(isinstance(cid, str) and cid, "无效排除案号")
            excluded.add(cid)
    return excluded
