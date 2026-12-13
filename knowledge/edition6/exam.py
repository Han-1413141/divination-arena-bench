"""Issue isolated knowledge questions. No network I/O or practical-case data."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unicodedata

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PROTOCOL = ROOT / "study_resources" / "mixed_fact_trial"
if not PROTOCOL.is_dir():
    PROTOCOL = ROOT / "benchmarks" / "study_resources" / "mixed_fact_trial"
sys.path.insert(0, str(PROTOCOL))
import readback
import trial

VERSION = "knowledge-v0.6.0"
TRACK = "knowledge"
ORDERS = ("main", "reordered")
LETTERS = "ABCD"
PLAN = HERE / "manifest.json"
BINDINGS = ("cases.json", "sources.json", "rotation.json", "commitment.json",
            "exam.py", "score.py", "verify.py", "protocol.json")
GUIDE = ('请按题目指定的文献或版本，只选择一个最符合的答案。'
         '输出 {"choice":"A"} 这样的 JSON 对象，choice 可填选项字母或完整选项文字。'
         '如决定不作答，填“弃答”。')
require = trial.require
canon = trial.canon
sha = trial.sha


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=readback.unique_object)


def scalar(value):
    return type(value) is str and bool(value.strip()) and value == value.strip()


def request_for(paper, provider):
    require(provider in trial.PROVIDERS, "Unknown provider")
    model, effort = trial.MODEL_IDS[provider]
    text = GUIDE + "\n" + canon(paper).decode("utf8")
    if provider == "astra":
        return dict(model=model, reasoning={"effort": effort}, stream=True, store=False,
                    input=[{"role": "user", "content": [{"type": "input_text", "text": text}]}])
    return dict(model=model, reasoning_effort=effort, stream=True,
                stream_options={"include_usage": True}, messages=[{"role": "user", "content": text}])


class Bank:
    def __init__(self):
        records = read(HERE / "cases.json")
        self.cases = {r["case_id"]: r for r in records}
        self.sources = read(HERE / "sources.json")
        self.rotation = read(HERE / "rotation.json")
        self.protocol = read(HERE / "protocol.json")
        require(self.protocol["track"] == TRACK and self.protocol["version"] == VERSION, "Wrong edition")
        require(len(records) == len(self.cases) and self.cases.keys() == self.sources.keys()
                == self.rotation.keys(), "Question coverage differs")
        require(len({r["question"] for r in records}) == len(records), "Repeated stem")
        require(Counter(r["method"] for r in records) == self.protocol["methods"], "Panel changed")
        require(len({r["source_group"] for r in self.sources.values()}) == self.protocol["source_groups"],
                "Source grouping changed")
        require(len({r["book_group"] for r in self.sources.values()}) == self.protocol["book_groups"]
                and len({r["source_id"] for r in self.sources.values()}) == self.protocol["source_pages"],
                "Reference coverage changed")
        for i, row in self.cases.items():
            require(re.fullmatch("K(?:JL|ZC)[0-9]{3}", i) and
                    set(row) == {"case_id", "question", "options", "method"}, "Unexpected question field")
            require({"KJL":"jiaoshi_yilin","KZC":"zhancha"}[i[:3]] == row["method"], "Task ID mismatch")
            opts = row["options"]
            require(list(opts) == list(LETTERS), "Expected four slots")
            strings = [row["question"], *opts.values()]
            require(all(scalar(s) and "://" not in s and i not in s for s in strings), "Invalid question text")
            require(len({unicodedata.normalize("NFC", s) for s in opts.values()}) == 4,
                    "Colliding option contents")
            order = self.rotation[i]
            require(sorted(order) == list(LETTERS) and all(k != v for k,v in zip(LETTERS, order)),
                    "A position did not change")
            src = self.sources[i]
            require(src["skill"] in self.protocol["skills"] and src["url"].startswith("https://") and
                    all(scalar(src[t]) for t in ("source_group", "version", "locator", "source_name",
                                                 "source_id", "book_group", "rights", "checked_utc")),
                    "Insufficient source attribution")
            trial.blind(row)
        for name in ("jiaoshi_yilin","zhancha"):
            selected = [self.sources[i] for i,r in self.cases.items() if r["method"]==name]
            require(Counter(s["skill"] for s in selected)=={k:10 for k in self.protocol["skills"]},
                    "Coverage of skills changed")
            group_count = len({s["source_group"] for s in selected})
            if name == "jiaoshi_yilin":
                require(len({s["king_wen"][0] for s in selected}) == group_count == 40,
                        "A base chapter was reused")
                for v in range(1,5):
                    counts = Counter(s["skill"] for s in selected if s["source_id"]==f"kr3g0029-v{v}")
                    require(sorted(counts.values()) == [2,2,3,3], "Volume and skill coverage drift")
            else:
                require(group_count==1 and all(s["line_ranges"] for s in selected), "Wooden wheel holdout")
        self.index = None

    def make(self, i, order):
        require(order in ORDERS and i in self.cases, "Unknown question or order")
        row = self.cases[i]
        labels = LETTERS if order == "main" else self.rotation[i]
        return {"question": row["question"],
                "options": {k:row["options"][j] for k,j in zip(LETTERS,labels,strict=True)}}

    def freeze(self):
        cells = []
        for i, row in sorted(self.cases.items()):
            for order in ORDERS:
                paper = self.make(i, order)
                requests = {p: trial.digest(request_for(paper,p)) for p in trial.PROVIDERS}
                cells.append({"case_id":i, "order":order, "method":row["method"],
                              "source_group":self.sources[i]["source_group"],
                              "paper_sha256":trial.digest(paper), "request_sha256":requests})
        files = {name:sha((HERE / name).read_bytes()) for name in BINDINGS}
        dependencies = {name:sha((PROTOCOL/name).read_bytes().replace(b"\r\n",b"\n"))
                        for name in ("trial.py","readback.py")}
        return dict(track=TRACK, version=VERSION, cells=cells, files=files,
                    protocol_lf_sha256=dependencies, models=trial.MODEL_IDS,
                    **read(HERE/"commitment.json"))

    def bind(self):
        frozen = self.freeze()
        raw = canon(frozen)
        require(PLAN.read_bytes() == raw, "Knowledge manifest changed")
        self.manifest = sha(raw)
        self.index = {(r["case_id"], r["order"]):r for r in frozen["cells"]}
        return self

    def paper(self, i, order):
        body = self.make(i,order)
        require(self.index and self.index[i,order]["paper_sha256"] == trial.digest(body), "Unbound question")
        return body

    def request(self, i, order, provider):
        wire = canon(request_for(self.paper(i,order), provider))
        require(self.index[i,order]["request_sha256"][provider] == sha(wire), "Request changed")
        return wire


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("verify")
    for name in ("paper", "request"):
        cmd = commands.add_parser(name)
        cmd.add_argument("--case", required=True)
        cmd.add_argument("--order", choices=ORDERS, default="main")
        if name == "request":
            cmd.add_argument("--provider",required=True,choices=trial.PROVIDERS)
            cmd.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    bank = Bank().bind()
    if args.action == "verify":
        print(json.dumps(dict(manifest_sha256=bank.manifest, questions=len(bank.cases), forms=len(bank.index))))
    elif args.action == "paper":
        print(json.dumps(bank.paper(args.case,args.order),ensure_ascii=False,indent=2))
    else:
        wire = bank.request(args.case,args.order,args.provider)
        with args.out.open("xb") as stream:
            stream.write(wire)
        print(json.dumps(dict(sha256=sha(wire),bytes=len(wire))))


if __name__ == "__main__":
    main()
