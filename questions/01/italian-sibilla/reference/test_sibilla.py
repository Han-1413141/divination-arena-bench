"""Factual encodings from collection #0027 and invariants for a single observed spread."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

import sibilla


class OriginalCards(unittest.TestCase):
    def test_reference_set_is_exact(self):
        cards = json.loads(sibilla.CARDS_PATH.read_text(encoding="utf8"))["cards"]
        self.assertEqual({row["id"] for row in cards}, {f"{s}{r:02}" for s in "HDCS" for r in range(1,14)})
        for row in cards:
            self.assertEqual(sibilla.lookup(row["title_it"])["id"], row["id"])
            self.assertEqual(sibilla.lookup(f"{row['rank']} di {row['suit']}")["id"],row["id"])
            for alias in row["aliases_it"]:
                self.assertEqual(sibilla.lookup(alias)["id"],row["id"])
            self.assertTrue(row["common_zh"] and row["reverse_example_zh"])

    def test_independent_plate_vectors(self):
        for title, expected in [
            ("Conversazione","H01"),("Denaro","H06"),("Fedeltà","H09"),("L’Amatrice","H12"),
            ("Stanza","D01"),("Donna di servizio","D03"),("Omaggio di preziosi","D08"),
            ("I Deliranti","D09"),("Ladro","D10"),("Donna maritata","D12"),
            ("Imeneo","C01"),("La Riunione","C08"),("Domestico","C11"),
            ("Vedovo","S03"),("Morte","S05"),("Prigione","S09"),("Sacerdote","S13"),
            ("Giovane Fanciulla","C12"),("Disperato per gelosia","S08"),("I Denari","H06"),
        ]:
            self.assertEqual(sibilla.lookup(title)["id"],expected)

    def test_orientation_does_not_propagate(self):
        inp=[{"card":"asso di fiori","orientation":"reversed","position":"prima"},"il Pensiero"]
        out=sibilla.spread(inp)["observations"]
        self.assertEqual([x["id"] for x in out],["C01","D06"])
        self.assertEqual(out[0]["position"],"prima")
        self.assertEqual(out[1]["orientation"],"unknown")
        self.assertIsNone(out[1]["position"])
        self.assertIsNone(out[1]["directional_gloss_zh"])
        self.assertIsNotNone(out[0]["directional_gloss_zh"])
        self.assertIsNone(sibilla.lookup("C01","upright")["directional_gloss_zh"])

    def test_no_cross_deck_alias_or_duplicate(self):
        for token in ("The Tower","Il Matto","Cavaliere di coppe","cavallo di cuori","0 di picche","H00","Lettera?"):
            with self.assertRaises(ValueError):
                sibilla.lookup(token)
        with self.assertRaises(ValueError):
            sibilla.spread(["Artista","Letterato"])
        self.assertEqual(len(sibilla.spread(["Artista","Letterato"],allow_repetition=True)["observations"]),2)
        with self.assertRaises(ValueError):
            sibilla.spread(["Donna di servizio"], edition="Armanino")
        for payload in [[{"card":"H01","outcome":"yes"}],[{"card":"H01","orientation":"guessed"}],None,[],{}]:
            with self.assertRaises(ValueError):
                sibilla.spread(payload)

    def test_uncertain_edition(self):
        out=sibilla.spread(["L'Amante","tre di quadri","Lettera"])["observations"]
        self.assertEqual([[r["id"] for r in x["alternatives"]] for x in out[:2]],[["H11","H12"],["D03","D08"]])
        self.assertEqual([x["id"] for x in out],[None,None,"D02"])
        self.assertEqual(sibilla.spread(["L’Amante"], source_edition=sibilla.EDITION)["observations"][0]["id"],"H11")

    def test_cli_stdin(self):
        raw='["Stanza",{"card":"La Falsità","orientation":"reversed"}]'.encode("utf8")
        proc=subprocess.run([sys.executable,"-X","utf8","-B",sibilla.__file__,"spread"],input=raw,capture_output=True,check=True)
        rec=json.loads(proc.stdout.decode("utf8"))["observations"]
        self.assertEqual([x["id"] for x in rec],["D01","D04"])
        self.assertEqual(rec[1]["orientation"],"reversed")


if __name__=="__main__":
    unittest.main()
