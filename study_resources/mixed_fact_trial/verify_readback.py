"""Offline checks for receipt decoding and frozen request identity."""

import subprocess
import sys
import tempfile
from pathlib import Path

import readback
import trial


def event(value):
    return b"data: " + trial.canon(value).rstrip(b"\n") + b"\r\n\r\n"


def main():
    corpus = trial.AvailablePapers()
    plan = trial.read(trial.PLAN)
    case = plan["first_tranche"][0]
    selected_content = None
    letters = set()
    for order in trial.VARIANTS:
        _, paper = trial.extract(corpus, plan, case, order)
        options = paper["options"]
        if selected_content is None:
            _, alternate = trial.extract(corpus, plan, case, trial.VARIANTS[1])
            selected_content = next(value for key, value in options.items() if alternate["options"][key] != value)
        letter = next(key for key, value in options.items() if value == selected_content)
        letters.add(letter)
        body = trial.canon(trial.request_for(paper, "astra"))
        data = {
            "id": "offline-example",
            "model": trial.MODEL_IDS["astra"][0],
            "status": "completed",
            "output": [{"type": "message", "role": "assistant",
                        "content": [{"type": "output_text", "text": letter}]}],
        }
        delta = event({"type": "response.output_text.delta", "delta": letter})
        terminal = event({"type": "response.completed", "response": data})
        for raw in (trial.canon(data), delta + terminal):
            result = readback.normalize(raw, body, corpus, plan, case, order, "astra")
            assert result["state"] == "selected" and result["option_content"] == selected_content
            assert result["receipt_sha256"] == trial.sha(raw)
            assert result["request_sha256"] == trial.sha(body)
        for tail in (terminal[:-2], b"data: {oops}\r\n\r\n", b"data: \xe4"):
            result = readback.normalize(delta + tail, body, corpus, plan, case, order, "astra")
            assert result["state"] in {"incomplete", "malformed_receipt"}
            assert result["visible_text"] == letter and "option_letter" not in result
        try:
            readback.normalize(delta + terminal, body + b"\n", corpus, plan, case, order, "astra")
        except ValueError as error:
            assert str(error) == "Archived request differs from the freeze"
        else:
            raise AssertionError("Modified request was accepted")
    assert len(letters) == 2
    assert readback.normalized_selected("A", {"A": "one", "B": "A"})["state"] == "ambiguous_choice"
    assert readback.normalized_selected('{"choice":"A","choice":"B"}', {})["state"] == "invalid_format"
    step_chunk = {"choices": [{"index": 0, "delta": {"content": "A"}, "finish_reason": "stop"}]}
    assert readback.decode(event(step_chunk) + b"data: [DONE]\n\n", "step")["transport_state"] == "complete"
    step_result = readback.decode(event(step_chunk) + b"data: [DONE]\n", "step")
    assert step_result["transport_state"] == "incomplete" and step_result["visible_text"] == "A"
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "request.json"
        subprocess.run(
            [sys.executable, "-B", str(trial.HERE / "trial.py"), "request",
             "--case", case, "--order", order, "--provider", "astra", "--out", str(path)],
            check=True,
        )
        assert path.read_bytes() == body
    print("Offline receipt and frozen-request checks passed.")


if __name__ == "__main__":
    main()
