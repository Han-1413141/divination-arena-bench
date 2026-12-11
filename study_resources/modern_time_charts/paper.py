"""Read or verify one frozen modern time-chart packet without network access."""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
COVERAGE = HERE / "coverage.json"
ORDERS = HERE / "alternate.json"
METHODS = ("daliuren", "qimen_time", "xiaoliuren", "meihua_time", "taiyi")


def ensure(condition, message):
    if not condition:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def output(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def read_index():
    raw = COVERAGE.read_bytes()
    ensure(sha(raw) == (HERE / "coverage.sha256").read_text(encoding="ascii").strip(), "Coverage digest differs")
    catalog = json.loads(raw)
    index = {}
    for entry in catalog["period"]:
        for method, path in entry["derived"].items():
            key = (entry["case"], method)
            ensure(method in METHODS and key not in index, "Conflicting packet entry")
            index[key] = (entry, path)
    return catalog, index, sha(raw)


def read_packet(key, item):
    entry, reference = item
    path = (HERE / reference["path"]).resolve()
    ensure(path.is_relative_to(HERE / "packets"), "Packet path escapes the archive")
    raw = path.read_bytes()
    ensure(sha(raw) == reference["sha256"], f"Packet digest mismatch: {key}")
    packet = json.loads(raw)
    ensure((packet["case_id"], packet["method"]) == key, "Packet identity differs")
    ensure([q["id"] for q in packet["form"]["questions"]] == entry["question_ids"], "Question IDs differ")
    ensure("【六爻排盘】" not in packet["form"]["context"], "Foreign chart included in context")
    ensure(not re.search(r"https?://", raw.decode("utf-8")), "Research source included in packet")
    return packet


def alternate(packet):
    revised = deepcopy(packet)
    changed = []
    for q in revised["form"]["questions"]:
        options = q.get("options")
        if not isinstance(options, list) or len(options) < 2:
            continue
        ensure(len({output(option) for option in options}) == len(options), "Option content is duplicated")
        q["options"] = options[1:] + options[:1]
        changed.append(q["id"])
    return (revised, changed) if changed else (None, [])


def lookup(value, pointer):
    if not pointer:
        return value
    ensure(pointer.startswith("/"), "Use a JSON Pointer")
    for part in pointer[1:].split("/"):
        ensure(not re.search(r"~(?:[^01]|$)", part), "Invalid JSON Pointer escape")
        name = part.replace("~1", "/").replace("~0", "~")
        if isinstance(value, list):
            ensure(bool(re.fullmatch(r"0|[1-9][0-9]*", name)) and int(name) < len(value),
                   "Array index outside packet")
            value = value[int(name)]
        else:
            ensure(isinstance(value, dict) and name in value, "Field missing from packet")
            value = value[name]
    return value


def verify(catalog, index, scope, freeze=False):
    totals = Counter()
    forms = {}
    planned = []
    paths = set()
    for (case, method), item in sorted(index.items()):
        packet = read_packet((case, method), item)
        totals[method] += 1
        paths.add((HERE / item[1]["path"]).resolve())
        form = output(packet["form"])
        ensure(case not in forms or forms[case] == form, f"Method changed the question: {case}")
        forms[case] = form
        revised, qids = alternate(packet)
        if revised:
            planned.append({"case_id": case, "method": method, "question_ids": qids,
                            "paper_sha256": sha(output(revised))})
    ensure(dict(totals) == catalog["added"], "Method totals differ")
    ensure(paths == {p.resolve() for p in (HERE / "packets").glob("*/*.json")}, "Extra or missing paper")
    saved = output({"coverage_sha256": scope, "cases": planned})
    if freeze and not ORDERS.exists():
        ORDERS.write_bytes(saved)
    ensure(ORDERS.read_bytes() == saved, "Alternate-order index differs")
    return {"events": len(forms), "packets": len(index), "by_method": dict(totals),
            "alternate_packets": len(planned), "alternate_sha256": sha(saved)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_mutually_exclusive_group()
    commands.add_argument("--verify", action="store_true")
    commands.add_argument("--freeze-order", action="store_true")
    commands.add_argument("--list", action="store_true")
    parser.add_argument("--case")
    parser.add_argument("--method", choices=METHODS)
    parser.add_argument("--order", choices=("original", "alternate"), default="original")
    parser.add_argument("--pointer", help="JSON Pointer to a field within this packet")
    args = parser.parse_args()
    catalog, index, scope = read_index()
    if args.verify or args.freeze_order:
        value = verify(catalog, index, scope, args.freeze_order)
    elif args.list:
        value = [{"case_id": case, "method": method} for case, method in sorted(index)
                 if args.method is None or method == args.method]
    else:
        key = args.case, args.method
        ensure(key in index, "Choose a registered case and method")
        value = read_packet(key, index[key])
        if args.order == "alternate":
            binding = json.loads(ORDERS.read_bytes())
            ensure(binding["coverage_sha256"] == scope, "Wrong alternate-order scope")
            entry = next((r for r in binding["cases"] if (r["case_id"], r["method"]) == key), None)
            ensure(entry is not None, "No alternative for this open-response paper")
            value, _ = alternate(value)
            ensure(sha(output(value)) == entry["paper_sha256"], "Alternate-paper digest differs")
        if args.pointer is not None:
            value = lookup(value, args.pointer)
    sys.stdout.buffer.write(output(value))


if __name__ == "__main__":
    main()
