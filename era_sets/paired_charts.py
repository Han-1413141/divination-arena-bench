"""按原案的已核时代，出一场同案换盘题或查询本案已备盘面。Python 3.10+。"""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ERAS = ("modern", "classical", "undated", "reference")
ELIGIBLE = frozenset(("modern", "classical"))
METHODS = ("xiaochengtu", "yilin", "meihua_single", "meihua_time", "xiaoliuren")
VARIANTS = ("main", "source", "A", "B")
SECTIONS = ("chart", "recorded", "palace", "passage", "roles", "day", "companions", "time")
PAIR_LOCATION = "study_resources/hexagram_views_by_source"
# Prefixes identify the native release/section; the era always comes from the event evidence.
EDITIONS = {
    "tianji03": ("field-v0.3.0", "tianji/", "field_round3/tianji/edition"),
    "jp03_daily": ("field-v0.3.0", "japan/", "field_round3/japan/daily"),
    "jp03_random": ("field-v0.3.0", "japan/", "field_round3/japan/random_draw"),
    "jp02": ("field-v0.2.0", "", "field_followups/japan/edition"),
}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def content_sha(value):
    return sha(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode())

def unique_object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "JSON 中有重复字段")
    return obj

def parse(raw):
    return json.loads(raw, object_pairs_hook=unique_object)

def verified_lines(path, digest):
    raw = path.read_bytes()
    require(sha(raw) == digest, "时代登记或分卷摘要不符，请使用同一次发行的文件")
    return [parse(line) for line in raw.splitlines() if line.strip()]

class EraCharts:
    def __init__(self, repo, era_root):
        self.pair_root = repo / PAIR_LOCATION
        self.era_root = era_root
        self.scope = parse((era_root / "scope_index.json").read_bytes())
        require(self.scope["schema"] == "era.delivery.v1", "不支持的时代分卷格式")
        self.pair_files = parse((self.pair_root / "PUBLIC_FILES.json").read_bytes())
        self.manifest = self.paired_json("manifest.json")
        self.forms = self.paired_json("paper_hashes.json")
        native_sources = self.paired_json("researcher/source_index.json")
        self.sources = {s["case_id"]:s for s in native_sources}
        require(len(self.sources) == len(native_sources) and set(self.sources) == set(self.manifest["cases"]) == set(self.forms),
                "原盘与冻卷案号不一致")
        evidence = verified_lines(era_root/"evidence/native/events.jsonl", self.scope["event_classification_sha256"])
        by_event = {}
        for event in evidence:
            key = (event["release"], event["event_group"])
            require(key not in by_event, "时代登记中有重复的原事件")
            by_event[key] = event
        self.events = {}
        for cid, source in self.sources.items():
            release, prefix, _ = EDITIONS[source["group"]]
            key = (release, prefix + source["event_key"])
            event = by_event.get(key)
            require(event is not None and cid in event["case_ids"] and event["era_class"] in ERAS,
                    "原事件没有唯一的时代记录")
            self.events[cid] = event

    def paired_file(self, relative):
        raw = (self.pair_root / relative).read_bytes()
        require(sha(raw) == self.pair_files[relative], "换盘发行文件与清单不一致")
        return raw

    def paired_json(self, relative):
        return parse(self.paired_file(relative))

    def rows(self, era):
        require(era in ERAS, "必须指定一个时代")
        desc = self.scope["eras"][era]
        base = self.era_root / "sets" / era
        packets = verified_lines(base/"manifest.jsonl", desc["manifest_sha256"])
        refs = verified_lines(base/"reference_index.jsonl", desc["reference_index_sha256"])
        require(desc["scope_id"] == era + "/" + desc["manifest_sha256"] and
                len(packets) == desc["packet_variants"] and len(refs) == desc["reference_only"],
                "时代卷记录数或 scope_id 不符")
        require(all(p["era_class"] == era for p in packets), "本卷中混入其他时代条目")
        by_case = {}
        for entry in packets:
            by_case.setdefault((entry["release"],entry["event_group"],entry["case_id"]), []).append(entry)
        listed = {(entry.get("release"),entry.get("event_group"),entry["case_id"]) for entry in refs}
        result = []
        for cid, e in sorted(self.events.items()):
            if e["era_class"] != era:
                continue
            native = self.sources[cid]
            paired = self.manifest["cases"][cid]
            group = native["group"]
            key = (e["release"],e["event_group"],cid)
            views = paired["method_views"]
            require(set(views) <= set(METHODS) and len(views)==len(set(views)) and group==paired["group"] and paired["event_key"]==native["event_key"],
                    "换盘方法或事件标识异常")
            permitted = []
            if era in ELIGIBLE:
                for name, orig in native["variants"].items():
                    root = EDITIONS[group][2]
                    if group in ("jp03_daily", "jp03_random"):
                        root += "/" + {"A":"paper_A","B":"paper_B","source":"edition"}[name]
                    path = root + "/" + orig["source_relative_path"]
                    matching = [p for p in by_case.get(key, []) if p["origin_path"] == path]
                    require(len(matching)<=1,"同一原卷出现多份冲突登记")
                    if not matching:
                        continue
                    p = matching[0]
                    require(p["origin_sha256"]==orig["native_unit_sha256"] and p["question_ids"]==paired["qids"],
                            "准入卷与原始单元或题号不符")
                    permitted.append(name)
            is_listed = bool(permitted) or key in listed
            require(is_listed, "时代证据与分卷准入登记未对应，请使用同版文件")
            result.append(dict(case_id=cid, era=era, event_group=e["event_group"], source_release=e["release"],
                               source_question_ids=paired["qids"], method_views=views, permitted_variants=permitted,
                               status="available" if permitted else "reference_only"))
        return result

    def counts(self, era):
        rows = self.rows(era)
        def distribution(selection):
            return {m:{"events":sum(m in r["method_views"] for r in selection),
                       "questions":sum(len(r["source_question_ids"]) for r in selection if m in r["method_views"])} for m in METHODS}
        allowed = [r for r in rows if r["permitted_variants"]]
        issues = distribution(allowed)
        return dict(era=era, source_events=len({r["event_group"] for r in rows}), source_questions=sum(len(r["source_question_ids"]) for r in rows),
                    admissible_events=len(allowed),admissible_questions=sum(len(r["source_question_ids"]) for r in allowed),
                    admissible_method_questions=sum(x["questions"] for x in issues.values()),by_method=issues,
                    catalog_only_sources=len(rows)-len(allowed),new_independent_questions=0,transferred_champion_scores=0)

    def issue(self, era, case, method, variant="main", section=None, question=None, value=None):
        require(era in ELIGIBLE, "未定年与参考资料卷只开放名录")
        rows = self.rows(era)
        row = next((r for r in rows if r["case_id"]==case),None)
        require(row is not None and row["status"]=="available", "本时代没有准入的该案")
        require(method in row["method_views"], "本案未收录这种盘")
        actual = ("A" if "A" in self.sources[case]["variants"] else "source") if variant=="main" else variant
        require(actual in row["permitted_variants"], "此选项顺序未获本时代分卷准入")
        if section is not None:
            require(question in row["source_question_ids"] and section in SECTIONS,"仅可查询当案已备盘面和原题号")
        self.paired_file("exam.py")
        self.paired_file("engine/yi_rules.py")
        def native(*args):
            cmd=[sys.executable,"-B","-E","-s","-X","utf8",str(self.pair_root/"exam.py"),*args]
            p=subprocess.run(cmd,capture_output=True)
            require(p.returncode==0,"此盘没有该查询项或查询值")
            return parse(p.stdout)
        doc = native("paper","--case",case,"--method",method,"--variant",actual)
        require(content_sha(doc)==self.forms[case][method][actual],"换盘题面与已冻结卷不符")
        if section is None:
            return doc
        # The original lookup engine returns precomputed aids only; they are invariant under option permutations.
        command = ["lookup","--case",case,"--method",method,"--question",question,"--section",section]
        if value is not None:
            command.extend(["--value",value])
        return native(*command)

