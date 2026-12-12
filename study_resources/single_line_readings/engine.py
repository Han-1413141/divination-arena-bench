"""Two separate, reproducible readings of a single moving line. No event outcomes."""
import argparse
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from community_cases.engine.meihua_zhouyi import LINE_TEXTS
from study_resources.hexagram_views_by_source.engine import yi_rules as yi, yilin_witness as witness
from study_resources.timed_hexagrams.exam import canon, read, require

INDEX = HERE / "witness.json"
METHODS = ("zhouyi_time_line", "jiaoshi_time_pair")


def grade_line(base, moving):
    require(type(moving) == int and 1 <= moving <= 6, "Expected one moving position from 1 through 6")
    initial, final = yi.from_positions(base, [moving])
    return yi.hexagram(initial), yi.hexagram(final)


def index_from(lookup):
    table = {}
    for base in witness.NAMES:
        for moving in range(1, 7):
            first, other = grade_line(base, moving)
            row = lookup(base, other["name"])
            require(row["header_status"] in {"same_name", "variant_spelling"}, "Heading conflict")
            require(row["pair_key"] not in table, "Pair occurs twice")
            row["external_glyphs"] = sorted(row["external_glyphs"])
            row["moving"] = moving
            table[row["pair_key"]] = row
    return {"edition": witness.FAMILY, "volumes": witness.FILES, "entries": table}


@lru_cache(maxsize=1)
def index():
    require(sha256(INDEX.read_bytes()).hexdigest() == (HERE/"witness.sha256").read_text("ascii").strip(),
            "Yilin witness hash mismatch")
    archive = read(INDEX)
    require(archive["edition"] == witness.FAMILY and archive["volumes"] == witness.FILES, "Wrong source edition")
    return archive["entries"]


def line_title(bit, number):
    value = "九" if bit == "1" else "六"
    if number == 1:
        return "初" + value
    if number == 6:
        return "上" + value
    return value + "一二三四五六"[number-1]


def charts(base, changed, moving):
    first, other = grade_line(base, moving)
    require(other["name"] == changed and first["name"] == base, "Inconsistent change")
    old, new = first["bits_bottom_up"], other["bits_bottom_up"]
    key = f"{first['king_wen']:02}-{other['king_wen']:02}"
    row = index()[key]
    require((row["base_hex"],row["changed_hex"],row["moving"]) == (base, changed, moving), "Witness mismatch")
    summary = dict(本卦=first, 之卦=other, 动爻自下数=moving,
                   本卦爻位=line_title(old[moving-1],moving), 之卦同位=line_title(new[moving-1],moving))
    line = dict(summary, 本卦动爻辞=LINE_TEXTS[base][moving-1],
                得位=(old[moving-1]=="1") == (moving%2==1), 居中=moving in (2,5),
                对应爻位=moving+3 if moving<=3 else moving-3,
                上下对应爻阴阳不同=old[moving-1]!=old[(moving+2)%6])
    result = {METHODS[0]: line}
    reading = row["reference_passage"]
    if row["external_glyphs"] == ["&KR0693;"] and (base,changed) == ("蛊","鼎"):
        require(reading.count("&KR0693;")==1, "Unexpected character count")
        reading = reading.replace("&KR0693;","兔")
    if "&KR" not in reading:
        result[METHODS[1]] = dict(summary, 篇内栏次=row["chapter_row"], 原篇题=row["chapter_header"],
                                  原栏题=row["printed_target"], 林辞=reading,
                                  底本夹注=row["original_notes"])
    return result


def verify(volumes=None):
    records = index()
    require(len(records) == 384 and set(yi.KING_WEN) == set(LINE_TEXTS), "Incomplete source table")
    missing = []
    for base in witness.NAMES:
        for moving in range(1,7):
            bits = yi.hex_bits(base)
            other_bits = "".join(str(1-int(bit)) if i==moving else bit for i,bit in enumerate(bits,1))
            changed = yi.NAMES[other_bits]
            views = charts(base, changed, moving)
            require(views[METHODS[0]]["本卦动爻辞"], "Empty line")
            if METHODS[1] not in views:
                missing.append((base,changed))
            else:
                body = views[METHODS[1]]
                order = [base] + [name for name in witness.NAMES if name!=base]
                require(body["篇内栏次"] == order.index(changed)+1 and
                        witness.LABEL[body["原栏题"]]==changed and body["林辞"] and "&KR" not in body["林辞"],
                        "Unresolved entry")
    require(charts("蛊","鼎",4)[METHODS[1]]["林辞"].startswith("獐鹿雉兔"),"Lost alternate character reading")
    require(set(missing)=={("睽","损")}, "Unexpected external character")
    if volumes:
        require(index_from(witness.make_lookup(public_volumes=volumes)) == read(INDEX),
                "Source reconstruction differs from released entries")
    return {"zhouyi":384,"jiaoshi_text":384-len(missing),"text_unavailable":missing,"source_rebuilt":bool(volumes)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["chart","verify"])
    parser.add_argument("--volumes",type=Path)
    parser.add_argument("--base")
    parser.add_argument("--moving",type=int)
    parser.add_argument("--method",choices=METHODS)
    args = parser.parse_args()
    if args.action=="chart":
        if not args.base or not args.moving or not args.method:
            parser.error("Provide --base, --moving and --method")
        first, other = grade_line(args.base,args.moving)
        result = charts(first["name"],other["name"],args.moving).get(args.method)
        if result is None:
            parser.error("Image-only glyph in source. No plain-text reading.")
    else:
        result = verify(args.volumes)
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
