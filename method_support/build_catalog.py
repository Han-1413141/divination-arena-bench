"""Compile the public taxonomy or refresh its counts from the four edition indexes."""
import argparse
from collections import Counter, defaultdict
import hashlib
import importlib
import json
from pathlib import Path
import re
import sys

from catalog_contracts import (ADDITIONAL_SOURCES, EXPLICIT_ALIASES, MINIMUM_INPUTS, NAME_ROLES, NATIVE_EVENT_SUPPLEMENTS, PROFILES,
                               PUBLISHED_TO_ENTRY, REGIONAL_ENTRIES, SPECIALIST_REFERENCES, TASK_SOURCES)

HERE = Path(__file__).resolve().parent
RELEASE = HERE.parent
CATALOG = HERE / "catalog.json"
DIRECTORY = HERE / "术数分组目录.md"
EXTENSIONS = HERE / "extensions.json"
sys.path.insert(0, str(RELEASE))
RESEARCH_TAXONOMY = Path("docs/术数目录/术数登记表.json")
CLASSIFICATION = [
    {"title": "《汉书·艺文志》术数略", "url": "https://zh.wikisource.org/wiki/漢書/卷030"},
    {"title": "《四库全书》子部书目", "url": "https://zh.wikisource.org/zh-hant/四庫全書/子部"},
    {"title": "台湾国图中文图书分类法宗教类表", "url": "https://catweb.ncl.edu.tw/class2007/b10_200.pdf#page=28"},
]
SCOPE = {
    "original": "有原赛事实和冠军原答的已登记独立赛事组；准确率按其原题条件。",
    "paired": "已公开赛事原案的同案重排，不增加独立事件或目标方法的冠军答卷。",
    "supplement": "按附卷登记的人类条件处理，同一目标或同一轮的多个题包按原簇划分。",
    "jp_views": "日本实物射覆的同一批九案四套盘。普通参赛者使用易占；其余方法由原卦推导。",
    "geomancy_pairs": "以六个西非原案的四母排另外两种地占图；原答不移用于派生条件。",
    "prashna_pairs": "以西洋卜问赛原始起问时地重排印度卜问，保留原问与相同事实项。",
}
EXCLUDED_STANDALONE = {
    "名称待考", "步骤、输入或共用规则", "其他研究负责", "应用、任务或相邻类型", "书目或文献"
}

def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def encode(value):
    return json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"

def links(text):
    return [{"title": title, "url": url} for title, url in re.findall(
        r"\[([^\]]+)\]\((https?://[^ )]+)\)", text
    )]

def text_value(*values):
    for value in values:
        if isinstance(value, str) and value.strip():
            return value
        if isinstance(value, list) and value:
            return "、".join(str(v) for v in value)
    return ""

def deduplicate(items, key):
    seen = set()
    result = []
    for item in items:
        if item[key] not in seen:
            seen.add(item[key])
            result.append(item)
    return result

def interface_sources(folder, card):
    sources = {}
    for name in ("sources.json", "source_register.json"):
        locator = folder / name
        if not locator.exists():
            continue
        obj = read(locator)
        if isinstance(obj, dict):
            obj = obj.get("sources", obj)
        if isinstance(obj, list):
            sources.update({s.get("id"): s for s in obj if isinstance(s, dict)})
        elif isinstance(obj, dict):
            sources.update(obj)
    selected = []
    for ref in card.get("sources", []) + card.get("source_ids", []):
        if not isinstance(ref, str):
            continue
        rec = ref if ref.startswith(("https://", "http://")) else sources.get(ref)
        if isinstance(rec, str) and rec.startswith(("https://", "http://")):
            selected.append({"title": ref if rec != ref else "所据版本或验证材料", "url": rec})
        elif isinstance(rec, dict) and str(rec.get("url", "")).startswith(("http://", "https://")):
            selected.append({"title": rec.get("title", ref), "url": rec["url"]})
    return deduplicate(selected, "url")

