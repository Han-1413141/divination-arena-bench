"""Reproduce the independent screening statistics for the public snapshot."""

import csv
from collections import Counter
from hashlib import sha256
from pathlib import Path


ROOT = Path(__file__).resolve().parent
EXPECTED = {"blind-horoscope-test": 0, "psychic-self-test": 26, "tarot-frequency-lab": 5}


def main():
    rows = {}
    prefix = "occultresearch-2026-12-11-"
    for line in (ROOT / "SHA256SUMS.txt").read_text(encoding="ascii").splitlines():
        expected, file = line.split("  ")
        slug = file.removeprefix(prefix).removesuffix(".csv")
        if slug in rows or slug not in EXPECTED or file != f"{prefix}{slug}.csv":
            raise ValueError("Unregistered or repeated experiment")
        raw = (ROOT / file).read_bytes()
        if sha256(raw).hexdigest() != expected:
            raise ValueError(f"Source bytes changed for {slug}")
        lines = raw.decode("utf-8-sig").splitlines()
        rows[slug] = list(csv.DictReader(s for s in lines if s.strip() and not s.startswith("#")))
    if {slug: len(entries) for slug, entries in rows.items()} != EXPECTED:
        raise ValueError("Snapshot coverage changed")
    trials = rows["psychic-self-test"]
    if len({row["commitment"] for row in trials}) != len(trials):
        raise ValueError("Duplicate card commitment")
    hits = 0
    for row in trials:
        payload = f"{row['card']}:{row['nonce']}".encode("utf-8")
        if sha256(payload).hexdigest() != row["commitment"]:
            raise ValueError("Card differs from published commitment")
        correct = row["card"] == row["guess"]
        if str(int(correct)) != row["is_hit"]:
            raise ValueError("Published judgment differs from revealed card")
        hits += correct
    clusters = Counter(row["participant_key"] for row in trials)
    if hits != 7 or sorted(clusters.values()) != [1, 1, 1, 1, 22]:
        raise ValueError("Human hits or participant groups differ")
    print(f"Verified {len(trials)} commitments, {hits} hits, {len(clusters)} participant keys")


if __name__ == "__main__":
    main()
