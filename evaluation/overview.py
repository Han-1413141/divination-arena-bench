"""Build the public catalogue from the event registry and the knowledge protocols.

Run on the research side. The catalogue is never included in a model request.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path

try:
    from .layout import ROOT, public_path
except ImportError:
    from layout import ROOT, public_path
REGISTRY = ROOT / "docs/modern100/registry"
TRACKS = ("all", "field", "knowledge")
START = "<!-- inventory -->"
END = "<!-- /inventory -->"
NAMES = {
    "abandoned_oracle": "The Abandoned Oracle",
    "altai_witch_oracle": "阿尔泰女巫神谕牌",
    "astrology_dice": "占星骰子",
    "baraja_espanola": "西班牙纸牌",
    "corti_damore": "Corti d’Amore",
    "daliuren": "大六壬",
    "facile_sibilla_regionale": "Facile Sibilla 地方版",
    "french_cartomancy": "法式普通纸牌",
    "is.raml": "地占（按地区分卷）",
    "jinkoujue": "金口诀",
    "jyotish_prashna": "印度卜问占星",
    "kipper": "基珀牌",
    "kp_prashna": "印度 KP 报数问事",
    "liuyao": "纳甲六爻",
    "lot_oracle": "签占",
    "luzu_taiji_shengsheng": "吕祖太极生生",
    "meihua": "梅花易数",
    "napoletane": "那不勒斯牌",
    "oracle_cards": "其他神谕牌",
    "petit_lenormand": "小雷诺曼",
    "piacentine": "皮亚琴察牌",
    "qimen": "奇门遁甲",
    "runes": "卢恩符文",
    "slavic_rezy": "斯拉夫刻符",
    "symbolon": "Symbolon",
    "taiyi_hourly": "太乙时计",
    "tarot": "塔罗",
    "tsyganskiy_orakul_unspecified_edition": "吉普赛神谕牌（版次未定）",
    "vera_sibilla": "Vera Sibilla",
    "western_horary": "西洋卜问占星",
    "wordtell": "测字",
    "xiaoliuren_extended_six_palaces": "小六壬扩展六宫",
    "xiaoliuren_jiang": "江氏小六壬",
    "xiaoliuren_number_cast": "小六壬报数",
    "ximo_star_marker_shefu": "皙墨星标射覆",
    "yizhan": "易占",
    "zhuge_shenshu": "诸葛神数",
    "jiaoshi_yilin": "焦氏易林",
    "zhancha": "占察木轮",
    "lingqi": "灵棋经",
    "taiyi": "太乙数",
    "yijing": "周易",
    "western_geomancy": "西方地占",
}
# Each link names a specific selection. The registry also contains unused reserve events.
HUNDRED = {
    "kp_prashna": "field_round44/",
    "liuyao": "study_resources/tianji_strict_100/",
    "daliuren": "study_resources/daliuren_100/",
    "jinkoujue": "study_resources/native_jinkou_100/",
    "meihua": "study_resources/native_meihua_100/",
    "qimen": "study_resources/clock_matched_v2/",
    "yizhan": "study_resources/native_yi_100/",
    "wordtell": "study_resources/native_wordtell_100/",
    "lot_oracle": "study_resources/native_lots_100/",
    "tarot": "study_resources/native_tarot_100/",
    "western_horary": "study_resources/native_western_100/",
    "petit_lenormand": "study_resources/native_lenormand/",
    "vera_sibilla": "study_resources/native_sibilla_100/",
    "french_cartomancy": "field_round30/",
    "baraja_espanola": "field_round38/",
}


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def events():
    with (REGISTRY / "events.jsonl").open(encoding="utf-8-sig") as lines:
        for line in lines:
            yield json.loads(line)


def require(ok: bool, label: str):
    if not ok:
        raise ValueError(label)


def check_modern() -> dict:
    counts = read(REGISTRY / "counts.json")
    ids = set()
    methods, versions = Counter(), Counter()
    shared = 0
    for row in events():
        event_id = row["event_id"]
        tags = row["native_methods"]
        require(event_id and event_id not in ids, f"重复或缺失事件号 {event_id}")
        require(tags and len(tags) == len(set(tags)), f"原始方法标签异常 {event_id}")
        ids.add(event_id)
        methods.update(tags)
        versions[row["release"]] += 1
        shared += int(len(tags) > 1)
    require(len(ids) == counts["modern_events"], "独立事件总量")
    require(dict(methods) == counts["events_by_native_method"], "各原始术数数量")
    require(dict(versions) == counts["events_by_release"], "逐批新增数量")
    require(shared == counts["events_documented_in_multiple_native_methods"], "多原盘事件")
    require(set(methods) <= NAMES.keys(), str(set(methods) - NAMES.keys()))
    for key, path in HUNDRED.items():
        require(methods[key] >= 100 and (ROOT / public_path(path) / "README.md").is_file(), key)
    return counts


def knowledge_protocols():
    return sorted((ROOT / "knowledge").glob("edition[0-9]*/protocol.json"),
                  key=lambda p: int(p.parent.name[7:]))


def check_knowledge() -> list[dict]:
    editions = []
    used_ids = set()
    for path in knowledge_protocols():
        protocol = read(path)
        cases = read(path.with_name("cases.json"))
        sources = read(path.with_name("sources.json"))
        ids = {case["case_id"] for case in cases}
        methods = Counter(case["method"] for case in cases)
        groups = {src["source_group"] for src in sources.values()}
        label = protocol["version"]
        require(protocol["track"] == "knowledge" and ids == set(sources), label)
        require(len(ids) == len(cases) and not used_ids.intersection(ids), label)
        require(dict(methods) == protocol["methods"] and set(methods) <= NAMES.keys(), label)
        require(len(groups) == protocol["source_groups"], label + " 规则组")
        used_ids.update(ids)
        editions.append({"methods": methods, "groups": len(groups), "total": len(ids),
                         "path": path.parent.relative_to(ROOT).as_posix(), "version": label})
    return editions


def batch_label(tag: str) -> tuple[str, str]:
    if tag.startswith("field-v0."):
        n=int(tag.split(".")[1])
        return f"{n:02}", f"questions/{n:02}/"
    return tag, "benchmarks/era_sets/"


def inventory(counts, editions):
    methods = counts["events_by_native_method"]
    threshold = sum(n>=100 for n in methods.values())
    total = sum(r["total"] for r in editions)
    subjects = len({m for r in editions for m in r["methods"]})
    latest = next(reversed(counts["events_by_release"]))
    return "\n".join([
        "| 现代实占案例 | 原始术数标签 | 达到百例 | 独立知识题 |",
        "| ---: | ---: | ---: | ---: |",
        f"| **{counts['modern_events']:,}** 宗 | **{len(methods)}** 个 | **{threshold}** 个 | "
        f"**{total}** 道，{subjects} 个科目 |",
        "", f"最近发布的[实占卷 {latest}]({batch_label(latest)[1]})和"
        f"[知识卷 {editions[-1]['version']}]({editions[-1]['path']}/)分别计分。"
    ])


def source_index(counts, editions):
    versions = counts["events_by_release"]
    methods = counts["events_by_native_method"]
    shared = counts["events_documented_in_multiple_native_methods"]
    groups = {tag: Counter() for tag in versions}
    by_method = {m: [] for m in methods}
    record_files = set()
    for record in events():
        groups[record["release"]].update(record["native_methods"])
        record_files.add(public_path(record["record_file"]))
    for field in record_files:
        require((ROOT/field).is_file(), field)
    for tag in reversed(versions):
        for name in groups[tag]:
            label, path = batch_label(tag)
            by_method[name].append(f"[{label}]({relative('questions',path)})")
    lines = [
        "# 占卜题库", "",
        f"现代实占共有 **{counts['modern_events']:,} 宗**去重事件。{shared} 宗有多种独立记录的原盘，"
        f"按术数分列共 {sum(methods.values()):,} 条。复排、追问和换序均不增加事件数。",
        "", "表中数字链接直达相应批次。固定百题优先用于同卷比较，原始记录可从批次目录或事件号查找。", "",
        "[固定试卷](../benchmarks/) · [古籍与现代分卷](../benchmarks/era_sets/) · "
        "[知识题库](../knowledge/) · [原始资料](../sources/) · [准确率](../results/)", "",
        "## 按术数找题", "",
        "| 原始术数 | 案例 | 距百例 | 固定试卷 | 来源批次 | 检索名 |",
        "| --- | ---: | ---: | --- | --- | --- |"
    ]
    for key, n in sorted(methods.items(),key=lambda t:(-t[1],t[0])):
        panel = "—"
        if key in HUNDRED:
            panel = f"[百题]({relative('questions',public_path(HUNDRED[key]))}/)"
        links = " · ".join(by_method[key])
        lines.append(f"| {NAMES[key]} | {n} | {max(0,100-n)} | {panel} | {links} | `{key}` |")
    lines += [
        "", "## 从事件号追到题源", "",
        "在仓库根目录运行，输出中 `record_file` 可直接打开。`original_path` 是原始冻结文件里的相对路径。", "",
        "```sh", "python -X utf8 -B bench.py find 六爻 --limit 3",
        "python -X utf8 -B bench.py find CF-E01", "```", "",
        "[逐宗登记](../docs/modern100/registry/events.jsonl) · [全库计数](../docs/modern100/registry/counts.json)"
        " · [按卷查看题源与许可](../LICENSE.md) · [数据卡](../docs/DATA_CARD.md)", "",
        "## 按批次找题", "",
        "下表只计首次纳入的现代事件。一个百题卷可能沿用既有案例。由其他方法重排所得的题不计入原生来源。", "",
        "| 版本 | 新增事件 | 主要原盘 |", "| --- | ---: | --- |"
    ]
    for version,n in reversed(versions.items()):
        key, target = batch_label(version)
        detail = "、".join(f"{NAMES[k]} {v}" for k,v in groups[version].most_common(5))
        if len(groups[version])>5:
            detail += f" 等 {len(groups[version])} 类"
        lines.append(f"| [{version}]({relative('questions',target)}) | {n} | {detail or '沿用已收案例'} |")
    lines += ["", "[全部发布记录](../docs/RELEASE_HISTORY.md) · [早期赛事卷](contests/) · "
              "[社区案例](community/) · [国际档案](archives/) · [返回首页](../)", ""]
    return "\n".join(lines)


def relative(folder,target):
    import posixpath
    return posixpath.relpath(target,folder) + ("/" if target.endswith("/") else "")


def knowledge_index(editions):
    lines = [
        "# 占卜知识题库", "",
        f"现有 **{sum(v['total'] for v in editions):,} 道**独立知识题，"
        f"按各卷登记共 {sum(v['groups'] for v in editions)} 个卷内来源组。涵盖理解、辨析、推理和应用。"
        "主序与换序按同一道计，知识题只报本轨准确率。",
        "", "题面、书目、原文定位与出卷程序均按版本保存。跨卷复用典籍时还需按篇章检查重叠。"
        "逐题答案和解析独立保管，向实占模型提供的查表不包含这些试题。", "",
        "| 版本 | 科目与题数 | 题量 | 卷内来源组 |", "| --- | --- | ---: | ---: |"
    ]
    for row in reversed(editions):
        detail = "、".join(f"{NAMES[k]} {n}" for k,n in sorted(row["methods"].items()))
        lines.append(f"| [{row['version']}]({row['path'].split('/')[-1]}/) | {detail} | "
                     f"{row['total']} | {row['groups']} |")
    lines += ["", "## 查看一道题", "", "```sh",
              "python -X utf8 -B bench.py run knowledge/edition5/exam.py paper --case KTY023 --order main",
              "```", "", "[实占题库](../questions/) · [评测说明](../evaluation/) · [来源许可](../LICENSE.md)", ""]
    return "\n".join(lines)


def build(write=False):
    counts = check_modern()
    editions = check_knowledge()
    summary = inventory(counts,editions)
    readme = ROOT/"README.md"
    old = readme.read_text(encoding="utf-8")
    require(old.count(START)==old.count(END)==1 and old.index(START)<old.index(END),"README")
    header = old.split(START)[0] + START + "\n" + summary + "\n" + END + old.split(END)[1]
    targets = [(ROOT/"questions/README.md",source_index(counts,editions)),
               (ROOT/"knowledge/README.md",knowledge_index(editions)), (readme,header)]
    for path, content in targets:
        if write:
            path.write_text(content, encoding="utf-8", newline="\n")
        else:
            require(path.read_text(encoding="utf-8")==content, f"{path.relative_to(ROOT)} 统计未同步")
    return summary


def field_matches(term, matched):
    for row in events():
        if not matched.intersection(row["native_methods"]) and term not in {
            s.casefold() for s in [row["event_id"],*row["case_ids"]]
        }:
            continue
        fields = ("event_id","case_ids","release","native_methods","record_position","evidence_layer")
        view = {k:row.get(k) for k in fields}
        view["original_path"]=row["record_file"]
        view["record_file"]=public_path(row["record_file"])
        yield view


def knowledge_matches(term, matched):
    for path in knowledge_protocols():
        version = read(path)["version"]
        cases_path = path.with_name("cases.json")
        paper_path = cases_path.relative_to(ROOT).as_posix()
        sources = read(path.with_name("sources.json"))
        for case in read(cases_path):
            case_id = case["case_id"]
            method = case["method"]
            group = sources[case_id]["source_group"]
            if method not in matched and term not in (case_id.casefold(), group.casefold()):
                continue
            yield {"track": "knowledge", "edition": path.parent.name, "version": version,
                   "case_id": case_id, "source_group": group, "method": method,
                   "method_name": NAMES[method], "paper_path": paper_path}


def query(term, limit=None, track=None):
    term = term.strip().casefold()
    require(bool(term), "输入一个术数名、标签、事件号或知识题号")
    require(limit is None or limit > 0, "展示条数必须大于零")
    require(track is None or track in TRACKS, "未知的检索范围")
    matched = {k for k,name in NAMES.items() if term in (k.casefold(),name.casefold())}
    if not matched:
        matched = {k for k,name in NAMES.items() if term in name.casefold() or term in k.casefold()}
    count = 0
    for name, search in (("field", field_matches), ("knowledge", knowledge_matches)):
        if track not in (None, "all", name):
            continue
        for view in search(term, matched):
            print(json.dumps(view, ensure_ascii=False))
            count += 1
            if limit is not None and count >= limit:
                return
        if track is None and count:
            return
    require(count, "没有匹配记录。可用 list 查看术数名称。")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    select=parser.add_mutually_exclusive_group()
    select.add_argument("--method")
    select.add_argument("--event")
    select.add_argument("--write",action="store_true")
    parser.add_argument("--limit",type=int)
    parser.add_argument("--track",choices=TRACKS,help="选择检索范围，默认先查实占，未命中再查知识卷")
    args=parser.parse_args()
    if args.method or args.event:
        query(args.method or args.event,args.limit,args.track)
    else:
        print(build(args.write))


if __name__=="__main__":
    main()