def local_interfaces(root, index):
    cards = {}
    for item in index["methods"]:
        path = root / item["details"]
        data = read(path)
        code = item["method"]
        card = data.get("methods", data)[code]
        available = text_value(card.get("outputs"), card.get("scope"), card.get("output"))
        example = path.parent / "examples" / (code + ".chart.json")
        if not available and example.is_file():
            sample = read(example)
            available = "、".join(sample.get("chart", sample))
        if not available and item["module"] == "observed_oracles":
            available = OBSERVED_FIELDS[code]
        cards[code] = {
            "title": item["title"], "local_level": item["declared_status"],
            "rule": text_value(card.get("school"), card.get("rule_version")),
            "input_contract": text_value(card.get("inputs"), card.get("input"), card.get("required")),
            "prepared_fields": available,
            "limits": text_value(card.get("limits"), card.get("limitations"), card.get("scope")),
            "validation_scope": text_value(card.get("test"), card.get("verification"), card.get("fixture_origin")),
            "source_links": interface_sources(path.parent, card),
        }
    return cards

OBSERVED_FIELDS = {
    "tarot_rws": "牌阵、各牌位、原牌及正逆", "petit_lenormand": "原牌序、36张版牌名和编号、原记牌位",
    "playing_cards_52": "各牌位的点数、花色、源牌名", "jiaobei": "每掷两面的组合和连续原序",
    "temple_lots": "原签号、版本、原录入签句或索引", "geomantic_shield": "四母、四女、四甥、证人和裁判",
    "ifa_signature": "两列四行签形及版本规定的两半名", "tibetan_mo_manjushri": "两次原相、先后、对应音节",
    "pyro_osteomancy": "标本与部位、实际兆纹或既有释读、原始记录", "character_divination": "原字、字形、原已记录的观察",
    "oneiromancy": "匿名梦叙、原载意象、时间信息", "palm_record": "左右手、既有掌纹观察与标注",
    "face_record": "原观察部位、方向、既有标注",
}

def build_base(root):
    taxonomy_file = root / RESEARCH_TAXONOMY
    taxonomy = read(taxonomy_file)
    index = read(taxonomy_file.with_name("排盘程序索引.json"))
    cards = local_interfaces(root, index)
    sections = {}
    scout = root / "sources/competitions/channel_scout/术数类型核查.md"
    for line in scout.read_text(encoding="utf-8-sig").splitlines():
        if line.startswith("|"):
            sections[line.split("|")[1].strip()] = links(line)
    entries = []
    for row in taxonomy["rows"]:
        profile = row["input_profile"]
        preparation, interpretation, task = PROFILES[profile]
        identifiers = [prog["method"] for prog in row["programs"]]
        refs = []
        if row["specific_reference"]:
            ref = row["specific_reference"]
            refs.append({"title": ref["title"], "url": ref["url"], "scope": "本条专题来源"})
        for code in identifiers:
            refs.extend({**v, "scope": "该接口的指定版本或验证依据"} for v in cards[code]["source_links"])
        if row["id"] in TASK_SOURCES:
            title, url = TASK_SOURCES[row["id"]]
            refs.append({"title": title, "url": url, "scope": "题型或用途的来源"})
        if row["id"] in SPECIALIST_REFERENCES:
            title, url = SPECIALIST_REFERENCES[row["id"]]
            refs.insert(0, {"title": title, "url": url, "scope": "该传统、著录或传本的出处"})
        has_specific = bool(refs)
        section_refs = sections.get(row["source_section"], [])
        if not section_refs and row["region"] == "中国":
            section_refs = CLASSIFICATION
        refs.extend({**v, "scope": "此类目的背景，未逐项证明本支规则"} for v in section_refs)
        if row["entry_class"] in EXCLUDED_STANDALONE:
            task = row["scope_note"] if row["entry_class"] == "其他研究负责" else "此条目不单独设赛事准确率。" + task
        entries.append({
            "id": row["id"], "name": row["name"], "region": row["region"],
            "entry_class": row["entry_class"], "kind": row["level"], "parent_id": row["parent_id"],
            "input_profile": profile, "required_inputs": MINIMUM_INPUTS.get(row["id"], row["raw_materials"]),
            "input_reuse": row["reuse_condition"],
            "prepared_fields": "；".join(cards[i]["title"] + "：" + cards[i]["prepared_fields"] for i in identifiers) or preparation,
            "field_scope": "local_interface_output" if identifiers else "collection_specification",
            "interpretive_material": interpretation, "accuracy_task": task,
            "specific_scope": row["scope_note"], "search_terms": row["search_terms"], "local_interface_ids": identifiers,
            "bibliographic_evidence": "specific_source" if has_specific else ("classification_only" if refs else "search_lead"),
            "source_section": row["source_section"], "sources": deduplicate(refs, "url"),
        })
    return {
        "schema": "divination.method-support/1.0", "version": "1.8", "classification_sources": CLASSIFICATION,
        "classification_crosswalk": taxonomy["source_class_crosswalk"], "prior_taxonomy_sha256": sha(taxonomy_file),
        "source_scope": SCOPE, "interfaces": cards, "entries": entries,
    }

