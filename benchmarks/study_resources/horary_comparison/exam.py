"""Reproducible Western 100 with degree-level aids and 84 matched Indian charts."""
import argparse
from collections import Counter
import json
from pathlib import Path
import random
import re
import secrets
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(ROOT))
from study_resources.native_western_100 import routes
from study_resources.horary_comparison import guide, grading
from field_round17.exam import trial, readback

SOURCE = "9532eca58296315603562fbbccf6a962005e246cf42f2048eb1ef6745dd1adbc"
PLAN = HERE / "manifest.json"
LAYOUT = HERE / "layout.json"
ARMS = ("standard","lilly","prashna")
ORDERS = ("baseline","reordered")
require = trial.require


def read(path):
    return json.loads(path.read_bytes(),object_pairs_hook=readback.unique_object)


def once(path, obj):
    if path.exists():
        require(path.read_bytes()==trial.canon(obj),"Refusing changed release")
        return
    with path.open("xb") as f:
        f.write(trial.canon(obj))


def rounded(item):
    if isinstance(item,dict):
        return {k:rounded(v) for k,v in item.items()}
    if isinstance(item,(tuple,list)):
        return [rounded(v) for v in item]
    return round(item,6) if type(item)==float else item


def wire(paper, provider):
    expected = ("用一个选项字母作答。" if "options" in paper else
                "按 response_format 的栏名填写对象。" if "response_format" in paper else "按题意给出简短答案。")
    text = '仅输出一个 JSON 对象 {"answer": ...}。' + expected + '无法判断可填“弃答”。\n'+trial.canon(paper).decode()
    model,effort=trial.MODEL_IDS[provider]
    if provider=="astra":
        payload=dict(model=model,reasoning={"effort":effort},stream=True,store=False,
                     input=[{"role":"user","content":[{"type":"input_text","text":text}]}])
    else:
        payload=dict(model=model,reasoning_effort=effort,stream=True,stream_options={"include_usage":True},
                     messages=[{"role":"user","content":text}])
    return trial.canon(payload)


def validate_match(native,indian):
    chart=indian["chart"]
    original=native["chart"]
    reference=native["reference"]["planets"]
    ayan=chart["basis"]["ayanamsa_deg_including_nutation"]
    def delta(first,second):
        return abs((first-second-ayan+180)%360-180)
    drift=max(delta(reference[name]["longitude_deg"],chart["grahas"][name]["longitude_deg"])
              for name in guide.PLANETS)
    asc=(original["angles"]["asc"]["longitude_deg"] if "angles" in original
         else original["四轴"]["上升"]["经度"])
    lag=delta(asc,chart["lagna"]["longitude_deg"])
    require(drift<0.01 and lag<0.01,"Time, coordinate or chart mismatch")
    return {"max_seven_deg":round(drift,5),"asc_deg":round(lag,5)}


