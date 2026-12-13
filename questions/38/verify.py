"""Check the delivered materials without a provider, and optionally validate the external opening."""
import argparse
import json
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from exam import PLAN, EXPECTED, Panel, open_results, score, summarize, trial, wire
from verify_accuracy import native


def check_catalog(panel,plan):
    from plates38 import lookup, GUIDE, LABELS
    require=trial.require
    for flag in ("unmarked","reversed","upright"):
        for label,info in GUIDE.items():
            obj=lookup(label,flag)
            require(lookup(LABELS[label],flag)==obj and obj["原牌"]==LABELS[label], "Wrong label")
            require(obj["常规解释"]==info["direct"] and obj["逆位解释"]==(info["reverse"] or "本书不分正逆"),"Wrong card text")
            if flag=="unmarked":
                require("按记录方向" not in obj, "Inferred a missing orientation")
            else:
                expect=info["reverse"] if flag=="reversed" and label!="6S" else info["direct"]
                require(obj["按记录方向"]==expect,"Direction disagreement")
    for case,item in panel.sources.items():
        require(item["opening"]["posted"]<item["feedback"]["posted"],"Feedback out of order")
        paper=panel.packets[case]["baseline"]
        chart=paper["chart"]
        table=paper["reference"]
        positions=table["逐位资料"]
        require(len(positions)==len(chart["positions"]),"Missing table row")
        require(sum(table["花色张数"].values())==sum(map(len,chart["orientation"])),"Bad suit total")
        for g,cards,flags in zip(positions,chart["positions"],chart["orientation"],strict=True):
            require(g["原位置"]==cards[0] and
                    [lookup(a,b) for a,b in zip(cards[1:],flags,strict=True)]==g["牌位表"],"Inconsistent layout")
        require(panel.packets[case+"@draw_only"]["baseline"]["reference"]=={}, "Draw-only reference")
    french=panel.packets["F38ES10964@french_recorded"]["baseline"]
    require(french["method"]=="french_cartomancy" and french["chart"]["原牌行列"]==
            [["方块A","红心9","红心K"],["红心A","方块10","红心J"],["方块8","梅花Q","红心8"]] and
            len(french["reference"]["逐牌"])==9,"Incorrect second original")
    require(len(panel.specific_strata()["scheduled100"])==66,"Wrong first batch size")


def check(opening=None):
    panel = Panel()
    plan = panel.freeze()
    check_catalog(panel,plan)
    trial.require(trial.canon(plan) == PLAN.read_bytes(), "Altered request freeze")
    key = open_results(opening, plan) if opening else None
    if key:
        groups = {}
        for identifier, record in panel.cases.items():
            if record["track"] != "native":
                continue
            choices = panel.paper(record, "baseline")["options"]
            counts = groups.setdefault((record["method"], len(choices), panel.sources[identifier]["pool"]), dict.fromkeys(choices, 0))
            correct, = (letter for letter, text in choices.items() if text == key[identifier])
            counts[correct] += 1
        for group in groups.values():
            trial.require(max(group.values()) - min(group.values()) <= 1, "Unbalanced positions")
    rows = []
    counts = Counter()
    with TemporaryDirectory() as temp:
        directory = Path(temp)
        for identifier, record in panel.cases.items():
            base = panel.paper(record, "baseline")
            other = panel.paper(record, "reordered")
            first = base["options"]["A"]
            case = record["event_id"]
            trial.require(all(a != other["options"][k] for k, a in base["options"].items()), "Choice not rotated")
            if record["track"] != "native":
                for order in trial.VARIANTS:
                    source = panel.packets[case][order]
                    view = panel.paper(record, order)
                    trial.require(all(view[k] == source[k] for k in ("question", "case_id", "options")),
                                  "Different fact or options")
            if record["track"]=="question_only":
                trial.require(not base["chart"] and not base["reference"], "Chart in control")
            if record["track"]=="draw_only":
                trial.require(base["chart"]==panel.packets[case]["baseline"]["chart"], "Different draw")
            for order in trial.VARIANTS:
                paper = panel.paper(record, order)
                if key:
                    labels = {text: score(paper, letter, key)["status"]
                              for letter, text in paper["options"].items()}
                    trial.require(list(labels.values()).count("correct") == 1 and
                                  all(score(paper, value, key)["status"] == status
                                      for value, status in labels.items()), "Content grading differs")
                for provider in trial.PROVIDERS:
                    options = paper["options"]
                    letter, = (pos for pos, content in options.items() if content == first)
                    number = str(len(rows))
                    request = directory / (number + ".request")
                    response = directory / (number + ".response")
                    payload = wire(panel, plan, identifier, order, provider)
                    body = json.loads(payload)
                    messages = body.get("input", body.get("messages"))
                    trial.require(case.encode() not in payload and b"://" not in payload, "Public ID in blind request")
                    trial.require([m["role"] for m in messages] == ["user"] and
                                  not ({"tools", "instructions", "previous_response_id"} & body.keys()),
                                  "Not an isolated one-turn input")
                    request.write_bytes(payload)
                    response.write_bytes(trial.canon(native(provider, "fixture-" + number, letter)))
                    rows.append(dict(provider=provider, case_id=identifier, order=order,
                                     request=request.name, receipt=response.name))
                    counts[provider] += 1
        path = directory / "index.json"
        index = {"manifest_sha256": trial.sha(PLAN.read_bytes()), "cohort": "field38", "rows": rows}
        path.write_bytes(trial.canon(index))
        report = summarize(panel, plan, path, opening)
        trial.require(len(report["guided_vs_control"])==4*(len(EXPECTED)-1) and all(
            diff["accuracy_delta"]==(0 if key else None) for diff in report["guided_vs_control"]),
            "Mismatched controls")
        trial.require(len(report["group_accuracy"]) == len(EXPECTED)*12 and all(
            (r["group_macro_accuracy"] is None) == (key is None) for r in report["group_accuracy"]),
            "Grouping failed")
        for group in report["tracks"].values():
            for check in group["option_order_check"]:
                trial.require(check["both_selected"] == check["same_option_content"] == check["planned"],
                              "Synthetic option normalization failed")
            for result in group["accuracy_by_method"]:
                trial.require((result["accuracy"] is None) == (key is None), "Wrong status for synthetic data")
        # The fixture must be rejected even when the two intended answers have identical text.
        rows[1]["receipt"] = rows[3]["receipt"]
        path.write_bytes(trial.canon(index))
        try:
            summarize(panel, plan, path)
        except ValueError as error:
            trial.require("Repeated native response ID" in str(error), "Unexpected rejection")
        else:
            raise ValueError("Repeated synthetic receipt accepted")
    print("Protocol fixtures only", dict(counts), "checked external opening", key is not None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--opening", type=Path)
    check(parser.parse_args().opening)
