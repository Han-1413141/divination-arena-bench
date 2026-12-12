"""Exhaustive rule checks plus in-memory native receipt fixtures."""
import argparse
from collections import Counter
from itertools import combinations
from pathlib import Path
import json
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from exam import PLAN, ARMS, Panel, old, trial, wire, select, require, receive, report, parse_result
from community_cases.engine.yizhan import KING_WEN, SIX_NAMES, LINE_TEXTS, JUDGMENTS
from verify_accuracy import native


def verify_rules():
    count=Counter()
    for base in KING_WEN:
        for changed in KING_WEN:
            bits=SIX_NAMES[base][3]
            final=SIX_NAMES[changed][3]
            moving=[n+1 for n in range(6) if bits[n]!=final[n]]
            still=[n for n in range(1,7) if n not in moving]
            guide=select(dict(base_hex=base,changed_hex=changed))
            require(guide["动位自下而上"]==moving and guide["不动位自下而上"]==still,"Wrong line convention")
            picks=[guide["主读"],*guide["参读"]]
            n=len(moving)
            count[n]+=1
            if n in (1,2,4,5):
                positions=sorted(moving,reverse=True) if n<3 else still
                name=base if n<3 else changed
                require([r["爻位"] for r in picks]==positions and all(r["卦名"]==name and
                        r["经文"]==LINE_TEXTS[name][r["爻位"]-1] for r in picks),"Wrong passage or priority")
            elif n==6 and base in ("乾","坤"):
                require(len(picks)==1 and picks[0]["所取"]=={"乾":"用九","坤":"用六"}[base],"Special case")
            else:
                if n==3:
                    rank=list(combinations(range(1,7),3)).index(tuple(moving))
                    names=[base,changed] if rank<10 else [changed,base]
                else:
                    names=[base if n==0 else changed]
                require([(p["卦名"],p["经文"]) for p in picks]==[(h,JUDGMENTS[h]) for h in names],
                        "Wrong judgment")
    require([count[i] for i in range(7)]==[64,384,960,1280,960,384,64],"Incomplete input space")
    for invalid in (dict(base_hex="乾"),dict(base_hex="坤",moving_lines=[2,2]),
                    dict(base_hex="坤",changed_hex="乾",moving_lines=[1]),
                    dict(base_hex="坤",moving_lines=[True]),dict(base_hex="乾",answer="x")):
        try:
            select(invalid)
        except ValueError:
            continue
        raise ValueError("Bad chart accepted")
    return sum(count.values())


def check(judge):
    combinations_checked=verify_rules()
    panel=Panel()
    plan=panel.verified()
    rules=old.open_books(panel.league,judge)[1] if judge else None
    require(len(plan["rows"])==len({r["event_id"] for r in plan["rows"]})==100,"Wrong cohort")

    def fixture(rule):
        if rule["kind"]=="all":
            return {k:fixture(v) for k,v in rule["parts"].items()}
        return rule["expected"]

    index=dict(manifest_sha256=trial.sha(PLAN.read_bytes()),rows=[])
    with TemporaryDirectory() as tmp:
        folder=Path(tmp).resolve()
        memory={}
        for row in plan["rows"]:
            case=row["case_id"]
            both=panel.forms(case)
            require({k:v for k,v in both["guided"].items() if k!="变占取辞"}==both["standard"],"Extra difference")
            for arm in ARMS:
                packet=both[arm]
                q,=packet["form"]["questions"]
                for provider in trial.PROVIDERS:
                    n=str(len(index["rows"]))
                    request=wire(packet,provider)
                    obj=json.loads(request)
                    messages=obj.get("input",obj.get("messages"))
                    require([r["role"] for r in messages]==["user"] and obj["stream"] and
                            not {"tools","instructions","previous_response_id"}.intersection(obj),"Bad input")
                    response=fixture(rules[case]) if judge else "弃答"
                    text=json.dumps({"answer":response},ensure_ascii=False)
                    raw=trial.canon(native(provider,"synthetic-"+n,text))
                    memory[folder/(n+".request")]=request
                    memory[folder/(n+".reply")]=raw
                    index["rows"].append(dict(provider=provider,arm=arm,case_id=case,
                                              request=n+".request",receipt=n+".reply"))
        path=folder/"index.json"
        # Only protocol fixtures in this directory are virtual. Original source checks use disk.
        original=Path.read_bytes
        def read_bytes(p):
            return memory[p] if p in memory else original(p)
        with patch.object(Path,"read_bytes",read_bytes):
            path.write_bytes(trial.canon(index))
            records=receive(panel,plan,path)
            first=report(panel,plan,records,judge)
            require(len(first)==4 and all(r["accuracy"]==(1 if judge else None) for r in first),"Scoring mismatch")
            require(judge or all(r["states"]=={"abstained":100} for r in first),"Invalid abstentions")
            memory[folder/"2.reply"]=memory[folder/"0.reply"]
            try:
                receive(panel,plan,path)
            except ValueError as exc:
                require("Duplicate native ID" in str(exc),"Wrong rejection")
            else:
                raise ValueError("Accepted reused response")
        incomplete=records[sorted(records)[0]]
        incomplete.pop(next(iter(incomplete)))
        require(report(panel,plan,records,judge)[0]["accuracy"] is None,"Missing case ignored")
        for provider in trial.PROVIDERS:
            raw=trial.canon(native(provider,"bad",'{"answer":"甲","answer":"乙"}'))
            require(parse_result(raw,provider,q)["status"]=="invalid","Duplicate fields")
            require(parse_result(raw[:12],provider,q)["status"]=="interrupted","Broken receipt")
    print(json.dumps(dict(inputs=combinations_checked,cases=100,fixtures=len(index["rows"]),
                          moving=Counter(r["moving_count"]for r in plan["rows"]),
                          private_grading=bool(judge))))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--judge",type=Path)
    check(parser.parse_args().judge)