def regional_rows():
    other = importlib.import_module("method_support.other_traditions")
    rows = []

    def append(ident, name, region, parent, profile, terms, inputs, note, refs, fields=None):
        prepared, interpretation, task = PROFILES[profile]
        rows.append({
            "id": ident, "name": name, "region": region, "entry_class": "具体方法、观测法或历史类型",
            "kind": "地方方法", "parent_id": parent, "input_profile": profile, "required_inputs": inputs,
            "input_reuse": "须有本地传统、原次序和同一次事前观察的记录。", "prepared_fields": fields or prepared,
            "field_scope": "public_interface_output" if fields else "collection_specification",
            "interpretive_material": interpretation, "accuracy_task": task, "specific_scope": note,
            "search_terms": terms, "local_interface_ids": [], "bibliographic_evidence": "specific_source",
            "source_section": "新增馆藏、社群与田野材料",
            "sources": [{"title": title, "url": url, "scope": "本条专题来源"} for title, url in refs],
        })

    for code, spec in REGIONAL_ENTRIES.items():
        ident, name, region, parent, profile, terms, inputs, note = spec
        card = other.describe(code)
        refs = [("该方法的馆藏、当地资料或研究文献", url) for url in card["sources"]]
        append(ident, name, region, parent, profile, terms, inputs, note, refs, "、".join(card["fields"]))
    for ident, (name, region, profile, terms, inputs, note, refs) in ADDITIONAL_SOURCES.items():
        append(ident, name, region, None, profile, terms, inputs, note, refs)
    return rows

def term_role(row, term):
    if term == row["name"]:
        return "registered_name"
    if term in EXPLICIT_ALIASES.get(row["id"], []):
        return "documented_alias"
    if row["id"] == "cn.kaoke":
        return "step_or_rule"
    if row["id"] == "cn.northsouth":
        return "subschool"
    for role, names in NAME_ROLES.items():
        if term in names:
            return role
    return "search_term"

