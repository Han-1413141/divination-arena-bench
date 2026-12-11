import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def safe_packet(relative):
    target = (HERE / relative).resolve()
    if not target.is_relative_to((HERE / "draft_packets").resolve()):
        raise ValueError("unrecognized packet location")
    return target


parser = argparse.ArgumentParser(description="Verify the two newly frozen PTT cases")
parser.add_argument("--opening", type=Path, help="Optional organizer-held commitment opening")
args = parser.parse_args()
body = (HERE / "new_case_manifest.json").read_bytes()
commitment = json.loads((HERE / "new_case_commitment.json").read_bytes())
manifest = json.loads(body)
assert sha(body) == commitment["manifest_sha256"]
assert commitment["case_count"] == len(manifest["cases"]) == 2
for row in manifest["cases"]:
    for method, item in row["packets"].items():
        packet = safe_packet(item["path"]).read_bytes()
        assert sha(packet) == item["sha256"]
        content = json.loads(packet)
        assert content["case_id"] == row["case_id"] and content["method"] == method
        assert content["options"] == row["options"] and content["question"] == row["question"]
if args.opening:
    opening = json.loads(args.opening.read_bytes())
    salt = bytes.fromhex(opening["salt_hex"])
    answers = opening["answers"]
    assert len(salt) == 32 and opening["manifest_sha256"] == sha(body)
    assert set(answers) == {row["case_id"] for row in manifest["cases"]}
    assert all(answers[row["case_id"]] in row["options"] for row in manifest["cases"])
    canonical = json.dumps(answers, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    assert sha(salt + canonical) == commitment["salted_key_sha256"]
print(json.dumps({"cases":len(manifest["cases"]),"packets":sum(len(r["packets"]) for r in manifest["cases"]),
                  "private_opening_verified":bool(args.opening)}))
