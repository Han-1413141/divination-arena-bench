"""Cross-check the published methods using source examples and deliberate errors."""
from pathlib import Path
import json
from lots import label
from shenshu import from_text, number, lookup, NAMES

HERE=Path(__file__).resolve().parent


def run():
    for method in NAMES:
        if from_text("佑咱統")["reductions"] != [792,408,24]:
            raise ValueError("Public numbering example failed")
        if from_text("天地人")["number"] != 78:
            raise ValueError("Incorrect stroke counts")
        for strokes, expected in [([3,8,4],384),([7,6,8],384),([1,10,20],100),([10,10,1],1)]:
            if number(strokes)["number"]!=expected:
                raise ValueError("Bad remainder")
        if not isinstance(lookup(method,384)["recorded"],list):
            raise ValueError("Unrecorded item")
    for test in ([10,10,20],[1,2],[0,1,2],[1,True,2],[30,3,1]):
        try:
            number(test)
        except ValueError:
            pass
        else:
            raise ValueError("Unspecified input accepted")
    for name,limit,first,last in [("六十甲子签",60,"甲子","癸亥"),("雷雨师关帝百签",100,"甲甲","癸癸")]:
        labels=[label(name,n+1) for n in range(limit)]
        if len(set(labels))!=limit or (labels[0],labels[-1])!=(first,last):
            raise ValueError("Invalid numbered series")
    rows=json.loads((HERE/"cases.json").read_bytes())
    cases=[v for v in rows if v["method"] in NAMES]
    if len(cases)!=6:
        raise ValueError("Different series")
    for item in cases:
        lot,=item["chart"]["lots"]
        result,=lookup(item["method"],lot["lot_number"])["recorded"]
        if result["签句"]!=lot["verse"]:
            raise ValueError("Verse drift")
    print("Verified 160 lot labels, two numbering examples, six documented records and invalid inputs.")


if __name__=="__main__":
    run()
