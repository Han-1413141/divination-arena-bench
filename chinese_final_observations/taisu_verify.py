"""离线核对两套目录索引、版本边界及真实病例输入隔离。"""
import json
from pathlib import Path

if __package__:
    from .taisu import BERLIN, KYOTO, build
else:
    from taisu import BERLIN, KYOTO, build


def verify():
    evidence = json.loads(Path(__file__).with_name("taisu_evidence.json").read_text(encoding="utf-8"))
    vectors = evidence["methods"]["cn.taisu"]["source_vectors"]
    assert len(vectors) == len({item["id"] for item in vectors}) == 14
    for vector in vectors:
        assert vector["source"] in evidence["sources"]
        result = build("cn.taisu", vector["inputs"])
        assert result["independent_outcome"] is None
        assert all(result[key] == value for key, value in vector["expected"].items()), vector["id"]
        assert result["extent_juan"] == (2 if result["edition"] == BERLIN else 7)
    invalid = [
        ("cn.other", {"edition": BERLIN, "entry": "寸"}),
        ("cn.taisu", {"edition": "黄帝内经太素", "entry": "上卷"}),
        ("cn.taisu", {"edition": BERLIN, "entry": "卷七"}),
        ("cn.taisu", {"edition": KYOTO, "entry": "清"}),
        ("cn.taisu", {"edition": BERLIN, "entry": "寸", "pulse_bpm": 80}),
        ("cn.taisu", {"edition": BERLIN, "entry": "关", "observed_outcome": "已经发生"}),
        ("cn.taisu", {"edition": BERLIN, "entry": []}),
        ("cn.taisu", {"entry": "尺"}),
    ]
    for method, inputs in invalid:
        try:
            build(method, inputs)
        except ValueError:
            continue
        raise AssertionError("应拒绝未收录的输入")
    first = build("cn.taisu", {"edition": BERLIN, "entry": "寸"})
    first["position_names"].clear()
    assert build("cn.taisu", {"edition": BERLIN, "entry": "寸"})["position_names"] == ["寸", "关", "尺"]
    return {"ok": True, "status": "passed", "source_vectors": len(vectors),
            "source_volumes_berlin": 2, "source_volumes_kyoto": 7,
            "invalid_inputs_rejected": len(invalid), "independent_observation_records": 0,
            "new_scored_event_questions": 0, "paid_model_calls": 0}


if __name__ == "__main__":
    print(json.dumps(verify(), ensure_ascii=False, indent=2))
