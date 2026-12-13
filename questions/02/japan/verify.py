"""用已有 bench.py 核对八案，并按首答、改答分别复算人答分母。"""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import hashlib
import json
import subprocess
import sys
ROOT=Path(__file__).resolve().parent
def read(name):return json.loads((ROOT/name).read_bytes())
def require(cond,reason):
    if not cond:raise ValueError(reason)
def main():
    parser=ArgumentParser()
    parser.add_argument("--bench",type=Path,required=True,help="现有 v1.8 的 bench.py")
    args=parser.parse_args()
    cat=read("catalog.json")
    p=ROOT/cat["edition_relative_path"]
    require(hashlib.sha256(p.read_bytes()).hexdigest()==cat["edition_sha256"],"清单变动")
    output=subprocess.run([sys.executable,"-B",str(args.bench.resolve()),"--root",str(p.parent),"verify"],capture_output=True,check=True)
    counts=json.loads(output.stdout)["counts"]
    require((counts["cases"],counts["questions"])==(8,8),"题量不符")
    mf=read("edition/manifest.json");ev={e["case_id"]:e for e in read("records/events.json")}
    obs=read("records/observations.json"); c=read("records/coding.json");ref=read("records/human_summary.json")
    ids={x["id"] for x in mf["cases"]}; require(ids==ev.keys(),"来源案号与题表不符")
    selected={(x["case_id"],int(x["reply_post"].split("/")[-1])) for x in obs if x["selected_for_model"]}
    keyed={(x["case_id"],x["reply_post"]):x["first_state"] for x in c["initial"]}
    require(len(selected)==8 and len(keyed)==len(c["initial"])==27,"参照人数重复或缺失")
    tallies={cid:Counter(state for (k,_),state in keyed.items() if k==cid) for cid in ids}
    for row in ref["by_event"]:
        tally=tallies[row["case_id"]]
        require(tally["correct"]==row["first_single_correct"] and tally["correct"]+tally["incorrect"]==row["first_single_count"] and tally["ambiguous"]==row["additional_non_single"],"逐案分母不符")
    require(sum(v=="correct" for v in keyed.values())==3 and sum(v in ("correct","incorrect") for v in keyed.values())==25 and all(keyed[k]=="incorrect" for k in selected),"首答计分不符")
    final=dict(keyed)
    for change in c["revisions"]:final[change["case_id"],change["original_post"]]=change["final_state"]
    cid="YA-157ACE29"; loc=[v for (k,_),v in final.items() if k==cid]
    require((loc.count("correct"),len(loc)-loc.count("ambiguous"))==(2,4),"改答计分不符")
    orig_mark=read("records/markers.json")
    require({x["case_id"] for x in orig_mark}==ids and all(x["verified_equals_opening_display"] for x in orig_mark),"缺少发题标记核对记录")
    print(json.dumps({"verified_cases":8,"questions":8,"all_first_single":{"correct":3,"n":25},"extra_ambiguous":2,"selected_matched_chart":{"correct":0,"n":8},"site_location_final":{"correct":2,"n":4},"opening_marker_matches_recorded":8,"official_champions":0,"model_attempts":0},ensure_ascii=False))
if __name__=="__main__":main()