def compile_facts():
    sets = defaultdict(list)
    files = ["editions.json", "paired/index.json", "supplements.json", "jp_views/manifest.json"]
    index = read(RELEASE / files[0])
    humans = read(RELEASE / "results/human_reference.json")["collection"]
    historic_path = "results/international_human_reference.json"
    historic = read(RELEASE / historic_path)["by_edition"]
    for method, counts in index["by_method"].items():
        human = humans.get(method)
        sets[PUBLISHED_TO_ENTRY[method]].append({
            "layer": "original", "method": method, "manifest": files[0], "cases": counts["cases"],
            "scored_slots": counts["questions"], "human": human,
        })
    for method, spec in read(RELEASE / files[1])["methods"].items():
        sets[PUBLISHED_TO_ENTRY[method]].append({
            "layer": "paired", "method": method, "manifest": spec["manifest"],
            "cases": spec["cases"], "scored_slots": spec["scored_slots"], "human": None,
        })
    supplements = read(RELEASE / files[2])["editions"]
    for spec in supplements:
        location = Path(spec["root"]) / "manifest.json"
        evidence = NATIVE_EVENT_SUPPLEMENTS.get(spec["root"])
        grouped = defaultdict(list)
        for r in read(RELEASE / location)["cases"]:
            grouped[r["method"]].append(r)
        registered = evidence["method"] if evidence else []
        allowed = {registered} if isinstance(registered, str) else set(registered)
        if evidence and set(grouped) != allowed:
            raise ValueError(f"{location} 分卷方法与登记的盘面条件不符")
        for key, rows in grouped.items():
            group = {
                "layer": "supplement", "method": key, "manifest": location.as_posix(),
                "case_packets": len(rows), "scored_slots": sum(len(r["qids"]) for r in rows),
                "human_condition": spec["level"], "human": None,
            }
            if evidence:
                group["event_evidence"] = {k: v for k, v in evidence.items() if k != "method"}
                comparison = historic[spec["root"]]
                if comparison["manifest_sha256"] != spec["manifest_sha256"]:
                    raise ValueError(f"{location} 人答与原卷摘要不符")
                group["historical_responses"] = {
                    "source": historic_path, "formal_first_place_items": comparison["formal_first_place_items"],
                    "observations": [o for o in comparison["observations"] if o.get("method", key) == key],
                }
            sets[PUBLISHED_TO_ENTRY[key]].append(group)
    jp = read(RELEASE / files[3])
    for method, count in jp["method_views"].items():
        sets[PUBLISHED_TO_ENTRY[method]].append({
            "layer": "jp_views", "method": method, "manifest": files[3], "cases": count,
            "scored_slots": sum(len(row["qids"]) for row in jp["pairs"] if method in row["derived"]),
            "human_condition": "普通参赛者使用易占，其余三法由同卦重排", "human": None,
        })
    prashna = "prashna_pairs/manifest.json"
    registry = read(RELEASE / prashna)
    pairs = registry["pairs"]
    if not pairs or any(row["method"] != "jyotish_prashna" for row in pairs):
        raise ValueError("跨术数卜问清单没有可用的印度卜问分盘")
    sets["in.prasna"].append({
        "layer": "prashna_pairs", "method": "jyotish_prashna", "manifest": prashna,
        "cases": len(pairs), "scored_slots": sum(len(row["qids"]) for row in pairs), "human": None,
        "human_condition": "由原赛问事时地按印度卜问规则重排，无印度卜问读者同盘作答。",
    })
    forum_prashna = "horary_prashna_v17/manifest.json"
    forum_rows = read(RELEASE / forum_prashna)["pairs"]
    for tag, label in (("forum_prospective", "事前问事"), ("forum_retrospective", "知情发帖人向读者封题")):
        chosen = [row for row in forum_rows if row["layer"] == tag]
        if not chosen or any(row["method"] != "jyotish_prashna" for row in chosen):
            raise ValueError("论坛卜问的同案印度盘分层不全")
        sets["in.prasna"].append({
            "layer": "prashna_pairs", "method": "jyotish_prashna", "manifest": forum_prashna,
            "cases": len(chosen), "scored_slots": sum(len(row["qids"]) for row in chosen),
            "source_stratum": tag, "human": None, "human_condition": label + "。原读者使用西洋卜问。",
        })
    geomancy = "geomancy_pairs/manifest.json"
    profiles = read(RELEASE / geomancy)["profiles"]
    for code, tradition in (("western_15", "eu.geomancy"), ("islamic_16", "is.raml")):
        profile = profiles[code]
        sets[tradition].append({
            "layer": "geomancy_pairs", "method": code, "manifest": geomancy,
            "cases": len(profile["cases"]), "scored_slots": profile["score_items"], "human": None,
            "human_condition": "同一原始四母和事实。未核得原读者在该派生版本下的同期原答。",
        })
    return sets, {f: sha(RELEASE / f) for f in files + [prashna, forum_prashna, geomancy, "results/human_reference.json", historic_path]}

