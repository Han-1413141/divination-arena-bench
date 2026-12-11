import unittest
from copy import deepcopy
import json
from score_by_era import aggregate, digest, KEY
def enc(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True).encode()

def fixture(era="modern",states=("correct","incorrect","abstained","invalid")):
    rows=[]
    for i in range(len(states)):
        rows.append(dict(release="toy",origin_path="toy/paper",edition_id="toy-main",case_id=f"C{i}",method=["M1","M2"][i%2],
                         variant="A",packet_id=f"P{i}",paper_sha256=digest(str(i).encode()),evidence_tier=["E1","E2"][i%2],
                         question_ids=["Q1"],era_class=era))
    raw=b"\n".join(enc(r) for r in rows)
    payload={"schema":"era.scored.v1","run_id":"synthetic-dry-run","model_id":"synthetic","reasoning_effort":"NA","scope_id":era+"/"+digest(raw),
             "selector":{k:rows[0][k] for k in ("release","edition_id","variant")},"items":[]}
    for r,state in zip(rows,states):
        item={**r,"question_id":"Q1"};payload["items"].append({**{k:item[k] for k in KEY},"state":state})
    return rows,payload

def invoke(rows,payload,era=None,release="approved",stale=None):
    raw=b"\n".join(enc(r) for r in rows)
    rec={k:payload[k] for k in ("scope_id","run_id","model_id","reasoning_effort","selector")}
    rec.update({"era_index_sha256":digest(raw),"era_class":era or rows[0]["era_class"],"release_decision":release,"score_file_sha256":stale or digest(enc(payload))})
    return aggregate(raw,digest(raw),enc(payload),enc(rec),digest(enc(rec)))

class Tests(unittest.TestCase):
    def test_scores(self):
        rows,p=fixture();s=invoke(rows,p)
        self.assertEqual(s["total"]["accuracy_fixed"],{"numerator":1,"denominator":4})
        self.assertEqual(s["total"]["valid_coverage"],{"numerator":2,"denominator":4})
        self.assertEqual(len(s["by_method_and_evidence"]),2)
    def test_classical(self):
        rows,p=fixture("classical",("correct",))
        self.assertEqual(invoke(rows,p)["era_class"],"classical")
    def test_unreceived_and_unopened(self):
        for states,flag in [(("not_dispatched",),"no_scored_item"),(("not_received",),"no_scored_item"),(("unopened",),"unopened"),
                             (("technical_failure",),"no_scored_item"),(("incorrect","not_received"),"partial")]:
            rows,p=fixture(states=states);s=invoke(rows,p)["total"]
            self.assertEqual(s["status"],flag);self.assertIsNone(s["accuracy_fixed"])
    def test_actual_zero(self):
        for states,status in [(("incorrect",),"complete"),(("invalid",),"only_abstained_or_invalid"),(("abstained",),"only_abstained_or_invalid")]:
            rows,p=fixture(states=states);s=invoke(rows,p)["total"]
            self.assertEqual(s["accuracy_fixed"],{"numerator":0,"denominator":1})
            self.assertEqual(s["status"],status)
            self.assertEqual(s["accuracy_valid"] is None,states!=("incorrect",))
    def test_reject_controls(self):
        for era in ("reference","undated","fake"):
            rows,p=fixture(era)
            with self.assertRaises(ValueError):invoke(rows,p)
        rows,p=fixture()
        with self.assertRaises(ValueError):invoke(rows,p,"classical")
        with self.assertRaises(ValueError):invoke(rows,p,release="sealed")
        with self.assertRaises(ValueError):invoke(rows,p,stale="0"*64)
        for key in KEY:
            data=deepcopy(p);data["items"][0][key]+="-wrong"
            with self.assertRaises(ValueError):invoke(rows,data)
        data=deepcopy(p);data["selector"]["variant"]="B"
        with self.assertRaises(ValueError):invoke(rows,data)
        data=deepcopy(p);data["items"][0]["era_class"]="classical"
        with self.assertRaises(ValueError):invoke(rows,data)
        data=deepcopy(p);data["items"].append(data["items"][0])
        with self.assertRaises(ValueError):invoke(rows,data)
        data=deepcopy(p);data["items"].pop()
        with self.assertRaises(ValueError):invoke(rows,data)
        data=deepcopy(p);data["scope_id"]="modern/wrong"
        with self.assertRaises(ValueError):invoke(rows,data)
        changed=deepcopy(rows);changed[-1]["era_class"]="classical"
        with self.assertRaises(ValueError):invoke(changed,p)
if __name__=="__main__":unittest.main()
