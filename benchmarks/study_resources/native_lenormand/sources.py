"""Derive a single factual question per registered native Lenormand event."""
from pathlib import Path
import sys
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from study_resources.native_tarot_100.routes import Reader, lines, load, clean, digest, REGISTRY
from field_round18.exam import dictionary, trial

EN = ("Rider Clover Ship House Tree Clouds Snake Coffin Bouquet Scythe Whip Birds Child Fox Bear "
      "Stars Stork Dog Tower Garden Mountain Ways Mice Heart Ring Book Letter Man Woman Lily "
      "Sun Moon Key Fish Anchor Cross").split()
ALIASES = {name: i for i, name in enumerate(EN, 1)}
ALIASES.update({row["name_zh"]: int(i) for i, row in dictionary().items()})
ALIASES.update({
    "Cavaliere": 1, "Quadrifoglio": 2, "Battello": 3, "Casa": 4, "Albero": 5, "Serpente": 7,
    "Bara": 8, "Falce": 10, "Scopa e Frusta": 11, "Bambino": 13, "Volpe": 14, "Stelle": 16,
    "Cane": 18, "Torre": 19, "Giardino": 20, "Montagna": 21, "Sentiero": 22, "Topi": 23,
    "Cuore": 24, "Libro": 26, "Diario": 26, "Lettera": 27, "Gentiluomo": 28, "Dama": 29,
    "Luna": 32, "Chiave": 33, "Ancora": 35, "Croce": 36, "猫头鹰": 12, "老鼠": 23,
    "男人": 28, "女人": 29, "四叶草": 2, "房子": 4, "孩子": 13, "小孩": 13, "十字路口": 22,
    "双鸟": 12, "云朵": 6, "星": 16, "棺木": 8, "高塔": 19, "信件": 27, "百合花": 30,
})


def flatten(names):
    for name in names:
        if isinstance(name, list):
            yield from flatten(name)
        else:
            yield ALIASES[name]


def native(packet):
    chart = packet["chart"]
    form = packet.get("form", packet)
    q = form["questions"][0] if "questions" in form else form["question"]
    if isinstance(chart, list):
        values = [ALIASES[c["label_zh"]] for c in chart]
    elif "cards" in chart:
        values = [c["card"] for c in chart["cards"]]
    elif "Q1" in chart:
        values = [c["rank"] for c in chart["Q1"]["cards"]]
    else:
        values = [ALIASES[c["card"]] for group in chart["by_question"].values()
                  for c in group["cards_in_source_order"]]
    context = [form.get(k) for k in ("context", "input_condition", "source_limits")]
    prompt = " ".join(x for x in context + [q["prompt"]] if x)
    return chart, values, prompt, q["options"], q["id"]


def source(row, reader, by_event):
    file = ROOT / row["record_file"]
    case = row["case_ids"][0]
    if row["record_file"].startswith("era_sets/"):
        records = sorted(by_event[row["event_id"]], key=lambda r: r["case_id"])
        entry = records[0]
        case = entry["case_id"]
        trial.require(case in row["case_ids"], "Different registration")
        packet, _ = reader.fetch(dict(engine="era", case_key=case, packet_id=entry["packet_id"]))
        return case, native(packet)
    batch = int(row["release"].split(".")[1])
    if batch == 4:
        rec = next(c for c in load(file)["cases"] if c["case_id"] == case)
        packet = load(file.parent / "aeclectic" / rec["papers"]["original"])
        return case, native(packet)
    if batch in (5, 7, 8, 10):
        item = next(c for c in load(file)["case_rows"] if c["case_id"] == case)
        physical = item["forms"]["A"]
        path = file.parent / physical["path"]
        trial.require(digest(path.read_bytes()) == physical["sha256"], "Different physical form")
        packet = load(path)
        trial.require(packet["case_id"] == case and not packet.get("mask", {}).get("asset"), "Review input")
        return case, native(packet)
    if batch in (12, 13, 14):
        item = load(file.parent / "papers.json")[case]
        chart = {k:v for k,v in item.items() if k not in ("case_id", "deck", "forms", "question_zh")}
        names = list(chart["card_groups"].values()) if "card_groups" in chart else chart["cards_left_to_right"]
        return case, (chart, list(flatten(names)), item["question_zh"], item["forms"]["A"], "Q1")
    if batch == 16:
        item = next(c for c in load(file.parent / "lenormand/cases.json") if c["case_id"] == case)
        chart = item["spread"]
        cards = [card["number"] for group in chart for card in group["cards"]]
        return case, (chart, cards, item["question_zh"], list(item["options"].values()), "Q1")
    trial.require(batch in (18, 19), "Unhandled collection")
    item = next(c for c in load(file.parent / "cases.json") if c["case_id"] == case)
    chart = item["chart"]
    cards = [c for group in chart["rows"] + chart.get("auxiliary_rows", []) for c in group]
    cards.extend(chart.get("jumpers", []))
    return case, (chart, cards, item["question"], list(item["options"].values()), "Q1")


def collect():
    current = ROOT / "field_round19"
    for name, expected in {
        "source_index.json": "693215413444997a70e03dcdb6127a5acd8b74906284329c5183aaa32445ff90",
        "cases.json": "58043f6167286680d45eb771b9c814b27a7edf77a2a6b0c4205addb5ee8a299d",
    }.items():
        trial.require(digest((current / name).read_bytes()) == expected, "New source material changed")
    reader = Reader(ROOT)
    by_event = defaultdict(list)
    for entry in reader.era().values():
        if entry["method"] == "petit_lenormand" and entry["primary_variant"]:
            by_event[entry["event_group"]].append(entry)
    cards = dictionary()
    papers, register = {}, {}
    for row in lines(ROOT / REGISTRY):
        if "petit_lenormand" not in row["native_methods"]:
            continue
        if row["release"].startswith("field-") and int(row["release"].split(".")[1]) > 19:
            continue
        case, (chart, numbers, question, options, qid) = source(row, reader, by_event)
        trial.require(len(options) == len(set(options)) and 2 <= len(options) <= 6, "Choices differ")
        trial.require(numbers and all(type(i) == int and 1 <= i <= 36 for i in numbers), "Invalid card")
        trial.require(case not in papers, "Duplicate case")
        aid = {"牌号按原列记录": numbers, "cards": {str(i): cards[str(i)] for i in numbers}}
        papers[case] = dict(case_id=case, method="petit_lenormand", chart=chart, reference=aid,
                            question=question, options=dict(zip("ABCDEF", options)))
        clean(papers[case])
        register[case] = dict(event=row["event_id"], release=row["release"], question_id=qid,
                              record_file=row["record_file"], layer=row["evidence_layer"],
                              groups=row.get("analysis_groups", []), choices=len(options))
    trial.require(len({r["event"] for r in register.values()}) == len(papers), "Duplicate event")
    return papers, register


def cohort(row):
    if row["release"] != "field-v0.19.0" or row["layer"] == "draw_then_report":
        return "fixed100"
    return row["layer"]
