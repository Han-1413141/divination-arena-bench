BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
STEMS = "甲乙丙丁戊己庚辛壬癸"
INSTRUMENTS = "戊己庚辛壬癸丁丙乙"
TRIGRAMS = dict(zip("乾兑离震巽坎艮坤", ((1, 1, 1), (1, 1, 0), (1, 0, 1),
                (1, 0, 0), (0, 1, 1), (0, 1, 0), (0, 0, 1), (0, 0, 0))))
TRIGRAM_BY_LINES = {lines: name for name, lines in TRIGRAMS.items()}


def qimen(inputs):
    direction = 1 if inputs["遁"] == "阳" else -1
    ground = {str((inputs["局"] - 1 + offset * direction) % 9 + 1): stem
              for offset, stem in enumerate(INSTRUMENTS)}
    return {"地盘九宫干": ground,
            "旬首仪所在本宫": next(palace for palace, stem in ground.items() if stem == inputs["旬首"])}


def meihua(inputs, native):
    if inputs["法"] == "年月日时":
        base = BRANCHES.index(inputs["年支"]) + 1 + inputs["月"] + inputs["日"]
        total = base + BRANCHES.index(inputs["时支"]) + 1
        order = tuple(TRIGRAMS)
        upper = order[(base - 1) % 8]
        lower = order[(total - 1) % 8]
        moving = (total - 1) % 6 + 1
    else:
        upper, lower, moving = (native[key] for key in ("上", "下", "动"))
    lines = list(TRIGRAMS[lower] + TRIGRAMS[upper])
    changed = lines.copy()
    changed[moving - 1] ^= 1
    return {"上": upper, "下": lower, "动": moving, "本卦爻自下而上": lines,
            "变卦上卦": TRIGRAM_BY_LINES[tuple(changed[3:])],
            "变卦下卦": TRIGRAM_BY_LINES[tuple(changed[:3])],
            "互卦上卦": TRIGRAM_BY_LINES[tuple(lines[2:5])],
            "互卦下卦": TRIGRAM_BY_LINES[tuple(lines[1:4])]}


def jinkou(inputs, native):
    def stem_at(branch):
        first_stem = 2 * (STEMS.index(inputs["日干"]) % 5)
        return STEMS[(first_stem + BRANCHES.index(branch)) % 10]

    result = {"人元": stem_at(inputs["地分"]),
              "贵神天干（以原载贵神地支校验）": stem_at(native["贵神"][1])}
    if inputs["月将"]:
        index = BRANCHES.index(inputs["月将"]) - BRANCHES.index(inputs["时支"])
        index += BRANCHES.index(inputs["地分"])
        branch = BRANCHES[index % 12]
        result["将神干支"] = stem_at(branch) + branch
    else:
        result["将神天干（以原载将神地支校验）"] = stem_at(native["将神"][1])
    return result


def calculate(school, inputs, native):
    if school == "时家奇门":
        return qimen(inputs)
    if school == "梅花易数":
        return meihua(inputs, native)
    if school == "金口诀":
        return jinkou(inputs, native)
    raise ValueError("未知术式")
