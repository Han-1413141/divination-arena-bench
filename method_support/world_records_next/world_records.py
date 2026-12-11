"""Edition-bound historical chart and observation adapters; no drawing or interpretation model."""

from copy import deepcopy
from pathlib import Path
import json
from math import atan2, degrees, hypot

HERE = Path(__file__).resolve().parent
SOURCES = json.loads((HERE / "sources.json").read_text(encoding="utf-8"))
SUITE = json.loads((HERE / "methods.json").read_text(encoding="utf-8"))
METHODS = SUITE["methods"]


def describe(method):
    if method not in METHODS:
        raise ValueError("unknown method")
    result = deepcopy(METHODS[method])
    result["source_records"] = {key: SOURCES[key] for key in result["source_ids"]}
    return result


def fields(value, required, optional=()):
    if (
        not isinstance(value, dict)
        or set(required) - value.keys()
        or value.keys() - set(required) - set(optional)
    ):
        raise ValueError(
            f"required fields {required}; allowed optional fields {optional}"
        )


def word(value):
    if (
        not isinstance(value, str)
        or not value.strip()
        or not value.strip().isprintable()
    ):
        raise ValueError("expected nonempty single-line text")
    return value.strip()


def choice(value, allowed):
    if not isinstance(value, str) or value not in allowed:
        raise ValueError(f"expected one of {tuple(allowed)}")
    return value


def integer(value, minimum, maximum=None):
    if (
        type(value) is not int
        or value < minimum
        or maximum is not None
        and value > maximum
    ):
        raise ValueError("integer outside scope")
    return value


def sequence(value, length=None):
    if (
        not isinstance(value, list)
        or not value
        or length is not None
        and len(value) != length
    ):
        raise ValueError("invalid observation count")
    return value


def point(value):
    seq = sequence(value, 2)
    if any(type(x) not in (float, int) or not 0 <= x <= 1 for x in seq):
        raise ValueError("coordinates must use one isotropic frame normalized to 0..1")
    return list(seq)


def rows_with_ids(source, required, optional=()):
    used = set()
    rows = []
    for item in sequence(source):
        fields(item, ("id", *required), optional)
        ident = word(item["id"])
        if ident in used:
            raise ValueError("duplicate object id")
        used.add(ident)
        rows.append((ident, item))
    return rows


def hakata(x):
    fields(x, ("tablets", "edition"))
    roles = ("senior_female", "senior_male", "junior_female", "junior_male")
    edition = choice(x["edition"], ("shona_table", "francistown_table"))
    names = (
        ("Kwami", "Tokwadzima", "Nhokwara", "Chirume")
        if edition == "shona_table"
        else ("Kwami", "Chilume", "Ntakwala", "Lumwe")
    )
    faces = x["tablets"]
    fields(faces, roles)
    ordered = [choice(faces[role], ("open", "closed", "unknown")) for role in roles]
    key = "".join({"open": "1", "closed": "0", "unknown": "?"}[v] for v in ordered)
    labels = []
    if "?" not in key and key.count("1") == 1:
        labels = [names[key.index("1")]]
        if key == "0001" and edition == "shona_table":
            labels.append("Mashungara")
    return {
        "edition": edition,
        "role_order": list(roles),
        "role_names": list(names),
        "figure_key": key,
        "open_roles": [role for role, face in zip(roles, ordered) if face == "open"],
        "complete": "?" not in key,
        "table_attested_names": labels,
    }


def basket(x):
    fields(x, ("inventory_size",), ("pieces",))
    size = integer(x["inventory_size"], 1)
    if "pieces" not in x:
        return {
            "inventory_size": size,
            "observed_pieces": None,
            "upper_rim_or_upright_ids": None,
        }
    pieces = []
    for i, row in rows_with_ids(x["pieces"], ("object", "position", "upright")):
        position = choice(
            row["position"], ("rim_surface", "surface", "below_surface", "not_recorded")
        )
        upright = row["upright"]
        if upright is not None and type(upright) is not bool:
            raise ValueError("upright must be true, false, or null")
        pieces.append(
            {
                "id": i,
                "object": word(row["object"]),
                "position": position,
                "upright": upright,
            }
        )
    if len(pieces) > size:
        raise ValueError("observations outnumber inventory")
    noted = [
        r["id"]
        for r in pieces
        if r["position"] == "rim_surface"
        or r["position"] == "surface"
        and r["upright"] is True
    ]
    return {
        "inventory_size": size,
        "observed_pieces": pieces,
        "upper_rim_or_upright_ids": noted,
    }


def itombwa(x):
    fields(x, ("object_id",), ("trials",))
    specimens = {
        "UMMA 1988/1.131": ("鳄鱼形", "木", "微凹平背"),
        "Lowe 89.0125": (None, "木、植物纤维、拉菲草、贝壳和颜料", None),
    }
    key = choice(x["object_id"], specimens)
    form, material, surface = specimens[key]
    trials = None
    if "trials" in x:
        trials = []
        for pos, row in enumerate(sequence(x["trials"]), 1):
            fields(row, ("spoken_candidate", "motion"))
            motion = choice(row["motion"], ("sticks", "slides", "unreadable"))
            trials.append(
                {
                    "sequence": pos,
                    "spoken_candidate": word(row["spoken_candidate"]),
                    "motion": motion,
                }
            )
    return {
        "object_id": key,
        "form": form,
        "material": material,
        "recorded_surface": surface,
        "trials": trials,
        "candidates_at_adhesion": (
            None
            if trials is None
            else [r["spoken_candidate"] for r in trials if r["motion"] == "sticks"]
        ),
    }


