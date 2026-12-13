"""Organizer-only source notices for the selected, unmodified native papers."""

from pathlib import Path
from urllib.parse import quote
import json
from native import R18, F1, F2, F3, canonical, inside, read, sha, require

TAG = "era-v1.0.0"
BASE = "https://github.com/Han-1413141/divination-arena-bench/blob/" + TAG + "/"


def read_lines(path):
    return [json.loads(line) for line in path.read_bytes().splitlines() if line]


class Notices:
    def __init__(self, repo):
        self.repo = repo
        self.documents = {}
        old = read_lines(repo / "raw_data/field_sources/cases.jsonl")
        self.old = {(r["release"], r["case_id"], r["method"]): r for r in old}
        self.old_cases = {(r["release"], r["case_id"]): r for r in old}
        self.catalog = {
            (r["edition_root"], r["method"]): r
            for r in read(repo / "raw_data/catalog/catalog.json")["source_groups"]
        }
        self.field3 = {}
        for r in read_lines(repo / "field_round3/catalog/sources.jsonl"):
            self.field3.setdefault(Path(r["packet"]["path"]).stem, []).append(r)

    def document(self, path):
        if path not in self.documents:
            source = inside(self.repo, path)
            self.documents[path] = {
                "path": path,
                "public_url": BASE + quote(path, safe="/"),
                "sha256": sha(source.read_bytes()),
            }
        return self.documents[path]

    def record(self, row):
        cid, release, method, ed = (
            row[x] for x in ("case_id", "release", "method", "edition_id")
        )
        rights, sources, notices, published = {"LICENSE.md"}, set(), [], []
        source_selector = None
        if release in (R18, F1, F2):
            o = (
                self.old.get((release, cid, method))
                or self.old_cases.get((release, cid))
                or self.old_cases.get((F1, cid))
            )
            require(o is not None, "unresolved earlier source for " + cid)
            rights.add(o["rights"])
            sources.add(o["source_record"])
            published.append(o["publisher"])
            source_selector = {
                "case_id": cid,
                "source_release": o["release"],
                "source_method": o["method"],
            }
            if release == R18:
                entry = self.catalog[ed, method]
                rights.update(entry["evidence_docs"])
                rights.add(entry["rights_document"])
                source_selector["source_group"] = entry["source_group"]
            if ed == "field_followups/horary-prashna":
                rights.update(
                    (
                        "field_followups/horary-prashna/README.md",
                        "method_support/indic_charts_sources.md",
                    )
                )
            if ed == "community_cases" or ed == "field_followups/wenwang-reader":
                rights.add("community_cases/RIGHTS.md")
                if ed == "field_followups/wenwang-reader":
                    rights.add("field_followups/wenwang-reader/README.md")
                if method in (
                    "yizhan",
                    "xiangshu",
                    "yizhan_recorded",
                    "xiaochengtu",
                    "yilin",
                    "jiaoshi_yilin",
                ):
                    for path in (
                        "community_cases/raw/zhouyi_revisions.json",
                        "community_cases/raw/yilin_passages.json",
                    ):
                        auth = read(inside(self.repo, path)).get("attribution")
                        notices.append(
                            {"credit": auth, "edition_record": self.document(path)}
                        )
        elif release == F3:
            items = self.field3[cid]
            for a in items:
                rights.update("field_round3/" + x["path"] for x in a["rights"])
                sources.add("field_round3/" + a["researcher_record"]["path"])
            source_selector = [
                {
                    "pointer": a["researcher_record"]["json_pointer"],
                    "source_id": a["source_id"],
                }
                for a in items
            ]
            published = sorted(
                {
                    a["researcher_opening_url"].split("/")[2]
                    for a in items
                    if a.get("researcher_opening_url")
                }
            )
        else:
            require(release == "archive", "unknown release")
            rights.add(ed + "/README.md")
            if ed.endswith("/horary-timing"):
                rights.update((ed + "/ATTRIBUTION.md", ed + "/SOURCE-LICENSE.txt"))
                sources.add(ed + "/ATTRIBUTION.md")
                published.append("Alexey Borealis")
            elif ed.endswith("/western-horary-retrospective"):
                sources.add(ed + "/provenance.json")
                rights.add("docs/ASTROLAND_RIGHTS.md")
            elif ed.endswith("/jinkou-and-historical"):
                sources.add(ed + "/README.md")
            else:
                sources.add("docs/V16_EVENT_SOURCES.md")
            source_selector = {"case_id": cid}
        if cid == "LR-SF-063B19C7":
            notices.append(
                {
                    "credit": "藤原定家《明月記》，国书刊行会1911年刊本，日本国立国会图书馆藏。管理员资料附三段不含揭晓的裁片。",
                    "administrator_evidence": "administrator/evidence/meigetsuki/sources.json",
                    "rights_and_changes": "administrator/evidence/meigetsuki/README.md",
                }
            )
        native = read(inside(self.repo, row["origin_path"]))
        if isinstance(native, dict) and native.get("text_attribution"):
            notices.append({"original_text_attribution": native["text_attribution"]})
        return {
            "packet_id": row["packet_id"],
            "case_id": cid,
            "method": method,
            "release": release,
            "origin_path": row["origin_path"],
            "origin_sha256": row["origin_sha256"],
            "era_class": row["era_class"],
            "evidence_tier": row["evidence_tier"],
            "source_assessment": row["source_assessment"],
            "publisher": published,
            "source_selector": source_selector,
            "source_documents": [self.document(p) for p in sorted(sources)],
            "rights_documents": [self.document(p) for p in sorted(rights)],
            "text_notices": notices,
        }

    def files(self, selected):
        credits = [self.record(row) for row in selected]
        result = {"administrator/rights.jsonl": b"".join(canonical(x) for x in credits)}
        for path in (
            "LICENSE.md",
            "archives/horary-timing/ATTRIBUTION.md",
            "archives/horary-timing/SOURCE-LICENSE.txt",
            "archives/horary-timing/upstream-citation.cff",
            "community_cases/raw/yilin_upstream_license.md",
        ):
            needed = (
                path == "LICENSE.md"
                or (
                    path.startswith("archives/horary-timing/")
                    and any(
                        x["edition_id"] == "archives/horary-timing" for x in selected
                    )
                )
                or (
                    path.startswith("community_cases/")
                    and any(x["edition_id"] == "community_cases" for x in selected)
                )
            )
            if needed:
                result["administrator/notices/" + path] = inside(
                    self.repo, path
                ).read_bytes()
        if any(item["case_id"] == "LR-SF-063B19C7" for item in selected):
            evidence = inside(self.repo, "era_sets/evidence/meigetsuki")
            manifest = (evidence / "PUBLIC_FILES.json").read_bytes()
            require(
                sha(manifest)
                == "51ebf304ad8aab81a75bdf6dd6cfe8a0bca7dc9b55b1a77296ff92e90077cea8",
                "classical source supplement changed",
            )
            members = json.loads(manifest)
            for name, digest in members.items():
                require(Path(name).name == name, "invalid source supplement name")
                data = inside(evidence, name).read_bytes()
                require(sha(data) == digest, "classical supplement hash mismatch")
                result["administrator/evidence/meigetsuki/" + name] = data
            result["administrator/evidence/meigetsuki/PUBLIC_FILES.json"] = manifest
        text = (
            "# 组织者发行说明\n\n版本 "
            + TAG
            + "。papers/ 每次只交付一份。aids/ 如有同一题号的文件，可同时供该案查阅；其余题面与辅助文件均须隔离。"
            "本目录及 ZIP 根部清单只交组织者。rights.jsonl 按 packet_id 保留题源、逐源权利文档的公开路径与原文件 SHA-256，以及原卷署名。"
            "部分查源文件含所属赛事的赛后信息，不得用于作答。匿名原问、原始盘面和程序辅助沿用原卷。不同组的证据条件见 evidence_tier、source_assessment。"
            "题目复排只整理 JSON 表示，未改变题面内容。换序、其他术数视图和同案的不同读者均不能增加事实分母。"
            "论坛及出版物的图片、帖子、人答、私信和私人资料没有统一转载许可。本仓库原创部分沿用原有权利声明，特定组件的署名及许可另列。\n"
        )
        result["administrator/README.md"] = text.encode()
        return result
