"""离线出卷、单案查盘、私有内容评分。需要 Python 3.10 或更新版本，仅使用标准库。"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter
from datetime import date
from pathlib import Path

METHODS = ("liuyao", "qimen", "astrology", "petit_lenormand", "tarot", "yizhan_recorded", "runes", "oracle_cards",
           "daliuren_recorded", "western_horary", "is.raml", "vera_sibilla")
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*\Z")
PRIVATE_FIELDS = {"gold", "official_key", "official_answer", "correct_answer", "champion_answer",
                  "champion_hit", "answer_key", "required_route", "answer_field", "key_commitment_private",
                  "answers", "answer", "ground_truth", "expected", "actual_outcome","standard_answer"}


class BenchError(ValueError):
    pass


def check(ok, reason):
    if not ok:
        raise BenchError(reason)


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        check(key not in obj, "JSON 含重复键")
        obj[key] = value
    return obj


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
                      parse_constant=lambda value: reject("JSON 含非有限数值"))


def reject(message):
    raise BenchError(message)


def bytes_hash(raw):
    return hashlib.sha256(raw).hexdigest()


def digest(obj):
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":"), sort_keys=True, allow_nan=False).encode()
    return bytes_hash(raw)


def public_only(obj):
    if isinstance(obj, dict):
        check(not PRIVATE_FIELDS.intersection(obj), "公开材料含答案侧字段")
        for v in obj.values():
            public_only(v)
    elif isinstance(obj, list):
        for v in obj:
            public_only(v)


def questions(doc):
    return doc.get("form", doc).get("questions", [])


class Edition:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.manifest_path = self.root / "manifest.json"
        self.sha256 = bytes_hash(self.manifest_path.read_bytes())
        self.manifest = read(self.manifest_path)
        public_only(self.manifest)
        self.index = {}
        self.paths = set()
        for row in self.manifest["cases"]:
            case, method = row["id"], row["method"]
            check(isinstance(case, str) and ID.fullmatch(case) and method in METHODS, "无效案例编号或术数")
            path = (self.root / row["path"]).resolve()
            data = (self.root / "data" / method)
            check(data.resolve().is_relative_to(self.root) and path.is_relative_to(data.resolve()), "题包路径越界")
            check(path == (data / (case + ".json")).resolve(), "题包文件名与编号不符")
            check(case.casefold() not in {k.casefold() for k in self.index} and path not in self.paths, "重复编号或路径")
            check(isinstance(row.get("qids"), list) and row["qids"] and
                  all(isinstance(q, str) and q for q in row["qids"]) and len(set(row["qids"]))==len(row["qids"]),
                  "计分项编号无效")
            check(type(row["question_count"]) is int and row["question_count"] == len(row["qids"]), "案例计分项数不符")
            self.index[case] = row
            self.paths.add(path)

    def unit(self, case):
        check(case in self.index, "案例不在公开清单")
        row = self.index[case]
        path = (self.root / row["path"]).resolve()
        raw = path.read_bytes()
        check(bytes_hash(raw) == row["sha256"], "题包 SHA-256 不符")
        doc = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_object,
                         parse_constant=lambda v: reject("非有限数值"))
        public_only(doc)
        check(doc["case_id"] == case and doc["method"] == row["method"], "题包身份不符")
        check(isinstance(doc.get("chart"), (list,dict)) and len(doc["chart"])>0, "缺完整盘面")
        qs = questions(doc)
        check(isinstance(qs,list) and qs, "缺公开设问")
        printed = [q["id"] for q in qs]
        check(len(set(printed)) == len(printed) and all(isinstance(q, str) and q for q in printed), "题面小问编号无效")
        for q in qs:
            check(isinstance(q.get("prompt") or q.get("question") or q.get("stem"),str), "缺设问文字")
            if "options" in q:
                check(isinstance(q["options"],list) and len(q["options"])>=2 and
                      all(isinstance(s,str) and s.strip() for s in q["options"]) and
                      len({normalize(s) for s in q["options"]})==len(q["options"]), "公开选项无效")
        missing = set(row["qids"])-set(printed)
        if missing:
            check(missing == {"Q_BRANCH"} and {"Q5","Q6"}<=set(printed), "计分位未对应题面或已登记互斥分支")
        return doc

    def verify(self):
        stats={m:{"cases":0,"questions":0,"printed":0} for m in METHODS}
        for case,row in self.index.items():
            doc=self.unit(case)
            s=stats[row["method"]]; s["cases"]+=1; s["questions"]+=len(row["qids"]); s["printed"]+=len(questions(doc))
        def match_count(value, expected, label):
            check(type(value) is int and value==expected, label+"计数不符")
        totals={k:sum(s[k] for s in stats.values()) for k in ("cases","questions","printed")}
        for key,field in (("case_count","cases"),("question_count","questions"),("printed_question_count","printed")):
            if key in self.manifest:match_count(self.manifest[key],totals[field],key)
        for field in ("methods","groups","method_counts"):
            if field not in self.manifest:continue
            groups=self.manifest[field]
            check(isinstance(groups,dict) and not set(groups)-set(METHODS), "清单术数分组无效")
            check({m for m,s in stats.items() if s["cases"]}<=set(groups), "清单缺少已收录的术数组")
            for method,value in groups.items():
                if type(value) is int:
                    match_count(value,stats[method]["questions"],method)
                else:
                    check(isinstance(value,dict), "分组计数应为整数或对象")
                    for k,slot in (("cases","cases"),("case_count","cases"),("question_count","questions"),("questions","questions"),
                                   ("printed_question_count","printed")):
                        if k in value: match_count(value[k],stats[method][slot],method+"/"+k)
        return {"manifest_sha256":self.sha256,"counts":totals,"by_method":stats}

    def paper(self, case):
        doc=self.unit(case)
        # Do not include identifiers linking to evidence, other cases, score slots, or any private material.
        source=doc.get("form") or doc
        form={k:source[k] for k in ("context","instructions","questions","rationale") if k in source}
        if self.manifest.get("edition") in {"liuyao-ranked-first-question-1.0.0", "liuyao-ranked-recovered-1.0.0", "liuyao-ranked-23-1.0.0", "tianji-original-whole-1.0.0"}:
            form["source_chart_observations"] = source["source_chart_observations"]
        if self.manifest.get("edition") in {"russian-v16-physical-targets", "russian-v16-missing-object-image", "russian-v15-image-identification"}:
            form["input_condition"] = source["input_condition"]
        return {"case_id":case,"method":doc["method"],"form":form,"chart":doc["chart"]}


def lookup(doc,section,value=None):
    official=doc.get("lookup",{})
    if section in official:
        table=official[section]
        k="" if value is None else str(value)
        check(k in table, "固定查盘表没有该值")
        return table[k]
    chart=doc["chart"]
    if isinstance(chart,list) and len(chart)==1 and isinstance(chart[0],dict) and "chart" in chart[0]:
        chart=chart[0]["chart"]
    if section=="all" and value is None:return chart
    check(isinstance(chart,dict), "此盘仅支持 all 查询")
    if section == "question_draw" and "by_question" in chart:
        check(value in chart["by_question"], "本题没有该问的原牌")
        return chart["by_question"][value]
    if doc["method"] == "daliuren_recorded":
        from method_support.event_family import RECORDED_LIUREN, explain_unit
        if section == "index" or section in RECORDED_LIUREN:
            return explain_unit(doc, doc["method"], doc["case_id"], section, value)["facts"]
    if doc["method"] == "western_horary":
        from method_support.native_horary import TOPICS, lookup as horary_lookup
        if section == "index" or section in TOPICS:
            return horary_lookup(doc, section, value)
    if section=="card" and doc["method"] in ("petit_lenormand","tarot"):
        cards=chart.get("cards",[])
        check(isinstance(cards,list) and bool(cards),"本盘未提供单一线性牌列，请按原题分组读取")
        check(str(value).isascii() and str(value).isdigit(),"牌位须为从 1 开始的序号")
        position=int(value)
        check(1<=position<=len(cards),"此牌位超出本案牌列")
        return cards[position-1]
    if section=="line" and doc["method"]=="liuyao":
        check(str(value) in list("123456") and len(chart.get("lines",[]))==6,"爻位须为1至6")
        n=int(value)
        return {"line":chart["lines"][n-1],"hidden_at_position":[v for v in chart.get("hidden",[]) if v.get("position")==n]}
    if section=="hexagrams" and doc["method"]=="liuyao" and value is None:
        return {k:chart[k] for k in ("base","changed","moving_positions")}
    if section=="calendar" and doc["method"]=="qimen" and value is None and "calendar" not in chart:
        result={k:chart[k] for k in ("clock","longitude_east","source_true_solar_local","ganzhi","solar_term","yuan","dun","ju",
                    "xun_head","concealed_jia_stem","hour_void","horse","subject_year_ganzhi") if k in chart}
        if result:return result
    if section=="palace" and doc["method"]=="qimen":
        names="坎坤震巽中乾兑艮离"
        query=str(value).removesuffix("宫")
        index=int(query) if query in list("123456789") else names.index(query)+1 if query in list(names) else 0
        check(index>0, "宫位须为1至9或宫名")
        pool=chart.get("palaces",[])
        check(isinstance(pool,list),"未提供九宫")
        for pos,palace in enumerate(pool,1):
            if str(palace.get("palace",pos)).removesuffix("宫") in {str(index),names[index-1]}:return palace
        reject("该宫不在本题")
    check(value is None and section in chart, "本题没有该分区或不接受附加值")
    return chart[section]


def normalize(value):
    """Preserve signs, decimal points, internal spaces and negation in factual answers."""
    return " ".join(unicodedata.normalize("NFKC",value).casefold().strip().split())


def content(value, q):
    if not isinstance(value,str):return None
    label=unicodedata.normalize("NFKC",value).strip().upper()
    opts=q.get("options",[])
    if opts and re.fullmatch("[A-Z]",label):
        idx=ord(label)-65
        if idx>=len(opts):return None
        return normalize(opts[idx])
    return normalize(value)


def aliases(rule):
    variants=[rule["expected"],*rule.get("aliases",[])]
    check(all(isinstance(v,str) and v.strip() for v in variants),"私有判分规则缺有效标准内容")
    return {normalize(v) for v in variants}


def natural_number(value):
    if value.isascii() and value.isdecimal():return int(value)
    word=value.replace("两","二").replace("〇","零");chars="零一二三四五六七八九"
    if word and all(c in chars for c in word):return int("".join(str(chars.index(c)) for c in word))
    if re.fullmatch(r"[一二三四五六七八九]?十[一二三四五六七八九]?",word):
        a,b=word.split("十");return (chars.index(a) if a else 1)*10+(chars.index(b) if b else 0)
    return None


def month_day(value,year):
    if not isinstance(value,str):return None
    num=r"([0-9零一二两三四五六七八九十〇]+)"
    match=re.fullmatch(r"(?:"+num+r"[年/.-])?"+num+r"[月/.-]"+num+r"[日号]?",normalize(value).replace(" ","").rstrip("。"))
    if not match:return None
    y,m,d=match.groups()
    try:
        if y is not None and natural_number(y)!=year:return None
        return date(year,natural_number(m),natural_number(d))
    except (TypeError,ValueError,OverflowError):return None


def short_hit(value,rule,q):
    kind=rule.get("kind","exact")
    if value is None or value=="":return False
    if kind=="recorded_time_prediction":
        if not isinstance(value,str):
            return False
        from scoring_time import single_prediction
        return single_prediction(normalize(value), rule, aliases(rule))
    if kind=="calendar_day":
        year=rule["year"]; check(type(year) is int and month_day(rule["expected"],year) is not None,"私有应期规则无效")
        return month_day(value,year)==month_day(rule["expected"],year)
    if kind=="integer":
        if type(value) is int:value=str(value)
        if not isinstance(value,str):return False
        text=normalize(value)
        for unit in sorted(rule.get("units",[]),key=len,reverse=True):
            if unit and text.endswith(unit):
                text=text[:-len(unit)].strip();break
        check(type(rule["expected"]) is int,"私有整数规则无效")
        return natural_number(text)==rule["expected"]
    if kind=="all":
        # Each component is separately named. An unstructured paragraph goes to both independent raters.
        parts=rule["parts"]
        check(isinstance(parts,dict) and parts,"复合项未登记组成部分")
        if not isinstance(value,dict):return None
        if set(value)!=set(parts):return False
        hits=[short_hit(value[k],v,{}) for k,v in parts.items()]
        return False if False in hits else None if None in hits else True
    check(kind in ("exact","choice","open","private"),"未知私有判分类型")
    if not isinstance(value,str):return False
    if kind=="private":return None
    got=content(value,q)
    if got in aliases(rule):return True
    if kind=="open":
        return False if got in {normalize(s) for s in rule.get("rejected",[])} else None
    return False


def grade_slot(rule,answers,printed):
    field=rule.get("field")
    check(field in printed,"私有计分规则指向未出示的问题")
    for selector,expected in rule.get("when",{}).items():
        check(selector in printed and isinstance(expected,str),"无效分支选择条件")
        if content(answers.get(selector),printed[selector])!=normalize(expected):return False
    siblings=rule.get("exclusive_fields",[])
    check(isinstance(siblings,list) and set(siblings)<=set(printed),"无效互斥分支")
    if any(answers.get(k) not in (None,"") for k in siblings if k!=field):return False
    return short_hit(answers.get(field),rule,printed[field])


def adjudicate(document, edition, case, slot, answer, rule):
    votes=document.get("cases",{}).get(case,{}).get(slot)
    if not votes:return None
    check(isinstance(votes,dict) and votes.get("answer_sha256")==digest(answer) and
          votes.get("rule_sha256")==digest(rule), "盲审记录不属于本答卷及判分规则")
    votes=votes.get("reviews")
    check(isinstance(votes,list) and len(votes)==2, "需要两份独立盲审记录")
    ids=[]
    receipts=[]
    for vote in votes:
        check(isinstance(vote,dict) and isinstance(vote.get("reviewer"),str) and vote["reviewer"].strip()
              and re.fullmatch(r"[0-9a-f]{64}",str(vote.get("receipt_sha256",""))) and
              type(vote.get("hit")) is bool and vote.get("blinded") is True, "盲审记录不完整")
        ids.append(vote["reviewer"]);receipts.append(vote["receipt_sha256"])
    check(len(set(ids))==len(set(receipts))==2,"盲审人员和原件须各自独立")
    return votes[0]["hit"] if votes[0]["hit"]==votes[1]["hit"] else None


def score(edition, submissions, key, decisions, method=None, include_champion=False, scored_methods=METHODS):
    check(submissions["manifest_sha256"]==key["manifest_sha256"]==edition.sha256,"答卷或私有评分册未绑定本版清单")
    check(decisions is None or decisions["manifest_sha256"]==edition.sha256, "裁决文件未绑定本版清单")
    roster=set(edition.index)
    check(not (set(submissions["cases"])-roster), "答卷含未登记的案例")
    keys=key["cases"]
    chosen=[m for m in scored_methods if not method or m==method]
    reports={}
    for m in chosen:
        states=Counter();details=[]; cases=0; champion_known=0;champion_hits=0;source_conditions=Counter()
        response_classes = Counter()
        for case,row in edition.index.items():
            if row["method"]!=m:continue
            cases+=1
            doc=edition.unit(case)
            printed={q["id"]:q for q in questions(doc)}
            active_rules=keys.get(case)
            check(isinstance(active_rules,dict) and set(active_rules)==set(row["qids"]), "隔离答案缺项或多项")
            record=submissions["cases"].get(case)
            rec_status=record.get("status","completed") if isinstance(record,dict) else "missing"
            check(rec_status in {"completed","missing","unsubmitted","abstained","invalid","interrupted","refused","unknown"},
                  "未识别的答卷状态")
            answer=record.get("answers",{}) if isinstance(record,dict) else {}
            if not isinstance(answer,dict) or set(answer)-set(printed)-{"依据"}:
                rec_status="invalid"
            resolved={}
            for slot in row["qids"]:
                rule=dict(active_rules[slot]);rule.setdefault("field",slot)
                if include_champion:
                    human=rule.get("champion_hit")
                    check(human is None or type(human) is bool,"历史冠军同题判定应为布尔值或空")
                    champion_known+=human is not None
                    champion_hits+=human is True
                    if human is not None:
                        relation = rule.get("historical_input_relation", "not_specified")
                        if edition.manifest.get("edition") == "liuyao-ranked-first-question-1.0.0":
                            relation = "winner_answered_original_compound_question"
                            response_classes[rule["champion_response_class"]] += 1
                        source_conditions[relation] += 1
                status=rec_status
                if status=="completed":
                    hit=grade_slot(rule,answer,printed)
                    if hit is None and decisions:
                        hit=adjudicate(decisions,edition,case,slot,answer,rule)
                    for prior in rule.get("requires_correct_slots",[]):
                        check(prior in resolved,"前置计分项未登记或顺序不正确")
                        if resolved[prior] is False:hit=False
                        elif resolved[prior] is None and hit is not False:hit=None
                    resolved[slot]=hit
                    status="pending_review" if hit is None else "correct" if hit else "incorrect"
                    if hit is False and answer.get(rule["field"]) in (None,"") and not rule.get("when"):
                        status="abstained"
                states[status]+=1
                details.append({"case":case,"slot":slot,"state":status})
        if not cases:continue
        n=sum(states.values()); pending=states["pending_review"]; unfinished=sum(states[s] for s in ("missing","unknown","unsubmitted"))
        reports[m]={"cases":cases,"opportunities":n,"correct":states["correct"],"states":dict(states),"pending_review":pending,
                    "unfinished":unfinished,"accuracy":None if pending or unfinished else states["correct"]/n,
                    "confirmed_correct_over_all":states["correct"]/n,"items":details}
        if include_champion:
            reports[m]["champion_reference"]={"correct":champion_hits,"covered":champion_known,"opportunities":n,
                    "coverage":champion_known/n,"accuracy_on_all_matched_source_facts":champion_hits/n if champion_known==n else None,
                    "reference":"historical_original_competition_answers","input_relation_by_slot":dict(source_conditions),
                    "accuracy_on_covered":champion_hits/champion_known if champion_known else None}
            if response_classes:
                reports[m]["champion_reference"]["original_response_class_counts"] = dict(response_classes)
                reports[m]["champion_reference"]["unambiguous_opportunities"] = response_classes["明确"]
                reports[m]["champion_reference"]["unambiguous_coverage"] = response_classes["明确"] / n
    return {"manifest_sha256":edition.sha256,"by_method":reports}


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root",type=Path,default=Path(__file__).resolve().parent,help="含 manifest.json 的公开题库目录")
    sub=ap.add_subparsers(dest="command",required=True)
    sub.add_parser("verify",help="核验题包、题号及独立机会数")
    listing=sub.add_parser("list",help="列出匿名案号");listing.add_argument("--method",choices=METHODS)
    paper=sub.add_parser("paper",help="导出单案公开题面与完整盘");paper.add_argument("--case",required=True)
    tool=sub.add_parser("lookup",help="读取当前案例的预排盘");tool.add_argument("--case",required=True);tool.add_argument("--section",required=True);tool.add_argument("--value")
    grading=sub.add_parser("score",help="持有人使用外置答案判分");grading.add_argument("--key",type=Path,required=True)
    grading.add_argument("--answers",type=Path,required=True);grading.add_argument("--decisions",type=Path)
    grading.add_argument("--method",choices=METHODS)
    grading.add_argument("--include-champion",action="store_true",help="分组列出私有评分册已核冠军同题判定及覆盖率")
    sub.add_parser("formats",help="查阅题包和外置答案格式")
    a=ap.parse_args(argv)
    if a.command=="formats":
        print((Path(__file__).resolve().parent/"tests"/"CLI使用说明.md").read_text(encoding="utf-8"));return
    edition=Edition(a.root)
    if a.command=="verify":result=edition.verify()
    elif a.command=="list":result=[{"case_id":cid,"method":r["method"]} for cid,r in edition.index.items() if not a.method or r["method"]==a.method]
    elif a.command=="paper":result=edition.paper(a.case)
    elif a.command=="lookup":result=lookup(edition.unit(a.case),a.section,a.value)
    else:result=score(edition,read(a.answers),read(a.key),read(a.decisions) if a.decisions else None,a.method,a.include_champion)
    print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))


if __name__=="__main__":
    try:main()
    except (BenchError,KeyError,IndexError,OSError,ValueError,TypeError) as exc:
        print("无法完成操作："+str(exc),file=sys.stderr);sys.exit(2)
