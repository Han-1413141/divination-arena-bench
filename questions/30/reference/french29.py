"""独立整理的索引。每格依次为常用义和一个扩展方向，出处见 SOURCES。"""

RANKS = ("A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K")
SUITS = {"c": "红心", "q": "方块", "f": "梅花", "p": "黑桃"}

KAPHERUS = {
    "c": [
        ("家庭", "住所或恋情开端"),
        ("情意往来", "孩子或喜讯"),
        ("爱慕", "艺术创作"),
        ("伴侣关系稳定", "婚姻或重聚"),
        ("亲昵", "温柔的肢体表达"),
        ("友情或爱情", "信任与支持"),
        ("逐渐好转", "第二次机会"),
        ("彼此有情", "两人合作"),
        ("心愿", "实现目标"),
        ("情感满足", "承诺或婚庆"),
        ("亲近的年轻人", "文艺工作者"),
        ("照顾家人的女性", "母亲或姐妹"),
        ("保护家人的男性", "父亲或伴侣"),
    ],
    "q": [
        ("书面消息", "邀请或新阶段"),
        ("款项往来", "账单或财务消息"),
        ("小额款项", "阶段性收获"),
        ("财务稳定", "证照或存放财物之处"),
        ("吸引力", "行为与后果的联系"),
        ("寡言或害羞", "技术设备与信息系统"),
        ("努力获酬", "收入或前景改善"),
        ("谨慎筹划", "收支约束"),
        ("额外收入", "想象与思考"),
        ("物质充裕", "大额资金"),
        ("思维敏捷的年轻人", "学生或书面消息"),
        ("精明的职业女性", "经济独立"),
        ("有活力的专业男性", "经营者或富裕人士"),
    ],
    "f": [
        ("事业起步", "待签文件或明确目标"),
        ("邀请", "礼物或利益交换"),
        ("机会扩大", "实际进展"),
        ("稳定的基础", "可靠的人脉"),
        ("行动与改变", "手工或沟通"),
        ("事务推进", "承担责任、解决问题"),
        ("投入精力", "工作过重或修理物件"),
        ("日常事务", "时间分配或工作"),
        ("有利机会", "旅行或职业变动"),
        ("事业成就", "水域或水路"),
        ("勤快的年轻人", "体育活动"),
        ("可靠的女性同事", "朋友或顾问"),
        ("善交际的男性", "企业经营者"),
    ],
    "p": [
        ("阶段结束与重启", "重大转变"),
        ("意见冲突", "分开或移除"),
        ("误会或欺瞒", "问题扩大"),
        ("休息与恢复", "行动受限"),
        ("愤怒或损失", "切断联系"),
        ("一个阶段结束", "关系走到尽头"),
        ("意外挫折", "计划受阻"),
        ("失衡或受限", "检查或考试"),
        ("悲伤或逆境", "身心痛苦"),
        ("严重挫败", "夜晚或寒冷"),
        ("机敏的年轻人", "年轻的领头人"),
        ("精明而有主见的女性", "年长或独居"),
        ("掌权男性", "领导或法律人士"),
    ],
}

