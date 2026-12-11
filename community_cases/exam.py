"""日常实占的离线出题、同案查盘与内容判分。Python 3.10+，无第三方依赖。"""
import argparse
import hashlib
import json
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from charts import make, methods

ROOT = Path(__file__).resolve().parent
def load(path):
    def pairs(seq):
        obj = dict(seq)
        if len(obj) != len(seq):
            raise ValueError("JSON 有重复字段")
        return obj
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=pairs)

def digest(obj):
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",",":"), allow_nan=False).encode()).hexdigest()

def require(ok, message):
    if not ok:
        raise ValueError(message)

def unit(case, rows):
    require(case in rows, "没有这个案号")
    path = ROOT / "raw" / "cases" / (case + ".json")
    require(hashlib.sha256(path.read_bytes()).hexdigest() == rows[case]["sha256"], "原始记录摘要不符")
    return load(path)

def paper(case, method, variant, rows):
    record = unit(case, rows)
    require(method in rows[case]["methods"], "这道题没有该方法的实录输入")
    question = dict(record["question"])
    if variant == "rotate":
        opts = question.get("options", [])
        require(len(opts) >= 2, "这道开放题没有选项可换序")
        question["options"] = opts[1:] + opts[:1]
    views = [{"side":d["side"], "facts":make(d, method)} for d in record["draws"]]
    return {"case":case,"method":method,"context":record["context"],"question":question,
            "casting_inputs":record["draws"],"charts":views,
            "instructions":"按选项内容或题目要求的单位作简短回答。"}

def normalized(value):
    return " ".join(unicodedata.normalize("NFKC",value).casefold().strip().split())

def grade(roster, rows, method, variant, key_path, submitted_path, decisions_path=None):
    key = load(key_path)
    submitted = load(submitted_path)
    require(key["salted_commitment"] == roster["key_commitment"] == digest([key["nonce"],key["answers"]]), "评分册承诺不符")
    require(submitted["edition_sha256"] == digest(roster) and submitted["method"] == method and submitted["variant"] == variant, "答卷版本或条件不符")
    require(isinstance(submitted["cases"],dict), "答卷缺少案例表")
    decisions=load(decisions_path) if decisions_path else {}
    if decisions:
        require(decisions["submission_sha256"]==digest(submitted),"复核记录不属于此份原答")
    cases = [cid for cid,r in rows.items() if method in r["methods"] and (variant=="main" or r["has_options"])]
    require(set(submitted["cases"]) <= set(cases) and set(key["answers"]) == set(rows), "案号与清单不符")
    results = {}
    for cid in cases:
        doc = paper(cid, method, variant, rows)
        reply = submitted["cases"].get(cid)
        if reply is None:
            results[cid] = "missing"
            continue
        require(reply["paper_sha256"] == digest(doc), "提交的题面摘要不符")
        state = reply["status"]
        require(state in {"completed","abstained","invalid","refused","unknown","unsubmitted","interrupted"}, "未知状态名")
        if state != "completed":
            results[cid] = state
            continue
        value = reply.get("answer")
        if not isinstance(value,str) or not value.strip():
            results[cid] = "invalid"
            continue
        options = doc["question"].get("options",[])
        value = normalized(value)
        if options and len(value)==1 and "a" <= value <= "z":
            pos = ord(value)-ord("a")
            if pos>=len(options):
                results[cid] = "invalid"
                continue
            value=normalized(options[pos])
        if value in {normalized(s) for s in key["answers"][cid]}:
            results[cid]="correct"
        elif options or (cid in {"X707CD21CFB","X7EFAFF545C","XCDB614C743"} and value.isdecimal()):
            results[cid]="incorrect"
        else:
            results[cid]="needs_blind_review"
            ruling=decisions.get("cases",{}).get(cid)
            if ruling:
                require(ruling["answer_sha256"]==digest(reply["answer"]) and ruling["paper_sha256"]==digest(doc),"复核未绑定原答及卷面")
                ballots=ruling["ratings"]
                require(len(ballots)==2 and all(type(b.get("correct")) is bool and isinstance(b.get("reader"),str) and b["reader"].strip() for b in ballots)
                        and ballots[0]["reader"]!=ballots[1]["reader"],"复核须有两份具名独立判定")
                if ballots[0]["correct"]==ballots[1]["correct"]:
                    results[cid]="correct" if ballots[0]["correct"] else "incorrect"
    counts = Counter(results.values())
    incomplete = sum(counts[s] for s in ("missing","unsubmitted","unknown","interrupted","needs_blind_review"))
    return {"method":method,"variant":variant,"enrolled":len(cases),"states":dict(counts),
            "accuracy":counts["correct"]/len(cases) if cases and not incomplete else None,"cases":results}

