"""从既有的匿名题包、同案观测抄录及其承诺生成各术数的事前事实数据。"""
from hashlib import sha256
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TABLE = HERE / "cases.jsonl"
SUMMARY = HERE / "coverage.json"


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def choose(value, fields):
    return {key: value[key] for key in fields if key in value}


def safe_casts(chart):
    # 完整题包还含查词程序生成的诗节、词义及牌义，均不进入观测表。
    return {key: ([{"subject": s["subject"], "draws": [rune(r) for r in s["draws"]]} for s in spread]
                  if key == "related_casts" else
                  {**choose(spread, ("layout",)), "draws": [rune(r) for r in spread["draws"]]})
            for key, spread in chart.items()}


def rune(row):
    return choose(row, ("position", "role", "source_spelling", "name", "orientation", "orientation_in_source",
                        "orientation_as_recorded", "rune", "rune_as_recorded", "option"))


def cards(chart):
    # 不输出牌义资料、原作答者的解释或任何结局。各刊本用的键名有所不同。
    allowed = {"spread", "cards", "groups", "positions", "deck", "orientation", "orientation_as_published",
               "source_representation", "by_question", "deck_as_recorded","cards_in_source_order",
               "cards_in_order", "position_meanings_as_recorded","additional_cards","orientation_note",
               "position_meanings","layout","bottom_card","final_card","order","draw_type","position_note",
               "牌组","莱德–韦特塔罗","雷诺曼塔罗","正逆位","所问元素","按原问顺序","按原记录的牌序"}
    def filter_tree(obj):
        if isinstance(obj,list):
            return [filter_tree(v) for v in obj]
        if isinstance(obj,dict):
            return {k:filter_tree(v) for k,v in obj.items()
                    if k not in {"用途的合成牌", "quintessence_as_reported","card_reference",
                                 "gloss_type","lexical_gloss","input_note"}}
        return obj
    if "cards" in chart or "positions" in chart:
        return filter_tree(choose(chart,allowed))
    raw=chart.get("by_question",chart)
    return {q:filter_tree(choose(row,allowed)) for q,row in raw.items()}


