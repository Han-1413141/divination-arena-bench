"""Verify the released checksums and run a separate offline CLI process for every issued paper and query."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def hs(data):return hashlib.sha256(data).hexdigest()
def rd(path):return json.loads(path.read_bytes())
def run(*args):
    env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONUTF8':'1'}
    p=subprocess.run([sys.executable,'-B',str(ROOT/'engine/bench.py'),'--root',str(ROOT/'edition'),*args],capture_output=True,env=env,check=True)
    return json.loads(p.stdout)
def check():
    freeze=rd(ROOT/'freeze.json');assert hs((ROOT/'edition/manifest.json').read_bytes())==freeze['manifest_sha256']
    if (ROOT/'SHA256SUMS').exists():
        for line in (ROOT/'SHA256SUMS').read_text(encoding='utf8').splitlines():
            digest,path=line.split('  ',1);file=(ROOT/path).resolve()
            assert file.is_relative_to(ROOT) and hs(file.read_bytes())==digest,path
    stat=run('verify'); rows=[];m=rd(ROOT/'edition/manifest.json')
    for case in m['cases']:
        c=case['id'];q=run('paper','--case',c)
        assert c in json.dumps(q,ensure_ascii=False)
        h=run('lookup','--case',c,'--section','hexagrams')
        lines=[run('lookup','--case',c,'--section','line','--value',str(i)) for i in range(1,7)]
        board=rd(ROOT/'edition'/case['path'])['chart']
        assert h=={k:board[k] for k in ('base','changed','moving_positions')} and [v['line'] for v in lines]==board['lines']
        canonical=lambda x:hs(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
        rows.append({'case_id':c,'paper_sha256':canonical(q),'hexagrams_lookup_sha256':canonical(h),'six_line_lookups_sha256':canonical(lines)})
    return {'manifest_sha256':stat['manifest_sha256'],'issued_papers':len(rows),'hexagram_queries':len(rows),'individual_line_queries':len(rows)*6,'receipts':rows}
if __name__=='__main__':
    observed=check()
    if (ROOT/'verification.json').is_file():assert observed==rd(ROOT/'verification.json')
    print(json.dumps(observed,ensure_ascii=False,indent=2))