def run():
    ap = argparse.ArgumentParser(description=__doc__)
    sp = ap.add_subparsers(dest="cmd",required=True)
    sp.add_parser("verify")
    sp.add_parser("list")
    for command in ("paper","lookup","score"):
        sub=sp.add_parser(command)
        sub.add_argument("--method",required=True)
        sub.add_argument("--variant", choices=("main","rotate"),default="main")
        if command=="score":
            sub.add_argument("--key",type=Path,required=True)
            sub.add_argument("--answers",type=Path,required=True)
            sub.add_argument("--decisions",type=Path,help="可选，绑定原答和题面的人工或受托盲审记录")
        else:
            sub.add_argument("--case",required=True)
        if command=="lookup":
            sub.add_argument("--draw",type=int,default=1,help="本案第几张盘，从1开始")
            sub.add_argument("--path",default="[]",help='JSON 路径，如 ["lines",0]，数组从0开始')
    args=ap.parse_args()
    roster=load(ROOT/"manifest.json")
    rows=roster["cases"]
    if args.cmd=="list":
        return {"edition_sha256":digest(roster),"cases":rows}
    if args.cmd=="score":
        require(any(args.method in row["methods"] for row in rows.values()),"没有登记该方法")
        return grade(roster,rows,args.method,args.variant,args.key,args.answers,args.decisions)
    if args.cmd=="verify":
        counts=Counter()
        expected={cid+".json" for cid in rows}
        require(expected=={p.name for p in (ROOT/"raw/cases").glob("*.json")},"目录含遗漏或未登记案例")
        for cid,row in rows.items():
            rec=unit(cid,rows)
            require(rec["case"]==cid and rec["native"] in row["methods"] and row["methods"]==methods(rec["draws"],rec["native"]), "术数原始输入或案号有误")
            for method in row["methods"]:
                p=paper(cid,method,"main",rows)
                require(digest(p)==row["paper_sha256"][method],"已冻结的题面发生变化")
                if row["has_options"]:
                    rot=paper(cid,method,"rotate",rows)
                    require(rot["question"]["options"]!=p["question"]["options"] and sorted(rot["question"]["options"])==sorted(p["question"]["options"]),"换序并未保持相同内容")
                counts[method]+=1
        return {"verified":True,"events":len(rows),"by_method":counts,"edition_sha256":digest(roster)}
    p=paper(args.case,args.method,args.variant,rows)
    if args.cmd=="paper":
        return {"paper_sha256":digest(p),"paper":p}
    require(1<=args.draw<=len(p["charts"]),"盘号越界")
    obj=p["charts"][args.draw-1]["facts"]
    path=json.loads(args.path)
    require(isinstance(path,list) and len(path)<=8,"路径须为 JSON 数组，最多8层")
    for step in path:
        if isinstance(obj,dict) and isinstance(step,str) and step in obj:
            obj=obj[step]
        elif isinstance(obj,list) and type(step) is int and 0<=step<len(obj):
            obj=obj[step]
        else:
            raise ValueError("本盘没有该字段或下标")
    return obj

if __name__=="__main__":
    try:
        print(json.dumps(run(),ensure_ascii=False,indent=2))
    except (ValueError, KeyError, TypeError, OSError) as err:
        sys.exit(str(err))

