"""使用 requests 从馆方部件目录取版号及签号；已编好的程序离线运行。"""
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
import json
import re
import requests

URL = "https://collections.nmth.gov.tw/CollectionContent.aspx?a=132&rno=2003.008.0758.0001"


class Cells(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = []
        self.row = []
        self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == "tr": self.row = []
        if tag == "td": self.cell = []

    def handle_endtag(self, tag):
        if tag == "td" and self.cell is not None:
            self.row.append("".join(self.cell).strip())
            self.cell = None
        if tag == "tr" and self.row: self.rows.append(self.row)

    def handle_data(self, data):
        if self.cell is not None: self.cell.append(data)


def digit(text):
    text = text.replace("廿", "二十")
    glyphs = "零一二三四五六七八九"
    if "十" in text:
        tens, ones = text.split("十")
        return (glyphs.index(tens) if tens else 1)*10 + (glyphs.index(ones) if ones else 0)
    return int("".join(str(glyphs.index(ch)) for ch in text))


def refresh():
    response = requests.get(URL,timeout=15)
    response.raise_for_status()
    raw = response.content
    parser = Cells()
    parser.feed(raw.decode("utf-8-sig"))
    plates = {}
    for row in parser.rows:
        if len(row) != 2 or not re.fullmatch(r"2003\.008\.0758\.\d{4}",row[0]): continue
        description = row[1].removeprefix("藥籤木刻印版第").removesuffix("首").replace("首","").replace("第","")
        numbers = []
        for segment in description.split("及"):
            ends = [digit(t) for t in segment.split("至")]
            numbers.extend(range(ends[0], ends[-1]+1))
        plates[row[0]] = numbers
    if len(plates) != 25: raise ValueError("馆方目录返回项数变化")
    out = {"collection":"2003.008.0758","catalogue_url":URL,"retrieved_html_sha256":sha256(raw).hexdigest(),
           "meaning":"馆方部件名称记载的签号。保留重号及不连续编号。","plates":plates}
    file = Path(__file__).with_name("medicine_plates.json")
    file.write_bytes((json.dumps(out,ensure_ascii=False,indent=2)+"\n").encode())
    print(len(plates),sum(len(v) for v in plates.values()),len(set().union(*plates.values())))


if __name__=="__main__":refresh()
