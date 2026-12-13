"""Reproduce the original competition 100-item paper's era table from three public indexes."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CLASSES = ("modern", "classical", "undated", "reference")
NAMES = {"modern":"现代原案","classical":"古籍原案","undated":"原案年代未定","reference":"参考资料"}
METHODS = {"liuyao":"六爻","qimen":"奇门遁甲"}
SOURCE_RELEASE = "v1.8.0"
CSV_PATH = Path("raw_data/field_sources/contest100.csv")
PAPER_PATH = Path("forms/pilot100.json")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def fingerprint(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def locate_events(repo, explicit):
    if explicit:
        return explicit
    path=repo/"era_sets/evidence/native/events.jsonl"
    require(path.is_file(),"未找到 era_sets/evidence/native/events.jsonl，可用 --events 指定同版来源分类文件。")
    return path


def project(source, paper, events):
    expected = [(case["case"],qid,case["method"],case["sha256"])
                for case in paper["cases"] for qid in case["qids"]]
    identity = [(r["case_id"],r["question_id"],r["method"],r["paper_sha256"]) for r in source]
    require(identity==expected,"原 CSV 的题号、顺序、术数或公开题面摘要与冻结卷不一致。")
    require(len(identity)==paper["question_count"]==100,"原百题分母不为 100。")
    require(len({r[:2] for r in identity})==100,"出现重复的案号与题号组合。")
    selected_ids={row[0] for row in expected}
    require(len(selected_ids)==paper["event_count"]==91,"原百题不是 91 个原案。")
    events_by_case={}
    for e in events:
        if e["release"]!=SOURCE_RELEASE:
            continue
        for cid in e["case_ids"]:
            if cid not in selected_ids:
                continue
            require(cid not in events_by_case,f"{cid} 在同一来源版本重复登记。")
            events_by_case[cid]=e
    require(events_by_case.keys()==selected_ids,"公开来源年代表未覆盖全部原百题案例。")
    rows=[]
    for position,r in enumerate(source,1):
        e=events_by_case[r["case_id"]]
        require(e["event_group"]==r["event_group"],f"{r['case_id']} 的原案簇不一致。")
        require(r["method"] in e["methods"] and r["method"] in METHODS,"原卷取法与来源不一致。")
        require(e["era_class"] in CLASSES,"无法识别的来源年代分类。")
        rows.append({"paper_order":position,"case_id":r["case_id"],"question_id":r["question_id"],
                     "event_group":r["event_group"],"source_release":SOURCE_RELEASE,"method":r["method"],
                     "era_class":e["era_class"],"era_evidence_level":e["era_evidence_level"],
                     "original_cast_year":e.get("original_cast_year"),"era_evidence":e["era_evidence"],
                     "publisher":r["publisher"],"source_urls":r["urls"],"paper_sha256":r["paper_sha256"]})
    require(len({r["event_group"] for r in rows})==91, "原案簇不是91组。")
    counts={}
    for era in CLASSES:
        keep=[r for r in rows if r["era_class"]==era]
        counts[era]={"label_zh":NAMES[era],"items":len(keep),"events":len({r["event_group"] for r in keep}),
                     "by_method":{m:{"items":sum(r["method"]==m for r in keep),
                                     "events":len({r["event_group"] for r in keep if r["method"]==m})} for m in METHODS}}
    require(sum(c["events"] for c in counts.values())==91, "原案跨越多个年代类别。")
    totals={m:{"items":sum(r["method"]==m for r in rows),"events":len({r["event_group"] for r in rows if r["method"]==m})} for m in METHODS}
    sizes=Counter(r["event_group"] for r in rows)
    summary={"paper":paper["paper"],"partition_schema":list(CLASSES),"event_release":SOURCE_RELEASE,
             "items":100,"events":91,"total_by_method":totals,"events_with_multiple_items":sum(n>1 for n in sizes.values()),
             "counts":counts,"projection_sha256":fingerprint(rows),
             "source_fingerprints":{"contest100_csv_rows":fingerprint(source),"pilot100_json":fingerprint(paper),
                                    "matched_event_records_sorted_by_case":fingerprint(dict(sorted(events_by_case.items())))},
             "count_as_new_github_items":0}
    return rows, summary


def render(rows, summary):
    buf=io.StringIO(newline="")
    csvout=csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator="\n")
    csvout.writeheader();csvout.writerows(rows)
    md=["# 原赛事百题的原案年代分布","","每格为计分项数 / 原案事件数。来源年代未核定时单列。","",
        "| 原案年代 | 六爻 | 奇门遁甲 | 合计 |","| --- | ---: | ---: | ---: |"]
    def fmt(x):
        return f"{x['items']} / {x['events']}"
    for era in CLASSES:
        c=summary["counts"][era]
        md.append("| "+" | ".join([c["label_zh"],*(fmt(c["by_method"][m]) for m in METHODS),fmt(c)])+" |")
    md.extend(["| 合计 | "+" | ".join([*(fmt(summary["total_by_method"][m]) for m in METHODS),fmt(summary)])+" |",
               "","[逐项来源与年代证据](items.csv) · [机器可读分母与指纹](summary.json)",""])
    return {"items.csv":buf.getvalue(),"summary.json":json.dumps(summary,ensure_ascii=False,indent=2)+"\n","counts.md":"\n".join(md)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("verify","build"))
    parser.add_argument("--repo",type=Path,default=HERE.parents[1],help="公开题源仓库根目录")
    parser.add_argument("--events",type=Path,help="该仓库中的原始 events.jsonl；默认 era_sets/evidence/native/events.jsonl")
    args=parser.parse_args()
    repo=args.repo.resolve()
    event_file=locate_events(repo,args.events)
    with (repo/CSV_PATH).open(encoding="utf-8-sig",newline="") as f:
        src=list(csv.DictReader(f))
    paper=json.loads((repo/PAPER_PATH).read_bytes())
    with event_file.open(encoding="utf-8-sig") as f:
        events=[json.loads(line) for line in f if line.strip()]
    rows,summary=project(src,paper,events)
    digest=hashlib.sha256(event_file.read_bytes()).hexdigest()
    summary["source_fingerprints"]["event_classification_sha256"]=digest
    scope_index=repo/"era_sets/scope_index.json"
    if scope_index.is_file() and not args.events:
        registered=json.loads(scope_index.read_bytes())["event_classification_sha256"]
        require(digest==registered, "来源分类文件摘要与发行清单不一致。")
    outputs=render(rows,summary)
    public_files=[".gitattributes","README.md","project.py","items.csv","summary.json","counts.md"]
    file_digests={name:hashlib.sha256((outputs[name] if name in outputs else (HERE/name).read_text(encoding="utf-8")).encode("utf-8")).hexdigest() for name in public_files}
    manifest={"install_directory":"era_sets/contest100","files":[*public_files,"PUBLIC_FILES.json"],"hash_convention":"UTF-8/LF, hash manifest excludes itself","sha256":file_digests}
    outputs["PUBLIC_FILES.json"]=json.dumps(manifest,ensure_ascii=False,indent=2)+"\n"
    for name,content in outputs.items():
        path=HERE/name
        if args.action=="build":
            path.write_bytes(content.encode("utf-8"))
        else:
            require(path.is_file() and path.read_text(encoding="utf-8")==content,f"冻结文件不一致：{name}")
    print(json.dumps({k:[v["items"],v["events"]] for k,v in summary["counts"].items()},ensure_ascii=False))


if __name__=="__main__":
    main()
