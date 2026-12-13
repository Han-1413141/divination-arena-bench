"""Numbering from documented three-character stroke counts. No inferred casts."""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAMES = {"zhuge_shenshu":"诸葛神数", "luzu_taiji_shengsheng":"吕祖太极生生神数"}


def number(strokes):
    if len(strokes) != 3 or any(type(n) is not int or not 1 <= n <= 29 for n in strokes):
        raise ValueError("请给出三个已核笔画数。此转录仅实现一至二十九画。")
    digits = [n % 10 for n in strokes]
    total = digits[0] * 100 + digits[1] * 10 + digits[2]
    if not total:
        raise ValueError("三位均为零，所据版本没有指定对应条目。")
    steps = [total]
    while steps[-1] > 384:
        steps.append(steps[-1] - 384)
    return dict(strokes=list(strokes), digits=digits, reductions=steps, number=steps[-1])


def from_text(text):
    import gzip
    import hashlib

    data=HERE.parent/"birth_support"
    proof=json.loads((data/"sources/unihan-manifest.json").read_bytes())
    table=gzip.decompress((data/"data/kTotalStrokes-17.0.tsv.gz").read_bytes())
    if hashlib.sha256(table).hexdigest()!=proof["uncompressed_sha256"]:
        raise ValueError("笔画表版本不符")
    if len(text)!=3:
        raise ValueError("请按原字输入三个汉字")
    targets={ord(glyph) for glyph in text}
    values={}
    for line in table.splitlines():
        code,count=line.split(b"\t")
        cp=int(code,16)
        if cp in targets:
            values[cp]=int(count)
    if values.keys()!=targets:
        raise ValueError("原字未被笔画表收录，请查核原版笔画后改用 --strokes")
    return dict(number([values[ord(glyph)] for glyph in text]), text=text,
                basis="Unihan kTotalStrokes "+proof["unicode_version"])


def recorded(method, lot):
    if method not in NAMES or lot["lot_system"] != NAMES[method]:
        raise ValueError("签系不符")
    no = lot["lot_number"]
    if type(no) is not int or not 1 <= no <= 384 or not lot["verse"]:
        raise ValueError("编号或签文不全")
    if lot["casting_method"] or lot["casting_input"]:
        raise ValueError("出现原始起数资料时须按来源另行复核")
    return dict(签系=NAMES[method], 编号=no, 起数说明="给出所据版本的条号和签句。原帖未记录起数输入。")


def lookup(method, no):
    if method not in NAMES or type(no) is not int or not 1 <= no <= 384:
        raise ValueError("签系或条号越界")
    records=json.loads((HERE/"cases.json").read_bytes())
    readings=[]
    for row in records:
        if row["method"] == method:
            for lot in row["chart"]["lots"]:
                if lot["lot_number"] == no:
                    readings.append(dict(recorded(method, lot), 签句=lot["verse"]))
    return dict(method=method,number=no,recorded=readings)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("method", choices=NAMES)
    args = parser.add_mutually_exclusive_group(required=True)
    args.add_argument("--strokes", type=int, nargs=3)
    args.add_argument("--number", type=int)
    args.add_argument("--text")
    request = parser.parse_args()
    steps = number(request.strokes) if request.strokes else {}
    if request.text is not None:
        steps = from_text(request.text)
    result = lookup(request.method, steps.get("number",request.number))
    if steps:
        result["calculation"] = steps
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
