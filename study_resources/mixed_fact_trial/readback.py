"""Read an archived official reply and recover the chosen option without opening the key."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import unicodedata

import trial


def frames(text):
    pending = []
    for line in re.split(r"\r\n|\r|\n", text)[:-1]:
        if line.startswith("data:"):
            pending.append(line[5:].removeprefix(" "))
        elif not line and pending:
            yield "\n".join(pending)
            pending.clear()


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def packet_object(content):
    result = json.loads(content, object_pairs_hook=unique_object)
    if not isinstance(result, dict):
        raise ValueError("expected a JSON object")
    return result


def parse_wire(raw):
    try:
        text = raw.decode("utf-8-sig")
        invalid_encoding = False
    except UnicodeDecodeError as error:
        text = raw[:error.start].decode("utf-8-sig")
        invalid_encoding = True
    if text.lstrip().startswith("{"):
        try:
            return [packet_object(text)], False, True, invalid_encoding
        except ValueError:
            return [], False, False, True

    packets = []
    done = False
    for content in frames(text):
        if done:
            return packets, True, done, True
        if content == "[DONE]":
            done = True
        else:
            try:
                packets.append(packet_object(content))
            except ValueError:
                return packets, True, done, True
    return packets, True, done, invalid_encoding


def public_usage(value):
    if not isinstance(value, dict):
        return {}
    return {field: value[field] for field in ("input_tokens", "output_tokens", "total_tokens",
                                             "prompt_tokens", "completion_tokens")
            if type(value.get(field)) is int and value[field] >= 0}


def astra_reply(packets, stream, _done):
    if not packets:
        return {"transport_state": "no_native_receipt", "visible_text": ""}
    terminals = {"response.completed", "response.incomplete", "response.failed"}
    endings = [event for event in packets if isinstance(event.get("type"), str) and event["type"] in terminals]
    partial = "".join(
        event["delta"] for event in packets
        if event.get("type") == "response.output_text.delta" and isinstance(event.get("delta"), str)
    )
    if stream and any(event.get("type") == "error" for event in packets):
        return {"transport_state": "provider_error", "visible_text": partial}
    if stream and any(
        not isinstance(event.get("type"), str)
        or (event["type"] == "response.output_text.delta" and not isinstance(event.get("delta"), str))
        for event in packets
    ):
        return {"transport_state": "malformed_receipt", "visible_text": partial}
    if stream and not endings:
        return {"transport_state": "incomplete", "visible_text": partial}
    if stream and (len(endings) != 1 or endings[0] is not packets[-1]):
        return {"transport_state": "malformed_receipt", "visible_text": partial}
    data = endings[0].get("response") if stream else packets[0]
    if not isinstance(data, dict):
        return {"transport_state": "malformed_receipt", "visible_text": partial}
    if stream and data.get("status") != endings[0]["type"].removeprefix("response."):
        return {"transport_state": "malformed_receipt", "visible_text": partial}
    visible = []
    refusal = False
    unexpected = []
    for item in objects(data, "output"):
        kind = item.get("type")
        if kind == "message" and item.get("role") == "assistant":
            for part in objects(item, "content"):
                kind = part.get("type")
                if kind == "output_text":
                    if not isinstance(part.get("text"), str):
                        unexpected.append("invalid_text")
                    else:
                        visible.append(part["text"])
                elif kind == "refusal":
                    refusal = True
                else:
                    unexpected.append(kind)
        elif kind != "reasoning":
            unexpected.append(kind)
    visible_text = "".join(visible)
    if partial and partial != visible_text and data.get("status") == "completed":
        unexpected.append("stream_text_differs_from_terminal")
    state = (
        "provider_error" if data.get("error") or data.get("status") == "failed" else
        "incomplete" if data.get("status") != "completed" else
        "refused" if refusal else "unexpected_output" if unexpected else "complete"
    )
    return {
        "transport_state": state, "visible_text": visible_text or partial,
        "response_id": data.get("id"), "response_model": data.get("model"),
        "usage": public_usage(data.get("usage")),
        "other_visible_item_types": unexpected,
    }


def objects(packet, field):
    value = packet.get(field, [])
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError(f"Malformed {field}")
    return value


def step_reply(packets, stream, done):
    if not packets:
        return {"transport_state": "no_native_receipt", "visible_text": ""}
    ids, models = set(), set()
    endings = []
    visible = []
    unexpected = []
    refusal = False
    usage = {}
    for packet in packets:
        for field, observed in (("id", ids), ("model", models)):
            value = packet.get(field)
            if value is None:
                continue
            if not isinstance(value, str) or not value:
                return {"transport_state": "malformed_receipt", "visible_text": "".join(visible)}
            observed.add(value)
        if len(ids) > 1 or len(models) > 1:
            return {"transport_state": "mixed_native_receipts", "visible_text": "".join(visible)}
        if packet.get("error"):
            return {"transport_state": "provider_error", "visible_text": "".join(visible)}
        usage.update(public_usage(packet.get("usage")))
        try:
            choices = objects(packet, "choices")
        except ValueError:
            return {"transport_state": "malformed_receipt", "visible_text": "".join(visible)}
        if len(choices) > 1 or (choices and endings):
            unexpected.append("extra_choice")
        for choice in choices:
            if choice.get("index", 0) != 0:
                unexpected.append("extra_choice")
                continue
            payload = choice.get("delta", {}) if stream else choice.get("message", {})
            if not isinstance(payload, dict):
                return {"transport_state": "malformed_receipt", "visible_text": "".join(visible)}
            content = payload.get("content")
            if isinstance(content, str):
                visible.append(content)
            elif content is not None:
                unexpected.append("structured_visible_output")
            if payload.get("tool_calls") or payload.get("function_call"):
                unexpected.append("tool_call")
            if payload.get("refusal"):
                refusal = True
            if choice.get("finish_reason") is not None:
                endings.append(choice["finish_reason"])
    state = (
        "incomplete" if not done or len(endings) != 1 else
        "refused" if refusal or endings == ["content_filter"] else
        "unexpected_output" if unexpected else
        "incomplete" if endings != ["stop"] else "complete"
    )
    return {
        "transport_state": state, "visible_text": "".join(visible),
        "response_id": next(iter(ids), None), "response_model": next(iter(models), None),
        "usage": usage, "other_visible_item_types": unexpected,
    }


def decode(raw, provider):
    packets, stream, done, malformed = parse_wire(raw)
    try:
        reply = (astra_reply if provider == "astra" else step_reply)(packets, stream, done)
    except (ValueError, TypeError):
        partial = "".join(
            event["delta"] for event in packets
            if event.get("type") == "response.output_text.delta" and isinstance(event.get("delta"), str)
        )
        reply = {"transport_state": "malformed_receipt", "visible_text": partial}
    if malformed:
        reply["transport_state"] = "malformed_receipt"
    return {**reply, "receipt_bytes": len(raw), "receipt_sha256": trial.sha(raw)}


def normalized_selected(visible, options):
    text = visible.strip()
    if not text:
        return {"state": "no_answer"}
    if text.startswith("{"):
        try:
            alleged = packet_object(text)
        except (ValueError, TypeError):
            return {"state": "invalid_format"}
        if type(alleged) is not dict or set(alleged) != {"choice"} or not isinstance(alleged["choice"], str):
            return {"state": "invalid_format"}
        text = alleged["choice"].strip()
    text = unicodedata.normalize("NFC", text)
    if text == "弃答":
        return {"state": "abstained"}
    options_nfc = {key: unicodedata.normalize("NFC", val) for key, val in options.items()}
    candidates = {key for key, value in options_nfc.items() if value == text or key == text}
    if not candidates:
        return {"state": "invalid_choice"}
    if len(candidates) != 1:
        return {"state": "ambiguous_choice"}
    letter = candidates.pop()
    return {"state": "selected", "option_letter": letter, "option_content": options[letter]}


def normalize(raw, wire_raw, corpus, plan, case_id, order, provider):
    row, paper = trial.extract(corpus, plan, case_id, order)
    forms = row["forms"][order]
    registered = forms["provider_requests"].get(provider)
    trial.require(registered and trial.sha(wire_raw) == registered, "Archived request differs from the freeze")
    reply = decode(raw, provider)
    if reply["transport_state"] == "complete":
        model, _ = trial.MODEL_IDS[provider]
        actual = reply.get("response_model")
        if not isinstance(reply.get("response_id"), str) or not reply["response_id"]:
            result = {"state": "missing_native_id"}
        elif not isinstance(actual, str) or not re.fullmatch(re.escape(model) + r"(?:-\d{4}-\d{2}-\d{2})?", actual):
            result = {"state": "actual_model_differs"}
        else:
            result = normalized_selected(reply["visible_text"], paper["options"])
    else:
        result = {"state": reply["transport_state"]}
    return {
        "case_id": case_id, "event_id": row["event_id"], "method": row["method"], "provider": provider,
        "order": order, "physical_form": forms["physical_form"], "source_release": row["source_release"],
        "adjudication_group": row["adjudication_group"], "request_sha256": registered,
        "request_bytes": len(wire_raw), **reply, **result,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True)
    parser.add_argument("--order", choices=trial.VARIANTS, default="baseline")
    parser.add_argument("--provider", required=True, choices=trial.PROVIDERS)
    parser.add_argument("--wire-request", type=Path, required=True)
    parser.add_argument("--native-reply", type=Path, required=True)
    args = parser.parse_args()
    result = normalize(
        args.native_reply.read_bytes(), args.wire_request.read_bytes(),
        trial.AvailablePapers(), trial.read(trial.PLAN), args.case, args.order, args.provider,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
