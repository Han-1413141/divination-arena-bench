"""Judge the reported calendar month with an isolated, exact-match outcome key."""
from __future__ import annotations
import argparse
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))
from field_round17.exam import trial,readback
from field_round36.plates36 import VIEWS, paper, require
from study_resources import outcome_groups

PLAN=HERE/"manifest.json"
SIZE=14
VERSION="field-v0.36.0-timing"
GUIDE=("请判断事件发生的公历年月。只提交一个 YYYY-MM 格式的年月，月份不足两位补零。"
       "按题中当地日历作答，不给区间、备选或理由。如决定不作答，只写“弃答”。")
MONTH=re.compile(r"[1-9][0-9]{3}-(?:0[1-9]|1[0-2])")

def load(path):
    return json.loads(path.read_bytes(), object_pairs_hook=readback.unique_object)


def one_user_request(document, provider):
    require(provider in trial.MODEL_IDS, "Unknown provider")
    model, effort = trial.MODEL_IDS[provider]
    payload = {k: v for k, v in document.items() if k != "case_id"}
    trial.blind(payload)
    text = GUIDE + "\n" + trial.canon(payload).decode("utf8")
    if provider == "astra":
        return dict(model=model, reasoning={"effort": effort}, stream=True, store=False,
                    input=[{"role": "user", "content": [{"type": "input_text", "text": text}]}])
    return dict(model=model, reasoning_effort=effort, stream=True, stream_options={"include_usage": True},
                messages=[{"role": "user", "content": text}])


class Panel:
    def __init__(self):
        rows = load(HERE / "cases.json")
        sources = load(HERE / "source_index.json")
        self.cases = {row["case_id"]: row for row in rows}
        require(len(rows) == len(self.cases) == SIZE and self.cases.keys() == sources.keys(),
                "Case identification differs")
        require(len({s["event_id"] for s in sources.values()}) == SIZE, "Repeated event")
        self.sources = sources
        for i,row in self.cases.items():
            require(set(row)=={"case_id","method","chart","question"} and row["method"]=="kp_prashna",
                    "Foreign record")
            record=sources[i]
            require(record["answer_format"]=="month" and record["site"]=="KP Ezine","Unexpected source")
            require(b"://" not in trial.canon(row),"Source leaked into paper")
            trial.blind(row)

    def freeze(self):
        rows=[]
        for i,row in self.cases.items():
            for view in VIEWS:
                form=paper(row,view)
                rows.append(dict(case_id=i,event_id=self.sources[i]["event_id"],view=view,
                                 method=row["method"],paper_sha256=trial.digest(form),
                                 provider_requests={p:trial.digest(one_user_request(form,p)) for p in trial.PROVIDERS}))
        files={name:trial.sha((HERE/name).read_bytes()) for name in
                    ("exam.py","cases.json","source_index.json","../plates36.py","../reconstruction.json")}
        return dict(edition=VERSION,files=files,rows=rows,providers=trial.MODEL_IDS,**load(HERE/"commitment.json"))

    def bound(self):
        plan = self.freeze()
        require(PLAN.read_bytes() == trial.canon(plan), "Request freeze changed")
        self.index = {(r["case_id"], r["view"]): r for r in plan["rows"]}
        return plan

    def issue(self, case, view):
        form = paper(self.cases[case], view)
        require(self.index[(case, view)]["paper_sha256"] == trial.digest(form), "Paper changed")
        return form

    def request(self, case, view, provider):
        raw = trial.canon(one_user_request(self.issue(case, view), provider))
        require(self.index[(case, view)]["provider_requests"][provider] == trial.sha(raw),
                "Request changed")
        return raw


def truth(path, panel):
    require(trial.sha(path.read_bytes())==load(PLAN)["opening_sha256"],"Wrong answer file")
    doc=load(path)
    require(doc["version"]==VERSION and doc["results"].keys()==panel.cases.keys(),"Wrong timing scope")
    require(all(MONTH.fullmatch(v) for v in doc["results"].values()),"Invalid outcome month")
    return doc["results"]


def normalized(text):
    if not isinstance(text,str) or not text.strip():
        return {"state":"no_answer"}
    content=text.strip()
    if content=="弃答":
        return {"state":"abstained"}
    if not MONTH.fullmatch(content):
        return {"state":"invalid_format"}
    return {"state":"selected","month":content}


