"""Same factual question, one reader's chart. Never fetch a discussion from the solver."""
from collections import Counter
from functools import lru_cache
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from community_cases.engine import yi_rules as yi
from community_cases.engine import yizhan
from study_resources.qimeng_100.selection import select
from study_resources.field_protocol_v1.common import require

ENGINE = ("meihua_zhouyi.py", "paipan.py", "yi_rules.py", "yizhan.py", "yizhan_judgments.py")
CHOICE_BINDINGS = ("plates.py", "paired.py", "yilin_sources.json", "reader_boards.json",
                   "../study_resources/qimeng_100/selection.py",
                   *("../community_cases/engine/" + f for f in ENGINE))
OPEN_BINDINGS = tuple("../" + k for k in CHOICE_BINDINGS)
PRIMARY = "yizhan"
MIGRATIONS = ("xiaochengtu", "jiaoshi_yilin", "meihua")
FACE = dict(乾=9, 兑=8, 离=8, 震=7, 巽=8, 坎=7, 艮=7, 坤=6)


def read(path):
    return json.loads((HERE / path).read_bytes())


@lru_cache(maxsize=1)
def witness():
    return read("yilin_sources.json")["entries"]


def check_pair(record):
    before, after = record["本卦"], record["之卦"]
    require(before in yi.BITS and after in yi.BITS, "Unidentified pair")
    built = yi.rebuild(before, after)
    moving = built["moving_positions"]
    if "爻位自下而上" in record:
        require(record["爻位自下而上"] == moving, "Recorded line and target disagree")
    if "爻卦自下而上" in record:
        marks = record["爻卦自下而上"]
        require(len(marks) == 6 and all(f in FACE for f in marks), "Unknown eight-face mark")
        require([FACE[f] for f in marks] == built["line_values"], "Dice and outline disagree")
    if "原记卦画" in record:
        require(record["原记卦画"] == [yi.BITS[before], yi.BITS[after]], "Wrong line order")
    if "中卦" in record:
        mid = yi.hex_bits(record["中卦"])
        a, b = yi.BITS[before], yi.BITS[after]
        require(sum(x != y for x, y in zip(a, mid)) == 1 and
                sum(x != y for x, y in zip(mid, b)) == 1 and len(moving) == 2,
                "Unexpected intermediate state")
    return built


def common_frame(pair, board):
    frame = dict(本卦=board["base"], 之卦=board["changed"],
                 卦画说明="最左为初爻，1 为阳，0 为阴。6 为老阴，7 为少阳，8 为少阴，9 为老阳。",
                 六爻数自下而上=board["line_values"], 动爻自下而上=board["moving_positions"])
    if "爻卦自下而上" in pair:
        frame["爻卦对读"] = [dict(爻位=p, 原记卦=face, 数值=FACE[face])
                           for p, face in enumerate(pair["爻卦自下而上"], 1)]
    if "中卦" in pair:
        first = yi.rebuild(pair["本卦"], pair["中卦"])
        second = yi.rebuild(pair["中卦"], pair["之卦"])
        frame["原列中卦"] = dict(卦=first["changed"], 本卦至中卦所变爻位=first["moving_positions"],
                               中卦至末卦所变爻位=second["moving_positions"])
    return frame


def reference(pair, method):
    board = check_pair(pair)
    packet = common_frame(pair, board)
    if method == "xiaochengtu":
        packet.update(八宫与逐宫正推=board["xiaochengtu"])
    elif method == "jiaoshi_yilin":
        key = "%02d-%02d" % tuple(board["yilin_pair"])
        row = witness()[key]
        require(row["base_hex"] == pair["本卦"] and row["changed_hex"] == pair["之卦"] and
                row["chapter_row"] == board["yilin_location"]["chapter_row"] and
                not row["external_glyphs"] and row["header_status"] in ("same_name", "variant_spelling"),
                "Wrong Yilin passage or unresolved heading")
        packet.update(林辞=row["reference_passage"], 本篇=board["yilin_pair"][0], 篇内顺序=row["chapter_row"],
                      底本="文渊阁四库全书本《焦氏易林》，正文按原字形，去夹注")
    elif method == "meihua":
        require(board["meihua_single"] is not None, "Single moving line required")
        packet.update(体用互变=board["meihua_single"], 月令说明="原投时间没有记载，月令未定。")
    else:
        require(method == PRIMARY, "Unknown approach")
        inputs = dict(base_hex=pair["本卦"], changed_hex=pair["之卦"])
        plate = yizhan.plate_yizhan(inputs)
        require(plate["moving_positions"] == board["moving_positions"] and
                [row["usual_6_to_9_value"] for row in plate["lines"]] == board["line_values"],
                "Independent line reconstruction disagrees")
        packet.update(互卦=board["nuclear"], 错卦=board["complement"], 综卦=board["reversed"],
                      卦辞=dict(本卦=plate["texts"]["base_judgment"], 之卦=plate["texts"]["changed_judgment"]),
                      六爻及经文=plate["lines"], 爻位关系=plate["relations"], 易学启蒙取辞参考=select(inputs))
        if "中卦" in pair:
            middle = yizhan.plate_yizhan(dict(base_hex=pair["中卦"]))
            packet["原列中卦"].update(卦辞=middle["texts"]["base_judgment"], 爻辞=middle["texts"]["base_lines"])
    return packet


