"""Offline tests on frozen inputs. The generated replies have no research value."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import compare as cm
from compare import trial, require
from verify_accuracy import native


def check(judge=None):
    panel=cm.Panel()
    plan=panel.freeze()
    manifest=trial.canon(plan)
    require(manifest == cm.PLAN.read_bytes(), "Unexpected change to emitted forms")
    registered=set()
    for label, group in plan["cohorts"].items():
        ids=group["events"]
        if label in ("fixed100","native_qimen100","qimen_replay100","nine_with_taiyi"):
            require(len(ids)==100, "Changed fixed set")
        if label not in ("native_qimen100","qimen_replay100"):
            require(len({panel.events[k]["cluster"] for k in ids})==len(ids) and "F17Q002" not in ids,
                    "Repeated cluster or scheduled bid time")
        for case in ids:
            for method in group["methods"]:
                key=case if method=="qimen" else case+"@"+method
                require(key in panel.cases,"Missing paired method")
                registered.add(key)
    if judge:
        book=cm.get_keys(judge)
        for key,forms in panel.packets.items():
            for packet in forms.values():
                options=packet["options"]
                flags=[cm.f17.score(packet,letter,book)["status"]=="correct" for letter in options]
                require(sum(flags)==1,"Non-unique option")
    samples={}
    for key in sorted(registered):
        row=panel.cases[key]
        samples.setdefault((row["batch"],row["view"],row["reused"]),key)
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        index=root/"index.json"
        data={"cohort":"clock-matched-v2","manifest_sha256":trial.sha(manifest),"rows":[]}
        for key in samples.values():
            first=panel.packets[key]["baseline"]["options"]["A"]
            for order in trial.VARIANTS:
                packet=panel.packets[key][order]
                choice,=(k for k,v in packet["options"].items() if v==first)
                require((order=="baseline")== (choice=="A"),"Missing rotation")
                for provider in trial.PROVIDERS:
                    number=str(len(data["rows"]))
                    wire=cm.f17.wire(panel,plan,key,order,provider)
                    request=number+".request"
                    receipt=number+".json"
                    (root/request).write_bytes(wire)
                    (root/receipt).write_bytes(trial.canon(native(provider,"fixture-"+number,choice)))
                    data["rows"].append(dict(case_id=key,order=order,provider=provider,
                                             request=request,receipt=receipt))
        index.write_bytes(trial.canon(data))
        report=cm.summarize(panel,plan,index,judge)
        comparisons=0
        for label,table in report["results"].items():
            for row in table["accuracy_by_method"]:
                require(row["accuracy"] is None, "Partial fixture generated a score")
                require(row["planned"]==len(plan["cohorts"][label]["events"]), "Wrong denominator")
            for row in table["option_order_check"]:
                require(row["both_selected"]==row["same_option_content"],"Rotation changed content")
                comparisons+=row["both_selected"]
        require(comparisons>0,"No paired fixtures")
        data["rows"][2]["receipt"]=data["rows"][0]["receipt"]
        index.write_bytes(trial.canon(data))
        try:
            cm.summarize(panel,plan,index)
        except ValueError as error:
            require("Repeated native response ID" in str(error),"Unexpected error")
        else:
            raise ValueError("Duplicate native receipt accepted")
        print("Frozen forms",len(panel.cases)*2,"unique cohort forms",len(registered)*2,
              "synthetic responses",len(data["rows"]),"external opening",bool(judge))


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--judge",type=Path)
    check(cli.parse_args().judge)
