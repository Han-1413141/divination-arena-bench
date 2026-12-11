import argparse
from collections import Counter, defaultdict
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
REG="docs/modern100/registry/events.jsonl"
ERA="era_sets/sets/modern/manifest.jsonl"
TAGS={"yizhan","yizhan_recorded"}
BLOCKED={"gold","correct_answer","answer_key","official_key","champion_answer","actual_outcome",
         "ground_truth","source_url","feedback_url","reveal_url","answers"}
FROZEN_RELEASES={"v1.8.0"} | {f"field-v0.{n}.0" for n in range(1,12)}


def load(p):
    return json.loads(p.read_bytes())


def lines(p):
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines()]


def encoded(x):
    return (json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def write(p,x):
    p.write_bytes((json.dumps(x,ensure_ascii=False,indent=2)+"\n").encode())


def inside(root,relative):
    p=(root/relative).resolve()
    if not p.is_relative_to(root):
        raise ValueError("Path leaves the repository")
    return p


class PublicReader:
    def __init__(self,root):
        self.root=root
        self.modules={}
        self.era={r["packet_id"]:r for r in lines(root/ERA)}
        self.editions={}

    def mod(self,path):
        if path not in self.modules:
            p=inside(self.root,path)
            spec=importlib.util.spec_from_file_location("_yi_"+sha(path.encode())[:10],p)
            obj=importlib.util.module_from_spec(spec)
            before=sys.path[:]
            try:
                sys.path[:0]=[str(p.parent),str(self.root)]
                sys.modules[spec.name]=obj
                spec.loader.exec_module(obj)
            finally:
                sys.path[:]=before
            self.modules[path]=obj
        return self.modules[path]

    def paper(self,r):
        if r["engine"]=="era":
            if "native" not in self.editions:
                self.editions["native"]=self.mod("era_sets/native.py").Native(self.root)
            indexed=self.era[r["packet_id"]]
            packet=self.editions["native"].paper(indexed)
            if sha(encoded(packet))!=indexed["paper_sha256"]:
                raise ValueError("Native paper no longer matches era inventory")
            return packet
        if r["engine"]=="edition":
            edition=r["edition_root"]
            if edition not in self.editions:
                self.editions[edition]=self.mod("bench.py").Edition(inside(self.root,edition))
            return self.editions[edition].paper(r["case_key"])
        raw=inside(self.root,r["paper_path"]).read_bytes()
        if sha(raw)!=r["paper_source_sha256"]:
            raise ValueError("Community source form differs")
        return json.loads(raw)


def check_blind(x):
    if isinstance(x,dict):
        if BLOCKED.intersection(x):
            raise ValueError("Grading or research field in recipient packet")
        for item in x.values():
            check_blind(item)
    elif isinstance(x,list):
        for item in x:
            check_blind(item)
    elif isinstance(x,str) and ("https://" in x or "http://" in x):
        raise ValueError("External locator in recipient packet")


def qids(packet,case):
    form=packet.get("form",packet)
    if "questions" in form:
        return [q["id"] for q in form["questions"]]
    q=form.get("question")
    if isinstance(q,dict):
        return [q.get("id","Q1")]
    if isinstance(q,str):
        return [case]
    raise ValueError("Unrecognized frozen question form")


def evidence_priority(row):
    registry=row["evidence_layer"]
    tier=row.get("native_input_tier")
    if registry=="prospective_registration_and_opened_box":
        return 0,"registered_before_reveal"
    if registry in {"public_before_reveal","published_original_hexagram_and_reveal",
                    "public_opening_and_participant_feedback"}:
        return 1,"public_original_or_opening_before_reveal"
    if tier in {"personal_cast_with_submission","daily","random_draw"} or (
        row.get("edition_root") in {"community_cases","supplements/jp-shooting","field_followups/japan/edition"}):
        return 1,"contemporary_pre_reveal_original"
    if tier in {"personal_cast_logged_after_choice_before_reveal","host_yi_cast_with_tarot_reader","host_cast_only"}:
        return 3,"timing_or_reader_conditions_differ"
    if registry in {"public_retrospective_of_own_outcome","retrospective"}:
        return 4,"public_retrospective"
    return 2,"modern_native_observation"


def compile_routes(root,reader):
    events=[r for r in lines(root/REG) if "yizhan" in r["native_methods"] and r["release"] in FROZEN_RELEASES]
    if len(events)!=114:
        raise ValueError(f"Expected 114 registered events, got {len(events)}")
    by_event=defaultdict(list)
    for r in reader.era.values():
        if r["method"] in TAGS and r["primary_variant"] and r["evidence_tier"] not in {"原卦重排","旧实占卷同案重排"}:
            by_event[r["release"],r["event_group"]].append(r)
    community={r["case"]:r for r in load(root/"community_cases/raw/researcher_sources.json")}
    old_japan={r["case_id"]:r for r in load(root/"field_followups/japan/records/events.json")}
    round03=load(root/"field_round3/japan/source_rounds.json")
    anchors={x["cluster"]:x for x in round03}
    known_hosts={key:f"H{i:02}" for i,key in enumerate(sorted({x["hosting_identity"] for x in round03
                                                             if x.get("hosting_identity")}),1)}
    for r in events:
        release=r["release"]
        event=r["event_id"]
        groups=list(r.get("analysis_groups",[]))
        route=dict(release=release,original_event_id=event,register_path=r["record_file"],
                   evidence_layer=r["evidence_layer"],analysis_groups=groups)
        if r["record_file"].startswith("era_sets/"):
            native=[x for x in by_event[release,event] if x["case_id"] in r["case_ids"] and x["method"] in r["source_method_labels"]]
            if not native:
                raise ValueError(f"No original primary paper for {event}")
            item=min(native,key=lambda x:x["case_id"])
            case=item["case_id"]
            route.update(engine="era",case_key=case,native_method_label=item["method"],
                         edition_root=item["edition_id"],packet_id=item["packet_id"],
                         native_input_tier=item["evidence_tier"],native_variant=item["variant"],
                         native_question_ids=item["question_ids"])
            if case in community and community[case].get("author_block_from_earlier_editions"):
                groups.append("author:community:"+str(community[case]["author_block_from_earlier_editions"]))
            if case in old_japan:
                groups.append("host:field02-japan:"+str(old_japan[case]["host_block"]))
            if item["edition_id"].startswith("field_editions/japan-zhucha"):
                groups.append("activity:field01-japanese-sealed-object")
                if item["evidence_tier"]!="host_yi_cast_with_tarot_reader":
                    groups.append("respondent:field01-japanese-sealed-object:selected-reader")
            if item["edition_id"].startswith("field_round3/japan/"):
                groups.append("activity:field03-japan:"+item["evidence_tier"])
                evidence=anchors.get(case) or anchors.get(event.rsplit("/",1)[-1])
                if evidence:
                    groups.append("thread:field03-japan:"+str(evidence["thread_id"]))
                    host=known_hosts.get(evidence.get("hosting_identity"))
                    if host:
                        groups.append("host:field03-japan:"+host)
                if item["evidence_tier"]=="random_draw":
                    route["event_kind"]="host_random_word_before_reveal"
            if item["edition_id"]=="supplements/jp-shooting":
                groups.append("activity:v1.8-jp-shooting")
        elif r["record_file"]=="field_round11/english_yi/manifest.json":
            case,=r["case_ids"]
            entry=next(x for x in load(root/r["record_file"])["case_rows"] if x["case_id"]==case)
            paper=entry["views"]["yizhan"]["A"]
            route.update(engine="file",case_key=case,native_method_label="yizhan",
                         paper_path="field_round11/english_yi/"+paper["path"],paper_source_sha256=paper["sha256"],
                         native_variant="A",scoring_key=case)
        else:
            case,=r["case_ids"]
            manifest=r["record_file"]
            if release=="field-v0.4.0":
                manifest="field_round4/japan/public/original/manifest.json"
            unit=next(x for x in load(root/manifest)["cases"] if x["id"]==case)
            route.update(engine="edition",case_key=case,native_method_label=unit["method"],
                         edition_root=manifest.rsplit("/",1)[0],native_question_ids=unit["qids"],
                         native_variant="original")
        doc=reader.paper(route)
        check_blind(doc)
        selected=qids(doc,route["case_key"])
        if route.get("native_question_ids",selected)!=selected:
            raise ValueError(f"Question IDs disagree: {event}")
        route["native_question_ids"]=selected
        route.setdefault("scoring_key",route["case_key"])
        route["event_score_strategy"]="all_original_applicable_questions" if len(selected)>1 else "one_original_fact"
        route["image_required"]=False
        route.setdefault("event_kind","historical_native_fact")
        route["analysis_groups"]=sorted(set(groups))
        route["subject_sha256"]=sha(encoded(doc))
        route["selection_priority"],route["selection_layer"]=evidence_priority(route)
        yield route


def select(root,reader):
    all_rows=sorted(compile_routes(root,reader),key=lambda r:(r["selection_priority"],r["case_key"],r["original_event_id"]))
    assert len({r["original_event_id"] for r in all_rows})==len({r["case_key"] for r in all_rows})==114
    selector={"sort":["selection_priority","case_key","original_event_id"],"full_total":len(all_rows),
              "strict_case_target":100,"registry_sha256":sha((root/REG).read_bytes())}
    for filename, rows in (("native_yi_routes.json",all_rows),("native_yi_fixed100.json",all_rows[:100])):
        write(HERE/filename,dict(selector,rows=rows,
                               counts=dict(Counter(r["release"] for r in rows)),
                               evidence_counts=dict(Counter(r["selection_layer"] for r in rows)),
                               reserve_case_keys=[r["case_key"] for r in all_rows[100:]]))


def discover(path):
    if path:
        return path.resolve()
    for p in (Path.cwd(),*Path.cwd().parents,HERE,*HERE.parents):
        if (p/REG).is_file() and (p/ERA).is_file():
            return p.resolve()
    raise ValueError("Specify --repo pointing to the complete public checkout")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--repo",type=Path)
    parser.add_argument("--fixed100",action="store_true")
    sub=parser.add_subparsers(dest="cmd",required=True)
    for cmd in ("build","verify","list"):
        sub.add_parser(cmd)
    issue=sub.add_parser("paper")
    issue.add_argument("--case",required=True)
    args=parser.parse_args()
    root=discover(args.repo)
    reader=PublicReader(root)
    if args.cmd=="build":
        select(root,reader)
    idx=load(HERE/("native_yi_fixed100.json" if args.fixed100 else "native_yi_routes.json"))
    rows=idx["rows"]
    if len({r["original_event_id"] for r in rows})!=len(rows):
        raise ValueError("Duplicate event")
    if args.cmd=="list":
        print(json.dumps([{k:r[k] for k in ("case_key","original_event_id")} for r in rows],ensure_ascii=False))
        return
    if args.cmd=="paper":
        r=next((r for r in rows if r["case_key"]==args.case),None)
        if not r:
            parser.error("Unknown case")
        doc=reader.paper(r)
        check_blind(doc)
        if sha(encoded(doc))!=r["subject_sha256"]:
            raise ValueError("Subject digest differs")
        print(json.dumps(doc,ensure_ascii=False,indent=2))
        return

    for r in rows:
        doc=reader.paper(r)
        check_blind(doc)
        if sha(encoded(doc))!=r["subject_sha256"] or qids(doc,r["case_key"])!=r["native_question_ids"]:
            raise ValueError("Subject digest or field IDs differ")
    print(json.dumps({"verified_events":len(rows),"releases":idx["counts"],"evidence":idx["evidence_counts"],
                      "multi_question_events":sum(len(r["native_question_ids"])>1 for r in rows)},ensure_ascii=False))


if __name__=="__main__":
    main()

