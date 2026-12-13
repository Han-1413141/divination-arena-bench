"""Exercise every public request and the sealed grading transition on synthetic receipts."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from exam import (PLAN, VIEWS, SIZE, Panel, trial, decode, open_cases, open_grade, inventory,
                  load, prepare_review, recover, require, scored)
from verify_accuracy import native


def reject(action):
    try:
        action()
    except (ValueError, TypeError, KeyError, FileNotFoundError):
        return
    raise AssertionError("Unexpected admission")


def fixture(provider, n, text):
    return trial.canon(native(provider, f"fixture-{n}", text))


def test_all(panel, plan):
    seen = set()
    for n, row in enumerate(plan["rows"]):
        case, view = row["case_id"], row["view"]
        body = panel.issue(case, view)
        original = panel.cases[case]
        require(body["question"] == original["question"] and "options" not in body, "Different task")
        if view == "native":
            ref = body["chart"]["reference"]
            chart = original["chart"]
            for key in ("rows","qs","cut","row_roles","positions","orientation_reported","fallen_cards","deck"):
                if key in chart:
                    require(chart[key] == ref[key], "Different draw")
            require(len(chart["rows"]) == len(ref["逐行"]), "Missing row")
            for line, forecast in zip(chart["rows"], ref["逐行"], strict=True):
                expected = [[a,b] for a,b in zip(line,line[1:])]
                require(expected == [r["牌号"] for r in forecast["相邻"]], "Wrong adjacent positions")
            used = set(chart.get("fallen_cards", []) + chart["qs"] + sum(chart["rows"], []))
            require(used == set(map(int,ref["cards"])), "Missing cards")
            require(all(r["meaning_zh"] and r["extension_zh"] for r in ref["cards"].values()),
                    "Missing core or extended reference")
        elif view == "draw_only":
            require(body["chart"] == original["chart"], "Unassisted case changed")
        else:
            require(set(body) == {"method", "question", "case_id"}, "Card leak in control")
        inputs = []
        for provider in trial.PROVIDERS:
            data = panel.request(case, view, provider)
            require(trial.sha(data) not in seen, "Reused request")
            seen.add(trial.sha(data))
            envelope = json.loads(data)
            messages = envelope.get("input", envelope.get("messages"))
            require([m["role"] for m in messages] == ["user"], "Role leakage")
            require(not ({"instructions", "tools", "previous_response_id", "conversation"} & set(envelope)),
                    "Not an isolated request")
            part = messages[0]["content"]
            user = part[0]["text"] if isinstance(part, list) else part
            require(case not in user and "://" not in user and "esoterikforum" not in user.lower(),
                    "Research identifiers inside user content")
            inputs.append(user)
            final = decode(panel, case, view, provider, data, fixture(provider, n, "某项活动"))
            require(final["state"] == "awaiting_blind_review", "No native reply")
        require(inputs[0] == inputs[1], "Provider content differs")
    require(len(seen) == len(trial.PROVIDERS) * SIZE * len(VIEWS), "Partial checks")


def test_offline_judges(panel, plan, path):
    # The simulated identities below are deliberately scoped to this offline test.
    known = {}

    def sample_verify(payload, signature):
        return known.get((payload, signature))

    def sample_receipt(review, tag, slot, label):
        name = "fixture-judge-" + str(slot)
        vote = open_grade.make_receipt(review, tag, slot, name, label, "仅供程序测试")
        payload = open_grade.signed_bytes(vote)
        token = "fixture-" + hashlib.sha256(payload).hexdigest()
        known[payload, token] = name
        return dict(vote, signature=token)

    facts = open_cases(path, panel, plan)
    with TemporaryDirectory() as td:
        root = Path(td)
        index = root / "records.json"
        rows = []
        for n, case in enumerate(panel.cases):
            body = panel.request(case, "native", "astra")
            request = f"{n}.request"
            receipt = f"{n}.receipt"
            (root / request).write_bytes(body)
            (root / receipt).write_bytes(fixture("astra", n, "弃答" if n == 0 else "仅用于离线测试"))
            rows.append(dict(case_id=case, provider="astra", view="native", request=request, receipt=receipt))
        def write(items):
            index.write_bytes(trial.canon(dict(rows=items, manifest_sha256=trial.sha(PLAN.read_bytes()))))
        def read():
            return recover(index, panel, "astra", "native")
        write(rows[:-1])
        reject(lambda: prepare_review(read(), facts))
        write(rows + [rows[0]])
        reject(read)
        write(rows)
        receipts = read()
        require(inventory(receipts)["closed"], "Not recovered")
        review = prepare_review(receipts, facts)
        roster = list(open_grade.packets(review))
        require(len(roster) == SIZE - 1, "Lost or invented blind review")
        votes = [sample_receipt(review, tag, slot, "hit" if i < 2 else "miss")
                 for i, tag in enumerate(roster) for slot in (1, 2)]
        def score_now(seq):
            return scored(index, "astra", "native", path, review, seq, sample_verify, review["plan_sha256"])
        require(score_now(votes[:-1])["accuracy"] is None, "Released incomplete result")
        result = score_now(votes)
        require(result["correct"] == 2 and result["accuracy"] == 2/SIZE and result["empty_or_abstained"] == 1,
                "Denominator changed")
        require(result["splits"]["draw_timing"]["previous_day"]["n"] == 11 and
                result["splits"]["equally_weighted_accounts"]["count"] == 6, "Incorrect splits")
        reject(lambda: score_now([dict(votes[0], signature="invalid")] + votes[1:]))
        (root / rows[1]["receipt"]).write_bytes(fixture("astra", 1, "已更改答案"))
        reject(lambda: score_now(votes))
        (root / rows[1]["receipt"]).write_bytes((root / rows[0]["receipt"]).read_bytes())
        reject(read)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--opening", type=Path)
    args = parser.parse_args()
    panel = Panel()
    plan = panel.bound()
    test_all(panel, plan)
    case = next(iter(panel.cases))
    wire = panel.request(case, "native", "astra")
    reject(lambda: decode(panel, case, "native", "astra", wire + b" ", b""))
    require(decode(panel, case, "native", "astra", wire, b"data: {")["state"] != "awaiting_blind_review",
            "Interrupted SSE admitted")
    if args.opening:
        test_offline_judges(panel, plan, args.opening)
    print("Checked protocol fixtures only", SIZE, "cases,", len(plan["rows"]),
          "forms; verified sealed facts:", bool(args.opening))


if __name__ == "__main__":
    main()
