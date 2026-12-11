"""边界测试、卦对往返及在公开仓库重新计算的结构验证。"""
import json
import unittest

from verify_release import ROOT, verify
from yi_rules import BITS, KING_WEN, from_line_values, from_positions, lunar_time, rebuild, rebuild_native


class PublicRulesTests(unittest.TestCase):
    def test_all_4096_hexagram_pairs_roundtrip(self):
        self.assertEqual(set(KING_WEN),set(BITS))
        for base in BITS.values():
            for target in BITS.values():
                values=[(7 if a=="1" else 8) if a==b else (9 if a=="1" else 6) for a,b in zip(base,target)]
                self.assertEqual(from_line_values(values),(base,target))
                positions=[i for i,val in enumerate(values,1) if val in (6,9)]
                self.assertEqual(from_positions(base,positions),(base,target))
                self.assertEqual(rebuild(base,target)["line_values"],values)

    def test_known_small_chart_and_mutual(self):
        sample=rebuild("中孚","既济")
        self.assertEqual(sample["line_values"],[7,9,6,8,7,9])
        self.assertEqual(sample["nuclear"]["name"],"颐")
        cells=sample["xiaochengtu"]["cells"]
        self.assertEqual({k:c["sky"] for k,c in cells.items()},
                         {"1":"兑","2":"震","3":"坎","4":"艮","6":"坎","7":"离","8":"离","9":"巽"})
        self.assertIsNone(sample["xiaochengtu"]["center"])
        self.assertIsNone(sample["meihua_single"])

    def test_single_line_and_pure_hexagram_exception(self):
        sample=rebuild("乾","姤","辰")
        self.assertEqual(sample["nuclear"]["name"],"乾")
        self.assertEqual(sample["meihua_single"]["mutual_basis"],"变卦")
        self.assertEqual(sample["meihua_single"]["roles"]["body"]["half"],"upper")
        self.assertEqual(sample["meihua_single"]["roles"]["use"]["trigram"],"乾")
        self.assertEqual(sample["meihua_single"]["roles"]["changed_use"]["trigram"],"巽")
        self.assertEqual(sample["meihua_single"]["month_qi"]["group"],"四季土月")
        self.assertIsNone(rebuild("乾","乾")["meihua_single"])

    def test_same_hexagram_first_in_its_yilin_chapter(self):
        self.assertEqual(rebuild("比","比")["yilin_location"],{"source_chapter":8,"chapter_row":1})
        self.assertEqual(rebuild("比","坤")["yilin_location"],{"source_chapter":8,"chapter_row":3})

    def test_reject_bad_values_and_contradictions(self):
        for invalid in ([True,7,8,9,6,7],[6]*7,[9,9,9,9,9,0]):
            with self.assertRaises(ValueError): from_line_values(invalid)
        for invalid in ([1,1],[0],[True],None):
            with self.assertRaises(ValueError): from_positions("蒙",invalid)
        with self.assertRaises(ValueError):rebuild("乾",None)
        path=next((ROOT/"data/liuyao").glob("*.json"))
        original=json.loads(path.read_bytes()); chart=original["chart"]
        if isinstance(chart,list):chart=chart[0]["chart"]
        chart["lines"][0]["moving"]=not chart["lines"][0]["moving"]
        with self.assertRaises(ValueError):rebuild_native(original)

    def test_time_branches_and_leap_month(self):
        result=lunar_time("寅",9,14,"巳")
        self.assertEqual(result["meihua_time"]["structural_chart"]["base"]["name"],"萃")
        self.assertEqual(result["meihua_time"]["moving_line"],2)
        self.assertEqual(result["xiaoliuren"]["hour_palace"],"速喜")
        normal=lunar_time("子",4,20,"午")
        leap=lunar_time("子",4,20,"午",True)
        self.assertNotEqual(leap["inputs"],normal["inputs"])
        self.assertEqual(leap["xiaoliuren"],normal["xiaoliuren"])
        with self.assertRaises(ValueError):lunar_time("子",13,1,"午")

    def test_published_release(self):
        report=verify()
        native=report["counts"]["native_liuyao"]
        self.assertEqual(native,141)
        self.assertEqual(report["counts"]["original_lines_checked"],6*native)
        self.assertEqual(report["counts"]["meihua_single"],60)
        for method in ("yizhan","xiaochengtu","yilin"):
            self.assertEqual(report["counts"][method],native)


if __name__=="__main__":
    unittest.main()
