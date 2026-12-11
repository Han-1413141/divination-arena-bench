"""Verify the four public collections, their lookup tools and the distributed offline ephemeris."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys

BASE = Path(__file__).resolve().parent
GROUPS = {
    "tianji": ("edition",),
    "european-cards": (".",),
    "horary": ("prospective", "retrospective", "indian_native"),
    "japan": ("daily/paper_A", "random_draw/paper_A"),
}
def read(path):
    return json.loads(path.read_bytes())
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def check(ok, message):
    if not ok:
        raise ValueError(message)
def command(script, *args, json_output=True):
    run=subprocess.run([sys.executable,"-X","utf8","-B",str(script),*map(str,args)],cwd=BASE,capture_output=True,encoding="utf-8")
    if run.returncode:
        raise RuntimeError(str(script.relative_to(BASE))+" "+run.stderr[:1800]+run.stdout[:300])
    return json.loads(run.stdout) if json_output else run.stdout
def inspect_unit(value):
    forbidden={"answers","answer","expected","gold","ground_truth","actual_outcome","correct_answer","official_answer","champion_answer","model_receipt"}
    if isinstance(value,dict):
        for key,child in value.items():
            check(key not in forbidden,"private key in public paper: "+key)
            inspect_unit(child)
    elif isinstance(value,list):
        for child in value:
            inspect_unit(child)
    elif isinstance(value,str):
        check("https://" not in value and "http://" not in value,"source navigation in model paper")
def inventory():
    inv=read(BASE/"PUBLIC_SHA256.json")["files"]
    for name,h in inv.items():
        path=(BASE/name).resolve()
        check(path.is_relative_to(BASE) and path.is_file() and not path.is_symlink() and digest(path)==h,"changed or missing: "+name)
    return len(inv)
def facts():
    by_group={}
    for group,editions in GROUPS.items():
        unique_cases=set();unique_facts=set();n_forms=n_appearances=0
        for edition in editions:
            root=BASE/group/edition;manifest=read(root/"manifest.json")
            for case in manifest["cases"]:
                path=(root/case["path"]).resolve();check(path.is_relative_to(root.resolve()) and digest(path)==case["sha256"],"unit hash or path")
                unit=read(path);inspect_unit({k:unit[k] for k in ("case_id","method","form","chart")})
                cid=case["id"];group_id=case.get("event_group",cid)
                qids=case["qids"];check(qids and len(qids)==len(set(qids)) and len(qids)==case["question_count"],"question roster")
                check(qids==[q["id"] for q in unit["form"]["questions"]],"question alignment")
                check(bool(unit["chart"]),"missing chart")
                unique_cases.add(group_id)
                unique_facts.update((group_id,qid) for qid in qids);n_forms+=1;n_appearances+=len(qids)
        by_group[group]=dict(events=len(unique_cases),facts=len(unique_facts),forms=n_forms,presentations=n_appearances)
    return by_group
def verify():
    files=inventory()
    by_group=facts()
    check([(v["events"],v["facts"],v["forms"],v["presentations"]) for v in by_group.values()]==[(2,2,2,2),(10,10,10,10),(5,5,6,6),(16,19,16,19)],"four collections counts")
    t=command(BASE/"tianji/verify.py")
    e=command(BASE/"european-cards/case_cli.py","verify")
    cards=BASE/"european-cards/case_cli.py"
    for cid in ("EU-173","EU-632"):
        a=command(cards,"paper","--case",cid);b=command(cards,"paper","--case",cid,"--rotate")
        first=a["form"]["questions"][0]["options"];second=b["form"]["questions"][0]["options"]
        check(Counter(first)==Counter(second) and first!=second and a["chart"]==b["chart"],"card option rotation")
        check(command(cards,"lookup","--case",cid)==a["chart"]["Q1"]["cards"],"card symbol lookup")
    h=command(BASE/"horary/exam.py","check")
    native=command(BASE/"horary/check_charts.py","--repository",BASE/"runtime")
    check(len(native)==5 and any(c.get("complete_indian_packet_reproduced") for c in native.values()),"horary chart calculation")
    jp=command(BASE/"japan/verify.py")
    issued=0
    for tier in ("daily","random_draw"):
        folder=BASE/"japan"/tier/"paper_A";engine=BASE/"runtime/bench.py"
        v=command(engine,"--root",folder,"verify")
        row=read(folder/"manifest.json")["cases"][0]
        packet=command(engine,"--root",folder,"paper","--case",row["id"])
        check(packet["case_id"]==row["id"] and packet["chart"]["by_question"],"Japanese paper")
        issued+=1
    command(BASE/"catalog/build.py","--check",json_output=False)
    return {"groups":by_group,"totals":{key:sum(x[key] for x in by_group.values()) for key in next(iter(by_group.values()))},"catalog_valid":True,
            "files_verified":files,"tianji_native_papers":t["issued_papers"],"cards_native_cases":e["cases"],
            "horary_charts_recomputed":len(native),"japanese_primary_editions_issued":issued,"local_model_requests":0}
if __name__=="__main__":
    print(json.dumps(verify(),ensure_ascii=False,indent=2))
