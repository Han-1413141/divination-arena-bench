import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description="Check the four frozen field09 factual cases")
parser.add_argument("--opening",type=Path)
args=parser.parse_args()
body=(HERE/"new_case_manifest.json").read_bytes()
manifest=json.loads(body)
commitment=json.loads((HERE/"new_case_commitment.json").read_bytes())
assert hashlib.sha256(body).hexdigest()==commitment["manifest_sha256"]
cases={r["case_id"]:r for r in manifest["cases"]}
assert len(cases)==commitment["case_count"]==4
for row in cases.values():
    for method,item in row["packets"].items():
        path=(HERE/item["path"]).resolve()
        assert path.is_relative_to(HERE/"packets")
        raw=path.read_bytes()
        assert hashlib.sha256(raw).hexdigest()==item["sha256"]
        paper=json.loads(raw)
        assert paper["method"]==method and paper["case_id"]==row["case_id"]
        assert paper["question"]==row["question"] and paper["options"]==row["options"]
if args.opening:
    holder=json.loads(args.opening.read_bytes())
    salt=bytes.fromhex(holder["salt_hex"])
    assert len(salt)==32 and holder["manifest_sha256"]==commitment["manifest_sha256"]
    answers=holder["answers"]
    assert answers.keys()==cases.keys()
    assert all(answers[case] in row["options"] for case,row in cases.items())
    encoded=json.dumps(answers,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
    assert hashlib.sha256(salt+encoded).hexdigest()==commitment["salted_key_sha256"]
print(json.dumps({"cases":len(cases),"packets":sum(len(r["packets"]) for r in cases.values()),
                  "private_opening_verified":bool(args.opening)}))
