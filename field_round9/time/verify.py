from datetime import datetime
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
required={"daliuren","qimen_time","xiaoliuren","meihua_time"}
registry=json.loads((HERE/"index.json").read_bytes())
assert len({row["source_url"] for row in registry["rows"]})==len(registry["rows"])==6
active=[row for row in registry["rows"] if row["strict_comparison"]]
assert len({row["participant_group"] for row in active})==registry["strict_events"]==4
tracked=set()
for row in active:
    cast=datetime.fromisoformat(row["printed_cast"])
    opened=datetime.fromisoformat(row["source_posted"])
    reply=datetime.fromisoformat(row["first_visible_reply"][0])
    feedback=datetime.fromisoformat(row["feedback_posted"])
    assert cast<=opened<reply<feedback
    assert required<=set(row["packets"])
    for method,entry in row["packets"].items():
        path=(HERE/entry["path"]).resolve()
        assert path.is_relative_to(HERE/"packets")
        raw=path.read_bytes()
        assert hashlib.sha256(raw).hexdigest()==entry["sha256"]
        body=json.loads(raw)
        assert body["case_id"]==row["case_id"] and body["method"]==method
        assert "https://" not in raw.decode() and row["printed_cast"] not in raw.decode()
        tracked.add(path)
assert tracked=={p.resolve() for p in (HERE/"packets").rglob("*.json")}
formal=json.loads((HERE/"contest_screen.json").read_bytes())
assert formal["prior_adjudicable"]==formal["exact_existing_image_matches"]==12
print(json.dumps({"admitted_ordinary_events":len(active),"packets":len(tracked),
      "formal_exact_duplicates":formal["exact_existing_image_matches"],
      "formal_new":formal["admitted_new_strict_champion_events"],
      "five_method_events":registry["strict_five_method_events"]}))
