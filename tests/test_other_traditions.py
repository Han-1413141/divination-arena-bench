"""Published worked examples and format errors for the regional adapters."""
import json
from itertools import product
import unittest

from method_support.other_traditions import METHODS, build, describe


class RegionalTraditionTests(unittest.TestCase):
    def test_finnegan_three_printed_examples(self):
        # Finnegan p.190 names the RIGHT column first in its mixed example.
        for right, left, names in [
            ([2, 2, 2, 2], [2, 2, 2, 2], ["oyeku", "oyeku"]),
            ([2, 1, 1, 2], [2, 1, 1, 2], ["iwori", "iwori"]),
            ([2, 1, 1, 2], [1, 2, 2, 2], ["iwori", "obara"]),
        ]:
            result = build("ifa", {"mode": "marks", "right": right, "left": left})
            self.assertEqual(result["name_components"], names)
            self.assertEqual(result["is_double"], right == left)
            self.assertEqual(result["rows"], [{"left": a, "right": b} for a, b in zip(left, right)])

    def test_ifa_256_signatures_agree_for_three_inputs(self):
        names = set()
        doubles = 0
        for values in product((1, 2), repeat=8):
            left, right = list(values[:4]), list(values[4:])
            marks = build("ifa", {"mode": "marks", "right": right, "left": left})
            for mode, table in [("opele_faces", {1: "concave", 2: "convex"}),
                                ("ikin_remainders", {1: 2, 2: 1})]:
                self.assertEqual(marks, build("ifa", {"mode": mode, "right": [table[v] for v in right],
                                                       "left": [table[v] for v in left]}))
            names.add(tuple(marks["name_components"]))
            doubles += marks["is_double"]
        self.assertEqual((len(names), doubles), (256, 16))

    def test_horniman_and_akinnaso_examples(self):
        documented = build("merindinlogun", {"convention": "horniman_2017.34.6", "open_count": 6})
        self.assertEqual((documented["opposite_total"], documented["edition_figure"]), (10, "obará"))
        self.assertIsNone(documented["shell_faces"])
        faces = ["eye_up"] * 8 + ["eye_down"] * 8
        result = build("merindinlogun", {"convention": "akinnaso_1992_table1", "shell_faces": faces})
        self.assertEqual(result["edition_figure"], "eji ogbe")
        for count, target in [(16, "irete"), (0, "opira"), (12, "ejila sebora")]:
            self.assertEqual(build("merindinlogun", {"convention": "akinnaso_1992_table1",
                                                      "eye_up_count": count})["edition_figure"], target)
        self.assertIsNone(build("merindinlogun", {"convention": "as_labelled_in_record",
                                                   "open_count": 6})["edition_figure"])

    def test_geometry_centres_and_missing_orientations(self):
        # Synthetic input solely to test geometry and shared nearest neighbours.
        pieces = [{"id": name, "label": name, "x": x, "y": 0} for name, x in
                  [("A", 0.0), ("B", 0.5), ("C", 1.0)]]
        result = build("southern_african_bone_cast", {"community": "fixture", "pieces": pieces})
        self.assertEqual(result["nearest_by_center"]["B"], ["A", "C"])
        self.assertNotIn("heading_degrees", result["pieces"][0])
        self.assertEqual(build("southern_african_bone_cast", {"community": "fixture",
                             "pieces": pieces[:1]})["nearest_by_center"], {"A": []})

    def test_observed_iwa_order_preserved(self):
        trials = [{"question": f"Q{i}", "motion": move} for i, move in
                  enumerate(["slide", "stick", "slide", "indeterminate"])]
        result = build("zande_iwa", {"trials": trials})
        self.assertEqual([t["question"] for t in result["trials"]], ["Q0", "Q1", "Q2", "Q3"])
        self.assertEqual((result["slide_count"], result["stick_count"], result["indeterminate_count"]), (2, 1, 1))

    def test_tedlock_printed_count_and_wrap(self):
        # Tedlock interview: 8 Monkey -> 9 E. Nine seeds give three piles in this fixture.
        result = build("maya_tzite", {"seed_count": 9, "start_number": 8, "start_day": "B’atz’"})
        self.assertEqual([(g["day_number"], g["day_name"], g["seeds"]) for g in result["groups"]],
                         [(8, "B'atz'", 4), (9, "E", 4), (10, "Aj", 1)])
        result = build("maya_tzite", {"seed_count": 8, "start_number": 13, "start_day": "Tz'i'"})
        self.assertEqual(result["final_group"], {"position": 2, "seeds": 4,
                                                  "day_number": 1, "day_name": "B'atz'"})
        for n in range(1, 17):
            output = build("maya_tzite", {"seed_count": n, "start_number": 2, "start_day": "No'j"})
            self.assertEqual(sum(g["seeds"] for g in output["groups"]), n)
            self.assertEqual(output["final_group"]["seeds"], (n - 1) % 4 + 1)

    def test_wrong_conventions_invalid_casts_and_extraneous_fields(self):
        cases = [
            ("ifa", {"mode": "marks", "right": [True, 1, 1, 1], "left": [2]*4}),
            ("ifa", {"mode": "marks", "right": [2]*4, "left": [1]*3}),
            ("merindinlogun", {"convention": "horniman_2017.34.6", "eye_up_count": 6}),
            ("merindinlogun", {"convention": "as_labelled_in_record", "shell_faces": ["open"]*16, "open_count": 4}),
            ("maya_tzite", {"seed_count": 2, "start_number": 0, "start_day": "E"}),
            ("maya_tzite", {"seed_count": 2, "start_number": 1, "start_day": "invented"}),
            ("zande_iwa", {"trials": [{"question": "Q", "motion": "stick", "answer": "later"}]}),
            ("southern_african_bone_cast", {"community": "fixture", "pieces": [
                {"id": "a", "label": "stone", "x": float("nan"), "y": 0}]}),
        ]
        for method, data in cases:
            with self.subTest(method=method, data=data), self.assertRaises(ValueError):
                build(method, data)

    def test_innu_marks_distinguish_trace_from_scorch(self):
        # Software geometry fixture. No actual hunted animal or outcome is asserted.
        chart = build("innu_scapulimancy", {"species": "caribou", "side": "not_recorded", "marks": [
            {"id": "a", "kind": "crack", "points": [[0, 0], [0.3, 0.4], [0.3, 0.9]]},
            {"id": "b", "kind": "scorch", "points": [[0.25, 0.25]]}]})
        self.assertEqual((chart["crack_count"], chart["scorch_count"]), (1,1))
        self.assertAlmostEqual(chart["marks"][0]["traced_length"], 1)
        self.assertEqual(chart["marks"][0]["bounds"], [0,0,0.3,0.9])
        self.assertNotIn("traced_length", chart["marks"][1])

    def test_coca_leaf_directions_and_attested_overlap(self):
        def leaf(ident, center, tip):
            return {"id": ident, "center": center, "tip": tip, "face": "upper",
                    "colour": "green", "condition": "intact"}
        leaves = [leaf("a",[0.1,0.2],[0.5,0.2]), leaf("b",[0.5,0.7],[0.5,0.2])]
        chart = build("andean_coca_qhaway", {"leaves": leaves, "overlaps": [["b","a"]]})
        self.assertEqual([row["tip_degrees"] for row in chart["leaves"]], [90,0])
        self.assertEqual(chart["recorded_overlaps"], [["b","a"]])
        self.assertEqual(chart["nearest_by_center"], {"a":["b"], "b":["a"]})
        partial = dict(leaves[0], face="not_recorded", condition="damaged")
        del partial["tip"]
        observed = build("andean_coca_qhaway", {"leaves":[partial]})
        self.assertNotIn("tip_degrees", observed["leaves"][0])
        self.assertIsNone(observed["recorded_overlaps"])

    def test_maori_1893_reference_distance_is_to_segment(self):
        first = {"id":"one", "ends":[[0.1,0.25],[0.75,0.25]], "source_hand":"left"}
        second = {"id":"two", "ends":[[1,0.5],[1,1]], "source_hand":"right"}
        chart = build("maori_niu", {"reference":[0.1,0.5], "sticks":[first,second]})
        self.assertEqual(chart["nearest_to_reference"], ["one"])
        self.assertAlmostEqual(chart["sticks"][0]["distance_to_reference"], .25)
        self.assertEqual(chart["sticks"][0]["axis_degrees_mod_180"], 90)
        first["ends"].reverse()
        same = build("maori_niu", {"reference":[0.1,0.5], "sticks":[first,second]})
        self.assertAlmostEqual(same["sticks"][0]["distance_to_reference"], .25)
        self.assertEqual(same["sticks"][0]["axis_degrees_mod_180"], 90)

    def test_yap_published_example_and_internal_disagreement(self):
        # The pattern printed on p.133 is 4/2 and 1/3; raw counts here test reduction.
        chart = build("yap_palm_knots", {"knot_counts":[12,6,9,7]})
        self.assertEqual(chart["remainders"], [4,2,1,3])
        first, second = chart["ordered_pairs"]
        self.assertEqual((first["table_name"],first["example_name"]),("Nafau","Vengek"))
        self.assertEqual(second["table_name"], "Nebul")
        self.assertEqual(build("yap_palm_knots", {"knot_counts":[1,1,4,4]})
                         ["ordered_pairs"][0]["prose_spelling"], "Thilibik")
        seen = {build("yap_palm_knots", {"knot_counts":[a,b,4,4]})["ordered_pairs"][0]["table_name"]
                for a in range(1,5) for b in range(1,5)}
        self.assertEqual(len(seen), 16)

    def test_four_new_adapters_reject_incompatible_material(self):
        leaf = {"id":"a", "center":[.2,.4], "face":"not_recorded", "colour":"?", "condition":"?"}
        invalid = [
            ("innu_scapulimancy", {"species":"caribou", "side":"left",
                                   "marks":[{"id":"a","kind":"crack","points":[[0,0]]}]}),
            ("andean_coca_qhaway", {"leaves":[leaf],"overlaps":[["a","other-case-id"]]}),
            ("maori_niu", {"reference":[.3,.3],"sticks":[{"id":"x","ends":[[.1,.1],[.1,.1]]},
                                                        {"id":"y","ends":[[0,0],[1,1]]}]}),
            ("yap_palm_knots", {"knot_counts":[0,2,3,4]}),
            ("yap_palm_knots", {"knot_counts":[2,4,3,2],"actual_result":"later"}),
        ]
        for method, raw in invalid:
            with self.subTest(method=method), self.assertRaises(ValueError):
                build(method, raw)

    def test_public_metadata_is_queryable_without_mutation(self):
        for method in METHODS:
            meta = describe(method)
            self.assertTrue(meta["sources"] and meta["fields"])
            self.assertEqual(json.loads(json.dumps(meta)), meta)
            meta["fields"].clear()
            self.assertTrue(describe(method)["fields"])