def mixe(x):
    fields(x, ("observations",), ("original_total", "querent_id"))
    if "original_total" in x and (
        type(x["original_total"]) is not int or x["original_total"] not in (13, 16, 18)
    ):
        raise ValueError("this edition documents sets of 13, 16 or 18")
    rows = []
    for ident, row in rows_with_ids(
        x["observations"], ("side",), ("zone", "center", "tip", "relation")
    ):
        side = choice(row["side"], ("flat", "concave", "unknown"))
        out = {
            "id": ident,
            "side": side,
            "edition_side_association": {
                "concave": "生命或正面情境",
                "flat": "亡者或不利情境",
                "unknown": None,
            }[side],
        }
        for k in ("zone", "relation"):
            if k in row:
                out[k] = word(row[k])
        for k in ("center", "tip"):
            if k in row:
                out[k] = point(row[k])
        if "tip" in out and "center" in out:
            dx, dy = [a - b for a, b in zip(out["tip"], out["center"])]
            if dx == dy == 0:
                raise ValueError("coincident tip and center")
            out["face_heading_degrees"] = degrees(atan2(dx, -dy)) % 360
        rows.append(out)
    if "original_total" in x and len(rows) > x["original_total"]:
        raise ValueError("observed pieces exceed source total")
    by_id = {r["id"]: r for r in rows}
    who = x.get("querent_id")
    if "querent_id" in x and (not isinstance(who, str) or who not in by_id):
        raise ValueError("querent seed must be recorded in this cast")
    if who and "center" in by_id[who]:
        x0, y0 = by_id[who]["center"]
        for r in rows:
            if "center" in r:
                r["distance_to_querent"] = hypot(
                    r["center"][0] - x0, r["center"][1] - y0
                )
    return {
        "original_total": x.get("original_total"),
        "observed_count": len(rows),
        "querent_id": who,
        "kernels": rows,
    }


RAML_HOUSES = (
    "灵魂与生命",
    "财产与收入",
    "兄弟姐妹",
    "父母",
    "子女",
    "疾病",
    "女性与性事",
    "杀戮与死亡",
    "移动与变化",
    "权势与荣誉",
    "希望与期盼",
    "敌人与嫉妒者",
    "问事人",
    "所问之事",
    "结果",
    "结果之结果",
)


def raml(x):
    fields(x, (), ("mothers", "houses"))
    if not x:
        raise ValueError("provide source house numbers or four original mothers")
    result = {}
    if "houses" in x:
        result["inscribed_house_labels"] = [
            {"house": integer(i, 1, 16), "label": RAML_HOUSES[i - 1]}
            for i in sequence(x["houses"])
        ]
    if "mothers" in x:
        figures = [list(sequence(v, 4)) for v in sequence(x["mothers"], 4)]
        for fig in figures:
            for v in fig:
                integer(v, 1, 2)
        # Figure 1 prints the feet of IV, III, II, I at the top of
        # daughter V. Input and returned stacks are read from head to foot.
        daughters = [list(reversed(column)) for column in reversed(list(zip(*figures)))]
        figures.extend(daughters)
        for lhs, rhs in (
            (1, 2),
            (3, 4),
            (5, 6),
            (7, 8),
            (9, 10),
            (11, 12),
            (13, 14),
            (1, 15),
        ):
            figures.append(
                [
                    2 if (a + b) % 2 == 0 else 1
                    for a, b in zip(figures[lhs - 1], figures[rhs - 1])
                ]
            )
        result["figures"] = [
            {"position": n, "marks": v, "label": RAML_HOUSES[n - 1]}
            for n, v in enumerate(figures, 1)
        ]
    return result


# Six inscription witnesses in Egbert's source edition/CIL I, presented in the
# source order with short editorial descriptions. The number is a catalogue ID.
LOTS = {
    1438: ("corrigi", "已经弯曲的事物难以矫正", "铭文末字有缺损，编辑有补字。"),
    1439: ("credis", "勿轻信流言", "铭文与编辑读法有差异。"),
    1440: ("incerto", "当心使未定之事成为定局", "编辑对单复数的读法不同。"),
    1442: ("equos", "马虽好看，未必能骑", None),
    1444: ("formidat", "谈到恐惧以及追随所惧之物", None),
    1454: ("consilium", "已过时才来问计", "roges 与 rogas 有异读。"),
}


def sortes(x):
    fields(x, ("cil_i",))
    num = integer(x["cil_i"], 1)
    if num not in LOTS:
        raise ValueError("outside this six-witness edition")
    latin, gloss, note = LOTS[num]
    return {
        "witness": f"CIL I {num}",
        "material": "青铜薄片，原物已失，依据既刊铭文",
        "latin_anchor": latin,
        "inscription_summary": gloss,
        "variant": note,
    }


