"""Verify source byte identities, chart citations and both 100-item manifests offline."""
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
import re

from index import HERE, ROOT, serialized

def read_json(name):
    return json.loads((ROOT/name).read_bytes())

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def require(test, detail):
    if not test:
        raise ValueError(detail)

def contest_table():
    paper = read_json("forms/pilot100.json")
    records = [json.loads(line) for line in (HERE/"cases.jsonl").read_bytes().splitlines()]
    sources = {row["case_id"]:(i,row) for i,row in enumerate(records,1) if row["release"]=="v1.8.0"}
    out = io.StringIO(newline="")
    writer = csv.writer(out,lineterminator="\n")
    writer.writerow(["case_id","event_group","method","question_id","publisher","source_locator_scope","urls","raw_observations_jsonl_line","paper_sha256"])
    touched, counts = set(), Counter()
    for case in paper["cases"]:
        line, row = sources[case["case"]]
        require(row["method"]==case["method"] and row["question_ids"]==case["qids"],case["case"])
        touched.add(row["event_group"])
        for qid in case["qids"]:
            writer.writerow([case["case"],row["event_group"],row["method"],qid,row["publisher"],
                             row["source_locator_scope"]," | ".join(row["publisher_urls"]),line,case["sha256"]])
            counts[row["method"]] += 1
    require(len(touched)==91 and counts=={"liuyao":89,"qimen":11},counts)
    return out.getvalue().encode("utf-8-sig")

def verify_references():
    directory = HERE/"reference_texts"
    archive = json.loads((directory/"files.json").read_bytes())["files"]
    old = read_json("community_cases/raw/zhouyi_revisions.json")["records"]
    revisions = {r["revid"]:r for r in old.values()}
    pairs = read_json("community_cases/raw/yilin_passages.json")["pairs"]
    volumes = {r["volume"]:r["source_volume_sha256"] for r in pairs.values()}
    verified_revisions, verified_volumes = set(), {}
    for row in archive:
        name = row["path"]
        path = (directory/name).resolve()
        require(path.is_relative_to(directory) and row["license"]=="CC-BY-SA-4.0",name)
        raw = path.read_bytes()
        require(len(raw)==row["bytes"] and digest(raw)==row["sha256"],name)
        if row["source_kind"]=="complete_main_slot_utf8":
            rev = row["revision"]
            expected = revisions[rev]
            require(name==f"zhouyi/{rev}.wiki" and row["title"]==expected["title"] and
                    row["source"]==expected["url"] and digest(raw)==expected["sha256_wikitext"],name)
            verified_revisions.add(rev)
        elif row["source_kind"]=="whole_git_blob":
            num = int(path.stem.split("_")[-1])
            require(name==f"yilin/KR3g0029_{num:03}.txt" and digest(raw)==volumes[num],name)
            require(hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==row["git_blob"],name)
            verified_volumes[num] = raw.decode("utf-8").splitlines()
        else:
            raise ValueError(row["source_kind"])
    require(len(archive)==68 and verified_revisions==revisions.keys() and
            verified_volumes.keys()==volumes.keys(), "Missing reference version")
    for key, row in pairs.items():
        match = re.search(r"#L(\d+)-L(\d+)$",row["source_url"])
        require(match,key)
        start,end = map(int,match.groups())
        require(verified_volumes[row["volume"]][start-1:end]==row["raw_witness"],key)
    require(len(pairs)==65,len(pairs))

def check_legacy():
    rows = [json.loads(line) for line in (HERE/"legacy_pilot/observations.jsonl").read_bytes().splitlines()]
    require(len(rows)==len({r["case"] for r in rows})==100,"Legacy study")
    require(Counter(r["method"] for r in rows if r["chart_input"])==
            {"纳甲六爻":62,"易占":16,"梅花易数":16},"Legacy chart coverage")
    for r in rows:
        require(r["rights"] and r["public_source_locations"] and
                re.fullmatch(r"[0-9a-f]{64}",r["main_form_sha256"]),r["case"])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write-pilot-index",action="store_true")
    args=p.parse_args()
    for name, data in serialized().items():
        require((HERE/name).read_bytes()==data,name)
    expected=contest_table()
    if args.write_pilot_index:
        (HERE/"contest100.csv").write_bytes(expected)
    require((HERE/"contest100.csv").read_bytes()==expected,"contest100.csv")
    verify_references()
    check_legacy()
    print("386 source records; 100 contest items; 100 legacy items (94 chart inputs); 68 source texts; 65 passage ranges verified.")

if __name__=="__main__":
    main()
