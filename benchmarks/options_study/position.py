"""在同案辅助题面上轮换一个问题的选项。仅对原卷明列的备选答案计分。"""
from collections import Counter, defaultdict
from copy import deepcopy
from fractions import Fraction
from pathlib import Path
import json

import assist
import bench


ROOT = Path(__file__).resolve().parents[1]
FORMAT = "single-question-cyclic-v1"
TERMINAL_ZERO = {"abstained", "invalid", "refused", "interrupted"}
UNFINISHED = {"missing", "unknown", "unsubmitted"}


def choice_fields(packet, slots):
    questions = {}
    for q in packet["form"]["questions"]:
        opts = q.get("options")
        if opts and q["id"] in slots:
            bench.check(2 <= len(opts) <= 26, "当前答卷字母最多支持 26 项")
            questions[q["id"]] = opts
    return questions


def rotate(packet, question, offset):
    """原序题面及所有其他问题均按原字节内容交付。"""
    result = deepcopy(packet)
    if question is not None:
        q = next(q for q in result["form"]["questions"] if q["id"] == question)
        opts = q["options"]
        bench.check(type(offset) is int and 0 < offset < len(opts), "换序位移不适用")
        q["options"] = opts[offset:] + opts[:offset]
    return result


def freeze(edition, case_ids=None):
    registered = assist.editions()
    selected = sorted(edition.index if case_ids is None else case_ids)
    bench.check(selected and len(selected) == len(set(selected)) and set(selected) <= edition.index.keys(),
                "案号为空、重复或不在该分卷")
    plan = {"format": FORMAT, "edition": edition.root.relative_to(ROOT).as_posix(),
            "manifest_sha256": edition.sha256, "case_filter": selected, "cases": [], "runs": {}}
    for case in selected:
        row = edition.index[case]
        bench.check(registered[case].sha256 == edition.sha256, "本案与公开发行记录不符")
        opts = choice_fields(edition.unit(case), row["qids"])
        if not opts:
            continue
        packet = assist.CaseSession(case, row["method"]).paper()
        bench.check(choice_fields(packet, row["qids"]) == opts, "辅助题面改变了原卷选项")
        primary = f"{case}/primary"
        plan["runs"][primary] = {"case": case, "question": None, "offset": 0, "paper_sha256": bench.digest(packet)}
        targets = {}
        for qid, labels in opts.items():
            positions = [primary]
            for offset in range(1, len(labels)):
                run = f"{case}/{qid}/{offset}"
                bench.check(run not in plan["runs"], "重复的单案作答编号")
                plan["runs"][run] = {"case": case, "question": qid, "offset": offset,
                                    "paper_sha256": bench.digest(rotate(packet, qid, offset))}
                positions.append(run)
            targets[qid] = positions
        plan["cases"].append({"case": case, "method": row["method"], "targets": targets})
    bench.check(plan["cases"], "所选案例没有明列选项且可独立计分的问题")
    return plan


def open_plan(path):
    saved = bench.read(path)
    name = saved["edition"]
    editions = {e.root.relative_to(ROOT).as_posix(): e for e in assist.editions().values()}
    bench.check(name in editions, "分卷未在当前发行记录中")
    edition = editions[name]
    bench.check(saved == freeze(edition, saved["case_filter"]), "试卷或辅助盘已变，须使用冻结时的发行版")
    return saved, edition


def render(plan, edition, run):
    spec = plan["runs"].get(run)
    bench.check(spec is not None, "作答编号不在冻结计划内")
    case = spec["case"]
    packet = assist.CaseSession(case, edition.index[case]["method"]).paper()
    result = rotate(packet, spec["question"], spec["offset"])
    bench.check(bench.digest(result) == spec["paper_sha256"], "该份辅助题面摘要不符")
    return result


def describe(plan):
    groups = defaultdict(list)
    for case in plan["cases"]:
        groups[case["method"]].append(case["targets"])
    result = {}
    for method, cases in groups.items():
        sizes = [len(runs) for targets in cases for runs in targets.values()]
        alternates = sum(k - 1 for k in sizes)
        result[method] = {"cases": len(cases), "score_items": len(sizes), "original_runs": len(cases),
                          "alternate_runs": alternates, "choice_counts": dict(sorted(Counter(sizes).items())),
                          "uniform_guess_if_one_correct": float(sum(Fraction(1, k) for k in sizes) / len(sizes))}
    return result


