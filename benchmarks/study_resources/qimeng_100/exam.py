"""Reissue the 100 league cases with and without the Qimeng passage guide."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from study_resources.qimeng_100.selection import select
from study_resources.tianji_strict_100 import exam as old
from field_round17.exam import readback, trial
import bench

PLAN = HERE / "manifest.json"
PRIOR_SHA = "01dab4b90f531b546c4254dd4a7c091f4925c9bb4ca59c490eae7ecb6cc3b305"
ARMS = ("standard","guided")
require, read = trial.require, bench.read


def wire(packet, provider):
    suffix = ('请只输出一个 JSON 对象 {"answer": ...}。单项给出一个明确结论。'
              '若有 answer_fields，answer 为按所列栏名作答的对象。无法判断可填“弃答”。')
    text = suffix + "\n" + trial.canon(packet).decode()
    model,effort = trial.MODEL_IDS[provider]
    if provider=="astra":
        body = dict(model=model,reasoning={"effort":effort},stream=True,store=False,
                    input=[{"role":"user","content":[{"type":"input_text","text":text}]}])
    else:
        body = dict(model=model,reasoning_effort=effort,stream=True,stream_options={"include_usage":True},
                    messages=[{"role":"user","content":text}])
    return trial.canon(body)


class Panel:
    def __init__(self):
        require(trial.sha(old.PLAN.read_bytes())==PRIOR_SHA,"Changed original cohort")
        self.league=old.League()
        self.rows=read(old.PLAN)["rows"][:100]
        require([r["case_id"] for r in self.rows]==self.league.roster[:100],"Different sample")
        self.cache={}

    def forms(self,case):
        if case not in self.cache:
            require(case in self.league.roster[:100],"Outside fixed hundred")
            original=self.league.paper(case,"yizhan")
            addition=select(original["chart"]["input"])
            enhanced=dict(original,变占取辞=addition)
            trial.blind(enhanced)
            self.cache[case]=dict(standard=original,guided=enhanced)
        return self.cache[case]

    def freeze(self):
        rows=[]
        for row in self.rows:
            case=row["case_id"]
            forms=self.forms(case)
            require(old.digest(forms["standard"])==row["paper_sha256"]["yizhan"],"Different original")
            fingerprints={arm:dict(sha256=old.digest(packet),requests={
                p:trial.sha(wire(packet,p)) for p in trial.PROVIDERS}) for arm,packet in forms.items()}
            rows.append(dict(case_id=case, event_id=row["event_id"],question_id=row["question_id"],
                             kind=row["kind"],moving_count=len(forms["standard"]["chart"]["moving_positions"]),
                             forms=fingerprints))
        return dict(cohort="qimeng-100-v1",parent_sha256=PRIOR_SHA,rows=rows,
                    providers={k:list(v) for k,v in trial.MODEL_IDS.items()})

    def verified(self):
        doc=self.freeze()
        require(PLAN.read_bytes()==trial.canon(doc),"Mismatch with released papers or requests")
        return doc


def parse_result(raw,provider,question):
    reply=readback.decode(raw,provider)
    if reply["transport_state"]!="complete":
        return dict(status="interrupted")
    actual=reply.get("response_model")
    model=trial.MODEL_IDS[provider][0]
    require(isinstance(actual,str) and re.fullmatch(re.escape(model)+r"(?:-\d{4}-\d\d-\d\d)?",actual),
            "Wrong response model")
    native_id=reply["response_id"]
    require(isinstance(native_id,str) and native_id,"Missing provider ID")
    result=dict(response_id=native_id,actual_model=actual,status="invalid")
    try:
        answer=readback.packet_object(reply["visible_text"])
    except (ValueError,TypeError):
        return result
    if not isinstance(answer,dict) or set(answer)!={"answer"}:
        return result
    value=answer["answer"]
    if isinstance(value,str) and value.strip()=="弃答":
        result.update(status="abstained")
        return result
    if question.get("answer_fields"):
        if not isinstance(value,dict) or set(value)!=set(question["answer_fields"]):
            return result
        cells=value.values()
    else:
        cells=[value]
    if not all(type(x) in (str,int) and str(x).strip() for x in cells):
        return result
    result.update(status="completed",answers={question["id"]:value})
    return result


def receive(panel,plan,path):
    index=read(path)
    require(index["manifest_sha256"]==trial.sha(PLAN.read_bytes()),"Wrong receipt scope")
    registry={r["case_id"]:r for r in plan["rows"]}
    seen=set()
    out={}

    def asset(name):
        file=(path.parent/name).resolve()
        require(file.is_relative_to(path.parent.resolve()),"Archive traversal")
        return file.read_bytes()

    for entry in index["rows"]:
        provider,arm,case=(entry[k] for k in ("provider","arm","case_id"))
        require(provider in trial.PROVIDERS and arm in ARMS and case in registry,"Unexpected unit")
        request=asset(entry["request"])
        frozen=registry[case]["forms"][arm]
        require(trial.sha(request)==frozen["requests"][provider],"Altered original request")
        results=out.setdefault((provider,arm),{})
        require(case not in results,"Duplicate submission for the same unit")
        question,=panel.forms(case)[arm]["form"]["questions"]
        result=parse_result(asset(entry["receipt"]),provider,question)
        if "response_id" in result:
            unique=(provider,result["response_id"])
            require(unique not in seen,"Duplicate native ID")
            seen.add(unique)
        results[case]=dict(result,paper_sha256=frozen["sha256"])
    return out


def report(panel,plan,records,judge=None,votes=None):
    rules=old.open_books(panel.league,judge)[1] if judge else None
    reports=[]
    for (provider,arm),cases in sorted(records.items()):
        states=Counter()
        binding=old.digest(dict(provider=provider,arm=arm,cases=cases,manifest_sha256=trial.sha(PLAN.read_bytes())))
        decision=votes.get(binding) if votes else None
        if decision is not None:
            require(decision.get("submission_sha256")==binding,"Blind review is for a different run")
        for row in plan["rows"]:
            case=row["case_id"]
            result=cases.get(case,{"status":"missing"})
            status=result["status"]
            if rules and status=="completed":
                qid=row["question_id"]
                answer=result["answers"]
                question,=panel.forms(case)[arm]["form"]["questions"]
                hit=bench.grade_slot(rules[case],answer,{qid:question})
                if hit is None and decision:
                    hit=bench.adjudicate(decision,None,case,qid,answer,rules[case])
                status="correct" if hit is True else "incorrect" if hit is False else "pending_review"
            states[status]+=1
        unknown=sum(states[x] for x in ("missing","pending_review","interrupted"))
        reports.append(dict(provider=provider,arm=arm,submission_sha256=binding,total=100,states=states,
                            accuracy=states["correct"]/100 if rules and not unknown else None))
    return reports


if __name__=="__main__":
    cmd=argparse.ArgumentParser(description=__doc__)
    actions=cmd.add_subparsers(dest="action",required=True)
    actions.add_parser("freeze")
    actions.add_parser("list")
    lookup=actions.add_parser("lookup")
    lookup.add_argument("--base",required=True)
    lookup.add_argument("--changed")
    lookup.add_argument("--moving",type=int,nargs="*")
    for key in ("paper","request"):
        sub=actions.add_parser(key)
        sub.add_argument("--arm",choices=ARMS,required=True)
        sub.add_argument("--case",required=True)
        if key=="request":
            sub.add_argument("--provider",choices=trial.PROVIDERS,required=True)
            sub.add_argument("--out",type=Path,required=True)
    sub=actions.add_parser("summary")
    sub.add_argument("--receipts",type=Path,required=True)
    sub.add_argument("--judge",type=Path)
    sub.add_argument("--decisions",type=Path)
    args=cmd.parse_args()
    if args.action=="lookup":
        result=select(dict(base_hex=args.base,changed_hex=args.changed,moving_lines=args.moving))
    else:
        panel=Panel()
        if args.action=="freeze":
            with PLAN.open("xb") as handle:
                handle.write(trial.canon(panel.freeze()))
            result=trial.sha(PLAN.read_bytes())
        elif args.action=="list":
            result=[r["case_id"] for r in panel.verified()["rows"]]
        elif args.action=="summary":
            plan=panel.verified()
            responses=receive(panel,plan,args.receipts)
            result=report(panel,plan,responses,args.judge,read(args.decisions) if args.decisions else None)
        else:
            plan=panel.verified()
            result=panel.forms(args.case)[args.arm]
            if args.action=="request":
                data=wire(result,args.provider)
                with args.out.open("xb") as handle:
                    handle.write(data)
                result={"bytes":len(data),"sha256":trial.sha(data)}
    print(json.dumps(result,ensure_ascii=False,indent=2))
