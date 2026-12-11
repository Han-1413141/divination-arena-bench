"""Create separately downloadable case inputs and organizer source materials using tracked files."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT=Path(__file__).resolve().parents[1]
EDITION="v1.8.0"
SUPPLEMENT="r1"

def read(path):
    return json.loads((ROOT/path).read_bytes())

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def tracked():
    names=subprocess.check_output(["git","-C",ROOT,"ls-files","-z"])
    return {item.decode() for item in names.split(b"\0") if item}

def checked_blob(name, allowed):
    path=(ROOT/name)
    if name not in allowed or path.is_symlink() or not path.resolve().is_relative_to(ROOT):
        raise ValueError(f"Not a tracked regular data file: {name}")
    return path.read_bytes()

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
    allowed=tracked()
    out.mkdir(parents=True,exist_ok=True)
    cases={}
    ids=set(); slots=0
    for registry in ["editions.json","supplements.json"]:
        cases[registry]=checked_blob(registry,allowed)
        index=read(registry)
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
    materials={n:checked_blob(n,allowed) for n in sorted(allowed) if n.startswith("raw_data/")}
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
