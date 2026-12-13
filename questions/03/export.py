"""Export a deterministic public field_round3 archive from an immutable Git tree or the staged frozen files."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import zipfile

BASE=Path(__file__).resolve().parent
def git(root,*args,stdin=None):
    r=subprocess.run(["git","-C",str(root),*args],input=stdin,capture_output=True)
    if r.returncode:raise RuntimeError(r.stderr.decode("utf8",errors="replace"))
    return r.stdout
def safe(name):
    if not name or name.startswith("/") or "\\" in name or ":" in name or any(x in (".","..","") for x in name.split("/")):
        raise ValueError("unsafe path "+name)
def from_git(ref):
    repo=Path(git(BASE,"rev-parse","--show-toplevel").decode().strip())
    prefix=BASE.relative_to(repo).as_posix()+"/"
    commit=git(repo,"rev-parse","--verify","--end-of-options",ref+"^{commit}").decode().strip()
    records=git(repo,"ls-tree","-rz",commit,"--",prefix).split(b"\0")
    entries={}
    for rec in records:
        if not rec:continue
        meta,full=rec.split(b"\t",1);mode,typ,obj=meta.split();full=full.decode()
        if not full.startswith(prefix) or typ!=b"blob" or mode not in (b"100644",b"100755"):raise ValueError("unexpected Git entry")
        name=full[len(prefix):];safe(name);entries[name]=obj
    if not entries:raise ValueError("this revision does not contain the installed field_round3 directory")
    batch=git(repo,"cat-file","--batch",stdin=b"".join(v+b"\n" for v in entries.values()));offset=0;data={}
    for name,obj in entries.items():
        end=batch.index(b"\n",offset);got,typ,size=batch[offset:end].split()
        if got!=obj or typ!=b"blob":raise ValueError("unexpected Git blob")
        pos=end+1;size=int(size);data[name]=batch[pos:pos+size];offset=pos+size+1
    return data
def from_directory():
    manifest=(BASE/"PUBLIC_SHA256.json").read_bytes()
    names=json.loads(manifest)["files"];data={"PUBLIC_SHA256.json":manifest}
    for name in names:
        safe(name);p=(BASE/name).resolve()
        if not p.is_relative_to(BASE) or p.is_symlink():raise ValueError(name)
        data[name]=p.read_bytes()
    return data
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    g=parser.add_mutually_exclusive_group();g.add_argument("--ref",help="Git tag or commit");g.add_argument("--directory",action="store_true",help="read frozen files from the unpacked directory")
    parser.add_argument("--out",type=Path,required=True);a=parser.parse_args()
    data=from_directory() if a.directory else from_git(a.ref or "HEAD")
    inv=json.loads(data["PUBLIC_SHA256.json"])["files"]
    if set(data)!=set(inv)|{"PUBLIC_SHA256.json"}:raise ValueError("Git tree and approved inventory do not match")
    for name,h in inv.items():
        safe(name)
        if hashlib.sha256(data[name]).hexdigest()!=h:raise ValueError("checksum mismatch "+name)
    path=a.out.resolve()
    if path.is_relative_to(BASE):raise ValueError("write the zip outside the distributed directory")
    path.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(path,"w") as archive:
        for name,raw in sorted(data.items()):
            member=zipfile.ZipInfo("field_round3/"+name,(1980,1,1,0,0,0))
            member.create_system=3;member.external_attr=0o100644<<16
            archive.writestr(member,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    print(json.dumps({"files":len(data),"bytes":path.stat().st_size,"sha256":hashlib.sha256(path.read_bytes()).hexdigest()}))
if __name__=="__main__":main()