HEDGE = {
    "c": [
        ("家庭", "新交情或迁居"),
        ("情感交流", "伴侣或艺术活动"),
        ("感情渐深", "孩子或三角关系"),
        ("情绪稳定", "公正或住所"),
        ("愉快相处", "朋友或娱乐"),
        ("愉快旅程", "与亲友同行"),
        ("情绪困扰", "心绪不宁"),
        ("情感方面的想法", "聚会或庆祝"),
        ("愿望实现", "心意转变"),
        ("家庭安稳", "配偶或婚姻"),
        ("感性的年轻人", "宠物或艺术气质"),
        ("重感情的女性", "母亲或直觉"),
        ("重感情的男性", "父亲或寻求安稳"),
    ],
    "q": [
        ("金钱", "信件或新财务事项"),
        ("钱款转手", "礼物、邀请或电话"),
        ("收益小幅增长", "小笔加薪"),
        ("财务稳定", "账户或证照"),
        ("物质生活", "衣食或购物"),
        ("距离", "车辆或达成财务目标的步骤"),
        ("经济困难", "收益下降或资源不够"),
        ("考虑钱财", "预算或计算机"),
        ("财务状况变化", "生活条件改善"),
        ("财务独立", "大笔钱或成交"),
        ("机灵的年轻人", "学生或家境优越"),
        ("富裕女性", "聪明或肤色浅"),
        ("富裕男性", "聪明或肤色浅"),
    ],
    "f": [
        ("新任务", "目标或机会"),
        ("协助", "商业伙伴或重复"),
        ("逐步进展", "工作增加或临时差事"),
        ("工作稳定", "重复劳动或土地"),
        ("身体活动", "手艺或辛勤工作"),
        ("工作行程", "学习或教学"),
        ("实际困难", "偶然因素"),
        ("考虑工作", "业务交谈或面试"),
        ("工作变化", "目标调整或复工"),
        ("事务繁多", "项目告一段落"),
        ("务实的年轻人", "社团或运动"),
        ("务实的女性", "女上司或职业女性"),
        ("务实的男性", "男上司或生意人"),
    ],
    "p": [
        ("重大决定", "结束或变动"),
        ("争执", "分离或不合"),
        ("烦恼累积", "第三方干扰或遗失"),
        ("局面不稳", "困境持续"),
        ("身体不适", "医生或负担过重"),
        ("离开", "放弃或清理旧事"),
        ("麻烦加重", "隐情或调查"),
        ("消极想法", "压抑气氛或流言"),
        ("情况恶化", "失望或愿望落空"),
        ("重大困扰", "悲伤或失败"),
        ("态度不友善的年轻人", "孤独或情绪低落"),
        ("独身或敌对的女性", "离异或丧偶"),
        ("独身或敌对的男性", "离异或丧偶"),
    ],
}

CORTEZ = {
    "6q": ("高塔，远见与保护", "财务安全，也有隔绝之意"),
    "8f": ("天平，心智平衡", "澄清偏见或共同思考"),
    "4q": ("南风，计划外的扰动", "误会或玩笑"),
    "Qc": ("Déja，感情成熟的女性", "同理心或内敛"),
}

# 仅用与帖主原断分开、以牌名为标题的词典段落。网页位置另列于 SOURCE.md。
KISMET = {
    "4f": ("休养", "恢复与更新"),
    "10p": ("挫败或终止", "跌到低谷或失去职位"),
    "3q": ("小幅增值", "逐步积累"),
    "9p": ("内疚或悲伤", "羞愧或感到有义务"),
    "3p": ("外来干扰", "介入或背叛"),
    "8q": ("职业变化", "身份转变"),
    "9f": ("历时较久的事情告一段落", "项目完结或退休"),
    "8f": ("移动、出行", "工作或关系的进展"),
    "2q": ("分成两份", "在两件事情间分配时间"),
}

SOURCES = {
    "K.c": "Kapherus 红心",
    "K.f": "Kapherus 梅花",
    "K.q": "Kapherus 方块",
    "K.p": "Kapherus 黑桃",
    "K.row": "Kapherus 横排",
    "K.pair": "Kapherus 牌对",
    "K.five": "Kapherus 五张横排",
    "H": "Hedge 公开整理本",
    "R.figures": "Richards 人物牌的论坛讨论",
    "M.1": "Kismet 同批帖子独列词条（一）",
    "M.2": "Kismet 同批帖子独列词条（二）",
    **{"C." + code: "Cortez 单牌条目" for code in CORTEZ},
}


def _make_table(by_suit):
    return {
        rank + suit: pair
        for suit, entries in by_suit.items()
        for rank, pair in zip(RANKS, entries, strict=True)
    }


