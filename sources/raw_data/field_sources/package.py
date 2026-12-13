"""Create the organizer's portable source bundle using byte-exact files from a Git commit."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile
import zipfile

ROOT=Path(__file__).resolve().parents[2]
SCOPE=["raw_data","field_editions","field_followups","community_cases","docs",
       "forms/pilot100.json","LICENSE.md","CITATION.cff"]
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--ref",default="HEAD")
    args=p.parse_args()
    content=subprocess.check_output(["git","archive","--format=tar",args.ref,"--",*SCOPE],cwd=ROOT)
    with tarfile.open(fileobj=io.BytesIO(content)) as archive:
        files={m.name:archive.extractfile(m).read() for m in archive if m.isfile()}
    if "raw_data/field_sources/cases.jsonl" not in files:
        raise ValueError("Commit predates the cross-edition source bundle")
    for record in files["raw_data/field_sources/cases.jsonl"].splitlines():
        row=json.loads(record)
        for key in ("source_record","observation_file","rights"):
            if row[key] not in files:
                raise ValueError((row["case_id"],key,row[key]))
    index={name:hashlib.sha256(raw).hexdigest() for name,raw in sorted(files.items())}
    files["FILE_SHA256.json"]=(json.dumps(index,indent=2,ensure_ascii=False)+"\n").encode()
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(args.out,"x") as bundle:
        for name,raw in sorted(files.items()):
            info=zipfile.ZipInfo(name,(1980,1,1,0,0,0))
            info.create_system=3
            info.external_attr=0o100644<<16
            bundle.writestr(info,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    print(json.dumps({"files":len(index),"bytes":args.out.stat().st_size,
                      "sha256":hashlib.sha256(args.out.read_bytes()).hexdigest()}))
if __name__=="__main__":
    main()
