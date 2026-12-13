"""Paired accuracy on the same real events and precomputed time charts in releases 16 and 17."""
from collections import Counter
from pathlib import Path
import argparse
import json
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from field_round16 import panel as earlier
from field_round17 import exam as later
import trial
import readback
import accuracy

EDITIONS = {"field16": earlier, "field17": later}
FOUR = ["daliuren", "meihua_time", "qimen_time", "xiaoliuren"]
FIVE = FOUR + ["taiyi"]
INDEX = HERE / "cohorts.json"


def build():
    source = {}
    records = {}
    catalog = {}
    for batch, module in EDITIONS.items():
        panel = module.Panel()
        plan = panel.freeze()
        trial.require(module.PLAN.read_bytes() == trial.canon(plan), "Changed source plan")
        source[batch] = trial.sha(module.PLAN.read_bytes())
        catalog[batch] = (panel, plan)
        for row in panel.cases.values():
            if row["view"] == "native":
                continue
            case = row["event_id"]
            native = panel.cases[case]
            item = records.setdefault(case, dict(batch=batch, native=native["method"],
                                              cluster=native["cluster"], views=[]))
            trial.require(item["batch"] == batch and row["cluster"] == item["cluster"], "Duplicate event")
            trial.require(row["case_id"] == case + "@" + row["view"], "Invalid view ID")
            item["views"].append(row["view"])
            for order in trial.VARIANTS:
                original = panel.paper(native, order)
                variant = panel.paper(row, order)
                trial.require(all(original[k] == variant[k] for k in ("case_id", "options", "question")),
                              "Fact or options differ between views")
    groups = {}
    for record in records.values():
        record["views"].sort()
        trial.require(set(record["views"]) in (set(FOUR), set(FIVE)), "Unexpected method")
    for label, methods in [("four", FOUR), ("five", FIVE)]:
        cases = sorted(c for c, item in records.items() if set(methods) <= set(item["views"]))
        groups[label] = dict(cases=cases, views=methods)
        groups[label + "_without_bid_time"] = dict(cases=[c for c in cases if c != "F17Q002"], views=methods)
    for method in sorted(set(r["native"] for r in records.values())):
        cases = sorted(c for c, r in records.items() if r["native"] == method)
        groups["original_" + method] = dict(cases=cases, views=["native"] + FOUR)
    trial.require([len(group["cases"]) for group in groups.values()] == [23, 22, 15, 14, 6, 3, 14],
                  "Changed case sets")
    return dict(source_sha256=source, events=records, groups=groups), catalog


def file_bytes(folder, name):
    path = (folder / name).resolve()
    trial.require(path.is_relative_to(folder.resolve()), "File outside receipt folder")
    return path.read_bytes()


def adjudicate(index, catalog, archives, judge):
    statuses = {}
    ids = set()
    for batch, archive in archives.items():
        module = EDITIONS[batch]
        panel, plan = catalog[batch]
        scorer = earlier.exam if batch == "field16" else later
        if judge:
            key = scorer.open_results(judge / batch / "opening.json", trial.read(scorer.PLAN))
        registered = {(provider, case, order) for case in panel.cases
                      for provider in trial.PROVIDERS for order in trial.VARIANTS}
        document = json.loads(archive.read_bytes(), object_pairs_hook=readback.unique_object)
        rows = accuracy.index_rows(document, manifest=index["source_sha256"][batch], cohort=batch,
                                   registered=registered, fields={"provider","case_id","order","request","receipt"})
        for unit, row in rows.items():
            provider, identifier, order = unit
            reply = readback.normalize(file_bytes(archive.parent, row["receipt"]),
                                       file_bytes(archive.parent, row["request"]),
                                       panel, plan, identifier, order, provider)
            if reply.get("response_id"):
                identity = provider, reply["response_id"]
                trial.require(identity not in ids, "Repeated provider receipt")
                ids.add(identity)
            state = reply["state"]
            status = accuracy.value(state, reply, None)
            if judge and status == "pending_review":
                if state == "selected":
                    packet = panel.paper(panel.cases[identifier], order)
                    status = scorer.score(packet, reply["option_content"], key)["status"]
                else:
                    status = accuracy.ANSWER_STATES[state]
            statuses[batch, *unit] = status
    return statuses


def report(index, statuses):
    results = []
    for group, design in index["groups"].items():
        cases = design["cases"]
        for provider in trial.PROVIDERS:
            for order in trial.VARIANTS:
                counts = {}
                for view in design["views"]:
                    stats = Counter()
                    for case in cases:
                        identifier = case if view == "native" else case + "@" + view
                        key = index["events"][case]["batch"], provider, identifier, order
                        stats[statuses.get(key, "not_received")] += 1
                    counts[view] = stats
                complete = all(set(stats) <= accuracy.FINAL for stats in counts.values())
                rates = {m: stats["correct"] / len(cases) for m, stats in counts.items()} if complete else None
                results.append(dict(group=group, provider=provider, order=order, events=len(cases),
                                    states=counts, accuracy=rates))
    return results


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze", action="store_true")
    cli.add_argument("--judge", type=Path)
    for batch in EDITIONS:
        cli.add_argument("--" + batch, type=Path)
    args = cli.parse_args()
    index, catalog = build()
    payload = (json.dumps(index, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()
    if args.freeze:
        with INDEX.open("xb") as output:
            output.write(payload)
    trial.require(INDEX.read_bytes() == payload, "Changed comparison plan")
    archives = {batch: getattr(args, batch) for batch in EDITIONS if getattr(args, batch)}
    if not archives:
        print({group: len(value["cases"]) for group, value in index["groups"].items()})
        return
    statuses = adjudicate(index, catalog, archives, args.judge)
    print(json.dumps(report(index, statuses), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