def decode(panel, case, view, provider, request, response):
    require(request==panel.request(case,view,provider),"Request does not match the freeze")
    reply=readback.decode(response,provider)
    state=reply["transport_state"]
    score={"state":state}
    if state in ("complete","refused"):
        model=trial.MODEL_IDS[provider][0]
        actual=reply.get("response_model")
        if not isinstance(reply.get("response_id"),str) or not reply["response_id"].strip():
            score={"state":"missing_native_id"}
        elif not isinstance(actual,str) or not re.fullmatch(re.escape(model)+r"(?:-\d{4}-\d{2}-\d{2})?",actual):
            score={"state":"actual_model_differs"}
        elif state=="complete":
            score=normalized(reply["visible_text"])
    return dict(case_id=case,view=view,provider=provider,request_sha256=trial.sha(request),
                request_bytes=len(request),**reply,**score)


def archive_file(folder, filename):
    require(type(filename) is str and filename, "Archive filename missing")
    path = (folder / filename).resolve()
    require(path.is_relative_to(folder.resolve()) and path.is_file(), "File outside archive or absent")
    return path.read_bytes()


def recover(index, panel, provider, view):
    initial = load(index)
    require(initial["manifest_sha256"] == trial.sha(PLAN.read_bytes()), "Foreign receipt index")
    received = {}
    seen = set()
    for row in initial["rows"]:
        require((row["provider"], row["view"]) == (provider, view), "Mixed provider or view")
        case = row["case_id"]
        require(case not in received and case in panel.cases, "Repeated or unplanned case")
        item = decode(panel, case, view, provider,
                      archive_file(index.parent, row["request"]), archive_file(index.parent, row["receipt"]))
        native = item.get("response_id")
        if native:
            require(native not in seen, "Native response reused")
            seen.add(native)
        received[case] = item
    return received


def summary(panel,provider,view,receipts,opening=None):
    received=recover(receipts,panel,provider,view)
    states=Counter(v["state"] for v in received.values())
    final={"no_answer","abstained","selected","invalid_format","refused"}
    ready=len(received)==SIZE and not states.keys()-final
    result=dict(provider=provider,view=view,planned=SIZE,received=len(received),valid=states["selected"],
                valid_coverage=states["selected"]/SIZE,closed=ready,states=dict(states),accuracy=None)
    if ready and opening:
        gold=truth(opening,panel)
        hits={i:int(gold[i]==row.get("month")) for i,row in received.items()}
        result.update(correct=sum(hits.values()),accuracy=sum(hits.values())/SIZE)
        strata={}
        for field in ("layer","printed_first_house_from","selection"):
            for value in sorted({s[field] for s in panel.sources.values()}):
                subset=[hits[i] for i,s in panel.sources.items() if s[field]==value]
                strata[field+"/"+str(value)]=dict(n=len(subset),correct=sum(subset),accuracy=sum(subset)/len(subset))
        result["strata"]=strata
        result["author_equal_weight"]=outcome_groups.summarize_groups(
            hits,{i:s["cluster"] for i,s in panel.sources.items()},VERSION)
    return result


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cmd=cli.add_subparsers(dest="action",required=True)
    cmd.add_parser("verify")
    for name in ("paper","request","readback","summary","score"):
        a=cmd.add_parser(name)
        a.add_argument("--view",choices=VIEWS,default="native")
        if name!="summary":
            a.add_argument("--case",required=True)
        if name in ("request","summary","readback"):
            a.add_argument("--provider",choices=trial.PROVIDERS,required=True)
        if name=="request":
            a.add_argument("--out",type=Path,required=True)
        elif name=="readback":
            a.add_argument("--request",type=Path,required=True)
            a.add_argument("--receipt",type=Path,required=True)
        elif name=="summary":
            a.add_argument("--receipts",type=Path,required=True)
            a.add_argument("--opening",type=Path)
        elif name=="score":
            a.add_argument("--opening",type=Path,required=True)
            a.add_argument("--answer",required=True)
    args=cli.parse_args()
    panel=Panel()
    plan=panel.bound()
    if args.action=="verify":
        out=dict(cases=SIZE,forms=len(plan["rows"]),manifest_sha256=trial.sha(PLAN.read_bytes()))
    elif args.action=="request":
        raw=panel.request(args.case,args.view,args.provider)
        with args.out.open("xb") as f:
            f.write(raw)
        out=dict(bytes=len(raw),sha256=trial.sha(raw))
    elif args.action=="paper":
        out=panel.issue(args.case,args.view)
    elif args.action=="readback":
        out=decode(panel,args.case,args.view,args.provider,args.request.read_bytes(),args.receipt.read_bytes())
    elif args.action=="score":
        chosen=normalized(args.answer)
        out=dict(**chosen,correct=chosen.get("month")==truth(args.opening,panel)[args.case])
    else:
        out=summary(panel,args.provider,args.view,args.receipts,args.opening)
    print(json.dumps(out,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
