"""Replay the original 104 time questions under two single-line reading conventions."""
from collections import Counter
from copy import deepcopy
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from study_resources.single_line_readings import engine
from study_resources.timed_hexagrams import exam as old
from study_resources.timed_hexagrams.exam import read, require, canon, digest, ORDERS
from study_resources.single_line_readings.engine import METHODS

PLAN = HERE / "manifest.json"
ORIGINAL = "a520860d56515505b2f03ac9480419028832211ace1d905e6ae5edb32eb83ef3"


def paper(inputs, case, method, order):
    require(method in METHODS and order in ORDERS, "Unknown condition")
    original = inputs[case]
    result = deepcopy(original["shared"])
    question, = result["questions"]
    if order=="alternate":
        if not question.get("options"):
            return None
        choices = question["options"]
        question["options"] = choices[1:] + choices[:1]
    chart = engine.charts(original["base"],original["changed"],original["moving"])[method]
    result.update(chart=chart, method=method, cast_pillars=original["pillars"],
                  cast_basis="沿用年月日时法所得本卦及单一动爻")
    require(b"://" not in canon(result), "Link in recipient paper")
    return result


def freeze(inputs):
    require(digest(old.PLAN.read_bytes()) == ORIGINAL, "Wrong source version")
    source = read(old.PLAN)
    require(digest(old.INPUTS.read_bytes()) == source["inputs_sha256"], "Inputs changed")
    require(set(inputs)==set(source["rows"]) and len(inputs)==104, "Changed source cases")
    rows = {}
    for case, record in source["rows"].items():
        forms = {method:{} for method in METHODS}
        for order in ORDERS:
            previous = old.paper(inputs, case, old.METHODS[0], order)
            stored = record["papers"][old.METHODS[0]][order]
            require((digest(canon(previous)) if previous else None) == stored, "Changed basis")
            for method in METHODS:
                doc = paper(inputs, case, method, order)
                require(bool(doc) == bool(previous), "Order mismatch")
                if doc:
                    require(all(doc[k]==previous[k] for k in ("questions","case_id","cast_pillars","cast_basis")),
                            "Changed underlying question")
                forms[method][order] = digest(canon(doc)) if doc else None
        rows[case] = {**record,"papers":forms}
    return {"edition":"single-line-104-v1", "upstream_sha256":ORIGINAL,
            "witness_sha256":digest(engine.INDEX.read_bytes()),"rows":rows}


def report(plan, archive):
    require(archive["manifest_sha256"] == digest(PLAN.read_bytes()), "Wrong manifest")
    method, order, decisions = (archive[k] for k in ("method","order","judgments"))
    require(method in METHODS and order in ORDERS, "Unknown condition")
    cohort = {k:r for k,r in plan["rows"].items() if r["papers"][method][order]}
    require(type(decisions) is dict and set(decisions)<=set(cohort), "Unregistered event")
    tally = Counter()
    for case, row in cohort.items():
        qid, = row["question_ids"]
        value = decisions.get(case,{})
        require(type(value) is dict and set(value)<={qid}, "Unknown question")
        state = value.get(qid,"not_received")
        require(state in {"correct","incorrect","partial","abstained","invalid","pending_review","not_received"},
                "Unknown adjudication")
        tally[state] += 1
    final = not (tally["not_received"] or tally["pending_review"])
    return dict(method=method,order=order,events=len(cohort),states=tally,
                accuracy=tally["correct"]/len(cohort) if final else None)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=["freeze","verify","paper","score-summary"])
    cli.add_argument("--case")
    cli.add_argument("--method",choices=METHODS)
    cli.add_argument("--order",choices=ORDERS,default="original")
    cli.add_argument("--file",type=Path)
    args=cli.parse_args()
    inputs=read(old.INPUTS)
    plan=freeze(inputs)
    raw=canon(plan)
    if args.action=="freeze":
        with PLAN.open("xb") as out:
            out.write(raw)
    require(raw == PLAN.read_bytes(), "Changed panel")
    if args.action=="paper":
        if args.case not in inputs or not args.method:
            cli.error("Supply case and method")
        result=paper(inputs,args.case,args.method,args.order)
        if result is None:
            cli.error("Open question has no alternate order")
    elif args.action=="score-summary":
        if not args.file:
            cli.error("Supply the judgment file")
        result=report(plan, read(args.file))
    else:
        engine.verify()
        for method in METHODS:
            for order,count in zip(ORDERS,(104,38)):
                test=dict(method=method,order=order,manifest_sha256=digest(raw),judgments={})
                require(report(plan,test)["accuracy"] is None,"Missing responses counted")
                test["judgments"]={case:{r["question_ids"][0]:"correct"} for case,r in plan["rows"].items()
                                   if r["papers"][method][order]}
                require(len(test["judgments"])==count and report(plan,test)["accuracy"]==1, "Incorrect count")
        result=dict(manifest=digest(raw), cases=len(inputs),groups=len({x["event_group"] for x in plan["rows"].values()}),
                    original_per_method=104, alternate_per_method=38)
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
