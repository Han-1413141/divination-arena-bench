"""离线验收旧卷。默认只读公开文件，传入 --judge 才核验本地外置承诺。"""
from __future__ import annotations

import argparse
from collections import Counter
import importlib.util
import json
from pathlib import Path
import re


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(judge=None):
    folder = Path(__file__).resolve().parent
    spec = importlib.util.spec_from_file_location("sibilla_legacy", folder / "legacy.py")
    legacy = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(legacy)
    root = legacy._PUBLIC
    source = json.loads((folder / "sources_legacy.json").read_bytes(), object_pairs_hook=legacy._unique)
    events = [json.loads(line) for line in (root / "docs/modern100/registry/events.jsonl").read_bytes().splitlines() if line.strip()]
    registered = {row["event_id"]: row for row in events if row["native_methods"] == ["vera_sibilla"] and
                  row["release"] in {f"field-v0.{n}.0" for n in legacy._BOOKS}}
    papers = legacy.legacy()
    require(len(papers) == 72 and {r["case_id"] for r in papers} == source.keys() == registered.keys(), "事件清单不符")
    require(Counter(len(r["options"]) for r in papers) == {2: 65, 3: 4, 4: 3}, "选项数不符")
    topics = set()
    positions = 0
    for row in papers:
        case_id = row["case_id"]
        meta = source[case_id]
        event = registered[case_id]
        require(meta["event_id"] == case_id and meta["release"] == event["release"] and
                meta["layer"] == event["evidence_layer"], "事件定位不符")
        require(all((root / meta[k]).is_file() for k in ("source_path", "paper_path")), "来源文件不存在")
        for key in ("question_url", "report_url"):
            link = re.fullmatch(r"https://cuorifiori\.forumattivo\.it/t(\d+)(?:p\d+)?-topic#p?\d+", meta[key])
            require(link, "来源链接含标题或缺少定位")
            if key == "question_url":
                topics.add(link[1])
        require(set(row) == {"case_id", "method", "question", "chart", "reference", "options"} and
                row["method"] == "vera_sibilla" and "://" not in json.dumps(row), "题面混入非公开字段或链接")
        chart = row["chart"]
        if "recorded_draw" in chart:
            positions += len(chart["recorded_draw"])
        elif "cards_left_to_right" in chart:
            positions += len(chart["cards_left_to_right"])
        else:
            positions += len(chart["cards"]) + len(chart.get("cut_cards", []))
    require(len(topics) == 72 and positions == 329, "主题或牌位总数不符")
    print("公开核验通过，共 72 宗、329 个牌位记录。")
    if judge is not None:
        grades = legacy.private_grades(judge)
        require(grades.keys() == source.keys(), "外置裁判覆盖不符")
        print("六批外置承诺核验通过，共 72 宗。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--judge", type=Path)
    verify(parser.parse_args().judge)
