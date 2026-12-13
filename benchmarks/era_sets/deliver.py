"""Issue one original anonymous paper, or export a single era's approved inputs. Python 3.10+, no network."""

import argparse, json, re, sys, zipfile
from notices import Notices
from pathlib import Path
from native import Native, ERA, inside, canonical, sha, require, read, engine_digest
from build_inventory import check_subject

BASE = Path(__file__).resolve().parent


def records(path):
    return [json.loads(x) for x in path.read_bytes().splitlines() if x]


def open_scope(base, era):
    require(era in ERA, "choose exactly one approved era")
    index = read(base / "scope_index.json")
    desc = index["eras"][era]
    p = base / "sets" / era / "manifest.jsonl"
    raw = p.read_bytes()
    hash_ = sha(raw)
    require(
        hash_ == desc["manifest_sha256"] and desc["scope_id"] == era + "/" + hash_,
        "era manifest fingerprint mismatch",
    )
    rows = records(p)
    require(
        len(rows) == desc["packet_variants"]
        and all(x["era_class"] == era for x in rows),
        "foreign era or changed size",
    )
    require(len({x["packet_id"] for x in rows}) == len(rows), "duplicate packet")
    require(
        all(re.fullmatch(r"EP-[0-9a-f]{20}", x["packet_id"]) for x in rows),
        "unsafe packet identifier",
    )
    return desc, rows


def render(api, row):
    if row.get("engine_path"):
        require(
            engine_digest(inside(api.repo, row["engine_path"]))
            == row["engine_sha256"],
            "native engine differs from frozen version",
        )
    obj = api.paper(row)
    check_subject(obj)
    raw = canonical(obj)
    require(
        sha(raw) == row["paper_sha256"] and len(raw) == row["paper_bytes"],
        "native issuance differs from frozen paper",
    )
    return raw


def render_tables(api, row):
    require(
        "lookup_sha256" in row,
        "no separately frozen native lookup table; query the paper with --pointer",
    )
    values = api.lookup_tables(row)
    check_subject(values)
    out = canonical(values)
    require(sha(out) == row["lookup_sha256"], "native lookup differs from frozen table")
    return out


def choose(rows, args):
    if getattr(args, "evidence", None):
        rows = [x for x in rows if x["evidence_tier"] == args.evidence]
    if getattr(args, "case", None):
        rows = [x for x in rows if x["case_id"] == args.case]
    if getattr(args, "edition", None):
        rows = [x for x in rows if x["edition_id"] == args.edition]
    if getattr(args, "method", None):
        rows = [x for x in rows if x["method"] == args.method]
    if getattr(args, "variant", None):
        rows = [
            x
            for x in rows
            if (
                x["primary_variant"]
                if args.variant == "primary"
                else True if args.variant == "all" else x["variant"] == args.variant
            )
        ]
    return rows


def write_zip(path, files):
    require(not path.exists(), "archive already exists; specify a new output filename")
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "x") as out:
        for name, data in sorted(files.items()):
            entry = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            out.writestr(
                entry, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9
            )


def build_export(api, rows, era, desc):
    files = {}
    items = []
    for r in rows:
        raw = render(api, r)
        name = "papers/" + r["packet_id"] + ".json"
        files[name] = raw
        entry = {
            "packet_id": r["packet_id"],
            "case_id": r["case_id"],
            "method": r["method"],
            "variant": r["variant"],
            "primary_variant": r["primary_variant"],
            "release": r["release"],
            "edition_id": r["edition_id"],
            "question_ids": r["question_ids"],
            "evidence_tier": r["evidence_tier"],
            "path": name,
            "sha256": sha(raw),
        }
        if "lookup_sha256" in r:
            tabpath = "aids/" + r["packet_id"] + ".json"
            files[tabpath] = render_tables(api, r)
            entry.update(lookup_path=tabpath, lookup_sha256=r["lookup_sha256"])
        items.append(entry)
    files.update(Notices(api.repo).files(rows))
    files["administrator/read_one.py"] = (BASE / "read_one.py").read_bytes()
    files["manifest.json"] = canonical(
        {"era": era, "scope_id": desc["scope_id"], "packets": items}
    )
    return files


class OnceEra(argparse.Action):
    def __call__(self, parser, namespace, value, option_string=None):
        if getattr(namespace, self.dest, None) is not None:
            raise argparse.ArgumentError(self, "choose exactly one era")
        setattr(namespace, self.dest, value)