def prepare(chart):
    require(set(chart) <= {"system", "答者盘", "题主所示盘"}, "Unrelated information in chart")
    result = {"答者盘": reference(chart["答者盘"], chart["system"])}
    if "题主所示盘" in chart:
        result["题主所示盘"] = reference(chart["题主所示盘"], chart["system"])
    return result


class Series:
    OPEN_BINDINGS = OPEN_BINDINGS

    def __init__(self, method, main_series):
        self.METHODS = (method,)
        self.VIEWS = ("native", "recorded_only", "question_only") if main_series else ("native",)

    def paper(self, row, view):
        require(view in self.VIEWS, "Unknown condition")
        if view == "question_only":
            return {k: v for k, v in row.items() if k != "chart"}
        if view == "recorded_only":
            return row
        return dict(row, chart={**row["chart"], "reference": prepare(row["chart"])})

    def check_open(self, body, original):
        chart = body["chart"]
        require({k: v for k, v in chart.items() if k != "reference"} == original["chart"], "Different plate")
        require(chart["reference"] == prepare(original["chart"]), "Reference changed")


def all_cases():
    row, = read("cases.json")
    case, primary = row["case_id"], row["chart"]
    other = read("reader_boards.json")[case][0]["chart"]
    views = {"native": {"chart": primary, "reference": prepare(primary)},
             "question_only": {"chart": {}, "reference": {}},
             "recorded_only": {"chart": primary, "reference": {}},
             "second_reader": {"chart": other, "reference": prepare(other)}}
    for method in MIGRATIONS:
        chart = dict(primary, system=method)
        views[method] = {"method": method, "chart": chart, "reference": prepare(chart)}
    return {case: views}, {"distinct_events": 1, "input_conditions": len(views)}


def check_catalog(panel, plan):
    from field_round43.paired import GROUPS
    sources = {**panel.sources, **read("open/source_index.json")}
    require(len(sources) == 18 and Counter(r["pool"] for r in sources.values()) ==
            {"same_signature": 9, "reply_or_name": 5, "supplement": 4}, "Incorrect sampling")
    roster = read("cases.json") + read("open/cases.json")
    original = {r["case_id"]: r for r in roster}
    require(set(sources) == set(original) and len(roster) == 18, "Bad roster")
    peers = read("reader_boards.json")
    require(len(peers) == 13 and sum(map(len, peers.values())) == 31, "Incorrect number of other answers")
    count = Counter()
    for row in roster:
        key = row["case_id"]
        src = sources[key]
        require(src["question_post"]["posted"] < src["opening"]["posted"] < src["feedback"]["posted"],
                "Time order mismatch")
        chart = row["chart"]
        prepare(chart)
        moves = check_pair(chart["答者盘"])["moving_positions"]
        count[len(moves)] += 1
        require(("题主所示盘" in chart) == (key == "F52AC010"), "Host and player plates mixed")
        if key == "F52AC010":
            require(chart["题主所示盘"]["本卦"] == "既济" and chart["答者盘"]["本卦"] == "节",
                    "Wrong role in the two charts")
        previous = src["opening"]["post"]
        for item in peers.get(key, []):
            require(src["question_post"]["post"] < item["plate"]["post"] <= item["answer"]["post"] <
                    src["feedback"]["post"] and item["weight_as_new_event"] == 0, "Peer outside cutoff")
            require(previous < item["answer"]["post"] and item["answer"]["posted"] < src["feedback"]["posted"],
                    "Duplicate or swapped answer")
            previous = item["answer"]["post"]
            require(item["chart"].get("题主所示盘") == chart.get("题主所示盘"), "Unequal host information")
            prepare(item["chart"])
    require(count == {0: 3, 1: 12, 2: 3}, "Change counts differ")
    require(len(witness()) == 19, "Missing passage")
    require(sources["F52AC014"]["feedback"]["post"] == 362, "Image preceded textual disclosure")
    for name, (method, size) in GROUPS.items():
        rows = read(name + "/cases.json")
        require(len(rows) == size and len({r["case_id"] for r in rows}) == size, "Incomplete panel")
        if name == "open":
            continue
        for row in rows:
            key = row["case_id"]
            source = original[key]
            require(row["method"] == method and row["question"] == source["question"], "Different question")
            expected = (peers[key][int(name[-1]) - 1]["chart"] if name.startswith("peer") else
                        dict(source["chart"], system=method))
            require(expected == row["chart"], "Unexpected plate substitution")
    require(len(read("cases.json")[0]["options"]) == 8, "Changed food choices")
