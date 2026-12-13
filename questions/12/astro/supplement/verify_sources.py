"""Verify the anonymous public case index and numbered KP replay data."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load(name):
    return json.loads((ROOT / name).read_bytes())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify():
    roster = load("manifest.json")["questions"]
    rows = load("source_index.json")["cases"]
    numbered = load("numbered_extra.json")["cases"]
    checks = load("chart_check.json")["cases"]
    require(set(rows) == set(roster), "来源索引案号与试卷不一致")
    require({row["case_id"] for row in numbered} ==
            {case for case, row in roster.items() if row["method"] == "kp_prashna"}, "编号盘案号不一致")
    for case, row in rows.items():
        core = {key: row[key] for key in ("case_id", "source", "original_observations", "human_answer_timing")}
        encoded = json.dumps(core, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
        require(hashlib.sha256(encoded).hexdigest() == row["anonymous_evidence_sha256"], f"{case} 证据摘要不符")
        require(row["structured_chart_file"] == f"papers/{case}.json", f"{case} 题面路径不符")
        packet = (ROOT / row["structured_chart_file"]).read_bytes()
        require(hashlib.sha256(packet).hexdigest() == row["structured_chart_sha256"] ==
                roster[case]["sha256"], f"{case} 结构化盘文件摘要不符")
        require(json.loads(packet)["case_id"] == core["case_id"] == case, f"{case} 案号不符")
    for row in numbered:
        case = row["case_id"]
        observations = rows[case]["original_observations"]
        require(row["number"] == observations["number"] and row["ayanamsa_arcsec"] ==
                observations["printed_ayanamsa_arcsec"], f"{case} 原报数或岁差不符")
        require(row["max_cusp_delta_deg"] == checks[case]["max_cusps_vs_numbered_program"] and
                row["numbered_asc_delta_arcsec"] == checks[case]["numbered_asc_delta_arcsec"],
                f"{case} 复排偏差不符")
    return {"public_source_cases":len(rows),"numbered_cases":len(numbered)}


if __name__ == "__main__":
    print(json.dumps(verify(), ensure_ascii=False))

