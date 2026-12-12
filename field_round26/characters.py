"""Offline character reference. Preserve the original glyph and all comparison glyphs."""
import argparse
from functools import lru_cache
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
GLYPH_NAMES = {"原字","首问用字","第二人所用字","同问其余用字","另问消息时间所用字","另一所学校所用字","乙校用字"}


@lru_cache(maxsize=1)
def lexicon():
    return json.loads((HERE/"glyphs.json").read_bytes())


def remove_glyphs(obj):
    if isinstance(obj, dict):
        return {key:remove_glyphs(value) for key,value in obj.items() if key not in GLYPH_NAMES}
    if isinstance(obj,list):
        return [remove_glyphs(value) for value in obj]
    return obj


def characters(obj, prefix=""):
    for field,value in obj.items():
        if field in GLYPH_NAMES:
            names=[value] if isinstance(value,str) else value
            for name in names:
                if not isinstance(name,str) or len(name)!=1:
                    raise ValueError("Unexpected glyph input")
                yield prefix+field,name
        elif isinstance(value,dict):
            yield from characters(value,prefix+field+"·")


def lookup(name):
    if name not in lexicon():
        raise ValueError("字表未收此字")
    return dict(原字=name,码位=f"U+{ord(name):04X}",**lexicon()[name])


def annotate(row):
    primary=row["chart"]["原字"]
    named=list(characters(row["chart"]))
    if ("原字",primary) not in named:
        raise ValueError("Primary glyph missing")
    records=[dict(用途=field,**lookup(name)) for field,name in named]
    return dict(原题资料=row["reference"],原字与对照字=records,
        说明="各字保持原字形。电子输入无笔迹。字形按常见结构拆分，部首与实际部件可有不同。音读和字典笔画供查阅，不代替发帖人的方音或实际书写。")


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("glyph",nargs="+")
    args=cli.parse_args()
    print(json.dumps([lookup(v) for v in args.glyph],ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
