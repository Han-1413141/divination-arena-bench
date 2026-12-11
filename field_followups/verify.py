"""从实际公开目录离线检查题面、同案迁移、来源和独立工具。"""
from pathlib import Path
import json, subprocess, sys, hashlib
ROOT=Path(__file__).resolve().parent
REPO=ROOT.parent
COMM=REPO/"community_cases"

def command(path,*args):
    p=subprocess.run([sys.executable,"-X","utf8","-B",str(path),*map(str,args)],cwd=ROOT,capture_output=True)
    if p.returncode:
        raise RuntimeError(p.stderr.decode("utf-8",errors="replace")[:1200])
    return p.stdout.decode("utf-8-sig")
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    index=json.loads(command(ROOT/"index.py"))
    community=json.loads(command(COMM/"exam.py","verify"))
    assert index["new_to_release_series"]==90 and index["views_including_old_events"]==313
    assert community["events"]==66 and sum(community["by_method"].values())==285
    command(ROOT/"tianji/verify.py")
    command(ROOT/"japan/verify.py","--bench",REPO/"bench.py")
    command(ROOT/"horary-prashna/exam.py","check","--source-root",REPO)
    command(ROOT/"wenwang-reader/cli.py","verify")
    command(ROOT/"regional-cards/case_cli.py","verify")
    cm=read(COMM/"manifest.json")
    src=read(COMM/"raw/researcher_sources.json")
    assert {r["case"] for r in src}==set(cm["cases"]) and all(r["original_page_sha256"] for r in src)
    assert len({h for r in src for h in r["original_page_sha256"]})==88
    assert sha(ROOT/"wenwang-reader/case.json")==sha(COMM/"raw/cases/X60469722E4.json")
    # 有哈希的原件与同题比较议程均不得跟随模型题面发放。
    for f in sorted((COMM/"raw/cases").glob("*.json")):
        raw=f.read_text(encoding="utf-8")
        assert all(k not in raw for k in ('https://','"answer":','"gold":','"correct":','"feedback":','"expected":'))
    reg=ROOT/"regional-cards"; m=read(reg/"manifest.json")
    for r in m["cases"]:
        f=reg/r["path"]
        assert sha(f)==r["sha256"]
        issued=json.loads(command(reg/"case_cli.py","paper","--case",r["id"]))
        assert r["id"] in json.dumps(issued)
    print(json.dumps({"approved_public_inventory":index,"community_by_method":community["by_method"],"checks":"actual CLI, frozen papers, recorded sources and method-specific views","official_model_calls":0},ensure_ascii=False))
if __name__=="__main__":main()

