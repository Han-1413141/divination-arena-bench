"""Verify each annex, public question and case cluster against its registered files."""
from collections import Counter
import json
from pathlib import Path
import bench

ROOT=Path(__file__).resolve().parent

def verify():
    base=bench.read(ROOT/"editions.json")
    annex=bench.read(ROOT/"supplements.json")
    cluster_map=bench.read(ROOT/"forms/supplement_clusters.json")
    core_ids={case for spec in base["editions"] for case in bench.Edition(ROOT/spec["root"]).index}
    seen=set()
    clusters=set()
    reports={}
    for spec in annex["editions"]:
        path=(ROOT/spec["root"]).resolve()
        bench.check(path.is_relative_to((ROOT/"supplements").resolve()),"附卷路径超出目录")
        edition=bench.Edition(path)
        bench.check(edition.sha256==spec["manifest_sha256"],"附卷清单摘要不符")
        summary=edition.verify()["counts"]
        bench.check((summary["cases"],summary["questions"])==(spec["cases"],spec["scored_targets"]),"附卷计数不符")
        bench.check(not(seen & edition.index.keys() or core_ids & edition.index.keys()),"同一案号在不同分卷重复")
        inventory={f.resolve() for f in (path/"data").rglob("*.json")}
        bench.check(inventory==edition.paths,"存在未登记的附卷题包")
        groups={cluster_map[c] for c in edition.index}
        bench.check(all(isinstance(g,str) and g.strip() for g in groups),"聚类编号缺失")
        seen.update(edition.index)
        clusters.update(groups)
        reports[spec["root"]]={"case_packets":len(edition.index),"slots":summary["questions"],
                               "clusters":len(groups),"human_condition":spec["level"]}
    bench.check(seen==cluster_map.keys(),"题卷与聚类编号不对应")
    return {"case_packets":len(seen),"scored_slots":sum(r["slots"] for r in reports.values()),
            "clusters":len(clusters),"editions":reports}

if __name__=="__main__":
    print(json.dumps(verify(),ensure_ascii=False,indent=2))
