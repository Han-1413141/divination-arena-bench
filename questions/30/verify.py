"""Check the delivered materials without a provider, and optionally validate the external opening."""
import argparse
import json
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from exam import EXPECTED, PLAN, Panel, open_results, score, summarize, trial, wire
from verify_accuracy import native


def check_catalog(panel, plan):
    from plates30 import SCHOOLS
    require=trial.require
    raw={r["case_id"]:r for r in trial.read(PLAN.parent/"cases.json")}
    require(len(raw)==100 and len(plan["text_rows"])==500,"Missing source or view")
    for case,source in raw.items():
        hand=source["chart"]
        cards=hand["recorded_draw"]
        material=panel.packets[case]["baseline"]["reference"]
        require(len(material["另表对照"])==2,"Two tables expected")
        matched=material["原记体系可查资料"]
        require(not any(k.startswith("M.") for k in matched["sources"]),"Same-thread training cue")
        for record,original in zip(matched["cards"],cards,strict=True):
            require(all(record[k]==original[k] for k in original), "Altered hand")
        for label,table in zip(SCHOOLS,material["另表对照"],strict=True):
            independent=panel.packets[case+"@"+label.lower()]["baseline"]
            require(independent["chart"]==hand and independent["reference"]["指定对照表"]==table
                    and table["表名"]==label, "School or hand changed")
            for current,start in zip(table["单牌"],cards,strict=True):
                require(current["序号"]==start["order"] and current["牌"]==start["card_zh"],"Card changed")
                if start["orientation_reported"]=="reversed":
                    require(not current["常用义"] and current["不分方向时的牌面主题"],"Invented reversal")
                else:
                    require(current["常用义"] and current["延伸义"],"Missing crosswalk")
        weak=panel.packets[case+"@draw_only"]["baseline"]
        require(weak["chart"]==hand and not weak["reference"],"Unaided control altered")
        for token in ("红心","梅花","黑桃","方块","代表牌"):
            require(token not in source["question"],"Designated card leakage")
    for provider in trial.PROVIDERS:
        digests=[form["provider_requests"][provider] for r in plan["text_rows"] for form in r["forms"].values()]
        require(len(digests)==len(set(digests))==1000,"Duplicate prompt body")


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
            counts = groups.setdefault((record["method"], len(choices)), dict.fromkeys(choices, 0))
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
                    trial.require([m["role"] for m in messages] == ["user"] and
                                  not ({"tools", "instructions", "previous_response_id"} & body.keys()),
                                  "Not an isolated one-turn input")
                    request.write_bytes(payload)
                    response.write_bytes(trial.canon(native(provider, "fixture-" + number, letter)))
                    rows.append(dict(provider=provider, case_id=identifier, order=order,
                                     request=request.name, receipt=response.name))
                    counts[provider] += 1
        path = directory / "index.json"
        index = {"manifest_sha256": trial.sha(PLAN.read_bytes()), "cohort": "field30", "rows": rows}
        path.write_bytes(trial.canon(index))
        report = summarize(panel, plan, path, opening)
        trial.require(len(report["guided_vs_control"])==16 and all(
            diff["accuracy_delta"]==(0 if key else None) for diff in report["guided_vs_control"]),
            "Mismatched controls")
        require=trial.require
        macro=report["equal_account_weight"]
        require(len(macro)==20,"Missing equal-weight scores")
        for summary in macro:
            require(summary["by_feedback_account"]["groups"]==28 and
                    summary["by_drawing_account"]["groups"]==25,"Changed grouping")
            require((summary["by_feedback_account"]["accuracy"] is not None)==bool(key),"Partial scores")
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
