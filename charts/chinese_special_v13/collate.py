"""Editorial collation only. This module is not imported by the chart builder."""
import json
from pathlib import Path
from .golden_mouth import golden_mouth,LAYERS

def compare():
    path=Path(__file__).resolve().parent/"collation"/"jinkou_boards.json"
    corpus=json.loads(path.read_text(encoding="utf-8"))
    records=[]
    for source in corpus["rows"]:
        chart=golden_mouth(source["inputs"])
        computed=[r.get("name", r["value"]) for r in chart["four_positions"]]
        attested=source["attested_positions"]
        differences=[{"layer":name,"computed":actual,"attested":old}
                     for name,actual,old in zip(LAYERS,computed,attested) if actual!=old]
        records.append({"id":source["id"],"inputs":source["inputs"],"computed":computed,
                        "attested":attested,"different_positions":differences})
    agree=sum(not r["different_positions"] for r in records)
    return {"source":corpus["source"],"kind":"公开古本四位校勘","positions":list(LAYERS),"record_count":len(records),
            "all_four_agree":agree,"one_or_more_differ":len(records)-agree,"records":records,
            "event_questions":0}