def build():
    rows=[]
    card_methods={"tarot","petit_lenormand","oracle_cards"}
    sources=read(HERE/"source_checks.json")
    event_groups=read(ROOT/"forms/supplement_clusters.json")
    for registry in ["editions.json","supplements.json"]:
        for edition in read(ROOT/registry)["editions"]:
            directory=ROOT/edition["root"]
            manifest=directory/"manifest.json"
            assert digest(manifest)==edition["manifest_sha256"]
            for item in read(manifest)["cases"]:
                case=item["id"]
                source=directory/item["path"]
                assert digest(source)==item["sha256"]
                unit=read(source)
                method=unit["method"]; chart=unit["chart"]
                assert case==unit["case_id"] and method==item["method"]
                row={"case_id":case,"event_group":event_groups.get(case,case),"method":method,
                     "question_ids":item["qids"],"printed_question_ids":[q["id"] for q in unit["form"]["questions"]],
                     "unit_path":source.relative_to(ROOT).as_posix(),"unit_sha256":item["sha256"],
                     "manifest_sha256":edition["manifest_sha256"]}
                reported={}; derived={}; limits=[]; unknown=[]; refs=[]
                if method=="liuyao":
                    boards=chart if isinstance(chart,list) else [{"chart":chart}]
                    reported["castings"]=[]
                    moving=[]
                    for board in boards:
                        board_chart=board["chart"]
                        reported["castings"].append({**choose(board,("side",)),
                            **choose(board_chart["input"],("base_hex","changed_hex","year","month_ganzhi","day_ganzhi","hour"))})
                        moving.append(board_chart["moving_positions"])
                    derived["moving_positions_from_hexagrams"]=moving
                    unknown.append("每次掷钱的各面或揲蓍的逐步计数。")
                    relative=Path("paired/yizhan")/(case+".json")
                    paired=read(ROOT/relative)
                    obs=paired.get("calendar",{}).get("source_time_observations",{})
                    extra=choose(obs,("civil_datetime_as_printed","lunar_month_day_as_printed",
                                        "xun_empty_as_printed","auxiliary_markers_as_printed"))
                    extra={k:v for k,v in extra.items() if v is not None}
                    if extra:reported["additional_source_fields"]=extra
                    casting=paired.get("casting",{}).get("original_cast_method_as_printed")
                    if casting:reported["cast_method"]=casting
                    if not casting:limits.append("逐次取卦流程没有在本表中得到证实。")
                    if "civil_datetime_as_printed" not in extra:
                        limits.append("本条未公开经核对的具体起卦分钟。不能由四柱反推唯一日期。")
                    refs.append({"path":relative.as_posix(),"sha256":digest(ROOT/relative)})
                    if case in sources:
                        row["source_check"]=sources[case]
                elif method=="qimen":
                    cal=chart.get("calendar",chart)
                    reported["reference_chart_header"]=choose(cal,("clock","source_true_solar_local","calendar_ganzhi",
                        "year_month_day_hour","longitude_east","lunar_date","solar_term","yuan","dun","ju","source_method",
                        "method","zhi_fu","zhi_shi","chief_star","chief_star_palace","chief_door","chief_door_palace",
                        "location_note","clock_basis"))
                    reported["reference_palaces"]=[choose(p,("palace","sky_god","star","sky_stem","door",
                                                              "earth_stem","earth_god","hidden_stem")) for p in chart["palaces"]]
                    limits.append("地点和经度须按表头注明的时基理解；排盘软件经度设置不表示当事人所在地。")
                    unknown.append("每位现场参赛者是否使用这一参考盘及其个人软件设置。")
                elif method=="yizhan_recorded":
                    casting=chart["casting"]
                    reported.update(base_name=casting["base"]["name"],moving_positions=casting["moving_positions"],
                                    **choose(chart["calendar"],("announced_date_jst","reply_date_jst")))
                    derived.update(changed_name=casting["changed"]["name"],equivalent_six_values=casting["six_values"])
                    unknown.extend(["实际投卦时刻。","每次投掷的各面或揲蓍步骤。"])
                elif method=="western_horary":
                    basis=chart["起盘依据"];loc=chart.get("取盘",{})
                    origin=chart["地点精度"]
                    reported.update(local_civil_time=basis["local_datetime"][:19],
                                    city=loc.get("地名","莫斯科"),coordinate_basis=origin)
                    coord={"latitude":basis["latitude"],"longitude":basis["longitude"]}
                    if "原帖经纬度" in origin:reported["coordinates_as_decimal_degrees"]=coord
                    else:
                        derived["city_representative_coordinates"]=coord
                        limits.append("地点只给到城市；重排使用城市代表坐标。")
                    derived.update(utc=basis["utc"],iana_time_zone=basis.get("site_timezone"))
                    unknown.append("具体建筑物的位置及原作者未明示的分宫选择。")
                    limits.append("当地钟表以公开题包的 ISO 格式表示，尾随零秒不证明原件有秒级精度。")
                elif method=="daliuren_recorded":
                    reported.update(choose(chart,("公历当地时刻","原记四柱","原记月将","原记旬空")))
                    reported["heaven_earth"]=[choose(p,("earth","heaven","general")) for p in chart["heaven_earth"]]
                    reported["lessons"]=[choose(p,("n","lower","upper","general")) for p in chart["lessons"]]
                    reported["transmissions"]=[choose(p,("n","index","stage","branch","general","kin","hidden_stem","dun_gan")) for p in chart["transmissions"]]
                    if chart.get("可复算组合"):derived["matching_reconstruction_profiles"]=chart["可复算组合"]
                    unknown.append("原作者采用的精确排课流派。")
                elif method=="is.raml":
                    names=chart.get("mother_names_in_source_order") or sources.get(case,{}).get("recorded_mother_names")
                    if case in sources:row["source_check"]=sources[case]
                    if names:
                        reported["mother_names_in_source_order"]=names
                        derived["mother_marks_from_names"]=[h["marks"] for h in chart["houses"][:4]]
                    else:
                        reported["four_mothers"]=[h["marks"] for h in chart["houses"][:4]]
                    limits.append("点串为统一自上至下的四行记法。其余十二宫可重排，未作为当时观察结果收录。")
                    unknown.append("原始点画过程和每次落点。")
                elif method=="runes":
                    reported["casts"]=safe_casts(chart)
                    unknown.append("投符动作和独立的实际取符时刻。")
                    if any(x in str(reported["casts"]) for x in ("未标","未记","unmarked","未注明")):
                        limits.append("未注明朝向的符保留未标状态；标注逆位与未标记分开。")
                elif method in card_methods:
                    reported["spread"]=cards(chart)
                    shared={"lenormand-ranked","lenormand-common","lenormand-early","lenormand-late","tarot-polish-shared-text","tarot-spanish-shared-icons"}
                    condition=("common_spread" if directory.name in shared else "selected_participant_draw")
                    row["spread_condition"]=condition
                    qchart=chart.get("by_question",chart)
                    for k,v in qchart.items():
                        if isinstance(v,dict) and "quintessence_as_reported" in v:
                            derived.setdefault("participant_reported_composite_card",{})[k]=v["quintessence_as_reported"]
                        if isinstance(v,dict) and "莱德–韦特塔罗" in v and "用途的合成牌" in v["莱德–韦特塔罗"]:
                            derived.setdefault("participant_reported_composite_card",{})[k]=v["莱德–韦特塔罗"]["用途的合成牌"]
                    unknown.append("洗牌、切牌、未显示牌和实际抽取过程。")
                    limits.append("字段转录公开列牌或图标，牌名可作中文规范化。各牌方向只依原记号，图示方向限于图标。")
                else:raise ValueError(method)
                row.update(reported=reported,derived=derived,partial=limits,unknown=unknown)
                if method=="runes":row["spread_condition"]="selected_participant_draw"
                if refs:row["additional_packet_sources"]=refs
                rows.append(row)
    assert len(set(r["case_id"] for r in rows))==len(rows)
    ordered=sorted(rows,key=lambda r:r["case_id"])
    def count(group):
        return {"case_packets":len(group),"scored_slots":sum(len(r["question_ids"]) for r in group),
                "event_groups":len({r["event_group"] for r in group}),
                "with_reported_fields":sum(bool(r["reported"]) for r in group),
                "with_derived_fields_in_this_table":sum(bool(r["derived"]) for r in group)}
    result={"schema":"divination.raw-observations/1","source_dataset":"1.8.0","total":count(rows),
            "by_original_method":{k:count([r for r in rows if r["method"]==k]) for k in sorted({r["method"] for r in rows})}}
    return ordered,result


def files():
    rows,summary=build()
    table="".join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n" for r in rows).encode()
    summary["observations_sha256"]=sha256(table).hexdigest()
    return {TABLE:table,SUMMARY:(json.dumps(summary,ensure_ascii=False,indent=2)+"\n").encode()}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check",action="store_true")
    args=cli.parse_args()
    for path,content in files().items():
        if args.check:
            if path.read_bytes()!=content:raise SystemExit("与冻结数据不一致: "+path.name)
        else:path.write_bytes(content)
    print(json.dumps(read(SUMMARY)["total"],ensure_ascii=False))
