"""Exercise every public request and the sealed grading transition on synthetic receipts."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from .free import (trial, decode, open_cases, open_grade, inventory,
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
            panel.adapter.check_open(body, original)
        elif view == "recorded_only":
            require(body["chart"] == original["chart"], "Unassisted case changed")
        else:
            require(set(body) == {"method", "question", "case_id"}, "Information leak in control")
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
            require(case not in user and "://" not in user,
                    "Research identifiers inside user content")
            inputs.append(user)
            final = decode(panel, case, view, provider, data, fixture(provider, n, "某项活动"))
            require(final["state"] == "awaiting_blind_review", "No native reply")
        require(inputs[0] == inputs[1], "Provider content differs")
    require(len(seen) == len(trial.PROVIDERS) * panel.size * len(panel.views), "Partial checks")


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
            (root / receipt).write_bytes(fixture("astra", n, "弃答" if n == 0 and panel.size > 1 else "仅用于离线测试"))
            rows.append(dict(case_id=case, provider="astra", view="native", request=request, receipt=receipt))
        def write(items):
            index.write_bytes(trial.canon(dict(rows=items, manifest_sha256=trial.sha(panel.manifest.read_bytes()))))
        def read():
            return recover(index, panel, "astra", "native")
        write(rows[:-1])
        reject(lambda: prepare_review(read(), facts))
        write(rows + [rows[0]])
        reject(read)
        write(rows)
        receipts = read()
        require(inventory(receipts, panel.size)["closed"], "Not recovered")
        review = prepare_review(receipts, facts)
        roster = list(open_grade.packets(review))
        require(len(roster) == panel.size - int(panel.size > 1), "Lost or invented blind review")
        exact = getattr(panel.adapter, "exact", lambda fact, text: None)
        fact_by_id = {fact["case_id"]:fact for fact in facts}
        deterministic, labels = {}, {}
        for i, entry in enumerate(review["entries"]):
            tag = entry["blind_id"]
            forced = exact(fact_by_id[entry["case_id"]], entry["packet"]["text"])
            if forced is not None:
                deterministic[tag] = forced
            labels[tag] = forced if forced is not None else i < 2
        def ballots(choices):
            return [sample_receipt(review, tag, slot, "hit" if choices[tag] else "miss")
                    for tag in roster for slot in (1, 2)]
        votes = ballots(labels)
        def score_now(seq):
            return scored(panel, index, "astra", "native", path, review, seq, sample_verify, review["plan_sha256"])
        require(score_now(votes[:-1])["accuracy"] is None, "Released incomplete result")
        result = score_now(votes)
        require(result["correct"] == sum(labels.values()) and
                result["accuracy"] == sum(labels.values())/panel.size and result["empty_or_abstained"] == int(panel.size > 1),
                "Denominator changed")
        require(sum(r["n"] for r in result["splits"]["layer"].values())==panel.size and
                result["splits"]["equally_weighted_cluster"]["count"]<=panel.size,"Grouping failure")
        if deterministic:
            tag = next(iter(deterministic))
            contradict = {**labels, tag:not labels[tag]}
            reject(lambda: score_now(ballots(contradict)))
        reject(lambda: score_now([dict(votes[0], signature="invalid")] + votes[1:]))
        (root / rows[-1]["receipt"]).write_bytes(fixture("astra", 1, "已更改答案"))
        reject(lambda: score_now(votes))
        if panel.size > 1:
            (root / rows[-1]["receipt"]).write_bytes((root / rows[0]["receipt"]).read_bytes())
            reject(read)
        else:
            (root / rows[0]["receipt"]).write_bytes(fixture("astra", 0, "弃答"))
            require(scored(panel, index, "astra", "native", path, {}, [], sample_verify, None)["correct"] == 0,
                    "A blank one-item panel must score zero")

def check_open(Panel, opening=None):
    panel = Panel()
    plan = panel.bound()
    test_all(panel, plan)
    case = next(iter(panel.cases))
    wire = panel.request(case, "native", "astra")
    reject(lambda: decode(panel, case, "native", "astra", wire + b" ", b""))
    require(decode(panel, case, "native", "astra", wire, b"data: {")["state"] != "awaiting_blind_review",
            "Interrupted SSE admitted")
    if opening:
        test_offline_judges(panel, plan, opening)
    print("Checked protocol fixtures only", panel.size, "cases,", len(plan["rows"]),
          "forms; verified sealed facts:", bool(opening))
