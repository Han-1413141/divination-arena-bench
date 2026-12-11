"""复核公开校例和帛书60项校表摘要。排盘过程不读此文件。"""
import hashlib
import json
from pathlib import Path

if __package__:
    from .bamboo import SIXTY, build
else:
    from bamboo import SIXTY, build

ROOT=Path(__file__).resolve().parent

def verify():
    if not __debug__:
        raise RuntimeError("校验不能禁用断言")
    methods=json.loads((ROOT/"bamboo_evidence.json").read_text(encoding="utf-8-sig"))["methods"]
    for record in methods["cn.shuzi"]["source_vectors"]:
        chart=build("cn.shuzi",record["inputs"])
        e=record["expected"]
        for cell in ("right_upper","right_lower"):
            assert chart["trigrams"][cell]["trigram_normalized_name"]==e[cell],record["id"]
        assert chart["seasonal_mark"]["observed_at"]==[{"cell":e["marked_cell"],"row_from_top":e["row_from_top"],"number":e["number"]}]
    # 陈睿宏第184页注23给左右列分别自下而上，属同一春例而非又一条题。
    sample=methods["cn.shuzi"]["source_vectors"][0]["inputs"]
    assert sample["right_top_to_bottom"]==list(reversed([6,6,6,1,1,1]))
    assert sample["left_top_to_bottom"]==list(reversed([1,1,8,6,1,1]))
    unknown=build("cn.shuzi",dict(sample,left_top_to_bottom=[1,1,6,None,1,1]))
    assert unknown["trigrams"]["left_lower"]["trigram_normalized_name"] is None
    assert unknown["seasonal_mark"]["presence"] is None
    for record in methods["cn.xingde"]["source_vectors"]:
        inp=record["inputs"]
        got=build("cn.xingde",inp)
        e=record["expected"]
        assert (got["xing"]["element"],got["de"]["element"])==(e["xing"],e["de"]),record["id"]
        if "index" in e:assert (got["cycle_index"],got["diagram_ziwu_label"])==(e["index"],e["ziwu"])
        else:assert got["line"]==e["line"]
    lines=[]
    for year in SIXTY:
        c=build("cn.xingde",{"edition":"yinyang_wuxing_b_dayou","taiyin_year":year})
        lines.append("|".join((str(c["cycle_index"]),c["xing"]["element"],c["de"]["element"],c["diagram_ziwu_label"])))
    # 摘要独立由高、程表一两个跨页表格的列题和单元格抽取，按行内序号排序。
    # 仅核序号、刑位、德位、子午；不把规范化干支年名计入原字形校验。
    result_hash=hashlib.sha256("\n".join(lines).encode("utf8")).hexdigest()
    assert result_hash=="550871d90e6b510725c808ee15960b9c4ff4fdc91fd1602acdd64c3f1c2bb580",result_hash
    for index,day in enumerate(SIXTY):
        for term,branches in (("冬至","子午"),("夏至","卯酉")):
            c=build("cn.xingde",{"edition":"xingde_b_solstice_gao_cheng","solstice":term,"solstice_day":day})
            delta=c["days_after_solstice"]
            assert 0<=delta<=5 and c["sexagenary_day"]==SIXTY[(index+delta)%60]
            assert c["sexagenary_day"][1] in branches
            assert not any(SIXTY[(index+k)%60][1] in branches for k in range(delta))
    for m,inputs in [("cn.shuzi",{**sample,"outcome":"无效"}),
                 ("cn.shuzi",{**sample,"right_top_to_bottom":[True]*6}),
                 ("cn.shuzi",{**sample,"left_top_to_bottom":[7]*6}),
                 ("cn.xingde",{"edition":"xingde_a_text","year_as_written":12}),
                 ("cn.xingde",{"edition":"yinyang_wuxing_b_dayou","taiyin_year":"甲丑"}),
                 ("cn.xingde",{"edition":"xingde_b_solstice_gao_cheng","solstice":"冬至","solstice_day":"辛午"})]:
        try:build(m,inputs)
        except ValueError:pass
        else:raise AssertionError("非法输入被接受")
    return {"ok":True,"status":"passed","shuzi_section_2_source_examples":4,"xingde_a_sourced_year_records":4,
            "yinyang_wuxing_b_chart_rows_verified":len(lines),"xingde_b_solstice_boundary_tests":120,
            "table_field_sha256":result_hash,"new_scored_event_questions":0,"model_requests":0}

if __name__=="__main__":print(json.dumps(verify(),ensure_ascii=False,indent=2))
