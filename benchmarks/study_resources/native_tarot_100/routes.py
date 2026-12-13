import argparse
import hashlib
import importlib.util
import json
from collections import Counter, defaultdict
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REGISTRY = "docs/modern100/registry/events.jsonl"
ERA = "era_sets/sets/modern/manifest.jsonl"
FIELD11_PREFIX = "field_round11/cards/public"
FIELD11_MANIFEST = FIELD11_PREFIX + "/manifest.json"
FORBIDDEN = {"gold","official_answer","official_key","correct_answer","answer_key","answers",
             "ground_truth","actual_outcome","champion_answer","feedback_url","source_url","reveal_url"}


def load(path):
    return json.loads(path.read_bytes())


def lines(path):
    return [json.loads(s) for s in path.read_text(encoding="utf-8").splitlines()]


def packed(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False,
                       separators=(",", ":"), allow_nan=False)+"\n").encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def require_png(data):
    if data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        raise ValueError("Expected an image/png asset")


def inside(root, relative):
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError("path leaves approved repository")
    return path


def module(name, path, prepend=()):
    spec = importlib.util.spec_from_file_location(name, path)
    obj = importlib.util.module_from_spec(spec)
    sys.modules[name] = obj
    old = sys.path[:]
    try:
        sys.path[:0] = [str(p) for p in prepend]
        spec.loader.exec_module(obj)
    finally:
        sys.path[:] = old
    return obj


class Reader:
    def __init__(self, repo, cards_source=None):
        self.repo=repo
        self.cards_source=cards_source
        self.modules={}
        self.era_map=None

    def use(self, path):
        if path not in self.modules:
            f=inside(self.repo,path)
            self.modules[path]=module("_tarot_"+digest(path.encode())[:12],f,(f.parent,self.repo))
        return self.modules[path]

    def era(self):
        if self.era_map is None:
            self.era_map={x["packet_id"]:x for x in lines(self.repo/ERA)}
        return self.era_map

    def asset(self, relative):
        if self.cards_source and relative.startswith(FIELD11_PREFIX+"/"):
            return inside(self.cards_source,relative.removeprefix(FIELD11_PREFIX+"/"))
        return inside(self.repo,relative)

    def fetch(self, route):
        name=route["engine"]
        case=route["case_key"]
        if name=="era":
            row=self.era()[route["packet_id"]]
            if not hasattr(self,"_native"):
                self._native=self.use("era_sets/native.py").Native(self.repo)
            packet=self._native.paper(row)
            if digest(packed(packet)) != row["paper_sha256"]:
                raise ValueError("paper digest differs from era inventory")
            return packet,None
        if name=="russian-open":
            obj=self.use("field_round4/russian/exam.py")
            return obj.render(case,"source",True),None
        if name=="r9-multimodal":
            root="field_round9/tarot_competition"
            obj=self.use(root+"/material.py")
            text,image=obj.verified_material(case,"A","image")
            require_png(image)
            if digest(image)!=route["image_sha256"]:
                raise ValueError("image digest differs")
            return json.loads(text),image
        if name!="native-form":
            raise ValueError("unknown paper route")
        raw=self.asset(route["paper_path"]).read_bytes()
        if digest(raw)!=route["source_paper_sha256"]:
            raise ValueError("frozen form digest differs")
        packet=json.loads(raw)
        image=None
        mask=packet.get("mask")
        if mask and mask.get("asset"):
            expected_path=FIELD11_PREFIX+"/"+mask["asset"]
            if (route.get("image_path")!=expected_path
                    or route.get("image_sha256")!=mask["sha256"]
                    or not route["image_required"]):
                raise ValueError("PNG asset disagrees with frozen paper metadata")
            image=self.asset(expected_path).read_bytes()
            require_png(image)
            if digest(image)!=mask["sha256"]:
                raise ValueError("PNG SHA-256 differs from frozen paper")
        return packet,image


