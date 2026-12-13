"""Create separately downloadable case inputs and organizer source materials using tracked files."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile
import zipfile

ROOT=Path(__file__).resolve().parents[1]
EDITION="v1.8.0"
SUPPLEMENT="r1"

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def committed_files():
    """Use Git's committed bytes on every OS, irrespective of checkout newline settings."""
    top=Path(subprocess.check_output(["git","-C",str(ROOT),"rev-parse","--show-toplevel"]).decode().strip())
    data = subprocess.check_output(["git", "-C", str(top), "archive", "--format=tar", "HEAD"])
    files = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as archive:
        for member in archive:
            if member.isfile():
                path = Path(member.name)
                if path.is_absolute() or ".." in path.parts:
                    raise ValueError(f"Invalid archive path: {member.name}")
                files[member.name] = archive.extractfile(member).read()
    if "evaluation/paths.json" in files:
        # Keep the old bundle names while reading the reorganized Git tree.
        import importlib.util
        location=top/"evaluation/layout.py"
        spec = importlib.util.spec_from_file_location("edition_layout",location)
        paths = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(paths)
        files = {paths.legacy_path(n):data for n,data in files.items() if paths.legacy_path(n)}
    return files

def checked_blob(name, files):
    if name not in files:
        raise ValueError(f"Missing committed data file: {name}")
    return files[name]

def write_bundle(name, payloads, output):
    index={k:sha(v) for k,v in sorted(payloads.items())}
    packet={**payloads,"FILE_SHA256.json":(json.dumps(index,sort_keys=True,indent=2,ensure_ascii=False)+"\n").encode()}
    target=output/name
    if target.exists():
        raise FileExistsError(f"Destination already exists: {target.name}")
    with zipfile.ZipFile(target,"x",compression=zipfile.ZIP_STORED) as archive:
        for key in sorted(packet):
            entry=zipfile.ZipInfo(key,date_time=(2026,12,11,0,0,0))
            entry.create_system=3
            entry.external_attr=0o100644<<16
            archive.writestr(entry,packet[key])
    with zipfile.ZipFile(target) as archive:
        if archive.testzip():raise ValueError("ZIP CRC mismatch")
        if {i:sha(archive.read(i)) for i in index}!=index:raise ValueError("Export differs from inputs")
    return {"file":name,"sha256":sha(target.read_bytes()),"files":len(packet),"bytes":target.stat().st_size}

def pack(out):
    allowed=committed_files()
    out.mkdir(parents=True,exist_ok=True)
    cases={}
    ids=set(); slots=0
    for registry in ["editions.json","supplements.json"]:
        cases[registry]=checked_blob(registry,allowed)
        index=json.loads(cases[registry])
        if index["version"]!=EDITION[1:]:raise ValueError("Unexpected dataset version")
        for edition in index["editions"]:
            folder=Path(edition["root"])
            n=(folder/"manifest.json").as_posix()
            manifest_bytes=checked_blob(n,allowed)
            if sha(manifest_bytes)!=edition["manifest_sha256"]:raise ValueError(n)
            cases[n]=manifest_bytes
            for c in json.loads(manifest_bytes)["cases"]:
                filename=(folder/c["path"]).as_posix()
                content=checked_blob(filename,allowed)
                if c["id"] in ids or sha(content)!=c["sha256"]:raise ValueError(filename)
                ids.add(c["id"]); slots+=len(c["qids"]); cases[filename]=content
    if (len(ids),slots)!=(249,290):raise ValueError("Unexpected case counts")
    for n in ("LICENSE.md","forms/pilot100.json"):
        cases[n]=checked_blob(n,allowed)
    materials={n:checked_blob(n,allowed) for n in sorted(allowed) if n.startswith("raw_data/") and not n.startswith("raw_data/field_sources/")}
    for n in ("LICENSE.md","CITATION.cff","results/human_reference.json","results/international_human_reference.json"):
        materials[n]=checked_blob(n,allowed)
    for n in sorted(allowed):
        if n.startswith("docs/") and n.endswith(".md"):
            materials[n]=checked_blob(n,allowed)
    return {"dataset":EDITION,"revision":SUPPLEMENT,"cases":len(ids),"items":slots,
            "files":[write_bundle(f"divination-{EDITION}-case-inputs.zip",cases,out),
                     write_bundle(f"divination-{EDITION}-source-data-{SUPPLEMENT}.zip",materials,out)]}

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(pack(args.out.resolve()),indent=2,ensure_ascii=False))
