"""按事实事件和实际盘面列出本批可发的单案题面。"""
from pathlib import Path
from collections import Counter
import argparse, csv, io, json
ROOT=Path(__file__).resolve().parent
COMM=ROOT.parent/"community_cases"
def read(p):return json.loads(p.read_bytes())
def question(form):
    q=form["questions"][0]
    return q.get("stem") or q.get("prompt") or q.get("question")
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--write",action="store_true")
    args=parser.parse_args()
    rows=[]
    def add(source,cid,event,method,kind,unit,text):
        assert isinstance(text,str) and len(text.strip())>=2,(source,cid)
        rows.append([source,cid,event,method,kind,unit,text])
    for cid,r in read(COMM/"manifest.json")["cases"].items():
        obj=read(COMM/"raw/cases"/(cid+".json"))
        for m in r["methods"]:
            add("community",cid,r["event_id"],m,"原案方法" if m==r["native"] else "原卦重排",obj["question"]["id"],obj["question"]["stem"])
    for name,folder in [("tianji","tianji/edition"),("japan","japan/edition"),("regional-cards","regional-cards")]:
        path=ROOT/folder
        for r in read(path/"manifest.json")["cases"]:
            doc=read(path/r["path"])
            add(name,r["id"],r.get("event_group",r["id"]),r["method"],"原案方法",r["qids"][0],question(doc["form"]))
    for r in read(ROOT/"horary-prashna/manifest.json")["pairs"]:
        payload=read(ROOT/"horary-prashna/data"/(r["event_id"]+".json"))
        add("horary-prashna",r["event_id"],r["event_cluster"],r["method"],"旧实占卷同案重排",r["qids"][0],question(payload["form"]))
    out=io.StringIO(newline="")
    writer=csv.writer(out,lineterminator="\n")
    writer.writerow(["source","case","event_group","method","relation","question_id","prompt"])
    writer.writerows(rows)
    raw=b"\xef\xbb\xbf"+out.getvalue().encode("utf-8")
    if args.write:(ROOT/"questions.csv").write_bytes(raw)
    else: assert raw==(ROOT/"questions.csv").read_bytes()
    native=[row for row in rows if row[4]=="原案方法"]
    events={row[2] for row in native}
    assert len(native)==len(events)
    print(json.dumps({"new_to_release_series":len(events),"native_by_group":dict(Counter(r[0] for r in native)),
                      "views_including_old_events":len(rows),"old_events_with_new_chart":len(set(r[2] for r in rows)-events)},ensure_ascii=False))
if __name__=="__main__":main()

