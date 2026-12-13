"""Serve a single public weather paper or verify the released public and organizer indexes."""
import argparse
from datetime import date, timedelta
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
GROUPS = ("panchang", "forum_feedback", "beijing_projection", "tokyo_selected")


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def options_for_station(thresholds, ordinal):
    # Keep content names, rotate a seeded four-option row, and vary the base permutation per block.
    keys = sorted(thresholds, key=lambda v: sha256(f"field03-rain-block-{ordinal // 4}|{v}".encode()).digest())
    offset = ordinal % 4
    return [{"content": v, "meaning": thresholds[v]} for v in keys[offset:] + keys[:offset]]


def papers():
    for row in read(HERE / "indian_panchang/questions.json"):
        for number, station in enumerate(row["stations"], 1):
            period = row["period_cluster"]
            year, index = map(int, period.split("-")[-2:])
            ordinal = ((year - 1994) * 13 + index - 1) * 3 + number - 1
            item = {k: v for k, v in row.items() if k not in {"stations", "thresholds"}}
            yield "panchang", {**item, "id": f"{period}-S{number}", "station": station,
                              "choices": options_for_station(row["thresholds"], ordinal),
                              "answer_format": "只输出所选档位的完整中文名称。"}
    for entry in read(HERE / "east_asia/questions.json"):
        yield entry["group"], entry


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("command", choices=["list", "paper", "verify"])
    args.add_argument("id", nargs="?")
    args.add_argument("--group", choices=GROUPS)
    a = args.parse_args()
    rows = list(papers())
    if a.command == "list":
        print("\n".join(item["id"] for group, item in rows if not a.group or group == a.group))
    elif a.command == "paper":
        hits = [v for _, v in rows if v["id"] == a.id]
        if len(hits) != 1:
            args.error("未知题目 ID")
        print(json.dumps(hits[0], ensure_ascii=False, indent=2))
    else:
        from collections import Counter
        counts = Counter(k for k, _ in rows)
        expected = {"panchang": 390, "forum_feedback": 3, "beijing_projection": 1, "tokyo_selected": 6}
        assert counts == expected
        assert len({r["id"] for _, r in rows}) == len(rows)
        months = read(HERE / "indian_panchang/questions.json")
        for year in range(1994, 2004):
            periods = [i["local_window_inclusive"] for i in months if i["local_window_inclusive"][0].startswith(str(year))]
            assert len(periods) == 13 and all(date.fromisoformat(a[1]) + timedelta(days=1) == date.fromisoformat(b[0]) for a, b in zip(periods, periods[1:]))
        assert len({i["period_cluster"] for i in months}) == 130
        assert len({r["event_cluster"] for g, r in rows if g == "tokyo_selected"}) == 1
        for _, item in rows:
            assert not {"gold", "observed_mm", "human_comparisons", "source_url", "response", "correct"}.intersection(item)
        print(json.dumps({"papers_by_stratum": counts, "public_content_digest": digest(rows)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
