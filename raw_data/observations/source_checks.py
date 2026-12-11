"""持有研究材料时生成可公开的六爻图版读数与指纹，不导出原始网页或私人分钟。"""
from pathlib import Path
import argparse, hashlib, json, re
HERE=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def build(study):
    s=study/"sources/github_publication";j=study/"judge/github_publication"
    out={}
    def add(case, fingerprint, facts=None):
        if not fingerprint:return
        assert re.fullmatch(r"[a-f0-9]{64}",fingerprint)
        row=out.setdefault(case,{})
        if "source_chart_sha256" in row:assert row["source_chart_sha256"]==fingerprint
        row["source_chart_sha256"]=fingerprint
        if facts:row.setdefault("additional_reported_fields",{}).update(facts)
    for r in read(s/"time_transfers/sources.json"):
        if r["source_method"]=="liuyao":
            add(r["source_case"],r["citations"].get("source_chart_sha256"))
    for case,r in read(s/"time_transfers/source_clock_supplement.json").items():
        add(case,r["source_image_sha256"],{"lunar_month_day_numbers":r["header_lunar_month_day"]})
    for case,r in read(j/"new_independent/evidence.json").items():
        if "original_image" not in r:continue
        f=r["full_source_evidence"]
        add(case,r["original_image"]["sha256"],{k:f[k] for k in ("moving","empty","lunar_day_text","aux") if f.get(k) is not None})
    for case,r in read(j/"extra_liuyao/evidence.json").items():
        add(case,r["local_evidence"]["original_chart"]["sha256"])
    for case,r in read(s/"ranked_round_v15_paired/.study/source_readback.json").items():
        add(case,r["source_chart_image_sha256"],{k:r[k] for k in ("moving_positions","casting_as_printed","lunar_month_day_as_printed") if r.get(k) is not None})
    newer=read(j/"ranked_next_after_v16/evidence.json")
    assert list(newer)==["RWCE2130AFE1E3"]
    # 裁切检查图的字节可能不同于完整原盘，单独标记。
    check=j/"ranked_next_after_v16/inspection/case_board.png"
    out["RWCE2130AFE1E3"]={"inspected_chart_copy_sha256":hashlib.sha256(check.read_bytes()).hexdigest()}
    historical_file=s/"native_cases_after_v14/geomancy/public/cases.json"
    archived=next(r for r in read(historical_file) if r["case_id"]=="RAM-N04")["chart"]
    published=read(HERE.parents[1]/"supplements/west-african-geomancy/data/is.raml/EV-C87D6A52B4.json")["chart"]
    assert [x["marks"] for x in published["houses"]]==[x["marks"] for x in archived["houses"]]
    out["EV-C87D6A52B4"]={
        "research_transcription_file_sha256":hashlib.sha256(historical_file.read_bytes()).hexdigest(),
        "recorded_mother_names":archived["mother_names_in_source_order"],
    }
    return (json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("study_root",type=Path);p.add_argument("--check",action="store_true")
    args=p.parse_args();out=HERE/"source_checks.json";data=build(args.study_root)
    if args.check:
        if out.read_bytes()!=data:raise SystemExit("读数或来源指纹有变")
    else:out.write_bytes(data)
