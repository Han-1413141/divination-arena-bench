"""馆藏与书例仅核对其实际给出的事实；模拟输入另列。"""
from collections import Counter
from copy import deepcopy
from .records import BASE, METHODS, PLATES, build, lookup, query_record, read_json


def verify():
    fixtures = {"mucem_catalogue":"eu.pendulum","tea_figure2":"eu.tea","coffee_catalogue":"eu.tea",
               "crystal_catalogue":"eu.scry","museum_mirror":"cn.object","body_sections":"cn.body",
               "bone_diagram":"cn.boneface","mole_sections":"cn.mole","voice_clip":"cn.voice",
               "woodblock_13":"cn.medicine_lot","bird_example":"cn.birdlot","rice_kunde":"cn.rice","rice_living":"cn.rice"}
    reports = {}
    material = {}
    checks = []
    def check(key, condition):
        if not condition:raise AssertionError(key)
        checks.append(key)
    def rejected(name,method,d):
        try:build(method,d)
        except (ValueError,KeyError,TypeError):checks.append(name)
        else:raise AssertionError(name)
    for name,method in fixtures.items():
        material[name] = read_json("examples/"+name+".json")
        reports[name] = build(method,material[name])["observation"]
    check("eleven_existing_ids",set(fixtures.values())==set(METHODS) and len(METHODS)==11)
    check("offline_examples",len(reports)==13)
    refs=read_json("reference_records.json")
    check("reference_ids",len({r["id"] for r in refs})==len(refs))
    for name in METHODS:
        check("method_sources_"+name,bool(lookup(name,"sources")) and bool(lookup(name,"references")))
    for code,expected in (("rice_kunde",("小过",3,"豫")),("rice_living",("渐",3,"观"))):
        r=reports[code]
        check(code,(r["base"]["name"],r["changing_line"],r["changed"]["name"])==expected)
    check("trigram_support",reports["rice_kunde"]["base"]["upper"]=="震" and reports["rice_living"]["base"]["upper"]=="巽")
    r=deepcopy(material["rice_kunde"]);r["observation"]={"edition":"th_892","counts":[1,2,3],"dishes":["甲","乙","丙"]}
    check("1080_protocol",build("cn.rice",r)["observation"]["remaining"]==1074)
    r["observation"]={"edition":"wu_yutang","counts":[1,8,6]}
    a=build("cn.rice",r)["observation"]
    check("upper_first_zero",a["base"]["name"]=="否" and a["changing_line"]==6 and a["changed"]["name"]=="萃")
    r["observation"]={"edition":"living_yi","counts":[8,8,6]}
    check("zero_as_last",build("cn.rice",r)["observation"]["base"]["name"]=="坤")
    r["observation"]["counts"]=[0,8,6];rejected("empty_pinch","cn.rice",r)
    check("nmth_25_faces",len(PLATES["plates"])==25)
    check("nmth_149_entries",sum(len(plates) for plates in PLATES["plates"].values())==149)
    check("nmth_89_distinct",len(set().union(*PLATES["plates"].values()))==89)
    for plate,ids in PLATES["plates"].items():
        check("plate_"+plate,all(plate in lookup("cn.medicine_lot","number",str(i))["plate_ids"] for i in ids))
    check("nmth_discontinuous",lookup("cn.medicine_lot","plate","2003.008.0758.0023")["lot_numbers"]==[1,2,3,4,5,13])
    r=deepcopy(material["woodblock_13"]);r["observation"]["lot_number"]=6;rejected("adjacent_unlisted_lot","cn.medicine_lot",r)
    r["observation"]["lot_number"]=13;r["observation"]["text"]="unregistered";rejected("lot_identifiers_only","cn.medicine_lot",r)
    check("tea_original_fig2",reports["tea_figure2"]["marks"][0]=={"symbol":"沙漏","zone":"rim","book_relative_time":"近"})
    for n in (4,6):
        ref=lookup("eu.tea","references",f"tea{n}")[0]
        r=deepcopy(material["tea_figure2"]);r["observation"]["marks"]=ref["marks"]
        check(f"tea_fig{n}_zones",[m["zone"] for m in build("eu.tea",r)["observation"]["marks"]]==(["bottom","side"] if n==4 else ["side","side"]))
    r=deepcopy(material["tea_figure2"]);r["observation"].update(handle_clock_deg=270,marks=[{"symbol":"测试点","zone":"side","clock_deg":180}])
    check("tea_handle_south",build("eu.tea",r)["observation"]["marks"][0]["book_compass_bearing_deg"]==90)
    check("cup_filtered",len(query_record("eu.tea",material["tea_figure2"],"marks","zone","rim"))==1)
    check("coffee_surface",reports["coffee_catalogue"]["surface"]=="saucer" and "book_relative_time" not in reports["coffee_catalogue"]["marks"][0])
    check("mucem_provenance",lookup("eu.pendulum","references","mucem-16079")[0]["catalogued_mass_g"]==20 and reports["mucem_catalogue"]["trials"]==[])
    r=deepcopy(material["mucem_catalogue"]);r["provenance"]["kind"]="test_fixture"
    r["observation"].update(predeclared_labels={"clockwise":"yes"},trials=[{"observed_motion":"clockwise","closed_points_xy":[[0,0],[1,0],[1,1],[0,1],[0,0]]}])
    check("clockwise_path",build("eu.pendulum",r)["observation"]["trials"][0]["net_orientation_y_down"]=="clockwise")
    check("calibration",build("eu.pendulum",r)["observation"]["trials"][0]["operator_code_under_predeclared_labels"]=="yes")
    r["observation"]["trials"][0]["closed_points_xy"].pop();rejected("open_path","eu.pendulum",r)
    check("museum_crystal_without_invented_vision",reports["crystal_catalogue"]["reports"]==[])
    r=deepcopy(material["crystal_catalogue"]);r["observation"]["reports"]=[{"observed":"测试形状","elapsed_seconds":2},{"observed":"第二形状","elapsed_seconds":1}]
    rejected("reverse_chronology","eu.scry",r)
    check("mirror_diam_thickness",[i["millimetres"] for i in reports["museum_mirror"]["dimensions"]]==[157.1625,6.35])
    check("typed_reference_plates",reports["body_sections"]["pose"]=="sitting" and reports["bone_diagram"]["figure_id"]=="枕骨图式" and reports["mole_sections"]["annotations"][0]["annotation_id"]==1)
    r=deepcopy(material["mole_sections"]);r["observation"]["annotations"][0]["xy"]=[1.1,0.5];rejected("invalid_coordinate","cn.mole",r)
    check("voice_archive_duration",reports["voice_clip"]["annotated_duration_ms"]==round(lookup("cn.voice","references","commons-example")[0]["duration_seconds"]*1000))
    r=deepcopy(material["voice_clip"]);r["observation"]["segments"].append({"start_ms":15,"end_ms":18,"label":"pause"});rejected("overlapping_audio","cn.voice",r)
    check("bird_pick_order",[v["card_number"] for v in reports["bird_example"]["draws"]]==[3,12,24])
    r=deepcopy(material["bird_example"]);r["observation"]["ordered_picks"]=[25];rejected("bird_deck_bounds","cn.birdlot",r)
    r["observation"]["ordered_picks"]=[3,3];rejected("replacement_rule","cn.birdlot",r)
    r=deepcopy(material["rice_living"]);r["provenance"]["kind"]="observed_before_outcome";rejected("actual_record_needs_source","cn.rice",r)
    r["provenance"].update(material_sha256="0"*64,recorded_at="2020-05-01T18:01:30");rejected("zoned_time","cn.rice",r)
    for key in ("identity","health","personality","protected_attribute"):
        r=deepcopy(material["body_sections"]);r["observation"][key]="test";rejected("irrelevant_field_"+key,"cn.body",r)
    return {"methods":len(METHODS),"catalogue_and_source_records":len(refs),"source_records_by_method":dict(Counter(r["method"] for r in refs)),
            "examples":dict(Counter(p["provenance"]["kind"] for p in material.values())),
            "checks_passed":len(checks),"check_names":checks,"scored_events":0,"new_model_requests":0,"champion_accuracy":None}
