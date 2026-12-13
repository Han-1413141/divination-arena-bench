"""Optional online source check for editors. The participant CLI never imports this file."""
import argparse
import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen

ROOT=Path(__file__).resolve().parent.parent

class OriginalParagraphs(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.section=None
        self.current=None
        self.rows=[]
    def handle_starttag(self,tag,attrs):
        at=dict(attrs)
        if tag in ("h2","h3") and at.get("id"):self.section=at["id"]
        if tag=="p" and "o" in at.get("class","").split():self.current=[]
    def handle_data(self,data):
        if self.current is not None:self.current.append(data)
    def handle_endtag(self,tag):
        if tag=="p" and self.current is not None:
            self.rows.append((self.section,"".join(self.current).strip()))
            self.current=None

def normalized(s):
    for a,b in (("腾蛇","螣蛇"),("腾虵","螣蛇"),("元武","玄武"),("太一","太乙"),("天乙","贵人")):s=s.replace(a,b)
    return s

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--html",type=Path,help="本机已有的来源页面，可选；不指定时访问固定公开页面")
    args=parser.parse_args()
    corpus=json.loads((ROOT/"collation/jinkou_boards.json").read_text(encoding="utf8"))
    if args.html:html=args.html.read_bytes()
    else:
        with urlopen(Request(corpus["source"],headers={"User-Agent":"DivinationBench-public-source-verification/1.3"}),timeout=30) as reply:
            html=reply.read()
    document=OriginalParagraphs()
    document.feed(html.decode("utf-8-sig"))
    for row in corpus["rows"]:
        r=row["inputs"]
        pattern=r["day_gz"]+r"日[，、\s]*"+r["hour_branch"]+r"时[，、\s]*(?:以)?"+r["earth_branch"]+"(?:地|位)"
        matches=[(p,m) for section,p in document.rows if (m:=re.search(pattern,p)) and section==row["source_section"]]
        if len(matches)!=1:raise ValueError(row["id"]+" 原文定位不唯一或缺失")
        p,m=matches[0]
        if row["id"]=="JQ-001":
            if not all(w in p for w in ("戌将","得子将神后","得玄武","亦得丙字","申地")):
                raise ValueError("卷上入式歌解算例的四位发生变动")
        else:
            bound=p[m.end():m.end()+75]
            if not re.search(".*?".join(map(re.escape,row["attested_positions"])),normalized(bound)):
                raise ValueError(row["id"]+" 原文所列次序或名称与冻结盘面表不同")
    print(json.dumps({"located_in_original_paragraphs":len(corpus["rows"]),"four_position_records_checked":len(corpus["rows"]),
                      "page_sha256_at_access":hashlib.sha256(html).hexdigest(),"modern_translation_used":False},indent=2,ensure_ascii=False))
if __name__=="__main__":main()