def build_public_registry():
    locator = RELEASE / "chart_plugins/public_registry.json"
    public = {}
    if locator.is_file() and (locator.parent / "vectors.json").is_file():
        checked = read(locator.with_name("validation.json"))
        accepted = {c["method"] for c in checked["checks"] if c["positive_passed"] and c["negative_rejected"]}
        for method in read(locator)["methods"]:
            if method["id"] not in accepted:
                raise ValueError("公开接口缺少正反输入核查 " + method["id"])
            public[method["id"]] = {
                "entry_point": "chart_plugins", "verification": method["verification"],
                "level": method["level"], "source": "chart_plugins/public_registry.json",
                "requirements": method["requirements"], "scope": method["scope"],
            }
    def register(code, module, level, check_file, requirements, scope):
        route = {"entry_point": module, "level": level, "verification": check_file,
                 "requirements": requirements, "scope": scope}
        if code not in public:
            public[code] = route
        elif module != public[code]["entry_point"]:
            public[code].setdefault("additional_routes", []).append(route)

    def register_module(name, checks, callback):
        if (RELEASE / checks).is_file():
            module = importlib.import_module("method_support." + name)
            for code in module.METHODS:
                level, inputs, scope = callback(module, code)
                register(code, "method_support." + name, level, checks, inputs, scope)

    def other_method(module, code):
        data = module.describe(code)
        mode = "recorded" if code in ("southern_african_bone_cast", "zande_iwa", "innu_scapulimancy",
                                      "andean_coca_qhaway", "maori_niu") else "partial"
        return mode, data["required_inputs"], data["fields"]

    def recorded_method(module, code):
        data = module.describe(code)
        mode = {"rule": "computed", "edition_lookup": "partial", "measurement": "partial"}.get(data["mode"], "recorded")
        return mode, data["inputs"], data["local_gloss"]

    def world_method(module, code):
        if code in module.ROLES:
            return "computed", ["time_role", "datetime", "latitude", "longitude", "house_system"], "七曜黄经、宫头、相位及行星运动状态。"
        if code == "geomantic_shield":
            return "computed", ["mothers 或 line_counts"], "四母起十五图盾盘，保留各图点数和名称。"
        if code == "lenormand_grand_tableau":
            return "partial", ["order", "bottom_row_start"], "36张原序、各牌行列、相邻牌。"
        if code in ("runes", "runes_old_english"):
            return "recorded", ["draws"], "原投符序、朝向、符名、核定本诗对照；未注明的朝向独立标记。"
        raise ValueError("世界方法尚待核实目录对应关系 " + code)

    def indic_method(module, code):
        card = module.describe(code)
        return card["level"], card["inputs"], card["fields"]

    register_module("other_traditions", "tests/test_other_traditions.py", other_method)
    register_module("recorded_practices", "tests/test_recorded_practices.py", recorded_method)
    register_module("world_charts", "tests/test_world_charts.py", world_method)
    register_module("indic_charts", "tests/test_indic_charts.py", indic_method)
    special = RELEASE / "chinese_special_v13"
    special_receipt = special / "validation.json"
    if special_receipt.is_file() and read(special_receipt)["ok"]:
        for code, card in read(special / "manifest.json")["methods"].items():
            description = text_value(card["fields"]) + "。" + card["scope"]
            register(code, "chinese_special_v13", card["level"], "chinese_special_v13/validation.json",
                     card["inputs"], description)
    birth = RELEASE / "birth_support/validation.json"
    if birth.is_file() and read(birth)["ok"]:
        for code, card in read(birth.with_name("methods.json")).items():
            register(code, "birth_support", card["status"], "birth_support/validation.json", card["input_fields"], card["scope"])
    reference = RELEASE / "reference_cards/validation.json"
    if reference.is_file() and read(reference)["status"] == "passed":
        for code, coverage in (("tarot_rws", "韦特–史密斯78张牌"),
                               ("petit_lenormand", "36个图符、线性邻牌关系"),
                               ("moon_oracle", "满月神谕卡原例5个牌题的本义，缺少整副牌的原手册")):
            register(code, "reference_cards", "reference", "reference_cards/validation.json",
                     ["method", "原牌名", "原记朝向及牌位"], coverage)
    for code, card in read(EXTENSIONS).items():
        if code in public or card["level"] not in {"computed", "partial", "recorded", "reference"}:
            raise ValueError("扩展程序编号或能力标注有误 " + code)
        for field in ("implementation", "verification", "guide"):
            path = (RELEASE / card[field]).resolve()
            if not path.is_relative_to(RELEASE) or not path.is_file():
                raise ValueError("扩展程序所登记的文件缺失 " + code + " " + field)
        if not card["requirements"] or not card["source_links"]:
            raise ValueError("扩展程序缺少原始输入或可核出处 " + code)
        public[code] = {k: card[k] for k in ("entry_point", "level", "requirements", "scope",
                                              "implementation", "verification", "guide")}
        for field in ("builder_module", "builder_function"):
            if field in card:
                public[code][field] = card[field]
    return public

