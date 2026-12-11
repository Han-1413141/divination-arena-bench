"""Verify, issue or score one observed event using the external answer opening."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import unicodedata

HERE = Path(__file__).resolve().parent


def read(file):
    return json.loads(file.read_bytes())


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


def paper(row, view, form):
    record = row["views"][view][form]
    file = HERE / record["path"]
    if digest(file) != record["sha256"]:
        raise ValueError("Published paper is different from the frozen manifest")
    return read(file)


def verify(manifest):
    for record in read(HERE / "PUBLIC_FILES.json")["files"]:
        if digest(HERE / record["path"]) != record["sha256"]:
            raise ValueError("Published source file checksum differs")
    for row in manifest["case_rows"]:
        for view in row["views"]:
            first, other = (paper(row, view, form) for form in ("A", "B"))
            options = first.pop("options")
            alternate = other.pop("options")
            if first != other or options == alternate or set(options) != set(alternate):
                raise ValueError("Rotation changed the case or choices")
    return {"native_events": len(manifest["case_rows"]),
            "method_views": sum(len(row["views"]) for row in manifest["case_rows"])}


def normalize(text):
    return unicodedata.normalize("NFKC", text).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("verify", "paper", "lookup", "score"))
    parser.add_argument("--case")
    parser.add_argument("--form", choices=("A", "B"), default="A")
    parser.add_argument("--view", default="yizhan")
    parser.add_argument("--key", type=Path)
    parser.add_argument("--answer")
    args = parser.parse_args()
    manifest = read(HERE / "manifest.json")
    indexed = {row["case_id"]: row for row in manifest["case_rows"]}
    if args.operation == "verify":
        out = verify(manifest)
    else:
        if args.case not in indexed or args.view not in indexed[args.case]["views"]:
            parser.error("未知案号或该案没有指定术数")
        out = paper(indexed[args.case], args.view, args.form)
        if args.operation == "score":
            if args.key is None or digest(args.key) != manifest["answer_opening_sha256"]:
                parser.error("外置答案与公开承诺不符")
            chosen = normalize(args.answer) if args.answer else ""
            options = [normalize(option) for option in out["options"]]
            if len(chosen) == 1 and chosen in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
                a = ord(chosen) - ord("A")
                chosen = options[a] if a < len(options) else chosen
            correct = normalize(read(args.key)["answers"][args.case])
            status = "missing" if not chosen else "invalid" if chosen not in options else (
                "correct" if chosen == correct else "wrong"
            )
            out = {"case_id": args.case, "method": args.view, "status": status}
        elif args.operation == "lookup":
            out = {name: out[name] for name in ("case_id", "method", "chart", "reference") if name in out}
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
