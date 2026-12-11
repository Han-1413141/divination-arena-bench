"""Audit published software labels and enumerate the convention's finite output space."""
import argparse
import hashlib
import itertools
import json
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from calculate import CYCLE, ZODIACS, calculate, month_compatible, hour_compatible, require
ANIMALS=dict(zip("rat ox tiger rabbit dragon snake horse sheep monkey rooster dog pig".split(),ZODIACS))
SAMPLE_SHA256="2e81715f9b698604ae78b2ff571eaa48494ccc08af0c4eb032e63c056ba6e397"

def census(pairs):
    bases, sequences, distinct_ids, n = set(), set(), set(), 0
    for year, month in pairs:
        result=calculate(year,month,{})
        bases.add(result["base"])
        sequences.update(tuple(row) for row in result["conditional_section_ids"])
        distinct_ids.update(result["ke_ids"])
        n+=1
    return {"year_month_pairs":n, "distinct_base_numbers":len(bases),
            "distinct_six_index_sequences":len(sequences),"distinct_section_numbers":len(distinct_ids)}

def check_sample(path):
    raw=path.read_bytes()
    require(hashlib.sha256(raw).hexdigest()==SAMPLE_SHA256,"样本指纹与固定提交不符")
    rows=[json.loads(line) for line in raw.splitlines()]
    sums={"rows":len(rows),"gua":0,"base":0,"eight_candidates":0,"kin_selector":0,"six_number_rows":0,
          "six_number_decisions":0,"compatible_year_month":0,"compatible_day_hour":0,"both_constraints":0}
    used_bases=set()
    seen_outputs=set()
    for row in rows:
        p=row["pillars"];q=row["qin"];m=row["meta"]
        require(m["template"]=="nineteen_lut_v1","样本模板不一致")
        kin={k:(v if k=="brothers" else ANIMALS[v]) for k,v in q.items()
             if k in ("father_zodiac","mother_zodiac","brothers","spouse_zodiac")}
        chart=calculate(p["year"],p["month"],kin)
        for label, observed, expected in (("gua",chart["gua"],m["gua"]),("base",chart["base"],m["base"]),
             ("eight_candidates",chart["ke_ids"],m["ke_ids"]),("kin_selector",chart["selected_index_zero_based"],m["true_ke_index"]),
             ("six_number_rows",chart["selected_section_ids"],m["verse_ids"])):
            sums[label]+=observed==expected
        sums["six_number_decisions"]+=sum(a==b for a,b in zip(chart["selected_section_ids"],m["verse_ids"]))
        ym=month_compatible(p["year"],p["month"]);dh=hour_compatible(p["day"],p["hour"])
        sums["compatible_year_month"]+=ym;sums["compatible_day_hour"]+=dh;sums["both_constraints"]+=ym and dh
        used_bases.add(m["base"]);seen_outputs.add(tuple(m["verse_ids"]))
    sums["distinct_base_numbers_in_sample"]=len(used_bases)
    sums["distinct_six_number_sequences_in_sample"]=len(seen_outputs)
    require(all(sums[k]==len(rows) for k in ("gua","base","eight_candidates","kin_selector","six_number_rows")),"算法与公开行不完全一致")
    return sums

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample",type=Path,help="optional upstream sample.jsonl")
    args=parser.parse_args()
    output={"uniform_jiazi_pair_domain":census(itertools.product(CYCLE,repeat=2)),
            "calendar_compatible_pair_domain":census((y,m) for y,m in itertools.product(CYCLE,repeat=2) if month_compatible(y,m))}
    if args.sample:
        output["public_sample_numeric_replay"]=check_sample(args.sample)
    print(json.dumps(output,ensure_ascii=False,indent=2))
