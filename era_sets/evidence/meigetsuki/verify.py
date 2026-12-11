"""Verify the research source packet; no revealed answer or judge data required."""
import argparse,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
def read(name):
    return json.loads((HERE/name).read_bytes())
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def require(ok,reason):
    if not ok:raise ValueError(reason)
def verify(frame,case):
    for name,expected in read("PUBLIC_FILES.json").items():
        require(Path(name).name==name and digest(HERE/name)==expected,name)
    sources=read("sources.json");observations=read("field_provenance.json")
    require(len(observations["chart_fields"])==32 and observations["new_scored_items"]==0,"field count")
    require(sources["rights"]["volume_label"]=="pdm" and sources["modern_lecture"]["p23_date_character"]=="ニ U+30CB","catalogue")
    recorded=sources["public_image_crops"]
    require(len(recorded)==3 and all(digest(HERE/n)==v["sha256"] for n,v in recorded.items()),"image file")
    if frame:
        from PIL import Image
        require(digest(frame)==sources["frames"][0]["image_sha256"],"full frame SHA-256")
        with Image.open(frame) as im:
            for name,details in recorded.items():
                with Image.open(HERE/name) as crop:
                    expected=im.crop(details["bbox_left_top_right_bottom_exclusive"])
                    require(crop.mode==expected.mode and crop.size==expected.size and crop.tobytes()==expected.tobytes(),name)
    if case:
        require(digest(case)==observations['frozen_case_file_sha256'],"case SHA-256")
    return {"pdm_source_clips":len(recorded),"mapped_chart_fields":32,"new_scored_items":0,"original_pixels_checked":bool(frame),"external_form_bytes_checked":bool(case)}
if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--frame90",type=Path);ap.add_argument("--case",type=Path)
    args=ap.parse_args()
    print(json.dumps(verify(args.frame90,args.case),ensure_ascii=False,indent=2))

