"""Freeze and read one modern occurrence in one interpretation method."""
import argparse
from collections import Counter
from dataclasses import dataclass
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1]
METHODS = ("liuyao", "yizhan", "xiaochengtu", "yilin")
PLAN = HERE / "manifest.json"
CHECKSUM = HERE / "manifest.sha256"


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical_sha(value):
    return sha(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode())


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def setup(root):
    sys.path.insert(0, str(root))
    import bench
    import paired
    sys.path.insert(0, str(root / "community_cases"))
    spec = spec_from_file_location("modern_community_exam", root / "community_cases" / "exam.py")
    community = module_from_spec(spec)
    spec.loader.exec_module(community)
    return bench, paired, community


@dataclass
class Source:
    root: Path

    def __post_init__(self):
        self.bench, self.paired, self.community = setup(self.root)
        self.originals = {}
        self.pairs = {}
        self.community_rows = load(self.root / "community_cases" / "manifest.json")["cases"]

    def original(self, folder):
        if folder not in self.originals:
            location = (self.root / folder).resolve()
            require(location.is_relative_to(self.root), "原卷目录越界")
            self.originals[folder] = self.bench.Edition(location)
        return self.originals[folder]

    def pair(self, method):
        if method not in self.pairs:
            self.pairs[method] = self.paired.Paired(method)
        return self.pairs[method]

    def render(self, row, method):
        case = row["case_id"]
        if row["source_kind"] == "community":
            doc = self.community.paper(case, method, "main", self.community_rows)
            require(self.community.digest(doc) == self.community_rows[case]["paper_sha256"][method], f"{case} 社区题面校验失败")
            form = {"context": doc["context"], "questions": [doc["question"]]}
            chart_data = {"casting_inputs": doc["casting_inputs"], "chart": doc["charts"]}
        else:
            original = self.original(row["edition_root"])
            native = original.paper(case)
            base = original.index[case]
            require(base["sha256"] == row["source_sha256"], f"{case} 原卷摘要不符")
            shared = self.pair("yizhan").paper(case)["form"]
            native_context = native["form"]["context"].partition("【六爻排盘】")[0].strip()
            shared_lines = shared["context"].splitlines()
            native_lines = native_context.splitlines()
            require(shared_lines[0] == native_lines[0], f"{case} 两种题面的事实起句不一致")
            # The derived Yi view already separates calendar facts from divination fields.
            # Some original six-line editions carry extra dated calendar lines.
            timing = ("起卦时间为", "次日起", "起卦当天", "原盘起卦时间为", "原载农历")
            combined_lines = shared_lines + [
                line for line in native_lines
                if line.startswith(timing) and line not in shared_lines
            ]
            form = {"context": "\n".join(combined_lines), "questions": shared["questions"]}
            if method == "liuyao":
                require(native["form"]["questions"] == form["questions"], f"{case} 六爻题干或选项不一致")
                chart_data = {"chart": native["chart"]}
                # Keep the original six-line ancillary observations with the six-line chart only.
                original_notes = [line for line in native_lines if "神煞" in line or "羊刃" in line]
                if original_notes:
                    chart_data["native_chart_notes"] = original_notes
            else:
                reader = self.pair(method)
                doc = reader.paper(case)
                require(reader.index[case]["source_sha256"] == base["sha256"], f"{case} 换盘源摘要不符")
                require(doc["form"] == shared, f"{case} 派生题面不一致")
                chart_data = {key: doc[key] for key in ("casting", "calendar", "chart") if key in doc}
        require([question["id"] for question in form["questions"]] == row["question_ids"], f"{case} 题号不符")
        payload = {"case_id": case, "method": method, "form": form, **chart_data}
        self.bench.public_only(payload)
        return payload


def request_exposure(runs, ids):
    affected = set()
    for pattern in ("request.public.json", "responses.public.sse"):
        for path in runs.rglob(pattern):
            affected.update(set(path.parts) & ids)
    return affected


