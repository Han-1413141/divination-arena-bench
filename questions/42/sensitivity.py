"""How many recorded-number chart fields change under explicit alternative assumptions?"""
from collections import Counter
import argparse
import json
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from field_round42.plates import kp,read,restore,require,mean_offset

def attributes(packet):
    features={}
    for stem,entries in (
        ("cusps",[(str(c["house"]),c) for c in packet["cusps"]]),
        ("bodies",packet["grahas"].items()),
    ):
        for name,data in entries:
            for key in ("sign_lord","star_lord","sub_lord","sub_sub_lord"):
                features[stem+"."+name+"."+key]=data[key]
            if stem=="bodies":
                features[stem+"."+name+".house"]=data["house"]
    assert len(features)==12*4+9*5
    ruling=packet["ruling_planet_inputs"]["actual_ascendant"]
    for field in ("sign_lord","star_lord","sub_lord","sub_sub_lord"):
        features["clock.asc."+field]=ruling[field]
    return features

def difference(a,b):
    return sorted(k for k,v in a.items() if v!=b[k])

def report():
    data={}
    for row in read("cases.json")+read("timing/cases.json"):
        chart=row["chart"]
        if not chart.get("estimated"):
            continue
        original,assumptions=restore(chart["basis"],chart.get("stated_latitude"))
        a=attributes(kp.build(original))
        shifts={}
        if "ayanamsa_arcsec" in assumptions:
            shifts["alternative_offset_plus_73_seconds"]={"ayanamsa_arcsec":original["ayanamsa_arcsec"]+73}
        for dim in ("latitude","longitude"):
            if dim in assumptions:
                for sign in (-1,1):
                    shifts[dim+("+" if sign>0 else "-")+"0.05"]={dim:original[dim]+sign*.05}
        data[row["case_id"]]={}
        for variation,modify in shifts.items():
            b=attributes(kp.build(dict(original,**modify)))
            changed=difference(a,b)
            data[row["case_id"]][variation]=changed
    summary={}
    for prefix in ("alternative_offset","latitude","longitude",""):
        matched=[{k for variant,cols in values.items() if variant.startswith(prefix) for k in cols}
                 for values in data.values() if any(v.startswith(prefix) for v in values)]
        require(matched,"No cases for this type of perturbation")
        primary=[[k for k in diff if not k.startswith("clock.")]for diff in matched]
        summary[prefix or "any"]=dict(
            eligible=len(matched),any_numbered_change=sum(bool(v) for v in primary),
            any_clock_ascendant_change=sum(any(k.startswith("clock.") for k in v) for v in matched),
            any_numbered_house_change=sum(any(k.endswith(".house") for k in v) for v in primary),
            any_numbered_sub_lord_change=sum(any(k.endswith(".sub_lord") for k in v) for v in primary),
            median_changed_numbered_fields=median(len(v) for v in primary))
    require(len(data)==28 and summary["alternative_offset"]["eligible"]==23 and
            summary["latitude"]["eligible"]==15 and summary["longitude"]["eligible"]==16,
            "Unexpected estimate count")
    require(mean_offset("2000-01-01T00:00:00+00:00")==85537 and
            mean_offset("2025-01-01T00:00:00+00:00")==86794 and
            mean_offset("2026-01-01T00:00:00+00:00")==86844, "Ayanamsa table changed")
    return dict(affected=data,summary=summary,estimate_count=28,
                comparisons=sum(map(len,data.values())),numbered_fields=93,clock_ascendant_fields=4)

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--save-new",action="store_true")
    args=cli.parse_args()
    output=report()
    if args.save_new:
        with (HERE/"sensitivity.json").open("xb") as f:
            f.write((json.dumps(output,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode())
    else:
        require(output==read("sensitivity.json"),"The sensitivity record has changed")
    print(output["summary"])