def refresh(base):
    base["version"] = "1.8"
    base["source_scope"] = SCOPE.copy()
    facts, stamps = compile_facts()
    public = build_public_registry()
    new = regional_rows()
    new_ids = {e["id"] for e in new}
    base["entries"] = [e for e in base["entries"] if e["id"] not in new_ids] + new
    name_index = []
    local = base["interfaces"]
    extra = {"ifa": "yo.ifa", "birth_pillars": "cn.cal", "tieban_original_record": "cn.tieban", "moon_oracle": "eu.oraclecards",
             "lenormand_grand_tableau": "eu.lenormand", "runes": "eu.runes", "runes_old_english": "eu.runes",
             "innu_scapulimancy": "innu.scapula", "andean_coca_qhaway": "ande.coca",
             "maori_niu": "maori.niu", "yap_palm_knots": "caroline.knots",
             **{code: data[0] for code, data in REGIONAL_ENTRIES.items()}}
    extensions = read(EXTENSIONS)
    extra.update({code: card["entry_id"] for code, card in extensions.items()})
    for entry in base["entries"]:
        added_sources = [
            {**source, "scope": "该程序所据版本"}
            for card in extensions.values() if card["entry_id"] == entry["id"]
            for source in card["source_links"]
        ]
        if entry["id"] in {"eu.runes", "eu.oraclecards"}:
            # Both have native contemporary contest records. Separate those records
            # from the historical background and from any other oracle decks.
            source = {"title": "СПАСАТЕЛИ 实物练习及赛事原记录", "url": "https://spasateli.ucoz.ru/",
                      "scope": "本卷所用现代参赛者的原投符或原抽牌，分卷详见附卷登记"}
            entry["sources"] = [source]
            entry["bibliographic_evidence"] = "specific_source"
        if entry["id"] == "eu.runes":
            entry["kind"] = "现代占法"
            entry["entry_class"] = "具体方法、观测法或历史类型"
            entry["sources"].append({"title": "丹麦国家博物馆的符文史料",
                                     "url": "https://en.natmus.dk/historical-knowledge/historical-themes/runes/",
                                     "scope": "历史文字背景。现代投符释义和史前占法的连续性未证。"})
        if added_sources:
            entry["sources"] = deduplicate(added_sources + entry["sources"], "url")
            entry["bibliographic_evidence"] = "specific_source"
        for term in dict.fromkeys([entry["name"], *entry["search_terms"]]):
            name_index.append({"name": term, "id": entry["id"], "role": term_role(entry, term)})
        matches = set(entry["local_interface_ids"]) | {k for k, owner in extra.items() if owner == entry["id"]}
        entry["public_interface_ids"] = sorted(matches & public.keys())
        entry["public_preparation"] = [
            {"method": code, "entry_point": route["entry_point"], "level": route["level"], "required": route["requirements"],
             "scope": route["scope"]}
            for code in entry["public_interface_ids"]
            for route in [public[code], *public[code].get("additional_routes", [])]
        ]
        entry["scored_sets"] = facts.get(entry["id"], [])
        entry["case_view_routes"] = []
        for group in entry["scored_sets"]:
            route = {
                "method": group["method"], "layer": group["layer"],
                "entry_point": {"jp_views": "jp_views/query.py", "geomancy_pairs": "geomancy_pairs/run.py"}.get(group["layer"], "assist.py"),
                "ability": "仅查公开单案的预排盘及已提供资料",
            }
            if "event_evidence" in group:
                route["manifest"] = group["manifest"]
                route["reading_program"] = group["event_evidence"]["reading_program"]
            entry["case_view_routes"].append(route)
        entry["support_level"] = (
            "public_interface" if entry["public_interface_ids"] else
            "published_cases" if entry["scored_sets"] else
            "local_version" if entry["local_interface_ids"] else
            "external_project" if entry["entry_class"] == "其他研究负责" else "registration_only"
        )
    base["name_index"] = name_index
    base["published_interfaces"] = public
    base["edition_index_sha256"] = stamps
    base["coverage"] = {
        "taxonomy_entries": len(base["entries"]), "name_records": len(name_index),
        "local_interface_ids": len(local), "public_interface_ids": len(public),
        "by_entry_class": dict(Counter(e["entry_class"] for e in base["entries"])),
        "by_bibliographic_evidence": dict(Counter(e["bibliographic_evidence"] for e in base["entries"])),
        "by_support_level": dict(Counter(e["support_level"] for e in base["entries"])),
        "entries_with_any_scored_set": sum(bool(e["scored_sets"]) for e in base["entries"]),
        "entries_by_scored_layer": {
            layer: sum(any(s["layer"] == layer for s in e["scored_sets"]) for e in base["entries"])
            for layer in SCOPE
        },
        "entries_with_public_interface": sum(bool(e["public_interface_ids"]) for e in base["entries"]),
        "concrete_entries_with_public_interface": sum(
            bool(e["public_interface_ids"]) and e["entry_class"] == "具体方法、观测法或历史类型" for e in base["entries"]
        ),
        "entries_with_original_champion_reference": sum(
            any(s["layer"] == "original" and s["human"] for s in e["scored_sets"]) for e in base["entries"]
        ),
        "layer_counts": {layer: {
            "method_conditions": sum(s["layer"] == layer for rows in facts.values() for s in rows),
            "scored_slots_across_methods": sum(s["scored_slots"] for rows in facts.values() for s in rows if s["layer"] == layer),
        } for layer in SCOPE},
    }
    return base

