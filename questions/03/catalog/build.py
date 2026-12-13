"""Build the researcher's third-round case and original-observation catalog offline."""
import argparse
import csv
import hashlib
import io
import json
from collections import defaultdict
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent
LOCAL = {
    "tianji": "chinese_contests_field03/release",
    "european-cards": "european_cards_field03/release",
    "horary": "horary_field03",
    "japan": "jp_tournament_field03",
}
MANIFESTS = {
    "tianji": [("league", "edition/manifest.json")],
    "european-cards": [("reader", "manifest.json")],
    "horary": [(s, f"{s}/manifest.json") for s in ("prospective", "retrospective", "indian_native")],
    "japan": [(s, f"{s}/edition/manifest.json") for s in ("daily", "random_draw")],
}
RIGHTS = {
    "tianji": ["RIGHTS.md"],
    "european-cards": ["README.md"],
    "horary": ["RIGHTS.md"],
    "japan": ["RIGHTS.md"],
}
EVIDENCE = {
    "tianji": ["researcher/source_registry.json", "researcher/initial_observations.json"],
    "european-cards": ["sources.json", "SEARCH.md", "card_reference.json"],
    "horary": ["sources.json", "editions.json", "README.md", "HUMAN_REFERENCE.md"],
    "japan": ["source_rounds.json", "raw_chart_facts.json", "sources.json", "human_reference.json"],
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def select(obj, keys):
    return {key: obj[key] for key in keys if key in obj}


def resolve_pointer(document, pointer):
    if pointer == "":
        return document
    require(pointer.startswith("/"), "invalid JSON Pointer")
    for encoded in pointer[1:].split("/"):
        key = encoded.replace("~1", "/").replace("~0", "~")
        document = document[int(key)] if isinstance(document, list) else document[key]
    return document


def sha(data):
    return hashlib.sha256(data).hexdigest()


def json_line(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


class PublishedGroup:
    def __init__(self, name, root):
        self.name = name
        self.root = root.resolve()
        self.cache = {}
        self.whitelist = None
        if name in {"horary", "japan"}:
            self.whitelist = self.read("PUBLIC_FILES.json")
            require(isinstance(self.whitelist, dict), f"Invalid public file list for {name}")
            # Japanese and French releases use a filename-to-digest map.
            if "files" in self.whitelist:
                raw = self.whitelist["files"]
                self.whitelist = raw if isinstance(raw, dict) else {
                    item["path"]: item["sha256"] for item in raw
                }

    def data(self, rel):
        if rel in self.cache:
            return self.cache[rel]
        name = PurePosixPath(rel)
        require(not name.is_absolute() and ".." not in name.parts and "\\" not in rel, rel)
        path = (self.root / str(name)).resolve()
        require(path.is_relative_to(self.root), rel)
        data = path.read_bytes()
        if self.whitelist is not None and rel != "PUBLIC_FILES.json":
            expected = self.whitelist.get(rel)
            if isinstance(expected, dict):
                expected = expected.get("sha256")
            require(expected == sha(data), f"Missing or changed public file: {self.name}/{rel}")
        self.cache[rel] = data
        return data

    def read(self, rel):
        return json.loads(self.data(rel).decode("utf-8-sig"))

    def ref(self, rel):
        return {"path": f"{self.name}/{rel}", "sha256": sha(self.data(rel))}


def index_of(items, key):
    keys = [key(item) for item in items]
    require(len(set(keys)) == len(items), f"duplicate source keys {keys}")
    return {value: (i, item) for i, (value, item) in enumerate(zip(keys, items))}


def adapters(g):
    if g.name == "tianji":
        sources = index_of(g.read(EVIDENCE[g.name][0]), lambda x: (x["case_id"], x["qid"]))
        raw = index_of(g.read(EVIDENCE[g.name][1]), lambda x: (x["case_id"], x["qid"]))
        def adapt(case, q, packet, part):
            key = (case["id"], q["id"])
            si, s = sources[key]
            ri, obs = raw[key]
            require(s["unit_sha256"] == obs["unit_sha256"] == case["sha256"], str(key))
            return dict(event=s["event_id"], stratum="organized_league", source_id=s["source_id"],
                        opening=s["organizer_post"], public_chart=s["native_chart_url"],
                        upstream={"original_chart_sha256": s["native_chart_sha256"],
                                  **select(s, ["year","round","original_slot"])},
                        source_pointer=f"researcher/source_registry.json#/{si}",
                        obs_pointer=f"researcher/initial_observations.json#/{ri}/recorded",
                        recorded=obs["recorded"], normalization={"computed_fields": obs["derived"],
                            "unreported": obs["unknown"]}, original_method="liuyao")
        return adapt
    if g.name == "european-cards":
        sources = index_of(g.read("sources.json")["cases"], lambda x: x["case_id"])
        def adapt(case, q, packet, part):
            i,s = sources[case["id"]]
            require(case["event_group"] == s["event_group"], case["id"])
            chart=packet["chart"][q["id"]]
            cards=[select(c, ("position","source_symbol","orientation")) for c in chart["cards"]]
            require(all("source_symbol" in c for c in cards) and len(cards) > 0, case["id"])
            return dict(event=s["event_group"], stratum=case["stratum"], source_id=s["case_id"],
                        opening=s["ask"]["url"], public_chart=s["reader_chart"]["url"],
                        upstream={"opening_post": select(s["ask"], ["url","post_id","time_on_site","sha256"]),
                            "cast_post": select(s["reader_chart"], ["url","post_id","time_on_site","sha256"]),
                            "reported_deck": s["edition"]},
                        source_pointer=f"sources.json#/cases/{i}",
                        obs_pointer=case["path"]+"#/chart/"+q["id"]+"/cards",
                        recorded={"card_sequence": cards},
                        normalization={"enrichment": "中文牌名、查阅义及可判定版本的编号见题包。"},
                        original_method=case["method"])
        return adapt
    if g.name == "horary":
        sources=g.read("sources.json")
        def adapt(case, q, packet, part):
            s=sources[case["id"]]
            require(case["event_cluster"] == s["event_cluster"], case["id"])
            upstream = select(s, ["topic", "question_post", "opening_html_sha256", "chart_file_sha256",
                                  "questioner_block", "known_before_public_exercise"])
            if part == "indian_native":
                # The original participant reports using the Indian method; the project's chart is reconstructed.
                native_post = s["opening_url"].split("#", 1)[0] + "#187008"
                require(native_post in g.data("README.md").decode("utf-8-sig"), "Indian participant locator")
                upstream["pre_reveal_native_method_post_url"] = native_post
            return dict(event=s["event_cluster"], stratum=part, source_id=s["topic"],
                        opening=s["opening_url"], public_chart=None,
                        upstream=upstream,
                        source_pointer="sources.json#/"+case["id"],
                        obs_pointer="sources.json#/"+case["id"]+"/observed_source_controls",
                        recorded={"chart_check_values":s["observed_source_controls"]},
                        normalization={"time_and_location_used":s["input"],
                            "computed_chart_pointer":"#/chart",
                            "original_evidence_scope": "取盘地点与坐标精度按坐标依据字段区分。"},
                        original_method=case["method"])
        return adapt
    rounds=index_of(g.read("source_rounds.json"), lambda x:x["cluster"])
    raw=index_of(g.read("raw_chart_facts.json"), lambda x:(x["cluster"],x["question_id"]))
    threads=index_of(g.read("sources.json"), lambda x:str(x["thread"]))
    def adapt(case, q, packet, part):
        si,s=rounds[case["id"]]
        ri,obs=raw[(s["cluster"],q["id"])]
        _,thread=threads[str(s["thread_id"])]
        require(s["partition"] == part and s["opening"] == obs["opening"],case["id"])
        require(q["id"] in {x["id"] for x in s["questions"]},q["id"])
        return dict(event=s["cluster"], stratum=part, source_id=f"{s['thread_id']}:{s['opening'].rsplit('/',1)[-1]}",
                    opening=s["opening"],public_chart=obs["pre_answer_cast"],
                    upstream={"thread_url":thread["original_url"],"thread_html_sha256":thread["native_html_sha256"],
                        "opening_post_sha256":s["source_post_body_utf8_sha256"]["opening"],
                        "cast_post_sha256":obs["source_post_sha256"], "cast_time_jst":obs["cast_time_jst"],
                        "opened_at_jst":s["opened_at_jst"]},
                    source_pointer=f"source_rounds.json#/{si}",obs_pointer=f"raw_chart_facts.json#/{ri}",
                    recorded=select(obs, ["base","source_moving_lines","source_changed","original_option_numbers"]),
                    normalization={"computed_chart_pointer":"#/chart/by_question/"+q["id"],
                        "unreported_changed_hexagram":"null 为原帖未记，程序复排见题包。"},
                    original_method=case["method"])
    return adapt


def produce(dirs):
    views=[]
    for name,folder in dirs.items():
        group=PublishedGroup(name,folder)
        adapted=adapters(group)
        for part,manifest_path in MANIFESTS[name]:
            manifest=group.read(manifest_path)
            for case in manifest if isinstance(manifest,list) else manifest["cases"]:
                packet_rel=str(PurePosixPath(manifest_path).parent/case["path"])
                packet_ref=group.ref(packet_rel)
                require(case["sha256"]==packet_ref["sha256"],packet_rel)
                packet=group.read(packet_rel)
                questions=packet["form"]["questions"]
                require(packet["case_id"]==case["id"] and packet["method"]==case["method"],packet_rel)
                require([q["id"] for q in questions]==case["qids"] and
                        len(questions)==case["question_count"],packet_rel)
                for ordinal,q in enumerate(questions,start=1):
                    a=adapted(case,q,packet,part)
                    row=dict(group=name,partition=part,case_id=case["id"],question_id=q["id"],
                             question_ordinal=ordinal,question_count_in_packet=len(questions),
                             event_id=name+"/"+a["event"],fact_id=name+"/"+a["event"]+"/"+q["id"],
                             packet_id=name+"/"+part+"/"+case["id"],method=case["method"],
                             original_method=a["original_method"],source_stratum=a["stratum"],
                             stem=q.get("prompt",q.get("stem")),mapdata=a)
                    row["view_id"]=row["packet_id"]+"/"+q["id"]
                    row["packet"]=packet_ref
                    row["manifest"]=group.ref(manifest_path)
                    row["rights"]=[group.ref(x) for x in RIGHTS[name]]
                    row["evidence"]=[group.ref(x) for x in EVIDENCE[name]]
                    for k in ("source_pointer","obs_pointer"):
                        path, pointer=a[k].split("#",1)
                        record = resolve_pointer(group.read(path), pointer)
                        require(isinstance(record, (dict, list)) and record != [], path + "#" + pointer)
                        row[k]={**group.ref(path),"json_pointer":pointer}
                    views.append(row)
    views.sort(key=lambda row:row["view_id"])
    require(len(set(x["view_id"] for x in views))==len(views),"duplicate views")
    event_facts=defaultdict(set)
    fact_views=defaultdict(list)
    for row in views:
        event_facts[row["event_id"]].add(row["fact_id"])
        fact_views[row["fact_id"]].append(row["view_id"])
    questions=[]
    observations=[]
    sources=[]
    for r in views:
        a=r["mapdata"]
        shared=fact_views[r["fact_id"]]
        nfact=len(event_facts[r["event_id"]])
        relation="same_event_same_fact_other_method" if len(shared)>1 else (
            "same_round_multiple_questions" if nfact>1 else "one_event_one_fact")
        row={k:r[k] for k in ["view_id","packet_id","event_id","fact_id","group","partition",
            "case_id","question_id","question_ordinal","question_count_in_packet","method",
            "original_method","source_stratum","stem"]}
        row.update(relation=relation,event_distinct_facts=nfact,fact_method_views=len(shared),
            other_views="|".join(x for x in shared if x!=r["view_id"]),
            packet_path=r["packet"]["path"],packet_sha256=r["packet"]["sha256"],
            observation_path=r["obs_pointer"]["path"],observation_json_pointer=r["obs_pointer"]["json_pointer"],
            observation_file_sha256=r["obs_pointer"]["sha256"],source_id=a["source_id"],
            rights_path="|".join(x["path"] for x in r["rights"]))
        questions.append(row)
        observations.append({k:row[k] for k in ("view_id","event_id","fact_id","method","relation")} |
            {"raw_observations":a["recorded"],"normalization_or_reconstruction":a["normalization"],
             "observation_source":r["obs_pointer"],"chart_packet":r["packet"]})
        sources.append({"view_id":r["view_id"],"event_id":r["event_id"],"fact_id":r["fact_id"],
            "source_id":a["source_id"],"researcher_opening_url":a["opening"],
            "researcher_original_cast_url":a["public_chart"],"upstream_evidence":a["upstream"],
            "researcher_record":r["source_pointer"],"observation_source":r["obs_pointer"],
            "rights":r["rights"],"public_research_files":r["evidence"],
            "manifest":r["manifest"],"packet":r["packet"]})
    def subtotal(rows):
        return {"events":len({x["event_id"] for x in rows}),"distinct_questions":len({x["fact_id"] for x in rows}),
                "packets":len({x["packet_id"] for x in rows}),"question_views":len(rows)}
    counts={"totals":subtotal(views),"by_group":{},"by_group_partition_method":{}}
    for name in dirs:
        rows=[x for x in views if x["group"]==name]
        counts["by_group"][name]=subtotal(rows)
        for part,method in sorted({(x["partition"],x["method"]) for x in rows}):
            counts["by_group_partition_method"][f"{name}/{part}/{method}"]=subtotal(
                [x for x in rows if x["partition"]==part and x["method"]==method])
    counts["multiple_views_of_one_fact"]={k:v for k,v in fact_views.items() if len(v)>1}
    counts["events_with_multiple_questions"]={k:sorted(v) for k,v in event_facts.items() if len(v)>1}
    out=io.StringIO(newline="")
    writer=csv.DictWriter(out,fieldnames=list(questions[0]),lineterminator="\n")
    writer.writeheader()
    writer.writerows(questions)
    return {"questions.csv":out.getvalue().encode("utf-8"),
            "sources.jsonl":("".join(json_line(x)+"\n" for x in sources)).encode("utf-8"),
            "observations.jsonl":("".join(json_line(x)+"\n" for x in observations)).encode("utf-8"),
            "counts.json":(json.dumps(counts,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode("utf-8")}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    locations=parser.add_mutually_exclusive_group()
    locations.add_argument("--root",type=Path,default=None,help="published field_round3 directory")
    locations.add_argument("--research-root",type=Path,help="local divination_bench directory")
    actions=parser.add_mutually_exclusive_group()
    actions.add_argument("--check",action="store_true",help="fail if exported bytes differ (default)")
    actions.add_argument("--write",action="store_true",help="write only the four outputs beside this script")
    args=parser.parse_args()
    if args.research_root:
        source=args.research_root/"sources"/"github_publication"
        dirs={key:source/value for key,value in LOCAL.items()}
    else:
        root=args.root or HERE.parent
        dirs={key:root/key for key in LOCAL}
    files=produce(dirs)
    for name,data in files.items():
        if args.write:
            (HERE/name).write_bytes(data)
        else:
            require((HERE/name).read_bytes()==data,f"{name} does not match the published inputs")
    print(json.loads(files["counts.json"])["totals"])


if __name__=="__main__":
    main()