def clean(value):
    if isinstance(value,dict):
        if FORBIDDEN.intersection(value):
            raise ValueError("grading or source field on paper")
        for sub in value.values():
            clean(sub)
    elif isinstance(value,list):
        for sub in value:
            clean(sub)
    elif isinstance(value,str) and ("https://" in value or "http://" in value):
        raise ValueError("external research link on paper")


def question_ids(packet, engine):
    if engine=="r9-multimodal":
        return ["Q1"]
    form=packet.get("form",packet)
    if "questions" in form:
        return [q["id"] for q in form["questions"]]
    if isinstance(form.get("question"),dict):
        return [form["question"].get("id","Q1")]
    if form.get("question_zh"):
        return ["native_open_response"]
    raise ValueError("No question registry in paper")


def source_form(prefix,row):
    entry=row["forms"]["A"]
    return dict(engine="native-form",paper_path=prefix+"/"+entry["path"],source_paper_sha256=entry["sha256"])


def match_routes(repo, cards_source=None):
    records=[x for x in lines(repo/REGISTRY) if "tarot" in x["native_methods"] and
             (x["release"]=="v1.8.0" or x["release"] in {f"field-v0.{n}.0" for n in range(1,11)})]
    if len(records)!=83:
        raise ValueError("Expected 83 registered tarot events through field10")
    era=defaultdict(list)
    reader=Reader(repo,cards_source)
    for row in reader.era().values():
        if row["method"]=="tarot" and row["primary_variant"]:
            era[row["release"],row["event_group"]].append(row)

    for r in records:
        event=r["event_id"]
        release=r["release"]
        prefix=r["record_file"].rsplit("/",1)[0]
        cases=set(r["case_ids"])
        row=dict(original_event_id=event,release=release,register_path=r["record_file"],
                 analysis_groups=r.get("analysis_groups",[]),evidence_layer=r["evidence_layer"],
                 native_method="tarot",
                 historical_reference=r.get("human_reference","refer_to_original_edition"))
        if r["record_file"].startswith("era_sets/"):
            source_rows=[x for x in era[release,event] if x["case_id"] in cases]
            if not source_rows:
                raise ValueError(f"no primary native packet for {event}")
            chosen=sorted(source_rows,key=lambda x:x["case_id"])[0]
            row.update(engine="era",case_key=chosen["case_id"],packet_id=chosen["packet_id"],
                       source_question_ids=chosen["question_ids"], source_edition=chosen["edition_id"],
                       native_input_tier=chosen["evidence_tier"],
                       alternate_same_event_case_keys=sorted({x["case_id"] for x in source_rows}-{chosen["case_id"]}))
        elif prefix=="field_round4":
            case,=cases
            row["case_key"]=case
            rec=next(x for x in load(repo/r["record_file"])["cases"] if x["case_id"]==case)
            if rec["group"]=="aeclectic":
                path=prefix+"/aeclectic/"+rec["papers"]["original"]
                row.update(engine="native-form",paper_path=path,
                           source_paper_sha256=digest((repo/path).read_bytes()))
                refs=load(repo/prefix/"aeclectic/public/research/release_reference.json")["rows"]
                row["upstream_event_id"]=next(x["event_id"] for x in refs if x["case_id"]==case)
            else:
                row["engine"]="russian-open"
        elif release=="field-v0.9.0":
            case,=cases
            row["case_key"]=case
            item=load(repo/prefix/"stimulus_manifest.json")["cases"][case]["A"]["image"]
            case_entry=next(x for x in load(repo/r["record_file"])["case_rows"] if x["case_id"]==case)
            row.update(engine="r9-multimodal",image_sha256=item["image_sha256"],image_mime="image/png",
                       frozen_stimulus_text_sha256=item["text_sha256"],
                       image_path=prefix+"/"+case_entry["mask"],image_required=True)
        else:
            case,=cases
            row["case_key"]=case
            entry=next(x for x in load(repo/r["record_file"])["case_rows"] if x["case_id"]==case)
            row.update(source_form(prefix,entry))
        packet,image=reader.fetch(row)
        clean(packet)
        selected=question_ids(packet,row["engine"])
        if "source_question_ids" in row and selected!=row["source_question_ids"]:
            raise ValueError(f"question identifiers disagree: {event}")
        row["source_question_ids"]=selected
        row["image_required"]=bool(image)
        row["visual_condition"]=("frozen_original_mask_png" if image else
                                 "original_image_missing_diagnostic" if row.get("native_input_tier")=="缺原图诊断" else
                                 "released_text_with_no_separate_image")
        row["primary_fact_question_id"]=selected[0]
        row["score_strategy"]=("whole_event_all_native_subquestions" if len(selected)>1 else
                               "native_open_rubric_full_event_only" if row["engine"]=="russian-open" else
                               "one_native_fact_packet")
        row["released_subject_sha256"]=digest(packed(packet))
        yield row

    field11=(cards_source/"manifest.json" if cards_source else repo/FIELD11_MANIFEST)
    if not field11.exists():
        return
    existing_events={r["event_id"] for r in records}
    existing_cases={case for r in records for case in r["case_ids"]}
    research=field11.parent/"research/sources.json"
    registered_winners={item["case_id"] for item in load(research)
                        if item.get("championship_result_url")} if research.exists() else set()
    for entry in load(field11)["case_rows"]:
        if entry["method"]!="tarot":
            continue
        event, case=entry["event_id"], entry["case_id"]
        if event in existing_events or case in existing_cases:
            raise ValueError(f"field11 reused an earlier event or case ID: {event}")
        existing_events.add(event)
        existing_cases.add(case)
        if entry["era"]!="modern" or entry["forms"]["A"].get("chart_order","source")!="source":
            raise ValueError("field11 packet is not the modern source draw")
        row=dict(original_event_id=event, release="field-v0.11.0", register_path=FIELD11_MANIFEST,
                 analysis_groups=[], evidence_layer=entry.get("evidence_tier","see_edition_source"),
                 native_method="tarot", case_key=case, image_required=False,
                 historical_reference=("official_champion_same_fact_modified_model_input"
                                       if case in registered_winners else "historical_reader_modified_model_input"),
                 visual_condition="released_text_with_no_separate_image",
                 score_strategy="one_native_fact_packet",
                 **source_form(FIELD11_PREFIX,entry))
        published=load(reader.asset(row["paper_path"]))
        mask=published.get("mask")
        if mask and mask.get("asset"):
            row.update(image_required=True,visual_condition="frozen_original_mask_png",
                       image_path=FIELD11_PREFIX+"/"+mask["asset"],image_sha256=mask["sha256"],
                       image_mime="image/png")
        packet,image=reader.fetch(row)
        clean(packet)
        selected=question_ids(packet,row["engine"])
        if packet["case_id"]!=case or packet["method"]!="tarot" or len(selected)!=1 or bool(image)!=row["image_required"]:
            raise ValueError("field11 source paper and case index differ")
        row["source_question_ids"]=selected
        row["primary_fact_question_id"]=selected[0]
        row["released_subject_sha256"]=digest(packed(packet))
        yield row


