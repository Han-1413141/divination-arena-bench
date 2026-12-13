"""Verify this release locally without fetching the original forum."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
PUBLIC = BASE / "public"


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main(opening_path=None, *, emit=True):
    manifest_path = PUBLIC / "manifest.json"
    manifest = read(manifest_path)
    commitment = read(PUBLIC / "commitment.json")
    require(digest(manifest_path) == commitment["manifest_sha256"], "Manifest hash mismatch")
    rows = manifest["case_rows"]
    require(len(rows) == manifest["case_count"], "Case count mismatch")
    require(len({row["event_id"] for row in rows}) == len(rows), "Duplicate events")
    require(Counter(row["method"] for row in rows) == manifest["method_counts"], "Method count mismatch")
    options = {}
    for row in rows:
        case = row["case_id"]
        packets = {}
        for form, entry in row["forms"].items():
            path = PUBLIC / entry["path"]
            require(digest(path) == entry["sha256"], f"{case}/{form} file hash mismatch")
            packet = read(path)
            require(packet["case_id"] == case, f"{case}/{form} identity mismatch")
            packets[form] = packet
        require(packets["A"]["chart"] == packets["B"]["chart"], f"{case} changed the source chart")
        original = [card["source_name"] for card in packets["A"]["chart"]]
        reversed_names = [card["source_name"] for card in packets["C"]["chart"]]
        require(reversed_names == original[::-1], f"{case} control is not in reverse order")
        require(packets["A"]["question"]["options"] == packets["C"]["question"]["options"], f"{case} changed control options")
        mask = packets["A"]["mask"]
        require(all(packet["mask"] == mask for packet in packets.values()), f"{case} mask differs across forms")
        if "asset" in mask:
            actual_digest = digest(PUBLIC / mask["asset"])
            require(actual_digest == mask["sha256"], f"{case} mask asset hash mismatch")
        options[case] = set(packets["A"]["question"]["options"])
        require(options[case] == set(packets["B"]["question"]["options"]), f"{case} option mismatch")

    holder_path = opening_path or (BASE / "holder" / "answer_opening.json")
    if opening_path is not None or holder_path.exists():
        opening = read(holder_path)
        canonical = json.dumps(opening, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        require(sha256(canonical).hexdigest() == commitment["holder_opening_sha256"], "Opening hash mismatch")
        require(opening["manifest_sha256"] == commitment["manifest_sha256"], "Opening binds another manifest")
        require(set(opening["rows"]) == set(options), "Answer case IDs mismatch")
        for case, entry in opening["rows"].items():
            require(entry["gold"] in options[case], f"{case} answer missing from options")
        method_index = read(PUBLIC / "method_commitments.json")
        for method, entry in method_index.items():
            path = holder_path.parent / f"{method}_opening.json"
            if path.exists():
                method_opening = read(path)
                method_bytes = json.dumps(method_opening, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
                require(sha256(method_bytes).hexdigest() == entry["opening_sha256"], "Method opening hash mismatch")
                method_ids = {row["case_id"] for row in rows if row["method"] == method}
                require(method_opening["rows"] == {case: opening["rows"][case] for case in method_ids},
                        "Method answer subset mismatch")
                require(entry["case_count"] == len(method_ids), "Method commitment count mismatch")
                require(method_opening["manifest_sha256"] == commitment["manifest_sha256"], "Method opening binds another manifest")
    if emit:
        print(json.dumps(manifest["method_counts"], ensure_ascii=False))


if __name__ == "__main__":
    main()
