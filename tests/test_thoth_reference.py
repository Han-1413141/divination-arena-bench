"""Regression checks for the Thoth deck's own card identities."""
import unittest

from reference_cards import card_entry, thoth
from reference_cards.marseille import deck_family


class ThothTests(unittest.TestCase):
    def test_inventory_and_decans(self):
        records, _ = thoth.catalog()
        positions = {(card["decan"]["sign"], card["decan"]["decan"])
                     for card in records.values() if "decan" in card}
        self.assertEqual(len(thoth.list_cards()), 78)
        self.assertEqual(positions, {(sign, n) for sign in thoth.SIGNS for n in (1, 2, 3)})
        for key, ruler in {"w2": "Mars", "w9": "Moon", "c10": "Mars", "s6": "Mercury", "d9": "Venus"}.items():
            self.assertEqual(records[key]["decan"]["ruler"], ruler)

    def test_distinct_title_and_rank(self):
        self.assertEqual(deck_family("Crowley Thoth Tarot"), "thoth")
        self.assertEqual(card_entry("tarot", "VIII", deck="Thoth Tarot")["printed_title_en"], "Adjustment")
        self.assertEqual(card_entry("tarot", "XI", deck="Thoth Tarot")["printed_title_en"], "Lust")
        self.assertEqual(card_entry("tarot", "Strength", deck="Thoth Tarot")["key"], "w9")
        self.assertEqual(card_entry("tarot", "The Æon", deck="Thoth Tarot")["trump_number"], 20)
        self.assertEqual(card_entry("tarot", "Knight of Disks", deck="Thoth Tarot")["rank_element"], "Fire")
        self.assertEqual(card_entry("tarot", "Prince of Cups", deck="Thoth Tarot")["rank_element"], "Air")
        self.assertEqual(card_entry("tarot", "King of Disks", deck="Thoth Tarot")["resolution"], "unresolved")
        self.assertEqual(card_entry("tarot", "Strength", deck="Rider-Waite")["key"], "8")

    def test_preserve_unknown_orientation(self):
        result = card_entry("tarot", "Prince of Swords", "not_reported", "Thoth Tarot")
        self.assertEqual(result["orientation"], "未记正逆")
        self.assertNotIn("reading_for_orientation", result)


if __name__ == "__main__":
    unittest.main()
