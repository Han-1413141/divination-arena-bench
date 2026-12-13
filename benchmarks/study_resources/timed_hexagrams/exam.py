"""Compare two board readings of the same previously frozen time hexagram."""
import argparse
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from chart_plugins import najia
from study_resources.hexagram_views_by_source.engine import yi_rules as rules

SOURCE = HERE.parent / "modern_time_comparison_v2/manifest.json"
PLAN = HERE / "manifest.json"
INPUTS = HERE / "inputs.json"
METHODS = ("najia_time_hexagram", "xiaochengtu_time_hexagram")
ORDERS = ("original", "alternate")


def require(test, reason):
    if not test:
        raise ValueError(reason)


def unique(items):
    result = dict(items)
    require(len(items) == len(result), "Repeated JSON key")
    return result


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def canon(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()


def digest(raw):
    return sha256(raw).hexdigest()


def upstream():
    require(digest(SOURCE.read_bytes()) == SOURCE.with_suffix(".sha256").read_text("ascii").strip(),
            "Source edition changed")
    return read(SOURCE)


def compress(source, case, originals):
    record = source["rows"][case]
    for method, packet in originals.items():
        require(packet["case_id"] == case and digest(canon(packet)) == record["papers"][method]["original"],
                "Original paper changed: " + case)
    plum = originals["meihua_time"]
    qi = originals["qimen_time"]
    for field in ("context", "questions", "reference_calendar"):
        require(plum.get(field) == qi.get(field), "Unequal stimulus")
    chart = plum["chart"]
    pair = chart["hexagrams"] if "hexagrams" in chart else chart["structural_chart"]
    pillars = qi["chart"]["ganzhi"]
    if "calendar" in chart:
        require(pillars[2] == chart["calendar"]["day_ganzhi"] and
                pillars[3][1] == chart["calendar"]["hour_branch"], "Different calendars")
    return {"shared": {k: plum[k] for k in ("case_id", "questions", "context", "reference_calendar") if k in plum},
            "pillars": pillars, "base": pair["base"]["name"], "changed": pair["changed"]["name"],
            "moving": chart["moving_line"]}


def rederive():
    from study_resources.modern_time_comparison_v2 import exam as prior
    source = upstream()
    loader = prior.Loader()
    recovered = {}
    for case in source["cohorts"]["four-derived"]["cases"]:
        packets = loader.instance(case, prior.base.FOUR)["papers"]
        selected = {name: packets[name]["original"] for name in ("qimen_time", "meihua_time")}
        recovered[case] = compress(source, case, selected)
    require(recovered == read(INPUTS), "Frozen inputs differ from previous edition")
    print("Matched upstream question, calendar and chart inputs for", len(recovered), "events")


def boards(base, changed, moving, pillars):
    year, month, day, hour = pillars
    require(all(x in najia.DAY_CYCLE for x in pillars), "Unknown pillar")
    a, b = rules.from_positions(base, [moving])
    require(rules.hex_bits(changed) == b, "Moving line and changed hexagram disagree")
    six = najia.plate(base, changed, month, day, year=year, hour=hour)
    small = rules.small_chart(a, b)
    require(six["moving_positions"] == small["moving_lines"] == [moving], "Different motion")
    require(six["base"]["bits_bottom_up"] == a and six["changed"]["bits_bottom_up"] == b, "Different bits")
    for start, path in small["forward_paths"].items():
        route = path["visited"]
        require(int(start) == route[0] and path["repeated"] in route and len(set(route)) == len(route),
                "Incorrect forward path")
        for left, right in zip(route, route[1:] + [path["repeated"]]):
            require(small["cells"][str(left)]["sky"] == small["cells"][str(right)]["ground"], "Bad palace")
    return dict(zip(METHODS, (six, small), strict=True))


def paper(inputs, case, method, order):
    row = inputs[case]
    chart = boards(row["base"], row["changed"], row["moving"], row["pillars"])[method]
    result = deepcopy(row["shared"])
    require(len(result["questions"]) == 1 and result["case_id"] == case, "Case scope")
    q = result["questions"][0]
    if order == "alternate":
        opts = q.get("options")
        if not opts:
            return None
        require(len(set(opts)) == len(opts) >= 2, "Ambiguous choices")
        q["options"] = opts[1:] + opts[:1]
    result.update(method=method, chart=chart, cast_basis="沿用年月日时法所得本卦及单一动爻",
                  cast_pillars=row["pillars"], original_hexagram=row["base"],
                  changed_hexagram=row["changed"], moving_line=row["moving"])
    require(b"://" not in canon(result), "Link in subject material")
    return result


def freeze(inputs):
    source = upstream()
    cases = source["cohorts"]["four-derived"]["cases"]
    require(set(inputs) == set(cases) and len(cases) == 104, "Cohort differs")
    entries = {}
    for case in cases:
        record = source["rows"][case]
        forms = {}
        for method in METHODS:
            forms[method] = {}
            for order in ORDERS:
                packet = paper(inputs, case, method, order)
                require(bool(packet) == bool(record["papers"]["meihua_time"][order]), "Order differs")
                forms[method][order] = digest(canon(packet)) if packet else None
        entries[case] = {k: record[k] for k in ("source_release", "event_group", "question_ids")}
        entries[case]["papers"] = forms
    return dict(edition="timed-hexagrams-v1", upstream_sha256=digest(SOURCE.read_bytes()),
                inputs_sha256=digest(INPUTS.read_bytes()), rows=entries)


def score_summary(plan, report):
    require(report["manifest_sha256"] == digest(PLAN.read_bytes()), "Wrong edition")
    method, order = report["method"], report["order"]
    require(method in METHODS and order in ORDERS, "Unknown condition")
    enrolled = {c:r for c,r in plan["rows"].items() if r["papers"][method][order]}
    judgments = report["judgments"]
    require(isinstance(judgments, dict) and set(judgments) <= set(enrolled), "Unexpected event")
    counts = Counter()
    for case, item in enrolled.items():
        qid, = item["question_ids"]
        values = judgments.get(case, {})
        require(isinstance(values, dict) and set(values) <= {qid}, "Unknown question")
        state = values.get(qid, "not_received")
        require(state in {"correct","incorrect","partial","abstained","invalid","pending_review","not_received"},
                "Unknown adjudication")
        counts[state] += 1
    ready = not (counts["not_received"] or counts["pending_review"])
    return dict(method=method, order=order, events=len(enrolled), states=counts,
                accuracy=counts["correct"]/len(enrolled) if ready else None)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("verify","rederive","paper","freeze","score-summary"))
    cli.add_argument("--case")
    cli.add_argument("--method", choices=METHODS)
    cli.add_argument("--order", choices=ORDERS, default="original")
    cli.add_argument("--file", type=Path)
    args = cli.parse_args()
    if args.action == "rederive":
        rederive()
        return
    inputs = read(INPUTS)
    if args.action == "freeze":
        with PLAN.open("xb") as handle:
            handle.write(canon(freeze(inputs)))
    plan = read(PLAN)
    require(digest(INPUTS.read_bytes()) == plan["inputs_sha256"], "Changed inputs")
    if args.action == "paper":
        if args.case not in inputs or not args.method:
            cli.error("Specify an enrolled case and method")
        result = paper(inputs, args.case, args.method, args.order)
        require(result and digest(canon(result)) == plan["rows"][args.case]["papers"][args.method][args.order],
                "No such frozen form")
    elif args.action == "score-summary":
        if not args.file:
            cli.error("--file is required")
        result = score_summary(plan, read(args.file))
    else:
        require(plan == freeze(inputs), "Changed freeze")
        for method in METHODS:
            for order in ORDERS:
                test = dict(method=method, order=order, manifest_sha256=digest(PLAN.read_bytes()), judgments={})
                require(score_summary(plan, test)["accuracy"] is None, "Scored missing events")
                test["judgments"] = {c: {r["question_ids"][0]: "correct"} for c,r in plan["rows"].items()
                                     if r["papers"][method][order]}
                require(score_summary(plan, test)["accuracy"] == 1, "Incorrect denominator")
        result = {"original_per_method":len(inputs), "alternate_per_method":len(test["judgments"]),
                  "groups":len(set(r["event_group"] for r in plan["rows"].values()))}
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