def validate(catalog):
    rows = catalog["entries"]
    by_id = {r["id"]: r for r in rows}
    assert len(by_id) == len(rows)
    for row in rows:
        assert row["input_profile"] in PROFILES and row["required_inputs"]
        assert all(isinstance(row[k], str) and row[k] for k in ("prepared_fields", "interpretive_material", "accuracy_task"))
        assert row["parent_id"] is None or row["parent_id"] in by_id
        assert set(row["local_interface_ids"]) <= catalog["interfaces"].keys()
        assert set(row["public_interface_ids"]) <= catalog["published_interfaces"].keys()
        assert all(str(x["url"]).startswith(("https://", "http://")) for x in row["sources"])
        assert all(s.get("human") is None for s in row["scored_sets"] if s["layer"] != "original")
    assert set(by_id) == {n["id"] for n in catalog["name_index"]}
    assert len({(n["name"], n["id"]) for n in catalog["name_index"]}) == len(catalog["name_index"])
    assert {k for e in rows for k in e["local_interface_ids"]} == catalog["interfaces"].keys()
    assert {k for e in rows for k in e["public_interface_ids"]} == catalog["published_interfaces"].keys()
    ranking_count = sum(e["human"]["champion_covered"] for row in rows for e in row["scored_sets"]
                        if e["layer"] == "original" and e["human"])
    assert ranking_count <= catalog["coverage"]["layer_counts"]["original"]["scored_slots_across_methods"]

