"""Compare five candidate topic IDs and question instants with the public field-v0.2.0 Git tree (read-only)."""
import argparse,json,subprocess,sys,re
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent
COMMIT='f3015c27e4df31bb24b8f6e7d48d818ac8d07deb'
OLD=('supplements/western-horary-astroland-prospective','supplements/western-horary-astroland-retrospective','archives/western-horary-retrospective','field_editions/horary/prospective','field_editions/horary/retrospective','field_editions/horary/archive')
def compare(repo):
 def run(args):
  return subprocess.run(['git','--no-optional-locks','-C',str(repo),*args],capture_output=True)
 def read(path):
  r=run(['show',COMMIT+':'+path]);r.check_returncode();return json.loads(r.stdout)
 index=json.loads((HERE/'sources.json').read_bytes());probes=set();topics=[]
 for r in index.values():
  t=r['topic'];topics.append(t)
  probes.add('t'+t+'(p[0-9]+)?-')
  date=datetime.fromisoformat(r['input']['当地问事时间']); probes.update((date.isoformat()[:16],date.astimezone(timezone.utc).isoformat()[:16]))
 cmd=run(['grep','-I','-i','-l','-E','|'.join(sorted(probes)),COMMIT,'--','*.md','*.json','*.jsonl','*.csv'])
 if cmd.returncode not in (0,1):raise RuntimeError(cmd.stderr)
 hits=cmd.stdout.decode('utf8').splitlines()
 old={}
 new_local={r['input']['当地问事时间'] for r in index.values()};new_utc={datetime.fromisoformat(t).timestamp() for t in new_local}
 same_time=[]
 for root in OLD:
  man=read(root+'/manifest.json');old[root]=len(man['cases'])
  for row in man['cases']:
   p=read(root+'/'+row['path']); d=p['chart']['取盘'];t=d.get('世界时')
   if t and datetime.fromisoformat(t).timestamp() in new_utc: same_time.append(p['case_id'])
 if sum(old.values())!=26 or hits or same_time:raise ValueError({'count':old,'hits':hits,'overlap':same_time})
 return {'base_tag':'field-v0.2.0','base_commit':COMMIT,'previous_horary_cases':sum(old.values()),'previous_horary_by_source':old,'new_events':5,'new_topic_ids':sorted(topics),'base_tree_public_file_formats':['json','jsonl','md','csv'],'topic_or_local_utc_hits':hits,'previous_horary_matching_source_utc':same_time,'scope':'检索整个指定公开提交中的原帖主题号和公历当地/UTC时刻至分钟；逐盘对照既有 26 案可用的世界时。异站转述且删改时地的事件仍可能遗漏。'}
if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--repository',type=Path,required=True);ap.add_argument('--output',type=Path);a=ap.parse_args();out=(json.dumps(compare(a.repository),ensure_ascii=False,indent=2)+'\n').encode()
 if a.output:a.output.write_bytes(out)
 else:sys.stdout.buffer.write(out)

