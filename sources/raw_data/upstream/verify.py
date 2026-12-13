"""Check deposited original bytes offline. Only the explicit mixed-source command retrieves the original case-and-outcome table."""
import argparse
import ast
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha1, sha256
from html import unescape
import io
import json
from pathlib import Path
from urllib.parse import parse_qsl
from urllib.request import HTTPRedirectHandler, build_opener
import zipfile
from zoneinfo import ZoneInfo


ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent.parent
BOREALIS = "https://raw.githubusercontent.com/aborealis/horary-astrology-study/3398b857b8886c627ae2d3f1cc89a95d7b01ec0b/"
MUYEN = "https://raw.githubusercontent.com/muyen/meihua-yishu/53d23e8a99bc7ba05702b599a06bc2afa384c88a/"
MEIHUA = "experiments/qualitative-match/"
WHEEL = "https://files.pythonhosted.org/packages/c7/b0/003792df09decd6849a5e39c28b513c06e84436a54440380862b5aeff25d/tzdata-2025.3-py2.py3-none-any.whl"
IANA = "https://data.iana.org/time-zones/tzdb-2025c/LICENSE"
MIXED = BOREALIS + "README.md"
MIXED_HASH = "a2f00aaf42f98ac79cdacbe0e6158b1b20f650fbb7f7c390ed08a06eb9dc2ea0"
SAFE_URLS = {
    BOREALIS + "CITATION.cff", BOREALIS + "LICENSE", MUYEN + "LICENSE", WHEEL, IANA,
    MUYEN + MEIHUA + "events/event_registry_batch4.json", MUYEN + MEIHUA + "hexagrams/cast_batch4.py",
}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("Unexpected redirect from fixed upstream URL")


def fixed_download(url, *, mixed=False):
    allowed = {MIXED} if mixed else SAFE_URLS
    check(url in allowed, "Unregistered upstream URL")
    with build_opener(NoRedirect()).open(url, timeout=20) as response:
        buf = response.read(1_048_577)
    check(len(buf) < 1_048_577, "Unexpected upstream file size")
    return buf


def verified_files(compare=False):
    rows = json.loads((ROOT / "files.json").read_bytes())["files"]
    check(len(rows) == len({r["path"] for r in rows}), "Duplicate path in inventory")
    cached = {}
    for r in rows:
        p = (ROOT / r["path"]).resolve()
        check(p.is_relative_to(ROOT), "Path outside deposited originals")
        b = p.read_bytes()
        check(len(b) == r["bytes"] and digest(b) == r["sha256"], f"Changed deposit: {r['path']}")
        if "git_blob" in r:
            check(sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest() == r["git_blob"],
                  "Git object differs from the published commit")
        if r["kind"] == "literal_byte_range":
            check(r["source"] == MIXED and r["source_sha256"] == MIXED_HASH, "Unexpected source for literal excerpt")
            check(r["end_exclusive"] - r["start"] == len(b), "Unexpected excerpt length")
            continue
        check(r["source"] in SAFE_URLS, "Unregistered upstream source")
        if compare:
            if r["source"] not in cached:
                cached[r["source"]] = fixed_download(r["source"])
            data = cached[r["source"]]
            if r["kind"] == "whole_wheel_member":
                check(digest(data) == r["container_sha256"], "Upstream wheel differs")
                with zipfile.ZipFile(io.BytesIO(data)) as archive:
                    data = archive.read(r["member"])
            check(data == b, "Upstream bytes differ")
    return rows


def source_inputs():
    registry = json.loads((ROOT / "muyen" / MEIHUA / "events/event_registry_batch4.json").read_bytes())
    script = ROOT / "muyen" / MEIHUA / "hexagrams/cast_batch4.py"
    numbers, = (ast.literal_eval(n.value) for n in ast.parse(script.read_bytes()).body if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == "QUXIANG" for t in n.targets))
    keys = {"event_id", "title_en", "title_zh", "domain", "expected_date", "description", "binary_outcome", "source_confidence"}
    check(all(set(row) == keys for row in registry["events"]), "Unexpected registry fields")
    check(len(numbers) == registry["total_events"] == len(registry["events"]) == 60, "Wrong batch size")
    check(set(numbers) == {e["event_id"] for e in registry["events"]}, "Questions and original numbers differ")
    for case_number in (4, 8):
        p = ROOT / f"borealis/excerpts/case-{case_number}/chart-query.html.txt"
        pairs = parse_qsl(unescape(p.read_text(encoding="utf8")), strict_parsing=True, keep_blank_values=True)
        check({k for k, v in pairs} == {"date","time","tz","ln_d","ln_m","dir_ln","lt_d","lt_m","dir_lt","fortune","q"}
              and dict(pairs)["q"] == "", "Unexpected fields or free text in chart query")
    files = sorted(REPO.glob("supplements/western-horary-astroland-*/data/western_horary/*.json"))
    files += sorted(REPO.glob("archives/western-horary-retrospective/data/western_horary/*.json"))
    check(len(files) == 19, "Published horary records missing")
    zones = Counter()
    for packet in files:
        basis = json.loads(packet.read_bytes())["chart"]["起盘依据"]
        zone = basis["site_timezone"]
        with (ROOT / "tzdata-2025.3" / "tzdata/zoneinfo" / zone).open("rb") as fp:
            tz = ZoneInfo.from_file(fp)
        dt = datetime.fromisoformat(basis["utc"]).astimezone(tz)
        original = datetime.fromisoformat(basis["local_datetime"])
        check(dt.isoformat() == original.isoformat(), "Original timezone or recorded UTC offset differs")
        zones[zone] += 1
    return {"meihua_registry_events": 60, "meihua_original_casts": len(numbers),
            "horary_case_excerpts": 2, "horary_timezone_checks": dict(zones)}


def mixed_check(rows, save_to):
    readme = fixed_download(MIXED, mixed=True)
    check(digest(readme) == MIXED_HASH and len(readme) == 17340, "Mixed source digest differs")
    for row in rows:
        if row["kind"] == "literal_byte_range":
            check(readme[row["start"]:row["end_exclusive"]] == (ROOT / row["path"]).read_bytes(),
                  "Case excerpt differs from original bytes")
    if save_to is not None:
        dest = save_to.resolve()
        check(not dest.is_relative_to(REPO) and not any((p / ".git").exists() for p in dest.parents),
              "Store the mixed table outside the repository and outside a Git working tree")
        with dest.open("xb") as output:
            output.write(readme)
    return {"mixed_source_sha256": digest(readme), "excerpts_compared": 4, "stored": save_to is not None}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action")
    verify = sub.add_parser("verify", help="check locally stored source bytes, without connecting by default")
    verify.add_argument("--safe-upstream", action="store_true", help="compare only the fixed answer-free upstream files")
    full = sub.add_parser("organizer-verify-mixed", help="organizers only: download the source including outcomes into memory")
    full.add_argument("--save-private-to", type=Path, help="optional new local file outside all Git checkouts")
    args = parser.parse_args()
    rows = verified_files(getattr(args, "safe_upstream", False))
    if args.action == "organizer-verify-mixed":
        result = mixed_check(rows, args.save_private_to)
    else:
        result = {"files_verified": len(rows), "file_kinds": dict(Counter(r["kind"] for r in rows)), **source_inputs()}
    print(json.dumps(result, ensure_ascii=False, indent=2))
