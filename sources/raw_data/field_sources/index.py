"""Build the organizer's case-by-case source index from the three frozen public editions."""
import argparse
from collections import Counter, defaultdict
import csv
from functools import lru_cache
import hashlib
import io
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
B = "v1.8.0"
F1 = "field-v0.1.0"
F2 = "field-v0.2.0"
ED = "field_editions/"
FU = "field_followups/"

@lru_cache(None)
def read(name):
    data = (ROOT/name).read_bytes()
    if name.endswith(".jsonl"):
        return [json.loads(line) for line in data.splitlines() if line]
    return json.loads(data)

@lru_cache(None)
def sha(name):
    return hashlib.sha256((ROOT/name).read_bytes()).hexdigest()

def table(name):
    with (ROOT/name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))

def one(rows, key, value):
    selected = [row for row in rows if row[key] == value]
    if len(selected) != 1:
        raise ValueError((key, value, len(selected)))
    return selected[0]

def emit(release, case, event, method, section, qids, observations, raw_path,
         publisher, links, precision, source_path, rights, evidence_type, variant=""):
    if not observations or not qids or not links or not all(link.startswith(("https://","http://")) for link in links):
        raise ValueError((release,case,links))
    for name in (raw_path, source_path, rights):
        if not (ROOT/name).is_file():
            raise ValueError((case,name))
    return dict(release=release, case_id=case, event_group=event, method=method,
                variant=variant, stratum=section, question_ids=qids, publisher=publisher,
                source_locator_scope=precision, publisher_urls=list(dict.fromkeys(links)),
                source_record=source_path, observation_file=raw_path, rights=rights,
                observation_kind=evidence_type, observation_file_sha256=sha(raw_path),
                observations=observations)

def base():
    rawfile = "raw_data/observations/cases.jsonl"
    observations = {row["case_id"]:row for row in read(rawfile)}
    catalog = "raw_data/catalog/catalog.json"
    groups = {row["source_group"]:row for row in read(catalog)["source_groups"]}
    for rec in table("raw_data/catalog/cases.csv"):
        cid = rec["case_id"]
        obs, group = observations[cid], groups[rec["source_group"]]
        yield emit(B,cid,rec["event_group"],rec["method"],group["tier"],
                   obs["question_ids"],{k:obs[k] for k in ("reported","derived","partial","unknown")},
                   rawfile,group["publisher"],group["upstream_urls"],group["locator_scope"],
                   catalog,group["rights_document"],"reported_and_calculated_in_separate_fields",rec["source_group"])

def first_fields():
    grouped = defaultdict(list)
    for row in table(ED+"questions.csv"):
        grouped[row["case_file"]].append(row)
    for unit, rows in grouped.items():
        row = rows[0]
        cid, event, edition = row["case_id"], row["event_group"], row["edition_dir"]
        source_path = ED + row["researcher_source"]
        source = read(source_path)
        kind = "anonymous_field_transcription"
        precision = "逐案原问或发盘帖"
        parent = edition.split("/")[0]
        rights = ED + parent + "/README.md"
        if parent == "italian-sibilla":
            src = one(source, "case_id", cid)
            path = ED+parent+"/observations.jsonl"
            obs = one(read(path),"case_id",cid)
            publisher, urls = src["source"], [src["organizer_source_url"]]
        elif parent == "italian-paired":
            src = one(source["cases"],"case_id",cid)
            path = ED+unit
            obs = read(path)["chart"]
            kind = "reported_cards_and_editorial_aids_labelled_in_chart"
            publisher, urls = "Cuori & Fiori", [src["source"]+"#"+src["chart_post"]]
        elif parent == "japan-zhucha":
            src = one(source,"event_id",event)
            path = ED+parent+"/records/observations.json"
            view = one(read(path),"public_case_file",unit.split("/",1)[1])
            obs = view["source_observations"]
            urls = [src.get("question",{}).get("post_url") or src["question_and_reveal_url"]]
            publisher = src["series"] if "series" in src else src["source_type"]
            rights = ED+parent+"/RIGHTS.md"
        elif parent == "horary":
            src = source[cid]
            path = ED+parent+"/chart_observations.json"
            obs = read(path)[cid]
            publisher, urls = src["site"],[src.get("opening_url") or src["source_url"]]
            rights = ED+parent+"/RIGHTS.md"
            kind = "chart_witness_with_coordinate_and_precision_notes"
        elif parent == "russian":
            src = source["records"][cid]
            variant = edition.split("/")[-1]
            variant = "cup-reader" if variant == "paired-round-reader" else variant
            path = ED+parent+"/observations/"+variant+"/"+cid+".json"
            obs = read(path)
            publisher = "Spasateli"
            urls = ["https://spasateli.ucoz.ru/forum/"+src["forum_topic"]+"-1"]
            precision = "原栏目；逐轮揭晓对应表隔离"
            rights = ED+parent+"/SOURCES_AND_RIGHTS.md"
        elif parent == "tianji":
            src = one(source["items"],"case_id",cid)
            path = ED+parent+"/source_chart_observations.json"
            obs = one(read(path)["records"],"case_id",cid)
            publisher, urls = "天机六爻联赛", [src["original_post"]]
            kind = "reported_and_calculated_in_separate_fields"
        else:
            raise ValueError(edition)
        yield emit(F1,cid,event,row["method"],row["stratum"],[q["question_id"] for q in rows],
                   obs,path,publisher,urls,precision,source_path,rights,kind,edition)

