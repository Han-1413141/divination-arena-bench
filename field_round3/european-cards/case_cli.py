"""Read one frozen European card case, inspect its original draw or score isolated responses offline."""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def read(path):
    return json.loads(path.read_bytes())

def load_public():
    manifest = read(ROOT / "manifest.json")
    rows = manifest["cases"]
    if len({row["id"] for row in rows}) != len(rows):
        raise ValueError("duplicate case")
    units = {}
    for row in rows:
        path = (ROOT / row["path"]).resolve()
        if not path.is_relative_to(ROOT / "units"):
            raise ValueError("unrecognized unit path")
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != row["sha256"]:
            raise ValueError("unit SHA mismatch")
        unit = json.loads(raw)
        if unit["case_id"] != row["id"] or unit["method"] != row["method"]:
            raise ValueError("case or method mismatch")
        if len(unit["chart"]["Q1"]["cards"]) == 0 or len(set(unit["form"]["questions"][0]["options"])) != len(unit["form"]["questions"][0]["options"]) or len(unit["form"]["questions"][0]["options"]) < 2:
            raise ValueError("incomplete question")
        if "http" in raw.decode("utf-8"):
            raise ValueError("source URL in issue packet")
        units[row["id"]] = unit
    if len(units) != manifest["case_count"] or len({r["event_group"] for r in rows}) != manifest["event_groups"]:
        raise ValueError("manifest count mismatch")
    return rows, units

def evaluate(rows, answers, key):
    binding = hashlib.sha256((ROOT / "manifest.json").read_bytes()).hexdigest()
    if key["manifest_sha256"] != binding or answers["manifest_sha256"] != binding:
        raise ValueError("frozen paper mismatch")
    case_ids = {row["id"] for row in rows}
    if set(key["cases"]) != case_ids or set(answers["cases"]) - case_ids:
        raise ValueError("wrong case roster")
    strata = defaultdict(Counter)
    for row in rows:
        cid = row["id"]
        expected = key["cases"][cid]["Q1"]["expected"]
        options = read(ROOT / row["path"])["form"]["questions"][0]["options"]
        if expected not in options:
            raise ValueError("unexpected scoring content")
        acc = strata[row["method"] + "/" + row["stratum"]]
        acc["total"] += 1
        response = answers["cases"].get(cid)
        if response is None:
            acc["missing"] += 1
        elif response.get("status") in ("unknown","interrupted","refused","abstained","invalid","unsubmitted","missing"):
            acc[response["status"]] += 1
        elif response.get("status","completed")=="completed" and isinstance(response.get("answers"),dict) and set(response["answers"])=={"Q1"} and response["answers"]["Q1"] in options:
            acc["valid"] += 1
            acc["correct"] += int(response["answers"]["Q1"] == expected)
        else:
            acc["invalid"] += 1
    return {name:{**dict(c),"accuracy":(c["correct"]/c["total"] if c["valid"]==c["total"] else None)} for name,c in strata.items()}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd",required=True)
    for cmd in ("list","verify"): sub.add_parser(cmd)
    for cmd in ("paper","lookup"):
        q = sub.add_parser(cmd); q.add_argument("--case",required=True)
        if cmd == "paper": q.add_argument("--rotate",action="store_true")
        if cmd == "lookup": q.add_argument("--field",choices=["cards","layout","study_aids"],default="cards")
    g=sub.add_parser("score");g.add_argument("--key",required=True,type=Path);g.add_argument("--answers",required=True,type=Path)
    a=p.parse_args()
    rows, units=load_public()
    if a.cmd=="verify": result={"cases":len(rows),"events":len({r["event_group"] for r in rows}),"score_items":sum(r["question_count"] for r in rows),"by_method":dict(Counter(r["method"] for r in rows))}
    elif a.cmd=="list": result=[{k:r[k] for k in ["id","method","event_group","stratum"]} for r in rows]
    elif a.cmd=="paper":
        u=units[a.case];result={k:u[k] for k in ("case_id","method","form","chart")}
        if a.rotate: 
            options=result["form"]["questions"][0]["options"]
            result["form"]["questions"][0]["options"]=options[1:]+options[:1]
    elif a.cmd=="lookup": result=units[a.case]["chart"]["Q1"][a.field]
    else: result=evaluate(rows,read(a.answers),read(a.key))
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__":
    main()
