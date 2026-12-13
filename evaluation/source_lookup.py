"""Organizer-only offline search over released case sources. Never mount it in a subject process."""
import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def lines(path):
    with path.open(encoding="utf-8-sig") as stream:
        for line in stream:
            if line.strip():
                yield json.loads(line)

def core_records(include_observations):
    folder = ROOT/"raw_data"/"field_sources"
    for item in lines(folder/"cases.jsonl"):
        yield {
            "release":item["release"], "case":item["case_id"],"event_group":item["event_group"],
            "questions":item["question_ids"],"method":item["method"],"collection":item["publisher"],
            "source_precision":item["source_locator_scope"],"source":item["publisher_urls"],
            "rights":item["rights"],"observation_file":item["observation_file"],
            "observation_file_sha256":item["observation_file_sha256"],
            **({"observations":item["observations"]} if include_observations else {})}
    for item in lines(folder/"legacy_pilot"/"observations.jsonl"):
        yield {
            "release":"legacy-direct-v1.1.0", "case":item["case"],"event_group":None,"questions":None,
            "method":item["method"],"collection":item["source"],"source":item["public_source_locations"],
            "source_precision":"早期原站、登记实验或诊断题文献",
            "rights":item["rights"],"observation_file":"raw_data/field_sources/legacy_pilot/observations.jsonl",
            "frozen_chart_sha256":item["frozen_chart_sha256"],
            **({"observations":item["chart_input"]} if include_observations else {})}
    catalog = ROOT/"field_round3"/"catalog"
    if not catalog.is_dir():
        return
    sources = {row["view_id"]:row for row in lines(catalog/"sources.jsonl")}
    observations = ({row["view_id"]:row for row in lines(catalog/"observations.jsonl")}
                    if include_observations else {})
    with (catalog/"questions.csv").open(encoding="utf-8-sig",newline="") as stream:
        for row in csv.DictReader(stream):
            source = sources[row["view_id"]]
            links = [source.get(key) for key in ("researcher_opening_url","researcher_original_cast_url")]
            yield {
                "release":"field-v0.3.0","case":row["case_id"],"event_group":row["event_id"],
                "questions":[row["question_id"]],"method":row["method"],"collection":row["group"],
                "source_precision":"逐案定位，原问与原盘按原记录分列",
                "source":list(dict.fromkeys(u for u in links if u)),
                "rights":"field_round3/"+row["rights_path"],
                "observation_file":"field_round3/"+row["observation_path"],
                "observation_file_sha256":row["observation_file_sha256"],
                **({"observations":observations[row["view_id"]]["raw_observations"]} if include_observations else {})}

def classified_records(include_observations):
    era_root = ROOT/"era_sets"
    native = era_root / "evidence" / "native"
    routing = {(item["release"], item["event_group"]): item for item in lines(native / "events.jsonl")}
    legacy = {item["case"]: item for item in lines(native / "legacy_pilot.jsonl")}
    for row in core_records(include_observations):
        evidence = (legacy[row["case"]] if row["release"] == "legacy-direct-v1.1.0"
                    else routing[(row["release"], row["event_group"])])
        yield dict(era=evidence["era_class"], era_basis=evidence["era_evidence"], **row)
    catalog=era_root/"evidence"/"archives"/"cases.jsonl"
    for item in lines(catalog):
        paths=[x for x in item["evidence"] if isinstance(x,str)]
        yield {"era":item["era"],"release":"archive-and-reference","case":item["case_id"],
               "event_group":item["event_group"],"method":item["method"],"collection":item["record_type"],
               "source_precision":item["basis"],"source":paths,"scoring_scope":item["allow_pool"],
               "origin_path":item["origin_path"],"origin_pointer":item["origin_pointer"],
               "observation_file_sha256":item["origin_file_sha256"],
               **({"period_evidence":{"event_time":item["event_time"],"publication":item["publication"],
                                      "reconstruction":item["reconstruction"]}} if include_observations else {})}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--era",choices=("modern","classical","undated","reference"),help="Origin of the case or type of reference")
    p.add_argument("--case",help="Exact case ID")
    p.add_argument("--method",help="Exact method as named in the original edition")
    p.add_argument("--release",help="Exact archive or release ID")
    p.add_argument("--source",help="Substring of publisher, collection label or URL")
    p.add_argument("--raw",action="store_true",help="Display the registered observation, including missing fields")
    p.add_argument("--list",action="store_true",help="List registered editions and the methods in each")
    args=p.parse_args()
    if not any((args.case,args.method,args.release,args.source,args.list,args.era)):
        p.error("Choose --list, --case, --source, --method, or --release")
    selected = [row for row in classified_records(args.raw) if (not args.era or row["era"]==args.era) and
                (not args.case or row["case"]==args.case) and (not args.method or row["method"]==args.method)
                and (not args.release or row["release"]==args.release)
                and (not args.source or args.source.casefold() in " ".join([row["collection"],*row["source"]]).casefold())]
    if not selected:
        p.exit(1,"No matching public source record.\n")
    if args.list:
        methods={}
        for row in selected:
            methods.setdefault(row["era"],{}).setdefault(row["release"],set()).add(row["method"])
        print(json.dumps({era:{r:sorted(m) for r,m in sorted(ed.items())} for era,ed in sorted(methods.items())},indent=2,ensure_ascii=False))
    else:
        if len({row["era"] for row in selected}) > 1:
            p.error("Search spans multiple eras. Select --era modern, classical, undated, or reference.")
        for row in selected:
            print(json.dumps(row,ensure_ascii=False))

if __name__=="__main__":
    main()
