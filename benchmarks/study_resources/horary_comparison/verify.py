"""Offline fixtures exercise both provider protocols. No account or real answers are sent."""
import argparse
from collections import Counter
from pathlib import Path
import json
from tempfile import TemporaryDirectory
from unittest.mock import patch

from exam import PLAN, Panel, guide, grading, trial, wire, receive, report, parse, require, ORDERS
from verify_accuracy import native


def check_tables():
    # Independent lookup strings in zodiac order.
    faces="火日金 水月土 木火日 金水月 土木火 日金水 月土木 火日金 水月土 木火日 金水月 土木火".replace(" ","")
    entries=("木6金8水7火5土4","金8水7木7土4火4","水7木7金7土4火5","火6木7水7金7土3",
             "土6水7金6木6火5","水7金6木5土6火6","土6金5木8水5火6","火6木8金7水6土3",
             "木8金6水5土6火5","金6水6木7火6土5","土6水6金8木5火5","金8木6水6火6土4")
    for sign,entry in enumerate(entries):
        expected="".join(k*int(n) for k,n in zip(entry[::2],entry[1::2],strict=True))
        require(len(expected)==30,"Invalid fixture")
        for degree,symbol in enumerate(expected):
            for partial in (0,0.999999):
                x=30*sign+degree+partial
                result=guide.degree_info(x)
                require(result["界主"]==guide.BODIES[symbol] and
                        result["面主"]==guide.BODIES[faces[int(x//10)]],"Wrong boundary")
                for field in ("映点","对映点"):
                    require(abs(guide.degree_info(result[field])[field]-x)<1e-6,"Reflection failed")


def example(rule):
    if rule["kind"]=="all":
        return {k:example(v) for k,v in rule["parts"].items()}
    return rule["expected"]


def check(judge=None):
    check_tables()
    panel=Panel()
    plan=panel.verified()
    rules=grading.read_rules(judge,panel.db) if judge else None
    counts=Counter((arm,o) for _,arm,o in panel.entries())
    require(counts=={("standard","baseline"):100,("lilly","baseline"):100,("prashna","baseline"):84,
                     ("standard","reordered"):84,("lilly","reordered"):84,("prashna","reordered"):71},
            "Eligibility changed")
    positions=Counter()
    index=dict(manifest_sha256=trial.sha(PLAN.read_bytes()),rows=[])
    with TemporaryDirectory() as temp:
        directory=Path(temp).resolve()
        files={}
        for case,arm,order in panel.entries():
            packet=panel.paper(case,arm,order)
            source=panel.paper(case,"standard",order)
            if arm=="lilly":
                require({k:v for k,v in packet.items() if k!="传统卜问查表"}==source,"Altered Western original")
            require(all(packet.get(k)==source.get(k) for k in ("options","question","case_id","context","response_format")),
                    "Different question")
            if arm=="prashna":
                require("传统卜问查表" not in packet and "positions" not in packet["chart"]
                        and len(packet["chart"]["D9_house_signs"])==12,"Cross-method information")
            if "options" in source:
                first=panel.paper(case,arm,"baseline")["options"]
                second=panel.paper(case,arm,"reordered")["options"]
                require(list(first.values())==list(second.values())[::-1],"Rotation mismatch")
                answer=rules[case]["content"] if rules else first["A"]
                letter,=(x for x,v in packet["options"].items() if v==answer)
                if rules:
                    positions[arm,order,letter]+=1
                answer=letter
            else:
                answer=example(rules[case]["rule"]) if rules else "弃答"
            for provider in trial.PROVIDERS:
                request=wire(packet,provider)
                payload=json.loads(request)
                messages=payload.get("messages",payload.get("input"))
                require([r["role"] for r in messages]==["user"] and payload["stream"] and
                        not ({"tools","previous_response_id","instructions"} & payload.keys()),"Prompt isolation")
                n=str(len(index["rows"]))
                response=trial.canon(native(provider,"fixture-"+n,json.dumps(dict(answer=answer),ensure_ascii=False)))
                files[directory/(n+".request")]=request
                files[directory/(n+".receipt")]=response
                index["rows"].append(dict(provider=provider,case_id=case,arm=arm,order=order,
                                          request=n+".request",receipt=n+".receipt"))
        if rules:
            for arm,order in counts:
                require(abs(positions[arm,order,"A"]-positions[arm,order,"B"])<=1,"Unbalanced answer positions")
        real=Path.read_bytes
        def read_bytes(p):
            return files[p] if p in files else real(p)
        path=directory/"index.json"
        path.write_bytes(trial.canon(index))
        with patch.object(Path,"read_bytes",read_bytes):
            records=receive(panel,plan,path)
            stats=report(panel,records,judge)
            require(len(records)==1046 and len(stats["scores"])==20 and all(
                    r["accuracy"]==(1 if rules else None) for r in stats["scores"]),"Wrong denominator or result")
            require(all(r["both_selected"]==r["same_content"]==r["planned"]
                        for r in stats["option_order_check"]),"Content consistency")
            files[directory/"2.receipt"]=files[directory/"0.receipt"]
            try:
                receive(panel,plan,path)
            except ValueError as exc:
                require("Reused native ID" in str(exc),"Unexpected rejection")
            else:
                raise ValueError("Duplicate native ID accepted")
            files[directory/"0.request"]+=b" "
            try:
                receive(panel,plan,path)
            except ValueError as exc:
                require("Request changed" in str(exc),"Unexpected rejection")
            else:
                raise ValueError("Changed request accepted")
    print(json.dumps(dict(synthetic_only=True,forms=len(plan["rows"]),providers=len(trial.PROVIDERS),
                          receipts=len(records),external_keys=bool(rules),boundary_tests=720,matched=len(panel.indian))))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--judge",type=Path)
    check(parser.parse_args().judge)