TABLES = {"Hedge": _make_table(HEDGE), "Kapherus": _make_table(KAPHERUS), "Cortez": CORTEZ, "Kismet": KISMET}


DIRECTIONS = {"R": "reversed", "D": "upright", "": "unknown"}
DIRECTION_ZH = {"reversed": "逆位", "upright": "正位", "unknown": "未标"}
GAPS = {
    "Kismet": "现有公开词条未覆盖此牌。",
    "unspecified": "未注明流派。",
    "个人牌义": "未提供可核对的个人牌表。",
    "五行牌阵": "仅有牌位，未确定所用牌表。",
    "Hedge 相近的个人牌义": "原记录只称近似 Hedge，保留个人牌义缺口。",
    "Tyson": "保留原记录的塔形位置，未另行确认 Tyson 牌义。",
}


def _identity(raw):
    code = raw["name_as_reported"]
    suffix = code[-1:] if code.endswith(("D", "R")) else ""
    base = code[:-1] if suffix else code
    rank, suit = base[:-1], base[-1:]
    if rank not in RANKS or suit not in SUITS:
        raise ValueError(f"无法识别意大利文牌号 {code!r}")
    expected = SUITS[suit] + rank
    if raw.get("card_zh", expected) != expected:
        raise ValueError(f"{code} 与所给中文牌名不一致")
    orientation = raw.get("orientation_reported", DIRECTIONS[suffix])
    if orientation not in DIRECTION_ZH or (suffix and orientation != DIRECTIONS[suffix]):
        raise ValueError(f"{code} 与所给正逆位不一致")
    return {
        "order": raw["order"],
        "role": raw["role"],
        "name_as_reported": code,
        "card_zh": expected,
        "suit_zh": SUITS[suit],
        "rank": rank,
        "color_zh": "红" if suit in "cq" else "黑",
        "orientation_reported": orientation,
        "orientation_zh": DIRECTION_ZH[orientation],
        "facing_zh": raw.get("facing_zh"),
    }, base


def _lookup(system, code, orientation, include_case_sources):
    pair = TABLES.get(system, {}).get(code)
    from_case = system == "Kismet"
    excluded = from_case and not include_case_sources
    if excluded or not pair or orientation == "reversed":
        # 无可靠逆位资料时不把常规释义替作逆位释义。
        return {
            "system": system,
            "common_zh": None,
            "extended_zh": None,
            "source": None,
            "gap_zh": ("未核到对应逆位义。" if orientation == "reversed"
                       else "仅查独立资料，未核到该流派的外部牌表。" if excluded
                       else GAPS.get(system, "未核到该体系的本牌释义。")),
        }
    source = {
        "Kapherus": "K." + code[-1],
        "Hedge": "H",
        "Cortez": "C." + code,
        "Kismet": "M.1" if code in ("9f", "8f", "2q") else "M.2",
    }[system]
    return {"system": system, "common_zh": pair[0], "extended_zh": pair[1], "source": source}


def _relationships(cards):
    # 只记录原输入连续同位的内部顺序，不推断牌阵中上下两行的配对。
    groups = []
    for card in cards:
        if not groups or groups[-1]["role"] != card["role"]:
            groups.append({"role": card["role"], "orders": []})
        group = groups[-1]
        group["orders"].append(card["order"])
        card["within_role_run"] = len(group["orders"])
    return groups


