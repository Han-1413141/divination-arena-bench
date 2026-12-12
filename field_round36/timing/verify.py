"""Exercise month-only normalization and replay of artificial submissions."""
from exam import (PLAN,Panel,SIZE,VIEWS,decode,load,normalized,require,summary,trial,truth)
from verify_accuracy import native
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json


def check(opening):
    panel=Panel()
    plan=panel.bound()
    actual=truth(opening,panel) if opening else None
    for bad in ("2020-1","2020-00","2020-13","2020-01-01","2019-01或2020-01","明年一月"):
        require(normalized(bad)["state"]=="invalid_format","Ambiguous month accepted")
    require(normalized("弃答")["state"]=="abstained","Abstention not recognized")
    seen=set()
    for case in panel.cases:
        base=panel.issue(case,"native")
        raw=panel.issue(case,"draw_only")
        control=panel.issue(case,"question_only")
        alternate=panel.issue(case,"clock_kp")
        require(base["chart"]==raw["chart"] and not raw["reference"],"Clock and original mixed")
        require(control["chart"]=={"制盘时刻":base["chart"]["制盘时刻"]} and
                not control["reference"],"Chart leaked into time-only condition")
        require("报数" not in alternate["chart"] and "报数区间" not in alternate["reference"],"Seed in clock-only")
        for view in VIEWS:
            texts=[]
            for provider in trial.PROVIDERS:
                wire=panel.request(case,view,provider)
                require(trial.sha(wire) not in seen,"Repeated request")
                seen.add(trial.sha(wire))
                body=json.loads(wire)
                messages=body.get("input",body.get("messages"))
                content=messages[0]["content"]
                texts.append(content[0]["text"] if type(content)==list else content)
                require(case.encode() not in wire and b"://" not in wire and
                        [m["role"] for m in messages]==["user"] and
                        not {"instructions","tools","previous_response_id"}&set(body),"Nonisolated question")
                raw=trial.canon(native(provider,str(len(seen)),"2000-02"))
                require(decode(panel,case,view,provider,wire,raw)["month"]=="2000-02","Unrecognized month")
                require(decode(panel,case,view,provider,wire,b"data: {")["state"]!="selected","Incomplete SSE")
            require(len(set(texts))==1,"Provider texts differ")
    with TemporaryDirectory() as td:
        folder=Path(td)
        index=folder/"index.json"
        rows=[]
        for n,case in enumerate(panel.cases):
            wire=panel.request(case,"native","astra")
            reply="弃答" if n==0 else (actual[case] if actual else "2000-03")
            qp,ap=folder/(case+".req"),folder/(case+".response")
            qp.write_bytes(wire)
            ap.write_bytes(trial.canon(native("astra","fixture-"+str(n),reply)))
            rows.append(dict(case_id=case,view="native",provider="astra",request=qp.name,receipt=ap.name))
        def assess(entries):
            index.write_bytes(trial.canon(dict(manifest_sha256=trial.sha(PLAN.read_bytes()),rows=entries)))
            return summary(panel,"astra","native",index,opening)
        require(not assess(rows[:-1])["closed"],"Missing answer accepted")
        full=assess(rows)
        require(full["closed"] and full["valid"]==SIZE-1,"Abstention changed denominator")
        if actual:
            require(full["accuracy"]==(SIZE-1)/SIZE,"Wrong controlled result")
        rows[-1]["receipt"]=rows[0]["receipt"]
        try:
            assess(rows)
        except ValueError as e:
            require("Native response reused" in str(e),"Wrong rejection")
        else:
            raise AssertionError("Repeated receipt admitted")
    print("Offline timing tests",len(panel.cases),len(plan["rows"]),len(seen),bool(actual))


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--opening",type=Path)
    check(cli.parse_args().opening)