def second_fields():
    for row in table(FU+"questions.csv"):
        if row["relation"] != "原案方法":
            continue
        cid, source = row["case"], row["source"]
        rights = FU+source+"/RIGHTS.md"
        kind = "anonymous_field_transcription"
        if source == "community":
            source_path = "community_cases/raw/researcher_sources.json"
            src = one(read(source_path),"case",cid)
            path = "community_cases/raw/cases/"+cid+".json"
            obs = {"draws":read(path)["draws"],"source_fields":src["raw_observations"]}
            publisher, urls = src["source_host"], [src["source_topic_url"]]
            rights = "community_cases/RIGHTS.md"
            stratum = "论坛日常问事，后有反馈"
        elif source == "regional-cards":
            source_path = FU+source+"/sources.json"
            src = one(read(source_path)["cases"],"case_id",cid)
            path = FU+source+"/units/"+cid+".json"
            obs = read(path)["chart"]
            kind = "reported_cards_and_editorial_aids_labelled_in_chart"
            publisher, urls = "Cuori & Fiori",[src["chart_permalink"]]
            rights = FU+source+"/README.md"
            stratum = src["stratum"]
        elif source == "japan":
            source_path = FU+source+"/records/events.json"
            src = one(read(source_path),"case_id",cid)
            path = FU+source+"/records/observations.json"
            obs = [o for o in read(path) if o["case_id"] == cid]
            publisher, urls = "5ch 易占论坛",[src["question_post"],src["pre_answer_first_cast"]]
            stratum = "主持人预留六选一谜底，普通读者作答"
        elif source == "tianji":
            source_path = FU+source+"/researcher/researcher_source_registry.json"
            src = one(read(source_path),"case_id",cid)
            path = FU+source+"/researcher/initial_observations.json"
            obs = one(read(path),"case_id",cid)
            publisher, urls = "天机六爻联赛",[src["original_post"]]
            stratum = "同届冠军整题原答"
            kind = "reported_and_calculated_in_separate_fields"
        else:
            raise ValueError(source)
        yield emit(F2,cid,row["event_group"],row["method"],stratum,[row["question_id"]],
                   obs,path,publisher,urls,"逐案原问或发盘帖",source_path,rights,kind,source)

def serialized():
    records = list(base())+list(first_fields())+list(second_fields())
    expected = {B:249,F1:47,F2:90}
    if Counter(r["release"] for r in records) != expected:
        raise ValueError("Edition coverage differs from frozen releases")
    ids = {(r["release"],r["case_id"],r["method"],r["variant"]) for r in records}
    if len(ids) != len(records):
        raise ValueError("Duplicate observation form")
    records.sort(key=lambda r:(r["release"],r["case_id"],r["method"],r["variant"]))
    data = "".join(json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n" for r in records).encode()
    csvfile = io.StringIO(newline="")
    fields = [key for key in records[0] if key!="observations"]+["jsonl_line"]
    writer = csv.DictWriter(csvfile,fieldnames=fields,lineterminator="\n")
    writer.writeheader()
    for n,record in enumerate(records,1):
        row = {k:v for k,v in record.items() if k!="observations"}
        for key in ("question_ids","publisher_urls"):
            row[key] = " | ".join(row[key])
        writer.writerow(dict(row,jsonl_line=n))
    return {"cases.jsonl":data,"case_index.csv":csvfile.getvalue().encode("utf-8-sig")}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true")
    parser.add_argument("--case",help="Print all public source records for a case; organizer use only")
    args = parser.parse_args()
    for name, data in serialized().items():
        file = HERE/name
        if args.write:
            file.write_bytes(data)
        elif file.read_bytes()!=data:
            raise ValueError("Index mismatch: "+name)
    if args.case:
        rows = [r for r in read("raw_data/field_sources/cases.jsonl") if r["case_id"]==args.case]
        if not rows:
            parser.error("Unknown case ID")
        print(json.dumps(rows,indent=2,ensure_ascii=False))
    else:
        print("386 case and observation forms; 249 base, 47 first supplement, 90 second supplement.")

if __name__ == "__main__":
    main()
