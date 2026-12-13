"""Knowledge scoring. A missing, interrupted or misidentified API receipt leaves a panel open."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
from statistics import fmean

from exam import (Bank, LETTERS, ORDERS, PLAN, TRACK, VERSION, canon, read,
                  readback, require, scalar, sha, trial)

FINAL = {"selected", "no_answer", "refused", "abstained", "invalid_format",
         "invalid_choice", "ambiguous_choice"}


def opening(path, bank):
    document = read(PLAN)
    require(sha(path.read_bytes()) == document["opening_sha256"], "Foreign knowledge key")
    sealed = read(path)
    require(sealed["version"] == VERSION and sealed["track"] == TRACK, "Wrong answer edition")
    truth = sealed["answers"]
    require(truth.keys() == bank.cases.keys(), "Key scope differs")
    for i,gold in truth.items():
        require(gold in bank.cases[i]["options"].values(), "Unknown answer content")
    return truth


def recover(bank, i, order, provider, request, response):
    require(request == bank.request(i,order,provider), "Request differs from frozen bytes")
    decoded = readback.decode(response,provider)
    state = decoded["transport_state"]
    result = {"state":state}
    if state in ("complete","refused"):
        slug = trial.MODEL_IDS[provider][0]
        model = decoded.get("response_model")
        if not scalar(decoded.get("response_id")):
            result = {"state":"missing_native_id"}
        elif not scalar(model) or not re.fullmatch(re.escape(slug) + r"(?:-\d{4}-\d{2}-\d{2})?",model):
            result = {"state":"actual_model_differs"}
        elif state == "complete":
            result = readback.normalized_selected(decoded["visible_text"],bank.paper(i,order)["options"])
    return {**result, "response_id":decoded.get("response_id"), "response_model":decoded.get("response_model"),
            "request_sha256":sha(request), "receipt_sha256":sha(response), "receipt_bytes":len(response)}


def member(folder,name):
    require(scalar(name) and not Path(name).is_absolute(), "Expected a relative archive path")
    path = (folder/name).resolve()
    require(path.is_relative_to(folder.resolve()) and path.is_file(), "Archive reference is not local")
    return path.read_bytes()


def inventory(bank, index):
    data = read(index)
    require(data["track"] == TRACK and data["manifest_sha256"] == bank.manifest, "Foreign receipt index")
    method, provider = data["method"], data["provider"]
    require(method in bank.protocol["methods"] and provider in trial.PROVIDERS, "Unknown series")
    require(data["attempt"] == "first", "Keep repeat submissions in a separate archive")
    orders = tuple(data["orders"])
    require(orders in (("main",), ORDERS), "Second order must be paired")
    names = sorted(i for i,r in bank.cases.items() if r["method"]==method)
    results = {order:{i:{"state":"missing"} for i in names} for order in orders}
    seen_ids, seen_bytes, seen_cells = set(), set(), set()
    for meta in data["rows"]:
        i, order = meta["case_id"], meta["order"]
        require(order in orders and i in names and (i,order) not in seen_cells, "Foreign or repeated cell")
        seen_cells.add((i,order))
        request = member(index.parent,meta["request"])
        response = member(index.parent,meta["receipt"])
        require(sha(request)==meta["request_sha256"] and sha(response)==meta["receipt_sha256"],
                "Request or response no longer matches archive")
        item = recover(bank,i,order,provider,request,response)
        native_id = item["response_id"]
        if scalar(native_id):
            require(native_id not in seen_ids, "Repeated native response ID")
            seen_ids.add(native_id)
        if item["state"] in FINAL:
            require(item["receipt_sha256"] not in seen_bytes, "Repeated final response")
            seen_bytes.add(item["receipt_sha256"])
        results[order][i] = item
    return method, provider, results


def partition(ids, categories, hits):
    groups = defaultdict(list)
    for i in ids:
        groups[categories[i]].append(hits[i])
    return {k:{"n":len(v),"correct":sum(v),"accuracy":fmean(v)} for k,v in sorted(groups.items())}


def metrics(bank, ids, hits):
    groups = {i:bank.sources[i]["source_group"] for i in ids}
    details = partition(ids,groups,hits)
    skills = {i:bank.sources[i]["skill"] for i in ids}
    editions = {i:bank.sources[i]["source_id"] for i in ids}
    books = {i:bank.sources[i]["book_group"] for i in ids}
    # Selection uses no key, answer, or provider information.
    reps = {}
    for i in ids:
        label = groups[i]
        rank = sha((VERSION+"|representative|"+i).encode())
        if label not in reps or rank < reps[label][0]:
            reps[label] = (rank,i)
    return dict(n=len(ids),correct=sum(hits[i] for i in ids),accuracy=fmean(hits[i] for i in ids),
                by_skill=partition(ids,skills,hits),by_source=partition(ids,editions,hits),
                by_book=partition(ids,books,hits),
                source_groups=len(details),group_macro_accuracy=fmean(t["accuracy"] for t in details.values()),
                one_per_group_accuracy=fmean(hits[i] for _,i in reps.values()))


def score_orders(bank, results, gold=None):
    score = {}
    for order,rows in results.items():
        count = Counter(r["state"] for r in rows.values())
        ready = sum(count[s] for s in FINAL)
        item = {"planned":len(rows),"final":ready,"states":dict(count),"valid":count["selected"],
                "valid_coverage":count["selected"]/len(rows),"accuracy":None}
        if gold is not None and ready == len(rows):
            hits = {i:int(r["state"]=="selected" and r["option_content"]==gold[i]) for i,r in rows.items()}
            item.update(metrics(bank,list(rows),hits))
            slots = {i:next(k for k,v in bank.paper(i,order)["options"].items() if v==gold[i]) for i in rows}
            item["by_key_position"] = partition(rows,slots,hits)
        score[order] = item
    if "reordered" in results:
        paired = [i for i,v in results["main"].items()
                  if v["state"] == results["reordered"][i]["state"] == "selected"]
        same = sum(results["main"][i]["option_content"]==results["reordered"][i]["option_content"]
                   for i in paired)
        score["stability"] = dict(valid_pairs=len(paired),same_content=same,
                                  rate=same/len(paired) if paired else None)
        if all(score[o]["accuracy"] is not None for o in ORDERS):
            score["stability"]["both_correct"] = sum(all(results[o][i]["option_content"]==gold[i]
                                                     for o in ORDERS) for i in paired)
            score["stability"]["both_correct_over_main_n"] = (
                score["stability"]["both_correct"]/len(results["main"]))
            score["stability"]["reordered_minus_main"] = score["reordered"]["accuracy"]-score["main"]["accuracy"]
    return score


def controls(bank,gold):
    def length_rate(i,mode):
        options = list(bank.cases[i]["options"].values())
        target = mode(map(len,options))
        candidates = [s for s in options if len(s)==target]
        return int(gold[i] in candidates)/len(candidates)

    tables = {}
    for method in sorted(bank.protocol["methods"]):
        ids = sorted(i for i,r in bank.cases.items() if r["method"]==method)
        table = {"n":len(ids),"uniform_expectation":0.25,
                 "expected_if_longest":fmean(length_rate(i,max) for i in ids),
                 "expected_if_shortest":fmean(length_rate(i,min) for i in ids)}
        for order in ORDERS:
            opts = {i:bank.paper(i,order)["options"] for i in ids}
            positions = {i:next(k for k,v in opts[i].items() if v==gold[i]) for i in ids}
            partitions = [[i for i in ids if bank.sources[i]["skill"]==s] for s in bank.protocol["skills"]]
            for part in [ids]+partitions:
                bins = Counter(positions[i] for i in part)
                counts = [bins[k] for k in LETTERS]
                require(max(counts)-min(counts)<=1,"Unbalanced position by skill or method")
            fixed = {k:sum(positions[i]==k for i in ids) for k in LETTERS}
            table[order] = dict(hits_by_constant_letter=fixed,
                                constant_a_accuracy=fixed["A"]/len(ids))
        tables[method]=table
    return tables


def trust(path, digest, index, archive_sha, manifest, method, provider, orders):
    """Require externally registered H1 and H2 signatures. The verification file contains public keys only."""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    from base64 import b64decode
    require(sha(path.read_bytes()) == digest, "Trust file has changed")
    config = read(path)
    require(config["h1_public_b64"] != config["h2_public_b64"], "Two independent keys required")
    require(archive_sha == sha(index.read_bytes()), "Receipt inventory has changed")
    base = dict(track=TRACK, version=VERSION, manifest_sha256=manifest, provider=provider,
                method=method, orders=orders, attempt="first")
    for tag,payload in (("h1",base), ("h2",dict(base,receipts_sha256=archive_sha))):
        key = Ed25519PublicKey.from_public_bytes(b64decode(config[tag+"_public_b64"],validate=True))
        key.verify(b64decode(config[tag+"_signature_b64"],validate=True),canon(dict(payload,gate=tag)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True,dest="mode")
    for mode in ("inventory","diagnostic","signed","controls"):
        cmd = commands.add_parser(mode)
        if mode!="controls":
            cmd.add_argument("--receipts",type=Path,required=True)
        if mode!="inventory":
            cmd.add_argument("--opening",type=Path,required=True)
        if mode=="signed":
            cmd.add_argument("--trust",type=Path,required=True)
            cmd.add_argument("--trust-sha256",required=True)
    args = parser.parse_args()
    bank = Bank().bind()
    if args.mode=="controls":
        result=controls(bank,opening(args.opening,bank))
    else:
        digest=sha(args.receipts.read_bytes())
        method,provider,results=inventory(bank,args.receipts)
        if args.mode=="signed":
            trust(args.trust,args.trust_sha256,args.receipts,digest,bank.manifest,method,provider,list(results))
        require(sha(args.receipts.read_bytes()) == digest, "Receipt inventory changed during scoring")
        ready = all(row["state"] in FINAL for rows in results.values() for row in rows.values())
        gold = opening(args.opening,bank) if args.mode!="inventory" and ready else None
        result=dict(mode=args.mode, track=TRACK, manifest_sha256=bank.manifest, method=method,
                    provider=provider, closed=ready, receipts_sha256=digest,
                    summary=score_orders(bank,results,gold))
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
