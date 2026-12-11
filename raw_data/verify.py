"""Cross-check case identity, original provenance, named licenses and file bytes without retrieving answers."""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlsplit

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent

def check(condition,message):
    if not condition: raise ValueError(message)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def jsonl(name):
    return [json.loads(s) for s in (HERE/name).read_text(encoding="utf8").splitlines()]

def table(path):
    with path.open(encoding="utf-8-sig",newline="") as f: return list(csv.DictReader(f))

def run():
    for sub in ("catalog","observations"):
        subprocess.run([sys.executable,"-B",str(HERE/sub/"build.py"),"--check"],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable,"-B",str(HERE/"upstream/verify.py")],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
    sources=table(HERE/"catalog/cases.csv")
    observed=jsonl("observations/cases.jsonl")
    questions=table(HERE/"questions-v1.8.0.csv")
    cases={x["case_id"]:x for x in sources}
    by_id={x["case_id"]:x for x in observed}
    check(cases.keys()==by_id.keys() and len(cases)==len(sources)==len(observed)==249,"不同的数据表未对应全部案例")
    units={}
    for k,x in by_id.items():
        source=cases[k]
        check(x["unit_sha256"]==source["unit_sha256"] and x["event_group"]==source["event_group"] and x["method"]==source["method"],f"原盘关联不一致 {k}")
        path=(ROOT/source["unit"]).resolve()
        check(path.is_relative_to(ROOT) and digest(path)==x["unit_sha256"],f"原题摘要不符 {k}")
        check(set(x["question_ids"])==set(source["qids"].split(" | ")),f"逐项题号不符 {k}")
        for q in x["question_ids"]: units[k,q]=x["method"]
    check(len(units)==len(questions)==290 and set(units)=={(r["案号"],r["计分项 ID"]) for r in questions},"问题行与源盘题号不符")
    check(len({x["event_group"] for x in observed})==245,"事件组数量不符")
    external=json.loads((HERE/"upstream/files.json").read_text(encoding="utf8"))["files"]
    entries={}
    for f in external:
        name=f["path"]
        path=(HERE/"upstream"/name).resolve()
        check(path.is_relative_to(HERE/"upstream") and not path.is_symlink() and path.is_file(),f"缺少上游文件 {name}")
        check(name not in entries and f["bytes"]==path.stat().st_size and f["sha256"]==digest(path),f"上游文件字节不符 {name}")
        check(urlsplit(f["source"]).scheme=="https" and f["license"],f"缺少可核对来源与许可 {name}")
        entries[name]=f["kind"]
    check(len(entries)>0,"没有随包上游原件")
    posts=jsonl("organizer_index/tianji_posts.jsonl")
    slots=jsonl("organizer_index/tianji_original_positions.jsonl")
    figures=jsonl("organizer_index/tianji_figure_fingerprints.jsonl")
    counts=Counter(r["original_post_id"] for r in slots)
    check(len(counts)==len(posts)==111 and len(slots)==len({r["source_id"] for r in slots})==326,"比赛原例列表不完整")
    check(all(counts[p["original_post_id"]]==p["source_slot_count"] for p in posts),"主楼与原题位不对应")
    known=[p["archive_page_sha256"] for p in posts if p["archive_page_sha256"]]
    check(len(known)==110 and len(figures)==36 and all(re.fullmatch(r"[0-9a-f]{64}",h) for h in known+[f["sha256"] for f in figures]),"历史源文件的指纹不完整")
    return {"data_version":"v1.8.0","case_records":len(by_id),"methods":len(set(units.values())),
            "score_items":len(units),"event_groups":245,"source_groups":len({x["source_group"] for x in sources}),
            "source_editions":len({x["edition_root"] for x in sources}),"upstream_file_types":dict(Counter(entries.values())),
            "tianji_discovery":{"posts":len(posts),"observed_page_hashes":len(known),"case_positions":len(slots),"figure_hashes":len(figures)}}

if __name__=="__main__":
    print(json.dumps(run(),ensure_ascii=False,indent=2))