def lookup(document, pointer):
    if pointer == "":
        return document
    require(pointer.startswith("/"), "use an RFC 6901 JSON Pointer")
    for encoded in pointer[1:].split("/"):
        require(not re.search(r"~(?:[^01]|$)", encoded), "invalid JSON Pointer escape")
        key = encoded.replace("~1", "/").replace("~0", "~")
        if isinstance(document, list):
            require(
                bool(re.fullmatch(r"0|[1-9][0-9]*", key)) and int(key) < len(document),
                "invalid array index",
            )
            document = document[int(key)]
        else:
            require(
                isinstance(document, dict) and key in document,
                "field not in this packet",
            )
            document = document[key]
    return document


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repository", type=Path, default=BASE.parent)
    sub = p.add_subparsers(dest="action", required=True)
    for name in ("list", "paper", "lookup", "single", "export", "references", "verify"):
        q = sub.add_parser(name)
        q.add_argument("--era", choices=ERA, action=OnceEra, required=True)
        if name in ("list", "export", "verify"):
            q.add_argument("--method")
            q.add_argument("--edition")
            q.add_argument("--case")
            q.add_argument("--evidence")
            q.add_argument(
                "--variant",
                default=("all" if name == "verify" else "primary"),
                help="primary, all, or an original variant identifier",
            )
        if name in ("paper", "lookup", "single"):
            q.add_argument("--packet", required=True)
        if name == "lookup":
            q.add_argument("--pointer", required=True)
            q.add_argument(
                "--table",
                action="store_true",
                help="read the separately frozen native lookup table for this packet",
            )
        if name in ("export", "single"):
            q.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    scope, rows = open_scope(BASE, a.era)
    if a.action == "references":
        f = BASE / "sets" / a.era / "reference_index.jsonl"
        require(
            sha(f.read_bytes()) == scope["reference_index_sha256"],
            "reference index mismatch",
        )
        out = records(f)
    elif a.action == "list":
        out = [
            {
                k: x[k]
                for k in (
                    "packet_id",
                    "edition_id",
                    "case_id",
                    "method",
                    "variant",
                    "question_ids",
                    "evidence_tier",
                    "era_class",
                )
            }
            for x in choose(rows, a)
        ]
    else:
        require(
            a.era in ("modern", "classical"),
            "reference and undated collections have no fact-paper issuance; use references",
        )
        api = Native(a.repository.resolve())
        if a.action in ("paper", "lookup", "single"):
            picked = [x for x in rows if x["packet_id"] == a.packet]
            require(len(picked) == 1, "case not in this era manifest")
            raw = render(api, picked[0])
            if a.action == "single":
                target = a.out.resolve()
                require(not target.exists(), "target directory must be new")
                public = {
                    "paper.json": raw,
                    "read_one.py": (BASE / "read_one.py").read_bytes(),
                }
                if "lookup_sha256" in picked[0]:
                    public["aids.json"] = render_tables(api, picked[0])
                target.mkdir(parents=True)
                for filename, data in public.items():
                    (target / filename).write_bytes(data)
                print(
                    json.dumps(
                        {
                            "scope_id": scope["scope_id"],
                            "packet_id": a.packet,
                            "files": {k: sha(v) for k, v in public.items()},
                        },
                        ensure_ascii=False,
                    )
                )
                return
            if a.action == "lookup" and a.table:
                raw = render_tables(api, picked[0])
            sys.stdout.buffer.write(
                raw
                if a.action == "paper"
                else canonical(lookup(json.loads(raw), a.pointer))
            )
            return
        selected = choose(rows, a)
        require(bool(selected), "no matching issue conditions")
        if a.action == "export":
            files = build_export(api, selected, a.era, scope)
            write_zip(a.out.resolve(), files)
            out = {
                "scope_id": scope["scope_id"],
                "packets": len(selected),
                "sha256": sha(a.out.read_bytes()),
            }
        else:
            for row in selected:
                render(api, row)
                if "lookup_sha256" in row:
                    render_tables(api, row)
            out = {
                "scope_id": scope["scope_id"],
                "verified": len(selected),
                "model_calls": 0,
            }
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8")
    try:
        main()
    except (ValueError, KeyError, FileNotFoundError) as e:
        raise SystemExit(str(e))
