"""Freeze single-case text and image requests locally. This module performs no API requests."""
from __future__ import annotations

import argparse
from base64 import b64decode, b64encode
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

import edition_cli
from reference_cards import card_entry

STIMULI = ("image", "text")
FORMS = ("A", "B")
API_FORMATS = ("responses", "chat-completions")
EDITION = "thoth-contest-stimulus-1.0"
MANIFEST = HERE / "stimulus_manifest.json"


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")


def digest(value):
    return sha256(value).hexdigest()


def material(case, form, stimulus):
    rows, _ = edition_cli.verify()
    edition_cli.require(case in rows and form in FORMS and stimulus in STIMULI, "Unknown case, form or stimulus")
    row = rows[case]
    paper = edition_cli.read(HERE / row["forms"][form]["path"])
    question = paper["question"]
    cards = []
    for card in paper["chart"]:
        guide = card_entry("tarot", card["source_name"], card["orientation"], paper["deck"])
        edition_cli.require(guide["resolution"] == "identified", "Thoth card could not be identified")
        reference = {key: guide[key] for key in ("printed_title_en", "core_meaning", "extended_meaning", "suit_element",
                                                 "rank_element", "decan", "correspondence") if key in guide}
        cards.append({"位置": card["position"], "原牌名": card["source_name"], "牌名": guide["name_zh"],
                      "原记朝向": guide["orientation"], "牌义参考": reference})
    mask = paper["mask"]
    if stimulus == "image":
        mask_path = (HERE / row["mask"]).resolve()
        edition_cli.require(mask_path.is_relative_to(HERE / "masks") and mask_path.suffix == ".png", "Unregistered image")
        visual = "附图为题目遮盖图。"
        image = mask_path.read_bytes()
        edition_cli.require(image.startswith(b"\x89PNG\r\n\x1a\n"), "Expected PNG")
    else:
        visual = {"宽": mask["width"], "高": mask["height"], "单一颜色_RGB": mask["rgb"]}
        image = None
    text = encoded({"情境": paper["context"], "所问事项": question["prompt"], "候选": question["options"],
                    "原牌组": paper["deck"], "原牌顺序与牌义": cards, "遮盖图": visual,
                    "回答方式": "选择一项并只返回该选项文字。无法判断可以回复“弃答”。"}).decode("utf-8")
    edition_cli.require("http://" not in text and "https://" not in text, "Research link in subject data")
    return text, image


def request(text, image, api_format, model, effort, max_tokens):
    edition_cli.require(type(max_tokens) is int and max_tokens > 0 and model.strip(), "A model and positive token limit are required")
    data_url = "data:image/png;base64," + b64encode(image).decode("ascii") if image is not None else None
    if api_format == "responses":
        content = [{"type": "input_text", "text": text}]
        if data_url is not None:
            content.append({"type": "input_image", "image_url": data_url, "detail": "auto"})
        payload = {"model": model, "input": [{"role": "user", "content": content}],
                   "stream": True, "store": False, "max_output_tokens": max_tokens}
        if effort is not None:
            payload["reasoning"] = {"effort": effort}
    elif api_format == "chat-completions":
        content = [{"type": "text", "text": text}]
        if data_url is not None:
            content.append({"type": "image_url", "image_url": {"url": data_url, "detail": "auto"}})
        payload = {"model": model, "messages": [{"role": "user", "content": content}],
                   "stream": True, "max_tokens": max_tokens}
        if effort is not None:
            payload["reasoning_effort"] = effort
    else:
        raise ValueError("Unknown request format")
    return payload


def identify(text, image):
    return {"text_sha256": digest(text.encode("utf-8")),
            "image_sha256": digest(image) if image is not None else None}


def inventory():
    rows, commitment = edition_cli.verify()
    cases = {}
    for case in rows:
        cases[case] = {
            form: {view: identify(*material(case, form, view)) for view in STIMULI} for form in FORMS
        }
    return {"edition": EDITION, "source_manifest_sha256": commitment["manifest_sha256"], "cases": cases}


def verified_material(case, form, stimulus):
    text, image = material(case, form, stimulus)
    approved = edition_cli.read(MANIFEST)["cases"][case][form][stimulus]
    edition_cli.require(identify(text, image) == approved, "Input differs from its frozen digest")
    return text, image


def validate():
    approved = inventory()
    edition_cli.require(MANIFEST.read_bytes() == encoded(approved), "Frozen stimulus manifest differs")
    count = 0
    for case in approved["cases"]:
        for form in FORMS:
            for stimulus in STIMULI:
                text, image = verified_material(case, form, stimulus)
                for api_format in API_FORMATS:
                    body = request(text, image, api_format, "local-verification-only", None, 128)
                    messages = body["input"] if api_format == "responses" else body["messages"]
                    content = messages[0]["content"]
                    edition_cli.require(len(messages) == 1 and messages[0]["role"] == "user"
                                        and content[0]["text"] == text, "Request changed the text")
                    if stimulus == "image":
                        encoded_image = content[1]["image_url"]
                        if isinstance(encoded_image, dict):
                            encoded_image = encoded_image["url"]
                        edition_cli.require(b64decode(encoded_image.split(",", 1)[1], validate=True) == image,
                                            "Request changed the image")
                    else:
                        edition_cli.require(len(content) == 1, "Text condition contains an image")
                    count += 1
    return {"cases": len(approved["cases"]), "stimulus_versions": count // len(API_FORMATS),
            "request_shapes_verified_offline": count, "model_requests_sent": 0}


def archive(directory, text, image, body, case, form, stimulus):
    directory.mkdir(parents=True)
    text_path = directory / "input.txt"
    text_path.write_bytes(text.encode("utf-8"))
    if image is not None:
        (directory / "cover.png").write_bytes(image)
    (directory / "request.json").write_bytes(body)
    record = {"edition": EDITION, "case_id": case, "order": form, "stimulus": stimulus,
              **identify(text, image), "request_sha256": digest(body)}
    (directory / "input_manifest.json").write_bytes(encoded(record))
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("verify")
    actions.add_parser("freeze")
    issue = actions.add_parser("request")
    issue.add_argument("--case", required=True)
    issue.add_argument("--form", choices=FORMS, default="A")
    issue.add_argument("--stimulus", choices=STIMULI, default="image")
    issue.add_argument("--api-format", choices=API_FORMATS, required=True)
    issue.add_argument("--model", required=True)
    issue.add_argument("--effort")
    issue.add_argument("--max-tokens", type=int, default=2048)
    issue.add_argument("--out", type=Path, help="An unused local directory for exact input files")
    args = parser.parse_args()
    if args.action in ("verify", "freeze"):
        if args.action == "freeze" and not MANIFEST.exists():
            with MANIFEST.open("xb") as sink:
                sink.write(encoded(inventory()))
        output = validate()
    else:
        text, image = verified_material(args.case, args.form, args.stimulus)
        output = request(text, image, args.api_format, args.model, args.effort, args.max_tokens)
        if args.out is not None:
            output = archive(args.out, text, image, encoded(output), args.case, args.form, args.stimulus)
    sys.stdout.buffer.write(encoded(output))


if __name__ == "__main__":
    main()