def birds(x):
    fields(x, ("observation",))
    value = choice(
        x["observation"],
        ("food_drops_from_beak_to_ground", "eats_only", "refuses", "unrecorded"),
    )
    return {
        "observed_condition": value,
        "recorded_technical_term": (
            "tripudium solistimum"
            if value == "food_drops_from_beak_to_ground"
            else None
        ),
        "tradition": "Cicero, De divinatione, II.72；鸡啄食的军旅占兆",
    }


def liver(x):
    fields(x, ("landmarks",), ("observed_marks",))
    lex = {
        "left_lobe": "肝左翼",
        "right_lobe": "肝右翼",
        "gallbladder_fossa": "肝的河岸",
        "umbilical_fissure": "肝之河／宫门",
    }
    landmarks = [choice(v, lex) for v in sequence(x["landmarks"])]
    marks = None
    if "observed_marks" in x:
        marks = []
        for item in sequence(x["observed_marks"]):
            fields(item, ("landmark", "description"))
            marks.append(
                {
                    "landmark": choice(item["landmark"], landmarks),
                    "description": word(item["description"]),
                }
            )
    return {
        "specimen": "ME 92668",
        "surface": "脏面",
        "inscribed_compartments": 55,
        "landmarks": [{"modern": v, "catalogued_gloss": lex[v]} for v in landmarks],
        "observed_marks": marks,
    }


def stars(x):
    fields(x, ("witness", "body", "reference", "relation"), ("halo_closure",))
    key = choice(x["witness"], ("P336420", "P237883"))
    body, ref, rel = (word(x[k]) for k in ("body", "reference", "relation"))
    matched = (body, ref, rel) == ("Jupiter", "lunar_halo", "inside")
    closure = choice(
        x.get("halo_closure", "unrecorded"), ("closed", "open", "unrecorded")
    )
    application = None
    if key == "P237883" and matched and closure == "open":
        application = "作者据月晕未闭合，判此兆不示凶"
    return {
        "witness": key,
        "relation": {"object": body, "reference": ref, "position": rel},
        "halo_closure": closure,
        "parallel_obverse_line": 1 if matched else None,
        "edition_consequence": (
            ("阿卡德王受困" if key == "P336420" else "国王受困") if matched else None
        ),
        "report_application": application,
    }


def mes_dream(x):
    fields(x, ("manual_work",))
    action = word(x["manual_work"])
    entries = {
        "make_door": (1, "门", "恶灵来临"),
        "make_chair": (2, "椅", "恶灵来临"),
        "make_bed_or_table": (3, "同一词在两译中分别作床和桌", "恶灵来临"),
        "do_leatherwork": (8, "皮革匠的工作", "损失财产"),
    }
    if action not in entries:
        raise ValueError("outside the compared lines of the edition")
    line, obj, gloss = entries[action]
    return {
        "edition": "Oppenheim 1956, III, p.263",
        "line": line,
        "dreamed_work": obj,
        "edition_consequence": gloss,
        "object_translation_disputed": line == 3,
    }


def eg_dream(x):
    fields(x, ("motif",))
    motif = choice(x["motif"], ("look_out_window", "bed_on_fire"))
    good = motif == "look_out_window"
    return {
        "witness": "Papyrus Chester Beatty III, recto",
        "motif": motif,
        "edition_verdict": "好" if good else "坏",
        "edition_consequence": "呼声被听见" if good else "妻子被赶走",
        "negative_in_red": not good,
    }


_FUNCTIONS = {
    "af.hakata": hakata,
    "af.basket": basket,
    "kuba.itombwa": itombwa,
    "mixe.maize": mixe,
    "is.raml": raml,
    "rom.lots": sortes,
    "rom.bird": birds,
    "mes.extispicy": liver,
    "mes.stars": stars,
    "mes.dream": mes_dream,
    "eg.dream": eg_dream,
}


def build(method, inputs):
    if method not in _FUNCTIONS:
        raise ValueError("unknown method")
    return _FUNCTIONS[method](inputs)


def main():
    import argparse
    import sys

    parser = argparse.ArgumentParser(description="按指定版本整理一份既有术数记录")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list")
    desc = commands.add_parser("describe")
    desc.add_argument("method", choices=METHODS)
    calc = commands.add_parser("build")
    calc.add_argument("method", choices=METHODS)
    calc.add_argument(
        "--input", metavar="FILE", help="UTF-8 JSON文件；省略时从标准输入读"
    )
    calc.add_argument("--field", help="只返回一项顶层公开字段")
    args = parser.parse_args()
    if args.command == "list":
        result = list(METHODS)
    elif args.command == "describe":
        result = describe(args.method)
    else:
        try:
            payload = (
                Path(args.input).read_text(encoding="utf-8-sig")
                if args.input
                else sys.stdin.read()
            )
            result = build(args.method, json.loads(payload))
            if args.field is not None:
                if args.field not in result:
                    raise ValueError("本次输入没有该字段")
                result = result[args.field]
        except (ValueError, OSError) as err:
            parser.error(str(err))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
