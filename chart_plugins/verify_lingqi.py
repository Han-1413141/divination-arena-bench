"""Offline structural tests. These 4,096 face patterns are never counted as events."""
import itertools
import math
from collections import Counter
from . import build
from .lingqi_table import index, reading


def verify():
    observed = Counter()
    for faces in itertools.product((0, 1), repeat=12):
        groups = {k:list(faces[i:i+4]) for i,k in ((0,"upper"),(4,"middle"),(8,"lower"))}
        values = tuple(map(sum, groups.values()))
        actual = build("lingqi_jing", {"marked_faces": groups})["chart"]
        assert actual["reading"] == reading(values)
        observed[values] += 1
    assert len(observed) == 125 and set(index()) == set(observed)
    assert {x["name"] for x in index().values()} and len({x["name"] for x in index().values()}) == 125
    for counts, times in observed.items():
        assert times == math.prod(math.comb(4, x) for x in counts)
        chart = build("lingqi_jing", {"counts_upper_middle_lower":list(counts)})["chart"]
        result = chart["reading"]
        assert tuple(p["visible"] for p in result["positions"]) == counts
        assert tuple(p["covered"] for p in result["positions"]) == tuple(chart["unmarked_counts"])
        assert (result["number"] is None) == (sum(counts) == 0) == chart["all_unmarked"]
        assert len(result["vacant"]) == counts.count(0)
        for item in result["pairs"]:
            assert (item["polarity_relation"] is None) == any(
                v in result["vacant"] for v in item["positions"])
    examples = {(1,1,1): (1, "大通"), (2,2,3):(23,"昌吉"), (4,4,2):(62,"阴长"),
                (4,4,3):(63,"遁世"), (1,1,0):(65,"苦节"), (0,3,1):(89,"福利"),
                (1,0,2):(98,"粗谐"), (0,1,0):(117,"发阳"), (0,0,4):(124,"送终"),
                (0,0,0):(125,"纯阴镘")}
    for triple, (slot, name) in examples.items():
        got = reading(triple)
        assert got["slot"] == slot and got["name"] == name+"卦"
    assert reading((0,3,1))["image"] == "元亨之象"
    assert reading((0,0,0))["attribute_as_listed"] is None
    invalid = [{"counts_upper_middle_lower": x} for x in ([True,0,0], [4,5,1], [0,0,-1], [1,2], [2,0,1.0])]
    invalid += [{"marked_faces":{"upper":[1], "middle":[0]*4,"lower":[0]*4}},
                {"counts_upper_middle_lower":[1,1,1],"gold":"x"},
                {"counts_upper_middle_lower":[1,1,1],"marked_faces":{}}]
    for item in invalid:
        try:
            build("lingqi_jing", item)
        except ValueError:
            continue
        raise AssertionError("Invalid chart was admitted")
    print("Face patterns", sum(observed.values()), "states", len(observed),
          "witnesses", len(examples), "rejected", len(invalid))


if __name__ == "__main__":
    verify()
