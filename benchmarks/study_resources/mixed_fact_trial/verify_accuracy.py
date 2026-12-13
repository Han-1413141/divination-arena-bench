"""Exercise the paired accuracy path using synthetic wire receipts."""

from pathlib import Path
from tempfile import TemporaryDirectory

import accuracy
import trial


def write_json(path, value):
    path.write_bytes(trial.canon(value))


def native(provider, identifier, choice):
    model, _ = trial.MODEL_IDS[provider]
    if provider == "astra":
        return {"id": identifier, "model": model, "status": "completed", "output": [
            {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": choice}]}
        ]}
    return {"id": identifier, "model": model, "choices": [
        {"index": 0, "finish_reason": "stop", "message": {"content": choice}}
    ]}


def main():
    plan = trial.read(trial.PLAN)
    manifest = trial.sha(trial.PLAN.read_bytes())
    corpus = trial.AvailablePapers()
    case = next(row for row in accuracy.cases_for(plan, "first24") if row["method"] == "daliuren")["case_id"]
    envelope = {"manifest_sha256": manifest, "cohort": "first24"}

    with TemporaryDirectory() as directory:
        folder = Path(directory)
        receipt_path, judge_path = folder / "receipts.json", folder / "judges.json"
        archive, labels = [], []
        _, base = trial.extract(corpus, plan, case, "baseline")
        target = next(iter(base["options"].values()))
        for provider in trial.PROVIDERS:
            option_status = "correct" if provider == "astra" else "incorrect"
            chosen = target if provider == "astra" else next(opt for opt in base["options"].values()
                                                              if opt != target)
            for order in trial.VARIANTS:
                unit = {"provider": provider, "case_id": case, "order": order}
                _, paper = trial.extract(corpus, plan, case, order)
                letter = next(key for key, opt in paper["options"].items() if opt == chosen)
                request = folder / f"{provider}-{order}-request.json"
                reply = folder / f"{provider}-{order}-reply.json"
                write_json(request, trial.request_for(paper, provider))
                write_json(reply, native(provider, f"fixture-{provider}-{order}", letter))
                archive.append({**unit, "request": request.name, "receipt": reply.name})
                labels.append({**unit, "receipt_sha256": trial.sha(reply.read_bytes()),
                               "option_content": chosen, "status": option_status})
        write_json(receipt_path, {**envelope, "rows": archive})
        write_json(judge_path, {**envelope, "rows": labels[:-1]})
        partial = accuracy.summarize(receipt_path, judge_path, "first24")
        matched = [row for row in partial["matched_same_order"] if row["method"] == "daliuren"]
        assert matched[0]["outcomes"] == {"astra_only": 1}
        assert matched[1]["outcomes"] is None
        assert all(row["accuracy"] is None for row in partial["accuracy_by_method"] if row["method"] == "tarot")
        write_json(judge_path, {**envelope, "rows": labels})
        report = accuracy.summarize(receipt_path, judge_path, "first24")
        method_accuracy = [(row["provider"], row["accuracy"]) for row in report["accuracy_by_method"]
                           if row["method"] == "daliuren"]
        assert method_accuracy == [("astra", 1), ("astra", 1), ("step", 0), ("step", 0)]
        assert all(row["same_option_content"] == 1 for row in report["option_order_check"]
                   if row["method"] == "daliuren")
        conflicting = [*labels[:-1], {**labels[-1], "status": "correct"}]
        write_json(judge_path, {**envelope, "rows": conflicting})
        try:
            accuracy.summarize(receipt_path, judge_path, "first24")
        except ValueError as error:
            assert "conflicting judgments" in str(error)
        else:
            raise AssertionError("Conflicting content grades across orders were accepted")
        write_json(judge_path, {**envelope, "rows": [{**labels[0], "option_content": "tampered"}]})
        try:
            accuracy.summarize(receipt_path, judge_path, "first24")
        except ValueError as error:
            assert str(error) == "Judged option differs from the original response content"
        else:
            raise AssertionError("Modified chosen content was accepted")
    print("Frozen paired accuracy and option-order checks passed with protocol fixtures.")


if __name__ == "__main__":
    main()
