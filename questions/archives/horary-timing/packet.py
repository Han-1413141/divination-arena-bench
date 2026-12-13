"""Offer one precomputed case only. This file does not access the judge, observations or the network."""
import argparse,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def lookup(case,section="all",body=None):
 if not re.fullmatch(r'HR-[0-9A-F]{9}',case):raise ValueError("未知题号")
 if body not in (None,'Sun','Moon','Mercury','Venus','Mars','Jupiter','Saturn'):raise ValueError("未知天体")
 m=json.loads((ROOT/"manifest.json").read_text(encoding="utf8"));layer=m["cases"][case]["layer"]
 names={"chart":"case.json","aspects":"aspects.json","transitions":"transitions.json"}
 if section not in ("all",*names):raise ValueError("未知字段")
 result={}
 for name,f in names.items():
  if section not in ("all",name):continue
  v=json.loads((ROOT/layer/case/f).read_text(encoding="utf8"))
  if body is not None and name=="aspects":v=[e for e in v if body in e["pair"]]
  if body is not None and name=="transitions":v=[e for e in v if e["body"]==body]
  result[name]=v
 return result
if __name__=="__main__":
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("case");ap.add_argument("--section",choices=("all","chart","aspects","transitions"),default="all");ap.add_argument("--body")
 o=ap.parse_args();print(json.dumps(lookup(o.case,o.section,o.body),ensure_ascii=False,indent=2))
