"""Offline integration checks. Exercises original issuers, native lookup tables, separation, and ZIP contents."""

import argparse
from collections import Counter
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import zipfile

from build_inventory import check_subject
from deliver import (
    BASE,
    Native,
    build_export,
    open_scope,
    records,
    render,
    render_tables,
    write_zip,
)
from native import canonical, inside, read, require, sha


def cmd(arguments, cwd, fail=False):
    result = subprocess.run(
        [sys.executable, "-X", "utf8", "-B", *map(str, arguments)],
        cwd=cwd,
        capture_output=True,
    )
    require(
        (result.returncode != 0) == fail,
        (result.stderr or result.stdout).decode("utf8", "replace")[:480],
    )
    return result.stdout


def test(repo, asset_dir=None):
    validated_assets = {}
    indexes = {
        era: open_scope(BASE, era)
        for era in ("modern", "classical", "undated", "reference")
    }
    require(
        not indexes["reference"][1] and not indexes["undated"][1],
        "a non-issuable era has formal rows",
    )
    rows = [r for _, ls in indexes.values() for r in ls]
    require(
        len({r["packet_id"] for r in rows}) == len(rows),
        "condition belongs to several eras",
    )
    api = Native(repo)
    # Each original renderer with its own CLI, including native option order semantics.
    sample = [r for r in rows if r["generator"] == "cards" and r["variant"] == "rotate"]
    direct = []
    for engine in sorted({r["engine_path"] for r in sample}):
        r = next(r for r in sample if r["engine_path"] == engine)
        direct.append((r, [repo / engine, "paper", "--case", r["case_id"], "--rotate"]))
    for gen in ("horary3", "edition", "timing", "jinkou"):
        r = next(
            r
            for r in rows
            if r["generator"] == gen
            and (gen != "jinkou" or r["era_class"] == "classical")
            and (gen != "horary3" or r["variant"] == "rotate")
        )
        args = {
            "horary3": ["order-check", r.get("native_group"), r["case_id"]],
            "edition": [
                "--root",
                repo / r["edition_id"],
                "paper",
                "--case",
                r["case_id"],
            ],
            "timing": [r["case_id"]],
            "jinkou": ["case", "--id", r["case_id"]],
        }[gen]
        direct.append((r, [repo / r["engine_path"], *args]))
    admin_cmd = [BASE / "deliver.py", "--repository", repo]
    with tempfile.TemporaryDirectory(
        dir=BASE.parent, prefix=".era-delivery-test-"
    ) as folder:
        outdir = Path(folder)
        for r, args in direct:
            native = json.loads(cmd(args, outdir))
            require(
                canonical(native) == render(api, r),
                "native CLI parity " + r["packet_id"],
            )
        meta = {}
        for era in ("classical", "modern"):
            scope, selected = indexes[era]
            files = build_export(api, selected, era, scope)
            names = set(files)
            require(
                all(
                    n == "manifest.json"
                    or n.startswith(("papers/", "aids/", "administrator/"))
                    for n in names
                ),
                "unexpected archive member",
            )
            credits = [
                json.loads(l) for l in files["administrator/rights.jsonl"].splitlines()
            ]
            by_credit = {x["packet_id"]: x for x in credits}
            require(len(by_credit) == len(selected), "rights rows")
            all_tiers = Counter()
            for row in selected:
                pid = row["packet_id"]
                c = by_credit[pid]
                require(
                    c["era_class"] == era
                    and c["rights_documents"]
                    and c["source_documents"],
                    "source rights missing",
                )
                for d in c["rights_documents"] + c["source_documents"]:
                    require(
                        sha(inside(repo, d["path"]).read_bytes()) == d["sha256"],
                        "rights document fingerprint",
                    )
                data = files["papers/" + pid + ".json"]
                check_subject(json.loads(data))
                require(sha(data) == row["paper_sha256"], "changed packet")
                if "lookup_sha256" in row:
                    table = files["aids/" + pid + ".json"]
                    check_subject(json.loads(table))
                    require(sha(table) == row["lookup_sha256"], "changed native table")
                all_tiers[row["evidence_tier"]] += 1
            target = outdir / (era + ".zip")
            write_zip(target, files)
            with zipfile.ZipFile(target) as z:
                require(
                    z.testzip() is None and set(z.namelist()) == names,
                    "ZIP checksum or paths",
                )
            second = outdir / (era + ".repeated.zip")
            write_zip(second, files)
            require(
                sha(second.read_bytes()) == sha(target.read_bytes()),
                "export not reproducible",
            )
            if asset_dir is not None:
                validated_assets[era] = target.read_bytes()
            meta[era] = {
                "all_variants": len(selected),
                "primary_variants": sum(r["primary_variant"] for r in selected),
                "native_lookup_tables": sum("lookup_sha256" in r for r in selected),
                "all_variants_zip_sha256": sha(target.read_bytes()),
                "asset_name": f"divination-{era}-all-{sha(target.read_bytes())[:12]}.zip",
                "all_variants_zip_bytes": target.stat().st_size,
                "scope_id": scope["scope_id"],
                "evidence_tiers": len(all_tiers),
            }
        ch = indexes["classical"][1][0]
        mo = indexes["modern"][1][0]
        classical_raw = cmd(
            [*admin_cmd, "paper", "--era", "classical", "--packet", ch["packet_id"]],
            outdir,
        )
        require(sha(classical_raw) == ch["paper_sha256"], "single classical delivery")
        parsed = json.loads(
            cmd(
                [
                    *admin_cmd,
                    "lookup",
                    "--era",
                    "classical",
                    "--packet",
                    ch["packet_id"],
                    "--pointer",
                    "/chart",
                ],
                outdir,
            )
        )
        require(parsed == json.loads(classical_raw)["chart"], "single chart lookup")
        t = next(r for r in indexes["modern"][1] if "lookup_sha256" in r)
        native_table = cmd(
            [
                *admin_cmd,
                "lookup",
                "--era",
                "modern",
                "--packet",
                t["packet_id"],
                "--table",
                "--pointer",
                "",
            ],
            outdir,
        )
        require(sha(native_table) == t["lookup_sha256"], "single native table lookup")
        isolated = outdir / "isolated-case"
        cmd(
            [
                *admin_cmd,
                "single",
                "--era",
                "modern",
                "--packet",
                t["packet_id"],
                "--out",
                isolated,
            ],
            outdir,
        )
        require(
            {f.name for f in isolated.iterdir()}
            == {"paper.json", "aids.json", "read_one.py"},
            "unexpected staged file",
        )
        with_lookup = cmd([isolated / "read_one.py", "aids"], outdir)
        require(
            sha(with_lookup) == t["lookup_sha256"],
            "standalone tool returned a different table",
        )
        tests = [
            ["paper", "--era", "classical", "--packet", mo["packet_id"]],
            ["paper", "--era", "modern", "--packet", ch["packet_id"]],
            ["list", "--era", "modern", "--era", "classical"],
            ["list", "--era", "modern", "--era", "modern"],
            ["paper", "--era", "undated", "--packet", mo["packet_id"]],
            ["paper", "--era", "reference", "--packet", mo["packet_id"]],
            [
                "export",
                "--era",
                "modern",
                "--case",
                "undefined-no-such-case",
                "--out",
                outdir / "missing.zip",
            ],
            [
                "lookup",
                "--era",
                "classical",
                "--packet",
                ch["packet_id"],
                "--pointer",
                "/researcher_source",
            ],
        ]
        for a in tests:
            cmd([*admin_cmd, *a], outdir, fail=True)
    if asset_dir is not None:
        asset_dir.mkdir(parents=True, exist_ok=True)
        for era, data in validated_assets.items():
            short = sha(data)[:12]
            name = asset_dir / f"divination-{era}-all-{short}.zip"
            if name.exists():
                require(
                    name.read_bytes() == data,
                    "different content in existing release asset",
                )
            else:
                with name.open("xb") as archive:
                    archive.write(data)
    return {
        "schema": "era.delivery.verification.v1",
        "eras": meta,
        "native_cli_samples": len(direct),
        "access_rejection_checks": len(tests),
        "cross_era_packet_ids": 0,
        "original_records_or_keys_published": False,
        "model_requests": 0,
        "network_required": False,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repository", type=Path, default=BASE.parent)
    p.add_argument("--write-report", action="store_true")
    p.add_argument(
        "--save-zips", type=Path, help="copy successfully tested release ZIP files here"
    )
    a = p.parse_args()
    report = test(a.repository.resolve(), a.save_zips)
    data = canonical(report)
    if a.write_report:
        (BASE / "VERIFICATION.json").write_bytes(data)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