class OnceEra(argparse.Action):
    def __call__(self,parser,namespace,values,option_string=None):
        if getattr(namespace,self.dest,None) is not None:
            raise argparse.ArgumentError(self,"每条命令必须且只能指定一个时代")
        setattr(namespace,self.dest,values)

def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument("--era",choices=ERAS,required=True,action=OnceEra)
    sub=p.add_subparsers(required=True,dest="action")
    sub.add_parser("counts")
    listing=sub.add_parser("list")
    listing.add_argument("--method",choices=METHODS)
    for cmd in ("paper","lookup"):
        op=sub.add_parser(cmd)
        op.add_argument("--case",required=True);op.add_argument("--method",choices=METHODS,required=True)
        op.add_argument("--variant",choices=VARIANTS,default="main")
        if cmd=="lookup":
            op.add_argument("--question",required=True);op.add_argument("--section",choices=SECTIONS,required=True);op.add_argument("--value")
    a=p.parse_args()
    here=Path(__file__).resolve().parent
    api=EraCharts(here.parent,here)
    if a.action=="counts":return api.counts(a.era)
    if a.action=="list":return [r for r in api.rows(a.era) if a.method is None or a.method in r["method_views"]]
    if a.action=="paper":return api.issue(a.era,a.case,a.method,a.variant)
    return api.issue(a.era,a.case,a.method,a.variant,a.section,a.question,a.value)

if __name__=="__main__":
    try:
        sys.stdout.reconfigure(encoding="utf8")
        print(json.dumps(main(),ensure_ascii=False,indent=2))
    except (OSError,ValueError,KeyError) as error:
        raise SystemExit(str(error))
