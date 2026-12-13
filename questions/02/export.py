"""从固定 Git 版本的原字节生成离线增补卷。"""
import argparse, hashlib, json, subprocess, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PATHS=["community_cases","field_followups","field_editions/horary","prospective/YP-390D6AFF",
       "bench.py","LICENSE.md","rules/README.md","method_support/indic_charts_sources.md"]
def git(*args, data=None):
    return subprocess.run(["git",*args],cwd=ROOT,check=True,input=data,capture_output=True).stdout
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True);p.add_argument("--ref",default="HEAD")
    args=p.parse_args()
    tree=git("ls-tree","-rz",args.ref,"--",*PATHS).split(b"\0")
    entries=[]
    for rec in tree:
        if not rec:continue
        meta,name=rec.split(b"\t",1);mode,kind,obj=meta.split()
        if kind==b"blob":
            assert mode in {b"100644",b"100755"} and b"__pycache__" not in name and not name.endswith(b".pyc")
            entries.append((name.decode("utf-8"),obj))
    content=git("cat-file","--batch",data=b"".join(obj+b"\n" for _,obj in entries))
    sections={};i=0
    for name,obj in entries:
        j=content.index(b"\n",i);sha,kind,n=content[i:j].split();assert sha==obj and kind==b"blob"
        start=j+1;end=start+int(n);sections[name]=content[start:end];i=end+1
    assert "field_followups/questions.csv" in sections and "community_cases/exam.py" in sections
    sums={name:hashlib.sha256(raw).hexdigest() for name,raw in sorted(sections.items())}
    sections["FILE_SHA256.json"]=(json.dumps(sums,ensure_ascii=False,indent=2)+"\n").encode()
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(args.out,"w") as f:
        for name,data in sorted(sections.items()):
            info=zipfile.ZipInfo(name,(1980,1,1,0,0,0));info.create_system=3;info.external_attr=0o100644<<16
            f.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    print(json.dumps({"packaged":len(sums),"bytes":args.out.stat().st_size,"sha256":hashlib.sha256(args.out.read_bytes()).hexdigest()}))
if __name__=="__main__":main()

