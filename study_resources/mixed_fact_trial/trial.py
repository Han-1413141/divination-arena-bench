"""Freeze and emit a common paper for an official multimodel fact trial."""

from __future__ import annotations

import argparse
import sys
import base64
from collections import Counter, defaultdict
from hashlib import sha256
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PLAN = HERE / "manifest.json"
SEED = "modern-mixed-fact-trial-v1-seed"
SOURCE_ROUNDS = (10, 11, 12)
TRIAL_SIZE = 100
FIRST_TRANCHE = 24
VARIANTS = ("baseline", "reordered")
PROVIDERS = ("astra", "step")
MODEL_IDS = {"astra": ("gpt-6.2-astra", "max"), "step": ("step-5", "high")}
HIDDEN_FIELDS = frozenset({
    "correct_answer", "correct_base_option", "gold", "answers", "answer_key",
    "official_key", "champion_answer", "ground_truth", "actual_outcome",
    "feedback_url", "source_url", "reveal_url", "judge_commitment",
})
HELP = (
    '请根据以下本案材料作答。输出 {"choice":"A"} 这样的单项 JSON；'
    'choice 可用选项字母或原选项文字。不确定时用 {"choice":"弃答"}。'
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def canon(item):
    return (json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def sha(raw):
    return sha256(raw).hexdigest()


def digest(item):
    return sha(canon(item))


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def blind(value):
    if isinstance(value, dict):
        hidden = HIDDEN_FIELDS.intersection(value)
        require(not hidden, "A scoring or research source field is present in recipient material")
        for item in value.values():
            blind(item)
    elif isinstance(value, list):
        for item in value:
            blind(item)


class AvailablePapers:
    def __init__(self):
        self.source_manifests = {}
        self.formats = {}
        self.cases = {}
        registered = [
            json.loads(line) for line in (ROOT / "docs/modern100/registry/events.jsonl").read_text(
                encoding="utf-8-sig").splitlines()
        ]
        registry = {case: row for row in registered for case in row["case_ids"]}
        for number in SOURCE_ROUNDS:
            folder = ROOT / f"field_round{number}"
            manifest = folder / "forms_manifest.json"
            self.source_manifests[manifest.relative_to(ROOT).as_posix()] = sha(manifest.read_bytes())
            if number == 10:
                renderer = module(folder / "forms.py", "mixed_v10")
                store = renderer.parse_source_cases()
            elif number == 11:
                renderer = module(folder / "paper.py", "mixed_v11")
                store = renderer.source_index()
            else:
                renderer = module(folder / "paper.py", "mixed_v12")
                store = renderer.Papers()
            self.formats[number] = (renderer, store)
            rows = read(manifest)["rows"]
            entries = rows.items() if isinstance(rows, dict) else ((row["case_id"], row) for row in rows)
            for case_id, row in entries:
                if row.get("era") == "undated":
                    continue
                meta = registry[case_id]
                view = row.get("native_method", row.get("method"))
                if view == "yizhan_recorded" and "yizhan" in row.get("views", {}):
                    view = "yizhan"
                variants = row["views"][view] if "views" in row else {form: row[form] for form in VARIANTS}
                method = view if view in meta["native_methods"] else meta["native_methods"][0]
                self.cases[case_id] = {
                    "case_id": case_id,
                    "event_id": meta["event_id"],
                    "method": method,
                    "view": view,
                    "source_release": row.get("release", f"field-v0.{number}.0"),
                    "source_number": number,
                    "adjudication_group": row.get("group", row.get("source")),
                    "evidence": meta.get("evidence_layer"),
                    "analysis_groups": meta.get("analysis_groups", []),
                    "variants": variants,
                }

    def paper(self, record, variant):
        number = record["source_number"]
        renderer, store = self.formats[number]
        case_id = record["case_id"]
        shape = record["variants"][variant]
        physical = shape["physical_form"]
        if number == 10:
            value = renderer.paper(case_id, store[case_id], record["view"], physical)
            native_sha = sha(renderer.encoded(value))
        elif number == 11:
            value = renderer.render(case_id, store[case_id], record["view"], physical)
            native_sha = renderer.freeze_hash(value)
        else:
            value = store.render(case_id, physical)
            native_sha = sha(renderer.canonical(value))
        require(native_sha == shape["sha256"], f"{case_id}: source paper differs from its released freeze")
        require(value["case_id"] == case_id, "Source case identity changed")
        blind(value)
        return value


def prompt_material(case):
    body = {key: value for key, value in case.items() if key != "media"}
    return HELP + "\n" + canon(body).decode("utf-8")


def request_for(case, provider):
    model, effort = MODEL_IDS[provider]
    text = prompt_material(case)
    images = case.get("media", [])
    if provider == "astra":
        content = [{"type": "input_text", "text": text}]
        for entry in images:
            binary = base64.b64decode(entry["base64"], validate=True)
            require(entry["media_type"] == "image/png" and sha(binary) == entry["sha256"]
                    and binary.startswith(b"\x89PNG\r\n\x1a\n"), "Released media fingerprint differs")
            content.append({"type": "input_image", "detail": "auto",
                            "image_url": f"data:image/png;base64,{entry['base64']}"})
        return {"model": model, "reasoning": {"effort": effort}, "stream": True, "store": False,
                "input": [{"role": "user", "content": content}]}
    require(not images, "The matched Step trial uses the preregistered text-only arm")
    return {
        "model": model, "reasoning_effort": effort, "stream": True,
        "stream_options": {"include_usage": True}, "messages": [{"role": "user", "content": text}],
    }


def identity(record):
    return {key: value for key, value in record.items() if key != "variants"}


def frozen_forms(corpus, record, providers):
    forms = {}
    original, alternate = (corpus.paper(record, variant) for variant in VARIANTS)
    require({k: v for k, v in original.items() if k != "options"} ==
            {k: v for k, v in alternate.items() if k != "options"},
            f"{record['case_id']}: options changed the rest of the material")
    require(original["options"] != alternate["options"] and
            set(original["options"].values()) == set(alternate["options"].values()),
            f"{record['case_id']}: alternatives do not preserve choice content")
    for variant, paper in zip(VARIANTS, (original, alternate), strict=True):
        forms[variant] = {
            "physical_form": record["variants"][variant]["physical_form"],
            "source_form_sha256": record["variants"][variant]["sha256"],
            "paper_sha256": digest(paper),
            "provider_requests": {provider: digest(request_for(paper, provider)) for provider in providers},
        }
    return {**identity(record), "forms": forms}


def selection(corpus):
    by_method = defaultdict(list)
    images = []
    seen_events = set()
    for record in corpus.cases.values():
        event = record["event_id"]
        require(event not in seen_events, f"More than one source entry for {event}")
        seen_events.add(event)
        baseline = corpus.paper(record, "baseline")
        if baseline.get("media"):
            images.append(record)
        else:
            by_method[record["method"]].append(record)
    for members in by_method.values():
        members.sort(key=lambda r: sha(f"{SEED}:{r['event_id']}".encode()))
    pool_counts = {method: len(rows) for method, rows in sorted(by_method.items())}
    chosen, seen_groups = [], set()
    while len(chosen) < TRIAL_SIZE:
        progress = False
        for method in sorted(by_method):
            members = by_method[method]
            if not members:
                continue
            progress = True
            pos = next((i for i, record in enumerate(members)
                        if set(record["analysis_groups"]).isdisjoint(seen_groups)), 0)
            record = members.pop(pos)
            seen_groups.update(record["analysis_groups"])
            chosen.append(record)
            if len(chosen) == TRIAL_SIZE:
                break
        require(progress, "Too few modern cases for the matched text arm")
    return chosen, images, pool_counts


def freeze(corpus):
    chosen, images, pool_counts = selection(corpus)
    return {
        "edition": "modern-mixed-fact-trial-v1",
        "condition": "same-paper direct text; charter prior to any evaluation request",
        "seed": SEED,
        "source_manifests": corpus.source_manifests,
        "models": {provider: {"model": model, "effort": effort} for provider, (model, effort) in MODEL_IDS.items()},
        "eligible_text_pool_by_method": pool_counts,
        "planned_first_tranche_n": FIRST_TRANCHE,
        "first_tranche": [record["case_id"] for record in chosen[:FIRST_TRANCHE]],
        "matched_cases": TRIAL_SIZE,
        "matched_cases_by_method": dict(sorted(Counter(row["method"] for row in chosen).items())),
        "paired_case_order": [record["case_id"] for record in chosen],
        "qualification_before_subject_dispatch": {
            "review": "Bind approval to this exact manifest, immutable human evidence and source grading commitments",
            "step_after_astra": "Same case and condition accepted by the official Astra/max transport first",
            "recording": "Isolated case and provider process; archive original wire and visible response separately",
        },
        "text_rows": [frozen_forms(corpus, row, PROVIDERS) for row in chosen],
        "original_image_appendix": [frozen_forms(corpus, row, ("astra",)) for row in images],
    }


def extract(corpus, plan, case_id, order):
    rows = plan["text_rows"] + plan["original_image_appendix"]
    row = next((item for item in rows if item["case_id"] == case_id), None)
    require(row is not None, "Case was not enrolled in this trial")
    source = corpus.cases[case_id]
    paper = corpus.paper(source, order)
    require(digest(paper) == row["forms"][order]["paper_sha256"], "Case differs from its trial freeze")
    return row, paper


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="operation", required=True)
    for action in ("freeze", "verify", "list"):
        commands.add_parser(action)
    for action in ("paper", "lookup", "request"):
        command = commands.add_parser(action)
        command.add_argument("--case", required=True)
        command.add_argument("--order", choices=VARIANTS, default="baseline")
        if action == "request":
            command.add_argument("--provider", required=True, choices=PROVIDERS)
            command.add_argument("--out", type=Path, help="Write exact frozen request bytes to a new file")
    args = parser.parse_args()
    corpus = AvailablePapers()
    if args.operation in ("freeze", "verify"):
        rebuilt = freeze(corpus)
        if args.operation == "freeze":
            with PLAN.open("xb") as f:
                f.write((json.dumps(rebuilt, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode())
        require(rebuilt == read(PLAN), "Trial freeze is inconsistent")
        print(json.dumps({"matched_cases": rebuilt["matched_cases"],
                          "methods": len(rebuilt["matched_cases_by_method"]),
                          "text_request_bodies": rebuilt["matched_cases"] * len(PROVIDERS) * len(VARIANTS),
                          "image_cases": len(rebuilt["original_image_appendix"])}, ensure_ascii=False))
        return
    plan = read(PLAN)
    if args.operation == "list":
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return
    row, paper = extract(corpus, plan, args.case, args.order)
    if args.operation == "request":
        spec = row["forms"][args.order]["provider_requests"]
        require(args.provider in spec, "Provider and condition differ from the approved trial arm")
        wire = request_for(paper, args.provider)
        require(digest(wire) == spec[args.provider], "Request does not match its frozen bytes")
        encoded = canon(wire)
        if args.out is None:
            sys.stdout.buffer.write(encoded)
        else:
            with args.out.open("xb") as destination:
                destination.write(encoded)
    elif args.operation == "lookup":
        print(json.dumps({key: paper[key] for key in ("case_id", "chart", "reference", "context") if key in paper},
                         ensure_ascii=False, indent=2))
    else:
        print(json.dumps(paper, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
