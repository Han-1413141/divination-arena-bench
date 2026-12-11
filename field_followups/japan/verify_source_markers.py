"""从发题及揭晓中直接验算赛方公开标记，不输出标记、短语或答案。"""
from argparse import ArgumentParser
import base64
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent
PATTERNS = {
    179: r"から［([^］]+)］",
    202: r"→「([^」]+)」となっ",
    502: r"安直に［([^］]+)］",
    872: r"因んで〔([^〕]+)〕",
    918: r"安直に〔([^〕]+)〕",
    450: r"トリップキー#([^\s]+)",
    569: r"トリップキー#([^\s]+)",
    911: r"トリップキー#([^\s]+)",
}

def calculated_marker(published_phrase):
    raw = published_phrase.encode("cp932")
    if len(raw) >= 12:
        return base64.b64encode(hashlib.sha1(raw).digest()).decode("ascii").replace("+", ".")[:12]
    salt = re.sub(rb"[^.-z]", b".", (raw + b"H.")[1:3])
    salt = salt.translate(bytes.maketrans(b":;<=>?@[\\]^_`", b"ABCDEFGabcdef"))
    perl = shutil.which("perl") or "C:/Program Files/Git/usr/bin/perl.exe"
    process = subprocess.run([perl, "-e", "print crypt(pack('H*',$ARGV[0]),$ARGV[1]);",
                              raw.hex(), salt.decode("ascii")], capture_output=True, check=True, timeout=8)
    return process.stdout.decode("ascii")[-10:]

def live_read(page):
    import requests
    from bs4 import BeautifulSoup
    result = requests.get(page, timeout=(8, 20))
    result.raise_for_status()
    number = int(page.rstrip("/").rsplit("/", 1)[1])
    doc = BeautifulSoup(result.content, "html.parser")
    item = doc.select_one(f'div.post[data-id="{number}"]')
    if item is None:
        raise ValueError(f"来源页未显示目标楼层 {number}")
    header = item.select_one(".post-header").get_text(" ", strip=True)
    marker = re.search(r"◆[A-Za-z0-9./]{10,12}", header)
    return {"trip": marker[0] if marker else "", "text": item.select_one(".post-content").get_text(" ", strip=True)}

def main():
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--source-cache", type=Path, help="持有人留存的原帖摘录。")
    mode.add_argument("--online", action="store_true", help="直接读取公开原站，另需 requests 和 beautifulsoup4。")
    args = parser.parse_args()
    cache = json.loads(args.source_cache.read_bytes()) if args.source_cache else None

    def read_post(link):
        thread, no = link.rstrip("/").split("/")[-2:]
        return cache[thread][no] if cache else live_read(link)
    counts = {10: 0, 12: 0}
    verified = []
    for row in json.loads((ROOT / "records/events.json").read_bytes()):
        opening = read_post(row["question_post"])
        reveal = read_post(row["host_reveal"])
        no = int(row["host_reveal"].rsplit("/", 1)[-1])
        phrase = re.search(PATTERNS[no], reveal["text"])
        if phrase is None:
            raise ValueError(f"未定位原站揭晓说明 {row['case_id']}")
        value = calculated_marker(phrase[1])
        if value != opening["trip"].removeprefix("◆"):
            raise ValueError(f"原问显示与公开揭晓说明不合 {row['case_id']}")
        counts[len(value)] += 1
        verified.append(row["case_id"])
    print(json.dumps({"verified_cases": verified, "by_marker_length": counts}, ensure_ascii=False))

if __name__ == "__main__":
    main()
