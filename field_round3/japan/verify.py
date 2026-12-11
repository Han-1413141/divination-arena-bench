"""离线核对同案、实抽盘原始数据和两份换序题面的内容。无需模型、网络和外部软件包。"""
import collections
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def load(path):
    return json.loads(path.read_bytes())

def collect(partition, form):
    folder = ROOT / partition / form
    manifest = load(folder / "manifest.json")
    rows = {}
    for case in manifest["cases"]:
        file = folder / case["path"]
        assert hashlib.sha256(file.read_bytes()).hexdigest() == case["sha256"]
        document = load(file)
        for question in document["form"]["questions"]:
            key = case["id"], question["id"]
            assert key not in rows
            rows[key] = (document["form"]["context"], question["prompt"], question["options"], document["chart"]["by_question"][question["id"]])
    assert len(rows) == manifest["question_count"]
    return rows

def verify():
    facts = {(r["cluster"], r["question_id"]): r for r in load(ROOT / "raw_chart_facts.json")}
    result = {}
    for tier in ("daily", "random_draw"):
        source, main, rotated = [collect(tier, name) for name in ("edition", "paper_A", "paper_B")]
        assert source.keys() == main.keys() == rotated.keys()
        for key, (context, question, options, board) in source.items():
            fact = facts[key]
            assert board["source_base"] == fact["base"]
            assert board["source_moving_positions"] == fact["source_moving_lines"]
            assert board["source_changed"] == fact["source_changed"]
            assert fact["option_count"] == len(set(options))
            for variant in (main, rotated):
                item = variant[key]
                assert (context, question, board) == (item[0], item[1], item[3])
                assert collections.Counter(item[2]) == collections.Counter(options)
            assert main[key][2] != rotated[key][2]
        result[tier] = {"rounds": len({k[0] for k in source}), "questions": len(source)}
    assert len(facts) == sum(v["questions"] for v in result.values())
    print(json.dumps(result, ensure_ascii=False))
if __name__ == "__main__":
    verify()
