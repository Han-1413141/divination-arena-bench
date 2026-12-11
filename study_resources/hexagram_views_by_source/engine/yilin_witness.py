"""Build the selected Jiaoshi Yilin entries from pre-reveal charts and four fixed source volumes."""
import argparse
import base64
import collections
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
COMMIT = "764e995ce74aa249081918ca1b0c23bbca62bec8"
ORIGIN = "https://github.com/kanripo/KR3g0029/blob/" + COMMIT + "/"
FILES = [
    "4c8ac7793a733323f1e43d6de2bfe744b2cd08cb7906955179e4c2e40aca3153",
    "9f68f88384a3b07c0b89f3cfea2937a823f20a2fe9a9f4d298e019c29123ceea",
    "244eb0068ab386509554cc16d94a05a41ff32027c2be454b60973988992e7863",
    "9d07448f8e2dc5b32b78f2c3010571482510b600144efdb5eef5a8c32f377ab1",
]
NAMES = "乾 坤 屯 蒙 需 讼 师 比 小畜 履 泰 否 同人 大有 谦 豫 随 蛊 临 观 噬嗑 贲 剥 复 无妄 大畜 颐 大过 坎 离 咸 恒 遁 大壮 晋 明夷 家人 睽 蹇 解 损 益 夬 姤 萃 升 困 井 革 鼎 震 艮 渐 归妹 丰 旅 巽 兑 涣 节 中孚 小过 既济 未济".split()
ORIGINAL_CHAPTERS = "乾 坤 屯 蒙 需 訟 師 比 小畜 履 泰 否 同人 大有 謙 豫 隨 蠱 臨 觀 噬嗑 賁 剥 復 无妄 大畜 頤 大過 坎 離 咸 恒 遯 大壯 晉 明夷 家人 睽 蹇 解 損 益 夬 姤 萃 升 困 井 革 鼎 震 艮 漸 歸妹 豐 旅 㢲 兊 渙 節 中孚 小過 既濟 未濟".split()
LABEL = {**dict(zip(ORIGINAL_CHAPTERS,NAMES)), **dict(zip(NAMES,NAMES)),"㤗":"泰","剝":"剥","暌":"睽","兌":"兑","遯":"遁"}
VERSIONS = ("v1.2.0","v1.3.0","v1.4.0")
FAMILY = {"work":"文渊阁《四库全书》本《焦氏易林》，旧题汉焦赣撰","contributors":"Kanseki Repository（漢籍リポジトリ）及 KR3g0029 录入者","license":"CC BY-SA 4.0","license_url":"https://creativecommons.org/licenses/by-sa/4.0/","commit":COMMIT,"changes":"从原始 TXT 按篇栏选择所需卦对，保留原文行，另提供合行、去夹注的阅读文本。"}

def require(test, detail):
    if not test: raise ValueError(detail)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def encoded(obj):
    return (json.dumps(obj,ensure_ascii=False,indent=2)+"\n").encode()

def scan_volume(path, number):
    raw=path.read_bytes()
    require(digest(raw)==FILES[number-1],f"Different source version: {path}")
    lines=raw.decode("utf8").splitlines()
    leaf=None
    chapter=None
    entries={}
    for i,original in enumerate(lines,1):
        text=original.rstrip("¶")
        if m:=re.fullmatch(r"<pb:([^>]+)>",text):
            leaf=m[1]
            continue
        if m:=re.fullmatch(r"　　(.+?)之第[一二三四五六七八九十百]+",text):
            chapter=ORIGINAL_CHAPTERS.index(m[1])+1
            chapter_line=i
            ordinal=0
            continue
        if chapter is None: continue
        if m:=re.fullmatch(r"([^　\s#<()¶]{1,3})　(.+)",text):
            ordinal+=1
            rec={"printed_target":m[1],"source_leaf":leaf,"leaf_end":leaf,
                 "start":i,"end":i,"chapter_line":chapter_line,"text":m[2]}
            entries[chapter,ordinal]=rec
        elif ordinal and text.startswith("　") and not text.startswith("　　") and text.strip() and "焦氏易林卷" not in text:
            rec=entries[chapter,ordinal];rec["text"]+=text.strip();rec["end"]=i;rec["leaf_end"]=leaf
    start,last=[(1,19),(20,30),(31,43),(44,64)][number-1]
    require(set(entries)=={(c,j) for c in range(start,last+1) for j in range(1,65)},path.name)
    for rec in entries.values():
        rec.update(raw_witness=lines[rec['start']-1:rec['end']],volume=number)
    return entries

def make_lookup(root=None, *, public_volumes=None):
    if (root is None) == (public_volumes is None):
        raise ValueError("请选择四卷公开录文或原研究目录")
    ed = root / "chart_plugins/evidence/old_oracles" if root is not None else None
    volume_dir = public_volumes if ed is None else ed / ".study/KR3g0029"
    computed = json.loads((ed/"jiao.json").read_bytes()) if ed is not None else None
    glyph_specs = json.loads((ed/"glyphs.json").read_bytes()) if ed is not None else {}
    rows = {}
    for volume in range(1, 5):
        rows.update(scan_volume(volume_dir / f"KR3g0029_{volume:03}.txt", volume))
    def resolve(a,b):
        i,j=NAMES.index(LABEL[a])+1,NAMES.index(LABEL[b])+1
        ordinal=1 if i==j else j+int(j<i)
        x=rows[i,ordinal]
        source=x["text"]
        text=re.sub(r"\([^()]*\)","",source).replace("/","").strip()
        require(text and not re.search(r"[()<>¶#]",text),(i,j,text))
        if computed is not None:
            compiled=computed[i-1][str(j)]
            require((x["printed_target"],x["source_leaf"],ordinal,text)==(compiled["printed_target"],compiled["leaf"],compiled["ordinal_in_chapter"],compiled["passage"]),f"Cross-check failed {i}-{j}")
        match=LABEL.get(x["printed_target"])==NAMES[j-1]
        glyphs={}
        for code in sorted(set(re.findall(r"&\w+;",text))):
            g=glyph_specs.get(code)
            if g:
                raw=(ed/g["image_file"]).read_bytes()
                require(digest(raw)==g["sha256"],code)
                glyphs[code]={"source":g["url"],"sha256":g["sha256"],"png_base64":base64.b64encode(raw).decode(),"license":"CC BY-SA 4.0"}
            else: glyphs[code]=None
        vol=x["volume"];name=f"KR3g0029_{vol:03}.txt"
        return {"pair_key":f"{i:02}-{j:02}","base_hex":NAMES[i-1],"changed_hex":NAMES[j-1],
                "king_wen":[i,j],"chapter_row":ordinal,"chapter_header":ORIGINAL_CHAPTERS[i-1],
                "printed_target":x["printed_target"],"reference_passage":text,
                "header_status":("unresolved_heading_conflict" if not match else "same_name" if x["printed_target"]==NAMES[j-1] else "variant_spelling"),
                "source_leaf":x["source_leaf"],"leaf_end":x["leaf_end"],"volume":vol,
                "source_url":ORIGIN+name+f"#L{x['start']}-L{x['end']}",
                "chapter_url":ORIGIN+name+f"#L{x['chapter_line']}","source_volume_sha256":FILES[vol-1],
                "raw_witness":x["raw_witness"],"original_notes":re.findall(r"\(([^()]*)\)",source),
                "external_glyphs":glyphs}
    return resolve

