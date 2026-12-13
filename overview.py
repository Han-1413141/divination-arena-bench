"""Build the public catalogue from the event registry and the knowledge protocols.

Run on the research side. The catalogue is never included in a model request.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REGISTRY = ROOT / "docs/modern100/registry"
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
        require(methods[key] >= 100 and (ROOT / path / "README.md").is_file(), key)
    return counts


def check_knowledge() -> list[dict]:
    editions = []
    used_ids = set()
    for path in sorted((ROOT / "knowledge").glob("edition[0-9]*/protocol.json"),
                       key=lambda p: int(p.parent.name[7:])):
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


def inventory(counts: dict, editions: list[dict]) -> str:
    methods = counts["events_by_native_method"]
    threshold = sum(value >= 100 for value in methods.values())
    questions = sum(row["total"] for row in editions)
    subjects = len({m for edition in editions for m in edition["methods"]})
    return (
        f"现代实占按已核到的同案合并，共 **{counts['modern_events']:,} 宗事件**，"
        f"{len(methods)} 个原始术数标签中有 **{threshold} 个达到百宗**。"
        f"另有 **{questions} 道知识题**，分属 {subjects} 个知识科目。两类成绩分开报告。\n\n"
        f"最新两卷为[现代实占 {next(reversed(counts['events_by_release']))}]"
        f"(field_round{next(reversed(counts['events_by_release'])).split('.')[1]}/)"
        f" 与[知识卷 {editions[-1]['version']}]({editions[-1]['path']}/)。"
    )


def table(counts: dict, editions: list[dict], summary: str) -> str:
    methods = counts["events_by_native_method"]
    shared = counts["events_documented_in_multiple_native_methods"]
    lines = [
        "# 按术数找原盘、题卷和人类成绩", "", summary, "",
        "## 现代实占", "",
        f"同一事件在原始记录中用过多种术数的有 {shared} 宗。各行合计 {sum(methods.values()):,} 个术数与事件的组合。"
        "换序、换算法和同一问题的其他回答均不增加事件数。按已知的同人、同场或同一活动分组后，可独立抽样的组数还会减少。", "",
        "原盘数按题源标注，包括事前留档、题主事后回报和作者回顾等不同证据。"
        "原始术数标签保留牌系和起法的区别。下表的百题链接指已专门整理的卷，空栏可按标签查分批原卷。"
        "原题版本、可比条件、具体盲测题量和授权见各卷说明。", "",
        "| 原始术数 | 检索标签 | 事件数 | 距百宗 | 固定百题 |",
        "|---|---|---:|---:|---|",
    ]
    for method, count in sorted(methods.items(), key=lambda row: (-row[1], row[0])):
        link = f"[百题卷]({HUNDRED[method]})" if method in HUNDRED else "—"
        lines.append(f"| {NAMES[method]} | `{method}` | {count} | {max(0, 100-count)} | {link} |")
    lines.extend([
        "", "[逐宗公开登记](docs/modern100/registry/events.jsonl) · [各批净增](docs/modern100/registry/counts.json) · "
        "[年代与原始资料](era_sets/) · [出卷和同案复排](study_resources/) · [完整版本记录](RELEASE_HISTORY.md)", "",
        "在仓库根目录运行下列命令。查询只输出事件号、原案号、版本、证据层及公开记录位置。"
        "旧卷缺少证据层或行号时保留空值，可按案号查分卷。查询和查看题源限研究侧使用。", "",
        "```sh", "python -X utf8 -B overview.py --method kp_prashna --limit 3",
        "python -X utf8 -B overview.py --event CF-E01", "python -X utf8 -B overview.py", "```", "",
        "## 可以怎样比较准确率", "",
        "1. [天机六爻固定百题](study_resources/tianji_strict_100/)的历届冠军同题命中 71/100。"
        "[同一范围内的完整可比池](docs/modern100/HUMAN_REFERENCE.md)为 73/102。四法同案试验只给六爻条件标注原赛冠军率。",
        "2. [大六壬射覆](field_round39/)保留首答者与题主揭晓，[法式纸牌](field_round30/)保留可判定的问事回复，"
        "[卢恩工作坊](field_round34/)按场次优胜者作答条件分层。这三类人答分开统计。",
        "3. [早期混合百题](raw_data/field_sources/legacy_pilot/)中有 94 道现代问事。"
        "gpt-6.2-astra/max 命中 52/94（55.32%），其中纳甲 33/62、易占 8/16、梅花 11/16。"
        "另 6 道诊断题不进分母。此卷与上述冠军百题的选题和作答条件不同。", "",
        "同案试验按同一个事实比较原盘、程序重排或删去盘面的条件，逐法给出正确数与分母。"
        "同一人、原盘或原帖群组应整体留出。正式盲测只向受试模型提供当次题面及该卷允许的查盘资料。", "",
        "## 独立知识卷", "",
        "知识题按指定版本的来源分组。每题的主序与换序只计一道。表内组数按各卷协议计算，"
        "跨卷复用典籍时还应按书目检查泄漏。", "",
        "| 版本 | 科目与题数 | 题数 | 卷内来源组 |",
        "|---|---|---:|---:|",
    ])
    for edition in editions:
        detail = "、".join(f"{NAMES[m]} {n}" for m, n in sorted(edition["methods"].items()))
        lines.append(f"| [{edition['version']}]({edition['path']}/) | {detail} | "
                     f"{edition['total']} | {edition['groups']} |")
    lines.extend([
        "", "[题源与授权](LICENSE.md) · [相关论文和基准](docs/RELATED_WORK.md) · [数据卡](DATA_CARD.md)", "",
        "本页由 `overview.py --write` 从现代登记表和各卷公开题库生成。", ""
    ])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    select = parser.add_mutually_exclusive_group()
    select.add_argument("--method")
    select.add_argument("--event")
    select.add_argument("--write", action="store_true")
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    if args.limit is not None and (args.limit <= 0 or not (args.event or args.method)):
        parser.error("--limit requires a lookup and a positive count")
    if args.method or args.event:
        emitted = 0
        fields = ("event_id", "case_ids", "release", "native_methods", "record_file",
                  "record_position", "evidence_layer")
        for row in events():
            if args.method and args.method not in row["native_methods"]:
                continue
            if args.event and args.event != row["event_id"]:
                continue
            print(json.dumps({name: row.get(name) for name in fields}, ensure_ascii=False))
            emitted += 1
            if emitted == args.limit:
                break
        if not emitted:
            parser.error("没有匹配的原始术数标签或事件号")
        return

    counts = check_modern()
    editions = check_knowledge()
    summary = inventory(counts, editions)
    readme = ROOT / "README.md"
    old = readme.read_text(encoding="utf-8")
    require(old.count(START) == old.count(END) == 1 and old.index(START) < old.index(END), "README")
    header = old.split(START)[0] + START + "\n" + summary + "\n" + END + old.split(END)[1]
    for path, content in ((ROOT / "OVERVIEW.md", table(counts, editions, summary)), (readme, header)):
        if args.write:
            path.write_text(content, encoding="utf-8", newline="\n")
        else:
            require(path.read_text(encoding="utf-8") == content, f"{path.name} 统计未同步")
    print(summary)


if __name__ == "__main__":
    main()
