"""两个新卷的真实牌序、体系差异及题目隔离回归。"""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
from unittest.mock import patch
import unittest

import assist
import bench
from reference_cards import card_entry, explain_unit, inventory
from reference_cards.marseille import major_table

ROOT=Path(__file__).resolve().parents[1]
SECTIONS={"es":"tarot-spanish-shared-icons","pl":"tarot-polish-shared-text"}
EXPECTED={"es":"081ff0fa995e12ab2d3c54f76083e0531d692f026b5a4a09163cf4c58e2cfef2",
          "pl":"8fd626a3d993986c19e82bc8c3c399c55c10b65dd7b0db0fbf6420097b492ec2"}


def native(code):
    edition=bench.Edition(ROOT/"supplements"/SECTIONS[code])
    assert edition.sha256==EXPECTED[code]
    return [edition.paper(case) for case in edition.index]


def occurrences(result):
    items={}
    for groups in result["by_question"].values():
        for group in groups:
            for card in group["cards"]:
                idx=card["sequence_in_record"]
                if idx in items and items[idx]!=card:raise AssertionError("共同切牌在两问中不同")
                items[idx]=card
    return [items[i] for i in sorted(items)]


class NewDeckTests(unittest.TestCase):
    def test_all_actual_cards_and_orientation(self):
        for code,n,slots,events in (("es",27,6,6),("pl",13,5,4)):
            papers=native(code);self.assertEqual(len(papers),events)
            families=Counter();total=0;questions=0
            for unit in papers:
                with self.subTest(code=code,case=unit["case_id"]):
                    result=explain_unit(unit);cards=occurrences(result)
                    groups=unit["chart"]["positions"]
                    names=[v["name"] if isinstance(v,dict) else v for g in groups for v in g["cards"]]
                    self.assertEqual(names,[c["source_card"] for c in cards])
                    self.assertEqual([c["sequence_in_record"] for c in cards],list(range(1,len(names)+1)))
                    families[cards[0]["deck_family"]]+=1;total+=len(cards);questions+=len(result["by_question"])
                    for entry in cards:
                        self.assertTrue(entry["card_category"] and entry["core_meaning"] and entry["extended_meaning"])
                        self.assertEqual(entry["deck_as_recorded"],unit["chart"]["deck"])
                        self.assertEqual(entry["orientation"],"图标正向" if code=="es" else "未记正逆")
                        self.assertEqual(entry["physical_orientation"],"未另记" if code=="es" else "未记正逆")
                    if len(unit["form"]["questions"])==2:
                        self.assertEqual(len(result["by_question"]["Q1"]),2)
                        self.assertEqual(len(result["by_question"]["Q2"]),2)
                        self.assertEqual(result["by_question"]["Q1"][0],result["by_question"]["Q2"][0])
                        self.assertNotEqual(result["by_question"]["Q1"][1],result["by_question"]["Q2"][1])
            self.assertEqual((total,questions),(n,slots))
            self.assertEqual(families,Counter({"rws":4,"marseille":2} if code=="es" else
                {"rws":1,"golden_dawn_named":1,"unknown":1,"pictorial_key_named":1}))

    def test_marseille_number_and_non_scenic_pips(self):
        for label,zh,n in (("VIII","正义",8),("XI","力量",11),("La Justice","正义",8),
                            ("La Force","力量",11),("Le Mat","愚人",None)):
            card=card_entry("tarot",label,deck="Tarot de Marseille")
            self.assertEqual((card["name_zh"],card["trump_number"]),(zh,n))
        for token,name in (("VIII","力量"),("XI","正义")):
            self.assertEqual(card_entry("tarot",token,deck="Rider–Waite")["name_zh"],name)
        for row in inventory()[0]["tarot"].values():
            ed=card_entry("tarot",row["name_zh"],deck="马赛")
            self.assertTrue(ed["core_meaning"] and ed["image_basis"] and ed["extended_meaning"])
            self.assertNotIn("WAITE",ed["source_ids"])
            if ed["card_category"]=="小阿尔卡那·点数牌":
                self.assertIn("花色",ed["image_basis"])
        card=card_entry("tarot","宝剑九",deck="马赛")
        self.assertEqual(card["pip_value"],9)
        self.assertNotIn("床",str(card))
        rws=next(u for u in native("es") if "韦特" in u["chart"]["deck"])
        ref=deepcopy(rws)
        ref["chart"]["positions"]=[{"position":"牌序","cards":[{"name":"力量","orientation":"图标正向"}]}]
        self.assertEqual(occurrences(explain_unit(ref))[0]["trump_number"],8)

    def test_ignorance_of_later_hints_and_private_store(self):
        unit=native("es")[0]
        expected=explain_unit(unit)
        altered=deepcopy(unit)
        altered["form"]["context"]="WITHHELD-TEST-SENTINEL"
        altered["form"]["questions"][0]["prompt"]="WITHHELD-TEST-SENTINEL"
        altered["chart"]["post_answer_hint"]="WITHHELD-TEST-SENTINEL"
        altered["private_scorebook"]="WITHHELD-TEST-SENTINEL"
        with patch("builtins.open",side_effect=AssertionError("禁止额外读取")),patch.object(Path,"open",side_effect=AssertionError("禁止额外读取")):
            self.assertEqual(explain_unit(altered),expected)
        session=assist.CaseSession(unit["case_id"],"tarot")
        for query in (["scorebook"],["/judge"],["reference","post_answer_hint"],["..","private_scorebook"]):
            with self.assertRaises(bench.BenchError):session.lookup(query)

    def test_cold_reader_accesses_only_packaged_reference_tables(self):
        # 附卷和题包由组织者预先读入。只允许首次加载固定的公开参考表。
        import builtins
        import io
        units=native("es")+native("pl")
        allowed={(ROOT/"reference_cards"/name).resolve() for name in ("tarot_zh.tsv","lenormand_zh.tsv","marseille_majors.tsv")}
        calls=[]
        original_open=io.open
        def checked_open(file,*args,**kwargs):
            path=Path(file).resolve()
            self.assertIn(path,allowed)
            calls.append(path)
            return original_open(file,*args,**kwargs)
        inventory.cache_clear()
        major_table.cache_clear()
        with patch.object(builtins,"open",side_effect=checked_open),patch.object(io,"open",side_effect=checked_open):
            for paper in units:explain_unit(paper)
        self.assertEqual(set(calls),allowed)

    def test_original_100_assisted_inputs(self):
        baseline=bench.read(ROOT/"forms/assisted100.json")
        self.assertEqual((len(baseline["cases"]),sum(len(v["qids"]) for v in baseline["cases"])),(91,100))
        for case in baseline["cases"]:
            self.assertEqual(assist.CaseSession(case["case"],case["method"]).sha256,case["assisted_paper_sha256"],case["case"])


if __name__=="__main__":unittest.main()