def make_directory(catalog):
    coverage = catalog["coverage"]
    levels = {"computed": "所列规则可计算", "partial": "部分字段或指定查表", "recorded": "整理事前观测",
              "reference": "所载资料查阅"}
    by_source = defaultdict(Counter)
    for info in catalog["published_interfaces"].values():
        for route in [info, *info.get("additional_routes", [])]:
            by_source[route["entry_point"]][route["level"]] += 1
    lines = [
        "# 术数适配覆盖与分门目录", "",
        f"本版有 **{coverage['public_interface_ids']} 个分别命名的公开接口**，对应 "
        f"**{coverage['entries_with_public_interface']} 条目录记录**。其中 "
        f"{coverage['concrete_entries_with_public_interface']} 条属于“具体方法、观测法或历史类型”，"
        "其余属于体系、分支、共用规则等。每个接口的计算范围以该版本为准。",
        "",
        f"目录共有 {coverage['taxonomy_entries']} 条、{coverage['name_records']} 条名称关联。"
        f"只登记且没有本版接口、研究版接口或实筛题卷的有 {coverage['by_support_level'].get('registration_only', 0)} 条。"
        f"另有 {coverage['by_support_level'].get('local_version', 0)} 条只有研究环境的程序，"
        f"{coverage['by_support_level'].get('external_project', 0)} 条归其他研究。书名、流派、步骤、用途均可检索，不能相加为全球术数门数。",
        "",
        "### 各类条目的实际覆盖", "",
        "| 条目类型 | 目录数 | 有本类公开程序 | 有断事题（含同案迁移） |",
        "|---|---:|---:|---:|",
    ]
    for entry_class, total in coverage["by_entry_class"].items():
        entries = [row for row in catalog["entries"] if row["entry_class"] == entry_class]
        supported = sum(bool(row["public_interface_ids"]) for row in entries)
        scorable = sum(bool(row["scored_sets"]) for row in entries)
        lines.append(f"| {entry_class} | {total} | {supported} | {scorable} |")
    lines += ["", "一个门类有公开程序，只表示该版本能提供表中标明的计算、查表或观测整理。"
              "断事题还需要赛前原盘和事后可核的事实答案。", "",
        "### 按资料与程序划分", "",
        "| 程序入口 | 所列规则可计算 | 部分字段或查表 | 整理实有观测 | 资料查阅 |",
        "|---|---:|---:|---:|---:|",
    ]
    for route, counts in sorted(by_source.items()):
        lines.append(f"| `{route}` | {counts['computed']} | {counts['partial']} | {counts['recorded']} | {counts['reference']} |")
    lines += ["", "同一稳定 ID 有多个可运行实现时，上表为每个入口各列一次，首页接口数只计一次。"
              "不同 ID 若只是同一术法的不同版本或不同资料入口，仍合在同一目录条目下。"
              "同一条目的原生程序与单案只读查盘也分别标记。",
              "", "### 可计算断事准确率的题卷", "",
              "| 题卷层次 | 有题目录条目 | 分卷方法条件 | 各条件的计分项合计 |",
              "|---|---:|---:|---:|"]
    names = {"original": "原赛事冠军层", "paired": "原案跨术法重排", "supplement": "分级赛事附卷",
             "jp_views": "日本射覆同案四盘", "prashna_pairs": "西洋与印度卜问同案", "geomancy_pairs": "西非原四母的两种派生地占盘"}
    for layer, display in names.items():
        c = coverage["layer_counts"][layer]
        lines.append(f"| {display} | {coverage['entries_by_scored_layer'][layer]} | {c['method_conditions']} | {c['scored_slots_across_methods']} |")
    lines += ["", "同案换盘及普通参与者记录各有自己的比较条件。不同层的计分项不可相加作独立事实总数。"
              "资料等级、来源和各项输入见[数据字典](CATALOG.md)与[机读目录](catalog.json)。"]
    sections = defaultdict(list)
    for row in catalog["entries"]:
        sections[row["source_section"]].append(row)
    for name, rows in sections.items():
        lines += ["", "## " + name, "",
                  "| 条目 | 性质 | 本版可用接口及能力 | 事实题来源 |", "|---|---|---|---|"]
        for row in rows:
            methods = []
            for key in row["public_interface_ids"]:
                route = catalog["published_interfaces"][key]
                abilities = dict.fromkeys(levels.get(r["level"], r["level"]) for r in [route, *route.get("additional_routes", [])])
                methods.append(f"`{key}`（{'、'.join(abilities)}）")
            status = "；".join(methods)
            if not status:
                if row["local_interface_ids"]:
                    status = "研究环境有实现"
                elif row["entry_class"] == "其他研究负责":
                    status = "其他研究"
                else:
                    status = "仅登记"
            observed = "、".join(dict.fromkeys(names[s["layer"]] for s in row["scored_sets"])) or "无发行题"
            if any("event_evidence" in s for s in row["scored_sets"]):
                observed = "、".join(
                    f"[{names[s['layer']]} {s.get('cases', s.get('case_packets'))} 案 "
                    f"{s['scored_slots']} 项](../{s['manifest']})" for s in row["scored_sets"])
            lines.append(f"| {row['name']} | {row['kind']} | {status} | {observed} |")
    return "\n".join(lines) + "\n"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--research-root", type=Path, help="可选，从持有的原分类和规则资料重新提取编目")
    parser.add_argument("--check", action="store_true", help="仅检查，保留发行文件")
    args = parser.parse_args()
    catalog = build_base(args.research_root) if args.research_root else read(CATALOG)
    catalog = refresh(catalog)
    validate(catalog)
    directory = make_directory(catalog)
    if args.check:
        if read(CATALOG) != catalog or DIRECTORY.read_text(encoding="utf-8") != directory:
            raise SystemExit("目录与已登记资料或发行清单不同，需重新生成")
    else:
        CATALOG.write_bytes(encode(catalog).encode("utf-8"))
        DIRECTORY.write_bytes(directory.encode("utf-8"))
    print(json.dumps(catalog["coverage"], ensure_ascii=False))

if __name__ == "__main__":
    main()
