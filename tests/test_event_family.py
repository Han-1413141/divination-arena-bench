"""用本版真实案例检查按法、按案的盘面查询。"""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from method_support.event_family import SECTIONS, explain_unit, guide
from paired import Paired


class EventFamilyTests(unittest.TestCase):
    def test_each_method_has_bound_documents(self):
        for method in SECTIONS:
            case = ("X018532E77F" if method=="liuyao" else "LC10" if method=="qimen"
                    else next(iter(Paired(method).index)))
            with self.subTest(method=method,case=case):
                report=guide(method,case,"all")
                self.assertEqual((report["method"],report["case_id"]),(method,case))
                self.assertTrue(report["field_meanings"])
                self.assertEqual(report["facts"]["topics"],guide(method,case)["facts"])
                self.assertNotIn("form",report["facts"])

    def test_native_liuyao(self):
        case="X018532E77F"
        self.assertEqual(guide("liuyao",case,"shi_ying","世")["facts"]["position"],6)
        self.assertEqual(guide("liuyao",case,"line",1)["facts"]["ganzhi"],"戊寅")
        self.assertEqual(guide("liuyao",case,"six_spirits",1)["facts"]["six_spirit"],"青龙")
        self.assertEqual(guide("liuyao",case,"kin","子孙")["facts"]["element"],"木")
        self.assertEqual(guide("liuyao","X045C2B654D","hidden",1)["facts"][0]["fly_ganzhi"],"乙未")

    def test_two_qimen_forms(self):
        self.assertEqual(guide("qimen","LC10","palace","坎宫")["facts"]["star"],"天柱")
        self.assertEqual(guide("qimen","QM099B2A124296","palace","1")["facts"]["star"],"天英")
        self.assertEqual(guide("qimen_time","NX13826606EAA3","palace","坎")["facts"]["star"],"天冲")

    def test_yi_and_meihua(self):
        case="EX1060EFE87AF5"
        self.assertEqual(guide("yizhan",case,"hexagrams","base")["facts"]["full_name"],"山水蒙")
        self.assertEqual(guide("yilin",case,"pair")["facts"]["hexagram_pair_numbers"],[4,41])
        self.assertTrue(guide("yilin",case,"verse","reference_passage")["facts"])
        self.assertEqual(guide("xiaochengtu",case,"palace",1)["facts"]["sky"],"坎")
        self.assertIsNone(guide("xiaochengtu",case,"palace",5)["facts"])
        self.assertEqual(guide("meihua_single",case,"roles","use")["facts"]["element"],"水")
        self.assertEqual(guide("meihua_time","NX13826606EAA3","roles","base_relation")["facts"],"用克体")

    def test_liuren_and_taiyi(self):
        case="NX13826606EAA3"
        self.assertEqual(guide("daliuren",case,"transmission","初")["facts"]["branch"],"午")
        self.assertEqual(guide("daliuren",case,"lesson",1)["facts"]["upper"],"酉")
        self.assertEqual(guide("daliuren",case,"heaven_earth","子")["facts"]["heaven"],"戌")
        self.assertEqual(guide("xiaoliuren",case,"landing","hour_palace")["facts"],"赤口")
        self.assertEqual(guide("taiyi","EX3910608B7591","station","子")["facts"]["spirit"],"地主")
        disputed=Paired("taiyi").unit("EX3910608B7591")
        disputed["chart"]["source_check"]["formal_core_chart_blocked"]=True
        self.assertEqual(list(explain_unit(disputed,"taiyi","EX3910608B7591")["facts"]),["source_check"])
        with self.assertRaises(ValueError):
            explain_unit(disputed,"taiyi","EX3910608B7591","all")

    def test_isolation_and_bad_selectors(self):
        unit=Paired("daliuren").unit("NX13826606EAA3")
        for method,case in [("liuyao",unit["case_id"]),("daliuren","X018532E77F")]:
            with self.assertRaises(ValueError):
                explain_unit(unit,method,case,"all")
        for args in [("liuyao","LC10"),("liuyao","../manifest.json"),("daliuren",unit["case_id"],"lesson",0),
                     ("liuyao","X018532E77F","line",-1),("daliuren",unit["case_id"],"all","extra")]:
            with self.assertRaises(ValueError):
                guide(*args)


if __name__=="__main__":
    unittest.main()
