import json
import re
import unittest
from pathlib import Path

from build import ROOT, SUMMARY, TABLE, build, files


class SourceObservations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rows, cls.coverage = build()
        cls.index = {row["case_id"]:row for row in rows}

    def test_all_frozen_units_and_slots(self):
        self.assertEqual(len(self.index),249)
        self.assertEqual(len({r["event_group"] for r in self.index.values()}),245)
        self.assertEqual(sum(len(r["question_ids"]) for r in self.index.values()),290)
        self.assertEqual(len(self.coverage["by_original_method"]),10)
        for filename, expected in files().items():
            self.assertEqual(filename.read_bytes(),expected)
        for row in self.index.values():
            self.assertTrue(row["reported"] and row["unknown"])
            self.assertEqual(len(row["unit_sha256"]),64)

    def test_no_outcome_or_unbounded_text(self):
        def check_tree(obj):
            if isinstance(obj,dict):
                for key,val in obj.items():
                    self.assertNotIn(key,{"expected","gold","correct","key","source_url","answer","feedback","uid",
                                          "author","account","context","form","reference","card_reference","lexical_gloss"})
                    check_tree(val)
            elif isinstance(obj,list):
                for el in obj:check_tree(el)
            elif isinstance(obj,str):
                self.assertFalse(re.search(r"https?://|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}",obj))
        for row in self.index.values():check_tree(row)

    def test_sensitive_provenance(self):
        for row in self.index.values():
            if row["method"]=="western_horary":
                self.assertNotIn("天体",row["reported"])
                original="原帖经纬度" in row["reported"]["coordinate_basis"]
                self.assertEqual(original,"coordinates_as_decimal_degrees" in row["reported"])
                self.assertEqual(not original,"city_representative_coordinates" in row["derived"])
            elif row["method"]=="liuyao":
                self.assertTrue(row["source_check"])
                self.assertTrue(all("base_hex" in x and "changed_hex" in x for x in row["reported"]["castings"]))
            elif row["method"]=="is.raml":
                self.assertNotIn("houses",row["reported"])
                self.assertEqual(len(row["reported"].get("four_mothers",row["reported"].get("mother_names_in_source_order"))),4)
        self.assertEqual(self.index["EV-C87D6A52B4"]["reported"]["mother_names_in_source_order"],
                         ["Mahdiou","Allah Taala","Omar","Moussa"])
        self.assertEqual(len(self.index["LC12"]["question_ids"])+1,len(self.index["LC12"]["printed_question_ids"]))
        w=self.index["RN-2B7A43ECC57E"]["reported"]["casts"]["Q1"]["draws"][1]
        self.assertEqual(w["name"],"Wyrd")
        self.assertNotIn("glyph",w)