def _rules(cards, groups, sources):
    tips = []
    if any(card["rank"] in ("J", "Q", "K") and
           any(m["system"] == "Richards" for m in card["meanings"]) for card in cards):
        tips.append({"source": "R.figures", "rule_zh": "论坛讨论认为 Richards 人物牌也可表示情境，不能仅凭人物牌确定所指的人。"})
    if any(c["rank"] == "8" and c["suit_zh"] == "梅花" and
           any(m["source"] == "M.1" for m in c["meanings"]) for c in cards):
        tips.append({"source": "M.1", "rule_zh": "Kismet 读作出行时，若梅花8后紧跟黑桃，可联想到延期或取消。"})
    if "H" in sources:
        tips.append({"source": "H", "rule_zh": "Hedge 先看红色偏顺或黑色偏阻，再结合花色和点数。红心关乎感情，方块关乎财物，梅花关乎事务，黑桃关乎困难。"})
    if any(key.startswith("K.") for key in sources):
        tips.append({"source": "K.pair", "rule_zh": "Kapherus 若按牌对解读，先牌是前提或发起者，后牌是承接者或结果。"})
        if any(len(g["orders"]) > 1 and g["role"] == "主牌" for g in groups):
            tips.append({"source": "K.row", "rule_zh": "Kapherus 若按横排阅读，从左至右，右邻牌可补充左牌的含义。"})
        if len(cards) == 5 and len(groups) == 1 and groups[0]["role"] == "主牌":
            tips.append({"source": "K.five", "rule_zh": "若按 Kapherus 五张横排法，首张为近期或当前情形，末张为结果。人物朝向可提示其关注的一侧。"})
    return tips


def assist(chart, *, include_case_sources=False):
    """仅消费公开 chart 的牌面字段。输入保持原样，输出可直接序列化。"""
    system = chart["reading_system"]
    schools = [name.strip() for name in system.split("/")]
    draw = chart["recorded_draw"]
    if not schools[0] or not draw:
        raise ValueError("需要流派标记和非空牌列")
    separate = len(schools) > 1 and {c["role"] for c in draw} == set(schools)
    cards = []
    seen = set()
    for raw in draw:
        card, base = _identity(raw)
        if card["order"] in seen:
            raise ValueError("原始序号重复")
        seen.add(card["order"])
        selected = [card["role"]] if separate else schools
        card["meanings"] = [_lookup(name, base, card["orientation_reported"], include_case_sources) for name in selected]
        cards.append(card)
    groups = _relationships(cards)
    sources = {m["source"] for card in cards for m in card["meanings"] if m["source"]}
    rules = _rules(cards, groups, sources)
    sources.update(rule["source"] for rule in rules)
    return {
        "reading_system": system,
        "grouping": "separate_draws" if separate else ("parallel_references" if len(schools) > 1 else "single"),
        "cards": cards,
        "role_runs": groups,
        "rules": rules,
        "scope_zh": "仅列独立牌表的常规义。未标正逆位时不推定正位，图中人物朝向另记。连续同位仅表示原记录顺序。",
        "sources": {key: SOURCES[key] for key in sorted(sources)},
    }


def main():
    import argparse
    import json
    import sys
    from pathlib import Path

    parser = argparse.ArgumentParser(description="普通扑克牌逐位资料查询，意大利记法。如 Qc 7fR 10qD。")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--chart", metavar="FILE", help="公开 chart 或含 chart 的 JSON，- 表示标准输入")
    mode.add_argument("--system", help="单独查表时指定体系，如 Hedge、Kapherus、Cortez")
    parser.add_argument("--include-case-sources", action="store_true", help="额外使用同批公开帖中单列的词典段落")
    parser.add_argument("codes", nargs="*", help="按顺序输入牌号")
    args = parser.parse_args()
    try:
        if args.chart:
            if args.codes:
                parser.error("--chart 不能附带牌号")
            data = sys.stdin.buffer.read() if args.chart == "-" else Path(args.chart).read_bytes()
            record = json.loads(data)
            chart = record.get("chart", record)
        else:
            chart = {"reading_system": args.system, "recorded_draw": [
                {"order": n, "name_as_reported": code, "role": "主牌"}
                for n, code in enumerate(args.codes, 1)
            ]}
        result = assist(chart, include_case_sources=args.include_case_sources)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        parser.error(str(exc))
    sys.stdout.buffer.write((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