def inventory():
    cases = defaultdict(list)
    totals = Counter()
    for case, edition in assist.editions().items():
        row = edition.index[case]
        totals[row["method"]] += len(row["qids"])
        fields = choice_fields(edition.unit(case), row["qids"])
        if fields:
            cases[row["method"]].append({"case": case, "method": row["method"], "targets": fields})
    counts = describe({"cases": [case for group in cases.values() for case in group]})
    return {method: {"all_score_items": total, "with_printed_options": counts.get(method, {}).get("score_items", 0),
                     "position_study": counts.get(method)} for method, total in sorted(totals.items())}


def verify_key(edition, key_path, nonce_path):
    key = bench.read(key_path)
    bench.check(key["manifest_sha256"] == edition.sha256, "评分册未绑定该卷")
    nonce = nonce_path.read_bytes()
    payload = json.dumps(key, ensure_ascii=False, separators=(",", ":"), sort_keys=True, allow_nan=False).encode()
    committed = bench.read(ROOT / "forms/extended_scorebook_commitments.json")["editions"].values()
    expected = {r["commitment"] for r in committed if r["manifest_sha256"] == edition.sha256}
    bench.check(len(nonce) == 32 and expected == {bench.bytes_hash(nonce + b"\0" + payload)},
                "持有端评分册与发布承诺不匹配")
    return key


def grade(plan, edition, responses, key):
    bench.check(responses["plan_sha256"] == bench.digest(plan), "答卷未绑定冻结计划")
    records = responses["runs"]
    bench.check(isinstance(records, dict) and records.keys() <= plan["runs"].keys(), "答卷含未知作答编号")
    results = defaultdict(list)
    for case in plan["cases"]:
        case_id = case["case"]
        # 判分仅需实发题面的题序与选项，盘面摘要已逐次校验。
        original = edition.unit(case_id)
        for qid, runs in case["targets"].items():
            rule = dict(key["cases"][case_id][qid])
            rule.setdefault("field", qid)
            bench.check(rule["field"] == qid, "本问题的独立计分字段未确认")
            states = []
            for run in runs:
                spec = plan["runs"][run]
                rec = records.get(run)
                if rec is None:
                    states.append("missing")
                    continue
                bench.check(rec["paper_sha256"] == spec["paper_sha256"], "作答与当时所见题面不匹配")
                status = rec["status"]
                if status in UNFINISHED | TERMINAL_ZERO:
                    states.append(status)
                    continue
                bench.check(status == "completed", "未知收件状态")
                form = rotate(original, spec["question"], spec["offset"])["form"]
                printed = {q["id"]: q for q in form["questions"]}
                answers = rec.get("answers")
                if not isinstance(answers, dict) or not answers.keys() <= printed.keys():
                    states.append("invalid")
                elif answers.get(qid) in ("", None):
                    states.append("abstained")
                else:
                    hit = bench.grade_slot(rule, answers, printed)
                    states.append("pending_review" if hit is None else ("correct" if hit else "incorrect"))
            results[case["method"]].append(states)
    summary = {}
    pending = UNFINISHED | {"pending_review"}
    for method, items in results.items():
        all_states = Counter(state for states in items for state in states)
        primary = [states[0] for states in items]
        any_pending = bool(pending & all_states.keys())
        summary[method] = {
            "score_items": len(items), "complete_items_all_positions": sum(not (pending & set(s)) for s in items),
            "states_by_item_position": dict(all_states),
            "primary_accuracy": None if pending & set(primary) else primary.count("correct") / len(items),
            "mean_accuracy_over_positions_per_item": None if any_pending else float(
                sum(Fraction(s.count("correct"), len(s)) for s in items) / len(items)),
            "accuracy_correct_at_every_position": None if any_pending else
                sum(all(state == "correct" for state in s) for s in items) / len(items),
        }
    return summary
