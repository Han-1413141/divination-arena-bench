"""原始资料与规则校验均不计入准确率；缺少历史结局、冠军分母或授权不构成题目。"""
import itertools
import unittest
from method_support import recorded_practices as p

HASH = "a" * 64
PAIR = ["flat", "convex"]
TRACE = [[0, 0.5], [1, 0.25]]


def chart(method, **facts):
    return p.build(method, facts)["chart"]


class RecordedPractices(unittest.TestCase):
    def test_public_scope_and_descriptions(self):
        self.assertEqual(len(p.METHODS), 19)
        for method in p.METHODS:
            with self.subTest(method=method):
                row = p.describe(method)
                self.assertTrue(row["inputs"] and row["local_gloss"] and row["references"])
                self.assertTrue(all(r["url"].startswith("https://") for r in row["references"].values()))
                with self.assertRaises(ValueError):
                    p.build(method, {"outcome": "unexpected"})
        with self.assertRaises(ValueError):
            p.lookup("oneiromancy", "glyph_witness")
        # 查阅描述后外部修改不会改变本地参考表。
        entries = p.describe("jiaobei")["references"]
        entries["BLOCKS"]["url"] = "changed"
        self.assertNotEqual(entries, p.describe("jiaobei")["references"])

    def test_blocks_and_edition_specific_confirmation(self):
        result = chart("jiaobei", upward_faces=[["flat","flat"], ["convex","convex"], PAIR, PAIR[::-1]])
        self.assertEqual([r["form"] for r in result["throws"]], ["笑筊","阴筊","圣筊","圣筊"])
        for attempts, stage in (([PAIR], "in_progress"), ([PAIR]*3,"confirmed"), ([PAIR,["flat","flat"]],"redraw")):
            self.assertEqual(chart("temple_lots",edition="lungshan_guanyin_100",number=1,confirmation_faces=attempts)["confirmation"]["ritual_stage"],stage)
        for attempts in ([["flat","flat"], PAIR], [PAIR]*4):
            with self.assertRaises(ValueError):
                chart("temple_lots",edition="lungshan_guanyin_100",number=1,confirmation_faces=attempts)

    def test_lot_identity_and_version_variants(self):
        taipei = chart("temple_lots",edition="lungshan_guanyin_100",number=1)
        beigang = chart("temple_lots",edition="beigang_mazu_60",number=1)
        self.assertEqual(taipei["attested_story_heading"],"宋太祖黃袍加身")
        self.assertEqual(beigang["catalogue_label"],"甲子")
        self.assertNotIn("attested_story_heading",beigang)
        index = [p.lookup("temple_lots","beigang_mazu_60",i) for i in range(1,61)]
        self.assertEqual(len({r["sexagenary_label"] for r in index}),60)
        self.assertEqual([r["number"] for r in index if r["catalogue_label"]!=r["sexagenary_label"]],[6,18,30,42,54])
        self.assertEqual(index[5]["catalogue_label"],"甲戍")
        self.assertEqual(index[59]["catalogue_label"],"癸亥")
        with self.assertRaises(ValueError):
            chart("temple_lots",number=1)
        with self.assertRaises(ValueError):
            chart("temple_lots",edition="beigang_mazu_60",number=61)
        with self.assertRaises(ValueError):
            chart("temple_lots",edition="beigang_mazu_60",number=1,printed_number=2)
        self.assertEqual(chart("omikuji_sensoji",drawn_stick="第九番",printed_number=9)["published_grade"],"大吉")
        self.assertNotIn("published_grade",chart("omikuji_sensoji",drawn_stick=1))
        with self.assertRaises(ValueError):
            chart("omikuji_sensoji",drawn_stick=9,printed_number=9,printed_grade="凶")

    def test_glyph_and_observation_schema(self):
        glyph = "葛\U000E0100"
        ch = chart("character_divination",character=glyph,form="handwritten",stroke_paths=[TRACE])
        self.assertEqual(ch["original_character"],glyph)
        self.assertEqual(ch["codepoints"],["U+845B","U+E0100"])
        self.assertEqual(ch["recorded_stroke_count"],1)
        with self.assertRaises(ValueError):
            chart("character_divination",character="發",form="handwritten")
        with self.assertRaises(ValueError):
            chart("character_divination",character="人人",form="typed")
        self.assertEqual(chart("oneiromancy",dream_segments=["桥","河"])["pre_reveal_dream"][1],{"sequence":2,"account":"河"})
        palm=chart("palm_record",hand="left",image_sha256=HASH,lines=[{"line_kind":"other","trace":TRACE}])
        self.assertEqual(palm["lines"][0]["trace_xy"],TRACE)
        face=chart("face_record",view="frontal",image_sha256=HASH,landmarks=[{"region":"nose","xy":[0.5,1]}])
        self.assertEqual(face["landmarks"][0]["point"],[0.5,1])
        tagged=chart("face_record",view="frontal",image_sha256=HASH,landmarks=[{"region":"nose","xy":[0.5,1]}],nomenclature="shenxiang_tushu_jicheng_632")
        self.assertEqual(tagged["landmarks"][0]["five_officers_term"],"審辨官")
        self.assertEqual(chart("pyro_osteomancy",material="plastron",surface="front",image_sha256=HASH,cracks=[{"trace":TRACE}])["marked_cracks"][0]["crack_number"],1)
        with self.assertRaises(ValueError):
            chart("face_record",view="frontal",image_sha256=HASH,landmarks=[{"region":"eye","xy":[2,0]}])

    def test_no_private_witness_locator_in_prompt(self):
        inputs={"dream_segments":["雪"],"record":{"capture_stage":"before_reveal","object_sha256":HASH,"witness_id":"vault-123","folio":"folio-z"}}
        result=p.build("oneiromancy",inputs)
        self.assertTrue(result["pre_reveal_record_supplied"])
        self.assertNotIn("vault-123",str(result))
        self.assertNotIn("folio-z",str(result))
        result["observed_before"]["dream_segments"].append("other")
        self.assertEqual(inputs["dream_segments"],["雪"])
        with self.assertRaises(ValueError):
            p.build("oneiromancy",{**inputs,"record":{"capture_stage":"after_reveal"}})

    def test_compass_and_survey(self):
        facing=chart("mountain24",north_reference="magnetic",facing_deg=0)
        self.assertEqual((facing["facing"]["mountain"],facing["sitting"]["mountain"]),("子","午"))
        with self.assertRaises(ValueError):
            chart("mountain24",north_reference="true",facing_deg=7.5)
        for options in ({"facing_deg":0,"sitting_deg":180},{"north_reference":"grid","facing_deg":90}):
            with self.assertRaises(ValueError):
                chart("mountain24",**options)
        place=chart("landform_survey",site_type="阳宅",north_reference="true",features=[{"kind":"水口","east_m":3,"north_m":4,"up_m":0}])
        self.assertEqual(place["features"][0]["horizontal_m"],5)
        self.assertAlmostEqual(place["features"][0]["azimuth_deg"],36.86989765)

    def test_hko_feb_3_boundary_and_day_tables(self):
        dt="2025-02-03T12:00:00+08:00"
        date_rule=chart("jianchu_day",timestamp=dt)
        real_time=chart("jianchu_day",timestamp=dt,term_boundary="instant")
        self.assertEqual((date_rule["month_branch"],date_rule["day_ganzhi"],date_rule["day_officer"]),("寅","癸卯","除"))
        self.assertEqual((real_time["month_branch"],real_time["current_jie"]),("丑","小寒"))
        self.assertTrue(date_rule["current_jie_at"].startswith("2025-02-03T22:10"))
        self.assertEqual(chart("huanghei_day",timestamp=dt)["day_officer"],"朱雀")
        self.assertEqual(chart("jianchu_day",month_branch="寅",day_branch="卯")["month_table"],date_rule["month_table"])
        for yr in [1901,2099]:
            self.assertEqual(len(chart("huanghei_day",timestamp=f"{yr}-12-31T23:59:00+08:00")["month_table"]),12)
        with self.assertRaises(ValueError):
            chart("jianchu_day",timestamp="2025-02-03T12:00:00")

    def test_dice_cowries_and_japan_reference_examples(self):
        ranks={chart("mo_mipham",ordered_pips=list(pair))["entry_number"] for pair in itertools.product(range(1,7),repeat=2)}
        self.assertEqual(ranks,set(range(1,37)))
        self.assertEqual(chart("mo_mipham",ordered_pips=[2,1])["entry_number"],12)
        self.assertEqual(p.lookup("mo_mipham","mipham_goldberg_snow_lion","RA")["direction"],"西")
        self.assertEqual(chart("kerala_ashtamangala",observed_remainders=[8,3,1])["ashtamangala_number"],831)
        self.assertEqual(chart("kerala_ashtamangala",left=40,front=35,right=33)["ashtamangala_number"],831)
        with self.assertRaises(ValueError):
            chart("kerala_ashtamangala",observed_remainders=[1,1,1])
        self.assertEqual(chart("japan_rokuyo",old_month=8,old_day=3)["rokuyo"],"仏滅")
        self.assertEqual(chart("japan_rokuyo",old_month=9,old_day=3)["rokuyo"],"大安")

    def test_korea_mongolia_java_bali(self):
        known=chart("korean_yutjeom",throw_names=["도","모","도"])
        self.assertEqual((known["code"],known["attested_motif"]),("141","樹木無根"))
        self.assertEqual(chart("korean_yutjeom",throws=[["flat","round","round","round"]]*3)["code"],"111")
        self.assertEqual(p.lookup("korean_yutjeom","aks_yutjeom","333")["motif_zh"],"树开花后结果")
        self.assertEqual(len({p.lookup("korean_yutjeom","aks_yutjeom","".join(combo))["motif_zh"] for combo in itertools.product("1234",repeat=3)}),64)
        self.assertEqual(chart("mongol_shagai",faces=["horse","sheep","goat","camel"])["attested_pattern"],"дөрвөн бэрх")
        java=chart("java_weton",calendar_date="1945-08-17")
        self.assertEqual((java["weekday"],java["pasaran"]),("Jumat","Legi"))
        self.assertEqual(chart("java_weton",weekday="Kamis",pasaran="Pon")["weton_neptu"],15)
        for day, name in (("2025-05-03","Kuningan"),("2025-04-23","Galungan"),("2025-09-20","Tumpek Landep")):
            self.assertEqual(chart("bali_pawukon",calendar_date=day)["festival_from_three_checked_names"],name)


if __name__ == "__main__":
    unittest.main()