def candidates(source):
    eras = {}
    with (source.root / "era_sets/evidence/native/events.jsonl").open(encoding="utf-8-sig") as file:
        for line in file:
            event = json.loads(line)
            if event["era_class"] == "modern":
                for case in event["case_ids"]:
                    if case in source.pair("yizhan").index or case in source.community_rows:
                        require(case not in eras, f"{case} 对应多个时代记录")
                        eras[case] = event
    editions = load(source.root / "editions.json")["editions"] + load(source.root / "supplements.json")["editions"]
    owners = {}
    for meta in editions:
        folder = meta["root"]
        for case in source.original(folder).index:
            require(case not in owners, f"{case} 对应多个原卷")
            owners[case] = folder
    overlap = set(source.community_rows) & source.pair("yizhan").index.keys()
    require(not overlap, "社区与竞技主卷重用案号")
    pools = []
    for case in sorted(set(eras) & source.pair("yizhan").index.keys()):
        folder = owners[case]
        original = source.original(folder)
        row = original.index[case]
        require(row["method"] == "liuyao" and len(row["qids"]) == 1, f"{case} 不符合单事件四法比较")
        pools.append({"case_id": case, "source_kind": "original", "edition_root": folder,
                      "question_ids": row["qids"], "source_sha256": row["sha256"],
                      "scoring_reference": {"edition_root": folder, "case_id": case, "question_ids": row["qids"]},
                      "champion_result_attribution": "liuyao_only_if_verified_in_original"})
    community_sources = {row["case"]: row for row in load(source.root / "community_cases/raw/researcher_sources.json")}
    for case, row in source.community_rows.items():
        if not set(METHODS) <= set(row["methods"]) or case not in eras:
            continue
        record = source.community.unit(case, source.community_rows)
        origin = community_sources[case]
        pools.append({"case_id": case, "source_kind": "community",
                      "question_ids": [record["question"]["id"]], "source_sha256": row["sha256"],
                      "scoring_reference": {"edition_root": "community_cases", "case_id": case,
                                            "question_ids": [record["question"]["id"]]},
                      "source_topic": origin["source_topic_url"],
                      "reported_edit_vs_feedback": [origin["reported_last_edit"], origin["feedback_post"]],
                      "champion_result_attribution": None})
    pilot = {row["case"] for row in load(source.root / "forms/pilot100.json")["cases"]}
    exposed = request_exposure(PROJECT / "runs", {row["case_id"] for row in pools})
    for row in pools:
        case = row["case_id"]
        event = eras[case]
        row["event_group"] = event["release"] + "/" + event["event_group"]
        row["evidence_level"] = event["era_evidence_level"]
        row["old_pilot_roster"] = case in pilot
        row["local_public_request_or_stream_found"] = case in exposed
    return pools


def freeze(source):
    eligible, mismatch = [], []
    for row in candidates(source):
        try:
            papers = {method: source.render(row, method) for method in METHODS}
        except ValueError as error:
            mismatch.append({"case_id": row["case_id"], "reason": str(error)})
            continue
        if len({canonical_sha(paper["form"]) for paper in papers.values()}) != 1:
            mismatch.append({"case_id":row["case_id"], "source_kind":row["source_kind"]})
            continue
        row["form_sha256"] = canonical_sha(papers["liuyao"]["form"])
        row["paper_sha256"] = {method: canonical_sha(paper) for method, paper in papers.items()}
        eligible.append(row)
    def priority(row):
        return (row["source_kind"] != "original",
                row["local_public_request_or_stream_found"], row["old_pilot_roster"],
                bool(row.get("reported_edit_vs_feedback", [None])[0]),
                sha(("modern100-paired-v1/" + row["case_id"]).encode()))
    eligible.sort(key=priority)
    rows = eligible[:100]
    require(len(rows) == len({row["event_group"] for row in rows}) == 100, "少于 100 个独立完整同案")
    doc = {"version": "modern100-paired-v1", "methods": METHODS, "rows": rows,
           "candidate_counts": dict(Counter(row["source_kind"] for row in eligible)),
           "parity_rejected": mismatch}
    data = (json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode()
    require(not PLAN.exists() or PLAN.read_bytes() == data, "冻结结果已存在且不同，请建立新版本")
    PLAN.write_bytes(data)
    CHECKSUM.write_text(sha(data) + "\n", encoding="ascii")
    return doc


def read_plan():
    data = PLAN.read_bytes()
    require(sha(data) == CHECKSUM.read_text(encoding="ascii").strip(), "百题清单摘要不符")
    doc = json.loads(data)
    require(len(doc["rows"]) == len({row["event_group"] for row in doc["rows"]}) == 100, "百题数量不符")
    return doc


def verified_paper(source, row, method):
    paper = source.render(row, method)
    require(canonical_sha(paper) == row["paper_sha256"][method], "冻结题面摘要不符")
    require(canonical_sha(paper["form"]) == row["form_sha256"], "冻结共同题面摘要不符")
    return paper


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("freeze")
    commands.add_parser("verify")
    paper = commands.add_parser("paper")
    paper.add_argument("--case", required=True)
    paper.add_argument("--method", choices=METHODS, required=True)
    args = parser.parse_args()
    source = Source(args.source.resolve())
    plan = freeze(source) if args.command == "freeze" else read_plan()
    if args.command == "paper":
        rows = {row["case_id"]: row for row in plan["rows"]}
        require(args.case in rows, "案号不在冻结百题")
        result = verified_paper(source, rows[args.case], args.method)
    else:
        if args.command == "verify":
            for row in plan["rows"]:
                for method in METHODS:
                    verified_paper(source, row, method)
        result = {"manifest_sha256": CHECKSUM.read_text(encoding="ascii").strip(),
                  "cases": len(plan["rows"]), "papers": len(plan["rows"]) * len(METHODS),
                  "by_source": dict(Counter(row["source_kind"] for row in plan["rows"])),
                  "candidate_counts": plan["candidate_counts"], "parity_rejected": plan["parity_rejected"],
                  "pilot_roster": sum(row["old_pilot_roster"] for row in plan["rows"]),
                  "local_exposure": sum(row["local_public_request_or_stream_found"] for row in plan["rows"])}
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