class Panel:
    def __init__(self,judge=None):
        require(trial.sha(routes.PLAN.read_bytes())==SOURCE,"Original cohort changed")
        self.db=routes.horary.Catalogue(15)
        self.meta=read(routes.PLAN)["rows"]
        self.original={c:routes.issue(self.db,r,c,"baseline") for c,r in self.meta.items()}
        self.indian={c:rounded(p) for c,raw in self.original.items() if (p:=guide.indian(raw))}
        require(len(self.original)==len({r["event_id"] for r in self.meta.values()})==100 and
                len(self.indian)==84,"Wrong question cohort")
        if judge:
            self.allocate(judge)
        self.order=read(LAYOUT)
        require(set(self.order)=={c for c,v in self.original.items() if "options" in v}
                and set(self.order.values())<={0,1},"Invalid choice order")

    def allocate(self,judge):
        proof=judge/"horary_comparison"
        proof.mkdir(exist_ok=True)
        seed=proof/"allocation.json"
        if not seed.exists():
            once(seed,dict(random_seed=secrets.token_hex(32)))
        rng=random.Random(read(seed)["random_seed"])
        rules=grading.read_rules(judge,self.db)
        flips={}
        first=rng.randrange(2)
        for matched in (True,False):
            codes=sorted(c for c,p in self.original.items() if "options" in p and (c in self.indian)==matched)
            rng.shuffle(codes)
            for index,case in enumerate(codes):
                choices=list(self.original[case]["options"].values())
                truth=choices.index(rules[case]["content"])
                flips[case]=truth^((index+first)%2)
            first=1-first
        once(LAYOUT,flips)

    def entries(self):
        for c,p in self.original.items():
            for arm in ARMS:
                if arm=="prashna" and c not in self.indian:
                    continue
                for order in ORDERS if c in self.order else ORDERS[:1]:
                    yield c,arm,order

    def paper(self,case,arm,order):
        packet=dict(self.original[case])
        require(arm in ARMS and order in ORDERS,"Bad study condition")
        if case in self.order:
            flip=self.order[case] ^ int(order=="reordered")
            if flip:
                a,b=packet["options"]["A"],packet["options"]["B"]
                packet["options"]={"A":b,"B":a}
        else:
            require(order=="baseline","No choices to rotate")
        if arm=="lilly":
            packet["传统卜问查表"]=guide.western(packet)
        if arm=="prashna":
            require(case in self.indian,"No documented chart site and time")
            packet.pop("time_local",None)
            packet.update(method="jyotish_prashna",**self.indian[case])
        trial.blind(packet)
        require(b"://" not in trial.canon(packet),"URL in participant packet")
        return packet

    def freeze(self):
        rows=[]
        for c,arm,order in self.entries():
            p=self.paper(c,arm,order)
            meta=self.meta[c]
            row=dict(case_id=c,event_id=meta["event_id"],arm=arm,order=order,
                     evidence=meta["evidence"],groups=meta["analysis_groups"],
                     source_release=meta["source_release"],source_sha256=meta["source_sha256"],
                     paper_sha256=trial.digest(p),
                     requests={name:trial.sha(wire(p,name)) for name in trial.PROVIDERS})
            if arm=="prashna":
                row["match"]=validate_match(self.original[c],p)
            rows.append(row)
        require(len(rows)==523,"Unexpected number of forms")
        return dict(edition="horary-comparison-v1",parent_sha256=SOURCE,
                    layout_sha256=trial.sha(LAYOUT.read_bytes()),
                    providers={k:list(v) for k,v in trial.MODEL_IDS.items()},rows=rows)

    def verified(self):
        plan=self.freeze()
        require(trial.canon(plan)==PLAN.read_bytes(),"Frozen examination changed")
        return plan


def parse(raw,provider,paper):
    parsed=readback.decode(raw,provider)
    if parsed["transport_state"]!="complete":
        return dict(status="interrupted",receipt_id=parsed.get("response_id"))
    model=trial.MODEL_IDS[provider][0]
    actual=parsed.get("response_model")
    require(isinstance(actual,str) and re.fullmatch(re.escape(model)+r"(?:-\d{4}-\d\d-\d\d)?",actual),
            "Unregistered provider response")
    result=dict(status="invalid",receipt_id=parsed["response_id"])
    require(bool(result["receipt_id"]),"Missing native response ID")
    try:
        answer=readback.packet_object(parsed["visible_text"])
    except (ValueError,TypeError):
        return result
    if not isinstance(answer,dict) or set(answer)!={"answer"}:
        return result
    value=answer["answer"]
    if isinstance(value,str):
        value=value.strip()
        if value=="弃答":
            result.update(status="abstained")
            return result
    if "options" in paper:
        if not isinstance(value,str):
            return result
        value=paper["options"].get(value,value)
        if value not in paper["options"].values():
            return result
    elif "response_format" in paper:
        if (not isinstance(value,dict) or value.keys()!=paper["response_format"].keys() or
            not all(type(x) in (int,str) and str(x).strip() for x in value.values())):
            return result
    elif type(value) not in (int,str) or not str(value).strip():
        return result
    return dict(result,status="completed",value=value)


def receive(panel,plan,index_path):
    index=read(index_path)
    require(index["manifest_sha256"]==trial.sha(PLAN.read_bytes()),"Index not for this study")
    frozen={(r["case_id"],r["arm"],r["order"]):r for r in plan["rows"]}
    results={}
    seen=set()
    def body(name):
        file=(index_path.parent/name).resolve()
        require(file.is_relative_to(index_path.parent.resolve()),"Path outside archive")
        return file.read_bytes()
    for r in index["rows"]:
        provider=r["provider"]
        key=tuple(r[k] for k in ("case_id","arm","order"))
        unit=(provider,*key)
        require(key in frozen and provider in trial.PROVIDERS and unit not in results,"Invalid or repeated submission")
        require(trial.sha(body(r["request"]))==frozen[key]["requests"][provider],"Request changed")
        record=parse(body(r["receipt"]),provider,panel.paper(*key))
        if record.get("receipt_id"):
            identifier=(provider,record["receipt_id"])
            require(identifier not in seen,"Reused native ID")
            seen.add(identifier)
        results[unit]=record
    return results


