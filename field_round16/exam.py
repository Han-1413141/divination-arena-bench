"""Offline single-event issuance, assistance, option rotation and content scoring."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from geomancy.rebuild_charts import make_chart

PLAN = HERE / "manifest.json"
VERSION = "field-v0.16.0"
ORDERS = ("baseline", "reordered")
EXPECTED = {"daliuren": 6, "jinkoujue": 3, "xiaoliuren_number_cast": 1, "petit_lenormand": 9, "is.raml": 7}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                       allow_nan=False) + "\n").encode()


def digest(raw):
    return sha256(raw).hexdigest()


def liuren_help(row):
    chart = row["native_chart"]
    method = row["method"]
    reference = dict(row["chart_lookup"])
    if method == "xiaoliuren_number_cast":
        wheel = chart["palace_sequence"]
        position = 0
        stages = []
        for number in chart["cast_numbers"]:
            position = (position + number - 1) % len(wheel)
            stages.append(wheel[position])
        require(stages == chart["stages"], "Number-cast reconstruction differs")
        reference["final_palace"] = stages[-1]
        return reference
    reference["time_zone_basis"] = "论坛使用东八区，起课地时区未独立确认。"
    reference["branches"] = {b: element for element, items in
                             (("水", "子亥"), ("木", "寅卯"), ("火", "巳午"), ("金", "申酉"), ("土", "辰戌丑未"))
                             for b in items}
    if method == "daliuren":
        branches = "子丑寅卯辰巳午未申酉戌亥"
        hour = chart["pillars"]["hour"][-1]
        offset = branches.index(chart["month_general"]) - branches.index(hour)
        heaven = chart["heaven_plate_by_earth_branch"]
        for i, b in enumerate(branches):
            require(heaven[b]["branch"] == branches[(i + offset) % 12], "Heaven plate differs")
        require(len(chart["four_lessons"]) == 4 and len(chart["three_transmissions"]) == 3,
                "Incomplete lessons or transmissions")
        deities = {v["branch"]: v["deity"] for v in heaven.values()}
        for entry in chart["three_transmissions"]:
            require(deities[entry["pillar_or_branch"][-1]] == entry["deity"], "Transmission deity differs")
        reference["heaven_to_earth"] = {v["branch"]: b for b, v in heaven.items()}
        reference["deity_names"] = dict(zip("贵蛇雀合勾龙空虎常玄阴后",
            ["贵人", "螣蛇", "朱雀", "六合", "勾陈", "青龙", "天空", "白虎", "太常", "玄武", "太阴", "天后"], strict=True))
    elif method == "jinkoujue":
        reference["four_positions"] = {"人元": chart["human_stem"], "贵神": chart["noble_spirit"],
                                       "将神": chart["general_spirit"], "地分": chart["earth_branch"]}
        require(chart["use_line"] in reference["four_positions"], "Unknown use line")
        reference["active_position"] = reference["four_positions"][chart["use_line"]]
    else:
        raise ValueError("Unsupported source method")
    return reference


def original_questions():
    for part in ("exam", "supplemental_exam"):
        for row in read(HERE / f"liuren/{part}.json"):
            prompt = row["question"]
            if row["id"] == "F16-LR-05":
                prompt = "一人正在找工作。按地支月份划分，哪一项符合截至回报时工作的落实情况？"
            yield row["id"], row["method"], prompt, row["native_chart"], liuren_help(row), row["options"]
    book = read(HERE / "lenormand/card_meanings.json")
    meanings = {r["number"]: r for r in book["cards"]}
    for row in read(HERE / "lenormand/cases.json"):
        used = {c["number"] for group in row["spread"] for c in group["cards"]}
        for group in row["spread"]:
            for card in group["cards"]:
                require(card["name_zh"] == meanings[card["number"]]["name_zh"], "Card identity mismatch")
        reference = {"reading": book["reading_zh"], "cards": [meanings[n] for n in sorted(used)]}
        yield row["case_id"], "petit_lenormand", row["question_zh"], row["spread"], reference, row["options"]
    folder = HERE / "geomancy/release"
    reference = read(folder / "reference.json")
    for line in (folder / "cases.jsonl").read_text("utf-8").splitlines():
        row = json.loads(line)
        chart = row["chart"]
        require(make_chart(chart["input"]["source_mother_encoding"]) == chart, "Shield differs")
        q, = row["form"]["questions"]
        stem = "这批文件的最终下落如何？" if row["case_id"] == "G16-01" else q["prompt"]
        options = dict(item.split(". ", 1) for item in q["options"])
        yield row["case_id"], row["method"], row["form"]["context"] + stem, chart, reference, options


def packets():
    rows = {}
    counters = Counter()
    for case, method, prompt, chart, reference, choices in sorted(
            original_questions(), key=lambda r: digest((VERSION + r[0]).encode())):
        n = len(choices)
        letters = "ABCD"[:n]
        require(set(choices) == set(letters) and 2 <= n <= 4 and len(set(choices.values())) == n,
                "Broken option set")
        require(case not in rows and bool(prompt), "Missing question or repeated ID")
        options = [choices[letter] for letter in letters]
        rows[case] = {}
        for index, order in enumerate(ORDERS):
            offset = (counters[method, n] + index) % n
            texts = options[offset:] + options[:offset]
            packet = {"case_id": case, "method": method, "question": prompt, "chart": chart,
                      "reference": reference, "options": dict(zip(letters, texts, strict=True))}
            require(b"://" not in encode(packet), "External location in the candidate packet")
            rows[case][order] = packet
        counters[method, n] += 1
    require(Counter(v["baseline"]["method"] for v in rows.values()) == EXPECTED, "Changed native counts")
    return rows


def freeze(data):
    index = read(HERE / "source_index.json")
    require(set(index) == set(data), "Missing research records")
    rows = {}
    for case, papers in data.items():
        meta = index[case]
        require(meta["method"] == papers["baseline"]["method"], "Method differs")
        rows[case] = {**{k: meta[k] for k in ("method", "cluster", "layer", "scope")},
                      "forms": {order: digest(encode(packet)) for order, packet in papers.items()}}
    return {"version": VERSION, "opening_sha256": read(HERE / "commitment.json")["opening_sha256"],
            "source_sha256": digest((HERE / "source_index.json").read_bytes()), "rows": rows}


def open_results(path, plan):
    raw = path.read_bytes()
    require(digest(raw) == plan["opening_sha256"], "Opening does not match the public commitment")
    book = json.loads(raw)
    require(book["version"] == VERSION and set(book["results"]) == set(plan["rows"]), "Wrong grade set")
    return book["results"]


def score(packet, answer, results):
    case = packet["case_id"]
    options = packet["options"]
    expected = results[case]
    require(expected in options.values(), "Judgment outside frozen options")
    text = answer.strip()
    content = options.get(text, text)
    if content in ("", "弃答"):
        status = "abstained"
    elif content not in options.values():
        status = "invalid"
    else:
        status = "correct" if expected == content else "incorrect"
    return {"case_id": case, "status": status}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("freeze", "verify", "list"):
        actions.add_parser(action)
    for action in ("paper", "lookup", "score"):
        cmd = actions.add_parser(action)
        cmd.add_argument("--case", required=True)
        cmd.add_argument("--order", choices=ORDERS, default="baseline")
        if action == "score":
            cmd.add_argument("--answer", required=True)
            cmd.add_argument("--opening", type=Path, required=True)
    args = parser.parse_args()
    data = packets()
    plan = freeze(data)
    if args.action == "freeze":
        with PLAN.open("xb") as file:
            file.write(encode(plan))
    require(plan == read(PLAN), "Plan or form changed")
    if args.action == "list":
        result = plan
    elif args.action in ("freeze", "verify"):
        result = {"events": len(data), "methods": EXPECTED, "sha256": digest(PLAN.read_bytes())}
    else:
        if args.case not in data:
            parser.error("Unknown case ID")
        result = data[args.case][args.order]
        if args.action == "lookup":
            result = {k: result[k] for k in ("case_id", "method", "chart", "reference")}
        elif args.action == "score":
            result = score(result, args.answer, open_results(args.opening, plan))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