def discover_repo(explicit):
    if explicit:
        return explicit.resolve()
    choices=(Path.cwd(),*Path.cwd().parents,HERE,*HERE.parents)
    for path in choices:
        if (path/REGISTRY).is_file() and (path/ERA).is_file():
            return path.resolve()
    raise ValueError("Cannot find the public repository. Supply --repo explicitly.")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--repo",type=Path,help="Optional root of the complete public checkout")
    parser.add_argument("--cards-source",type=Path,help="Optional field11 public directory until installed")
    parser.add_argument("--fixed100",action="store_true",help="Use the fixed first-round 100-event selection")
    commands=parser.add_subparsers(dest="command",required=True)
    commands.add_parser("build")
    commands.add_parser("verify")
    commands.add_parser("list")
    paper=commands.add_parser("paper")
    paper.add_argument("--case",required=True)
    paper.add_argument("--image-out",type=Path)
    args=parser.parse_args()
    repo=discover_repo(args.repo)
    cards_source=args.cards_source.resolve() if args.cards_source else None
    target=HERE/"native_tarot_routes.json"
    fixed=HERE/"native_tarot_fixed100.json"
    if args.command=="build":
        rows=list(match_routes(repo,cards_source))
        if len({r["original_event_id"] for r in rows})!=len(rows):
            raise ValueError("Duplicate event IDs")
        field11=(cards_source/"manifest.json" if cards_source else repo/FIELD11_MANIFEST)
        plan={"edition":"native-tarot-cumulative" if len(rows)>=100 else "native-tarot-through-field10",
              "target_cases":100,"verified_events":len(rows),"gap":max(100-len(rows),0),
              "field11_manifest_sha256":digest(field11.read_bytes()) if field11.exists() else None,
              "registry_sha256":digest((repo/REGISTRY).read_bytes()),
              "counts_by_release":dict(Counter(r["release"] for r in rows)),
              "rows":rows}
        target.write_bytes((json.dumps(plan,ensure_ascii=False,indent=2)+"\n").encode())
        if len(rows)>=100:
            backups=sorted((r for r in rows if r["visual_condition"]=="original_image_missing_diagnostic"),
                           key=lambda r: r["case_key"],reverse=True)
            exclude_count=len(rows)-100
            if len(backups)<exclude_count:
                raise ValueError("Insufficient image diagnostics to keep a fixed 100")
            reserve={r["case_key"] for r in backups[:exclude_count]}
            selection=[r for r in rows if r["case_key"] not in reserve]
            frozen=dict(plan,edition="native-tarot-fixed-first100",verified_events=100, gap=0, rows=selection,
                        counts_by_release=dict(Counter(r["release"] for r in selection)),
                        reserve_case_keys=sorted(reserve),
                        selection_rule="Only missing-original-image diagnostic cases are reserved, in descending case ID order")
            fixed.write_bytes((json.dumps(frozen,ensure_ascii=False,indent=2)+"\n").encode())
            if args.fixed100:
                plan,rows=frozen,selection
    else:
        plan=load(fixed if args.fixed100 else target)
        rows=plan["rows"]
    reader=Reader(repo,cards_source)
    if len({r["original_event_id"] for r in rows})!=len(rows):
        raise ValueError("Duplicate event IDs")
    if plan["field11_manifest_sha256"]:
        field11=(cards_source/"manifest.json" if cards_source else repo/FIELD11_MANIFEST)
        if digest(field11.read_bytes())!=plan["field11_manifest_sha256"]:
            raise ValueError("field11 manifest digest differs")
    if args.command=="list":
        print(json.dumps([{k: row[k] for k in ("original_event_id","case_key","image_required")}
                          for row in rows],ensure_ascii=False,indent=2))
        return
    if args.command=="paper":
        route=next((r for r in rows if r["case_key"]==args.case),None)
        if route is None:
            parser.error("Unknown case")
        packet,image=reader.fetch(route)
        clean(packet)
        if digest(packed(packet))!=route["released_subject_sha256"]:
            raise ValueError("paper digest differs")
        if image:
            if args.image_out is None:
                parser.error("This original stimulus route requires --image-out <file.png>")
            with args.image_out.open("xb") as f:
                f.write(image)
        print(json.dumps(packet,ensure_ascii=False,indent=2))
    else:
        for row in rows:
            packet,image=reader.fetch(row)
            clean(packet)
            assert question_ids(packet,row["engine"])==row["source_question_ids"]
            assert digest(packed(packet))==row["released_subject_sha256"]
            assert bool(image)==row["image_required"]
            if image:
                assert digest(reader.asset(row["image_path"]).read_bytes())==row["image_sha256"]
                assert row["image_mime"]=="image/png"
        print(json.dumps({"verified_events":len(rows),"image_packets":sum(r["image_required"] for r in rows),
                          "multi_question_packets":sum(len(r["source_question_ids"])>1 for r in rows),
                          "gap":max(100-len(rows),0),
                          "by_release":plan["counts_by_release"]},ensure_ascii=False))


if __name__=="__main__":
    main()
