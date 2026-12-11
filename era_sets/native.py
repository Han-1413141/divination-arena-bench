"""Read only existing public case indexes and native, offline delivery APIs."""

import csv, hashlib, importlib.util, json, sys
from pathlib import Path

R18 = "v1.8.0"
F1 = "field-v0.1.0"
F2 = "field-v0.2.0"
F3 = "field-v0.3.0"
ERA = ("modern", "classical", "undated", "reference")


def canonical(obj):
    return (
        json.dumps(
            obj,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
        + "\n"
    ).encode("utf8")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def engine_digest(path):
    """Hash Python source with LF, independent of the Git checkout line endings."""
    return sha(path.read_bytes().replace(b"\r\n", b"\n"))


def read(p):
    return json.loads(p.read_bytes())


def table(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def require(x, msg):
    if not x:
        raise ValueError(msg)


def inside(root, name):
    require(
        isinstance(name, str)
        and name
        and not name.startswith(("/", "\\"))
        and ".." not in Path(name).parts
        and ":" not in name,
        "unsafe relative path",
    )
    p = (root / name).resolve()
    require(p.is_relative_to(root.resolve()), "path escapes root")
    return p


class Native:
    def __init__(self, repo):
        self.repo = repo.resolve()
        self.modules = {}
        self.editions = {}
        self.card_units = {}

    def module(self, filename):
        if filename not in self.modules:
            p = inside(self.repo, filename)
            name = "_era_native_" + sha(filename.encode())[:12]
            spec = importlib.util.spec_from_file_location(name, p)
            mod = importlib.util.module_from_spec(spec)
            sys.modules[name] = mod
            sys.path[:0] = [str(p.parent), str(self.repo)]
            try:
                spec.loader.exec_module(mod)
            finally:
                # Native modules may add their own path; remove only our two leading entries if still present.
                for entry in (str(p.parent), str(self.repo)):
                    if entry in sys.path:
                        sys.path.remove(entry)
            self.modules[filename] = mod
        return self.modules[filename]

    def lookup_tables(self, r):
        if r["generator"] != "edition":
            return {}
        doc = read(inside(self.repo, r["origin_path"]))
        native_tables = doc.get("lookup", {})
        if not native_tables:
            return {}
        module = self.module(r["engine_path"])
        return {
            section: {
                value: module.lookup(doc, section, None if value == "" else value)
                for value in native_tables[section]
            }
            for section in native_tables
        }

    def paper(self, r):
        c = r["case_id"]
        m = r["method"]
        v = r["variant"]
        ed = r["edition_id"]
        g = r["generator"]
        fn = r["engine_path"]
        src = inside(self.repo, r["origin_path"])
        require(
            sha(src.read_bytes()) == r["origin_sha256"], "changed original " + str(src)
        )
        if g == "direct_case":
            return read(src)
        mod = self.module(fn)
        if g == "edition":
            if (fn, ed) not in self.editions:
                self.editions[fn, ed] = mod.Edition(inside(self.repo, ed))
            return self.editions[fn, ed].paper(c)
        if g == "cards":
            if fn not in self.card_units:
                self.card_units[fn] = mod.load_public()[1]
            u = self.card_units[fn][c]
            out = {k: u[k] for k in ("case_id", "method", "form", "chart")}
            if v == "rotate":
                import copy

                out = copy.deepcopy(out)
                q = out["form"]["questions"][0]
                o = q["options"]
                q["options"] = (
                    o[1:] + o[:1]
                    if fn.startswith("field_round3/")
                    else list(reversed(o))
                )
            return out
        if g == "russian":
            return mod.get_case(mod.read("manifest.json"), r["native_group"], c)
        if g == "community":
            rows = read(self.repo / "community_cases/manifest.json")["cases"]
            return mod.paper(c, m, v, rows)
        if g == "horary_pair":
            return mod.case_material(c)
        if g == "horary3":
            u = mod.material(r["native_group"], c)
            if v == "rotate":
                u["form"]["questions"][0]["options"].reverse()
            return u
        if g == "wenwang":
            return mod.paper(v)
        if g == "jinkou":
            by = mod.public_index()
            require(
                c in by and src == inside(self.repo, ed) / by[c]["form"],
                "archive ID binding",
            )
            return mod.read(src)
        if g == "timing":
            return mod.lookup(c)
        raise ValueError("unsupported issuer " + g)


def discover(repo):
    repo = repo.resolve()
    rows = []

    def append(
        release,
        ed,
        method,
        cid,
        event,
        origin,
        g,
        engine,
        qids,
        tier,
        variant="main",
        native_group="",
        part=None,
        source_sha=None,
    ):
        path = inside(repo, origin)
        digest = sha(path.read_bytes())
        require(not source_sha or digest == source_sha, "unit digest " + origin)
        key = [release, ed, cid, method, variant]
        uid = "EP-" + sha(canonical(key))[:20]
        row = dict(
            packet_id=uid,
            release=release,
            edition_id=ed,
            case_id=cid,
            method=method,
            event_group=event,
            variant=variant,
            origin_path=origin,
            origin_sha256=digest,
            generator=g,
            engine_path=engine,
            question_ids=list(qids),
            evidence_tier=tier,
        )
        if native_group:
            row["native_group"] = native_group
        if part:
            row.update(part)
        rows.append(row)
        return row

    def manifest(folder):
        return read(inside(repo, folder) / "manifest.json")

    for x in table(repo / "raw_data/catalog/cases.csv"):
        append(
            R18,
            x["edition_root"],
            x["method"],
            x["case_id"],
            x["event_group"],
            x["unit"],
            "edition",
            "bench.py",
            x["qids"].split(" | "),
            x["source_group"],
            source_sha=x["unit_sha256"],
        )
    grouped = {}
    for x in table(repo / "field_editions/questions.csv"):
        key = x["case_file"], x["edition_dir"]
        grouped.setdefault(key, []).append(x)
    for (path, folder), items in grouped.items():
        x = items[0]
        ed = "field_editions/" + folder
        engine = "bench.py"
        gen = "edition"
        group = ""
        if folder.startswith("italian-paired"):
            gen = "cards"
            engine = ed + "/case_cli.py"
        if folder.startswith("russian/"):
            gen = "russian"
            engine = "field_editions/russian/bench.py"
            group = folder.split("/")[-1]
            group = "cup-reader" if group == "paired-round-reader" else group
        if folder.startswith("horary/"):
            engine = "field_editions/horary/arena_core.py"
        args = (
            F1,
            ed,
            x["method"],
            x["case_id"],
            x["event_group"],
            "field_editions/" + path,
            gen,
            engine,
            [v["question_id"] for v in items],
            x["stratum"],
        )
        append(*args, native_group=group, source_sha=x["case_sha256"])
        if gen == "cards":
            append(
                *args, native_group=group, variant="rotate", source_sha=x["case_sha256"]
            )
    f2 = table(repo / "field_followups/questions.csv")
    comm = read(repo / "community_cases/manifest.json")["cases"]
    for x in f2:
        e, cid, m, ev, src = (
            x["source"],
            x["case"],
            x["method"],
            x["event_group"],
            x["relation"],
        )
        qs = [x["question_id"]]
        if e == "community":
            base = "community_cases"
            path = base + "/raw/cases/" + cid + ".json"
            args = (F2, base, m, cid, ev, path, "community", base + "/exam.py", qs, src)
            append(*args, source_sha=comm[cid]["sha256"])
            if comm[cid]["has_options"]:
                append(*args, variant="rotate", source_sha=comm[cid]["sha256"])
        elif e == "horary-prashna":
            ed = "field_followups/horary-prashna"
            reg = next(a for a in manifest(ed)["pairs"] if a["event_id"] == cid)
            append(
                F2,
                ed,
                m,
                cid,
                ev,
                ed + "/" + reg["path"],
                "horary_pair",
                ed + "/exam.py",
                qs,
                src,
                source_sha=reg["sha256"],
            )
        else:
            ed = "field_followups/" + (
                {
                    "tianji": "tianji/edition",
                    "japan": "japan/edition",
                    "regional-cards": "regional-cards",
                }[e]
            )
            reg = next(a for a in manifest(ed)["cases"] if a["id"] == cid)
            gen, eng = (
                ("cards", ed + "/case_cli.py")
                if e == "regional-cards"
                else (
                    "edition",
                    (
                        "field_followups/tianji/engine/bench.py"
                        if e == "tianji"
                        else "bench.py"
                    ),
                )
            )
            args = (F2, ed, m, cid, ev, ed + "/" + reg["path"], gen, eng, qs, src)
            append(*args, source_sha=reg["sha256"])
            if e == "regional-cards":
                append(*args, variant="rotate", source_sha=reg["sha256"])
    ed = "field_followups/wenwang-reader"
    x = manifest(ed)
    cid = x["existing_case"]
    q = read(repo / ed / "case.json")["question"]["id"]
    for v in ("reported", "derived"):
        append(
            F2,
            ed,
            "liuyao",
            cid,
            comm[cid]["event_id"],
            ed + "/case.json",
            "wenwang",
            ed + "/cli.py",
            [q],
            "旧社区原问原记与逐爻复核",
            variant=v,
        )
    summary = {}
    for x in table(repo / "field_round3/catalog/questions.csv"):
        summary.setdefault(x["packet_id"], []).append(x)
    for items in summary.values():
        x = items[0]
        c = x["case_id"]
        m = x["method"]
        event = x["event_id"]
        group = x["group"]
        base = "field_round3/" + group
        path = "field_round3/" + x["packet_path"]
        qs = [a["question_id"] for a in items]
        tier = x["source_stratum"]
        ed = base
        if group == "european-cards":
            for v in ("main", "rotate"):
                append(
                    F3,
                    ed,
                    m,
                    c,
                    event,
                    path,
                    "cards",
                    ed + "/case_cli.py",
                    qs,
                    tier,
                    variant=v,
                    source_sha=x["packet_sha256"],
                )
        elif group == "horary":
            orig = x["packet_path"]
            part = orig.split("/")[1]
            ed = base + "/" + part
            for v in ("main", "rotate"):
                append(
                    F3,
                    ed,
                    m,
                    c,
                    event,
                    path,
                    "horary3",
                    base + "/exam.py",
                    qs,
                    tier,
                    variant=v,
                    native_group=part,
                    source_sha=x["packet_sha256"],
                )
        elif group == "tianji":
            append(
                F3,
                base + "/edition",
                m,
                c,
                event,
                path,
                "edition",
                base + "/engine/bench.py",
                qs,
                tier,
                source_sha=x["packet_sha256"],
            )
        elif group == "japan":
            part = x["packet_path"].split("/")[1]
            for v in ("paper_A", "paper_B", "edition"):
                ed = base + "/" + part + "/" + v
                reg = next(k for k in manifest(ed)["cases"] if k["id"] == c)
                append(
                    F3,
                    ed,
                    m,
                    c,
                    event,
                    ed + "/" + reg["path"],
                    "edition",
                    "field_round3/runtime/bench.py",
                    qs,
                    tier,
                    variant=v,
                    source_sha=reg["sha256"],
                )
        else:
            raise ValueError(group)
    ed = "archives/jinkou-and-historical"
    for x in manifest(ed)["cases"]:
        append(
            "archive",
            ed,
            x["method"],
            x["id"],
            x["id"],
            ed + "/" + x["form"],
            "jinkou",
            ed + "/archive.py",
            ["Q1"],
            x["group"],
            source_sha=x["form_sha256"],
        )
    ed = "archives/horary-timing"
    for cid, x in manifest(ed)["cases"].items():
        path = ed + "/" + x["layer"] + "/" + cid + "/case.json"
        append(
            "archive",
            ed,
            "western_horary",
            cid,
            cid,
            path,
            "timing",
            ed + "/packet.py",
            ["Q1"],
            x["layer"],
        )
    all_paths = {x["origin_path"] for x in rows}
    for ed, group, tier in [
        (
            "archives/western-horary-retrospective",
            "western_horary",
            "现代执业者事后回顾",
        ),
        (
            "archives/russian-image-identification",
            "tarot",
            "历史图像未能转载，参加者与模型看到的条件不同",
        ),
        ("archives/russian-missing-object-image", "tarot", "缺原图，不能还原原任务"),
    ]:
        for r in manifest(ed)["cases"]:
            origin = ed + "/" + r["path"]
            if origin in all_paths:
                continue
            append(
                "archive",
                ed,
                r["method"],
                r["id"],
                r["id"],
                origin,
                "edition",
                "bench.py",
                r["qids"],
                tier,
                source_sha=r["sha256"],
            )
    check_ids = [r["packet_id"] for r in rows]
    require(len(check_ids) == len(set(check_ids)), "ambiguous packet identity")
    return rows
