"""Verify the public field-thirteen issue, supporting inputs and release counts."""

from collections import Counter
import json
import re

from paper import PLAN, Papers, make_plan


EXPECTED = {
    "daliuren": 1, "jinkoujue": 3, "kp_prashna": 3, "meihua": 4,
    "petit_lenormand": 12, "qimen": 3, "runes": 2, "symbolon": 3,
    "western_horary": 13,
}


def main():
    papers = Papers()
    frozen = make_plan(papers)
    if frozen != json.loads(PLAN.read_bytes()):
        raise ValueError("Frozen forms differ")
    rows = frozen["rows"]
    counts = Counter(row["method"] for row in rows.values())
    if counts != EXPECTED or frozen["counts_by_era"] != {"modern": 44}:
        raise ValueError(f"Unexpected field coverage: {counts}")
    for case, row in rows.items():
        for order in ("baseline", "reordered"):
            form = papers.render(case, row[order]["physical_form"])
            allowed = {"case_id", "method", "question", "chart", "options", "context", "reference"}
            if form.keys() - allowed or re.search(r"https?://", json.dumps(form, ensure_ascii=False)):
                raise ValueError(f"Source metadata may have entered the subject view: {case}")
    commitment = json.loads((PLAN.parent / "contests/commitment.json").read_bytes())
    if not re.fullmatch(r"[0-9a-f]{64}", commitment["digest"]):
        raise ValueError("Missing Daliuren commitment")
    print(json.dumps({"modern_cases": len(rows), "alternate_checks": len(rows),
                      "methods": counts}, ensure_ascii=False))


if __name__ == "__main__":
    main()