def report(panel,records,judge=None,votes=None):
    rules=grading.read_rules(judge,panel.db) if judge else None
    counts,agreement=[],[]
    states={}
    for unit,obs in sorted(records.items()):
        state=obs["status"]
        if rules and state=="completed":
            key=trial.digest(dict(scope=list(unit),record=obs,manifest=trial.sha(PLAN.read_bytes())))
            state=grading.grade(rules,unit[1],obs["value"],(votes or {}).get(key))
        states[unit]=state
    for provider in trial.PROVIDERS:
        for arm in ARMS:
            scopes={"matched":panel.indian}
            if arm!="prashna":
                scopes["full"]=panel.original
            for scope,cases in scopes.items():
                for order in ORDERS:
                    units=[(provider,c,arm,order) for c in cases if order=="baseline" or c in panel.order]
                    tally=Counter(states.get(u,"missing") for u in units)
                    unresolved=sum(tally[k] for k in ("missing","pending_review","interrupted"))
                    counts.append(dict(provider=provider,scope=scope,arm=arm,order=order,planned=len(units),states=tally,
                        accuracy=tally["correct"]/len(units) if rules and not unresolved else None))
                pairable=[c for c in cases if c in panel.order]
                compared=[]
                for case in pairable:
                    pair=[records.get((provider,case,arm,o),{}) for o in ORDERS]
                    if all(r.get("status")=="completed" for r in pair):
                        compared.append(pair[0]["value"]==pair[1]["value"])
                agreement.append(dict(provider=provider,scope=scope,arm=arm,planned=len(pairable),
                                      both_selected=len(compared),same_content=sum(compared)))
    return dict(scores=counts,option_order_check=agreement)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    actions=parser.add_subparsers(dest="action",required=True)
    freeze=actions.add_parser("freeze")
    freeze.add_argument("--judge",type=Path,required=True)
    actions.add_parser("verify")
    for name in ("paper","lookup","request","score"):
        command=actions.add_parser(name)
        command.add_argument("--case",required=True)
        command.add_argument("--arm",choices=ARMS,required=True)
        command.add_argument("--order",choices=ORDERS,default="baseline")
        if name=="request":
            command.add_argument("--provider",choices=trial.PROVIDERS,required=True)
            command.add_argument("--out",type=Path,required=True)
        if name=="score":
            command.add_argument("--judge",type=Path,required=True)
            command.add_argument("--value",type=json.loads,required=True)
    summary=actions.add_parser("summary")
    summary.add_argument("--receipts",type=Path,required=True)
    summary.add_argument("--judge",type=Path)
    summary.add_argument("--decisions",type=Path)
    args=parser.parse_args()
    panel=Panel(args.judge if args.action=="freeze" else None)
    if args.action=="freeze":
        once(PLAN,panel.freeze())
    plan=panel.verified()
    if args.action in ("freeze","verify"):
        result=dict(forms=len(plan["rows"]),matched=len(panel.indian),manifest_sha256=trial.sha(PLAN.read_bytes()))
    elif args.action=="summary":
        records=receive(panel,plan,args.receipts)
        result=report(panel,records,args.judge,read(args.decisions) if args.decisions else None)
    else:
        packet=panel.paper(args.case,args.arm,args.order)
        if args.action=="lookup":
            result={k:v for k,v in packet.items() if k in ("chart","reference","传统卜问查表")}
        elif args.action=="score":
            value=args.value
            if "options" in packet:
                require(isinstance(value,str),"Expected one choice")
                value=packet["options"].get(value,value)
                require(value in packet["options"].values(),"Invalid choice")
            result=dict(status=grading.grade(grading.read_rules(args.judge,panel.db),args.case,value))
        elif args.action=="request":
            payload=wire(packet,args.provider)
            with args.out.open("xb") as out:
                out.write(payload)
            result=dict(bytes=len(payload),sha256=trial.sha(payload))
        else:
            result=packet
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
