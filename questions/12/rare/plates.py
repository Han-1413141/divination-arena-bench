PALACES = tuple("大安 留恋 速喜 赤口 小吉 空亡".split())
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
ELEMENTS = "水土木木土火火土金金土水"
GENERATING = "木火土金水"
KIN = "兄弟 子孙 妻财 官鬼 父母".split()
SPIRITS = "青龙 朱雀 勾陈 白虎 玄武 腾蛇".split()
STARS = "木 火 土 金 水 天空".split()


def calculate(ritual, inputs):
    lunar_day = inputs["农历日"]
    hour = BRANCHES.index(inputs["时支"])
    if ritual == "常用小六壬六宫":
        month = (inputs["农历月"] - 1) % 6
        day = (month + lunar_day - 1) % 6
        return dict(月宫=PALACES[month], 日宫=PALACES[day], 时宫=PALACES[(day + hour) % 6])

    start = ((inputs["报数"] if inputs["方法"] == "报数" else lunar_day) - 1) % 6
    body = (start + hour) % 6
    dragon = hour % 6
    relatives = {body: "自身"}
    first_earth = True
    for distance in range(1, 6):
        palace = (body + distance) % 6
        element = ELEMENTS[(hour + 2 * distance) % 12]
        self_element = ELEMENTS[hour]
        if element == "土" and self_element != "土" and first_earth:
            relatives[palace] = "兄弟"
            first_earth = False
        else:
            increment = (GENERATING.index(element) - GENERATING.index(self_element)) % 5
            relatives[palace] = KIN[increment]
    fields = []
    for index, palace in enumerate(PALACES):
        branch = BRANCHES[(hour + 2 * (index - body)) % 12]
        fields.append({
            "宫": palace, "地支": branch, "六亲": relatives[index],
            "六神": SPIRITS[(index - dragon) % 6], "六星": STARS[(index - start) % 6],
        })
    return dict(起宫=PALACES[start], 身宫=PALACES[body], 各宫=fields)


def observations(plate):
    result = {key: value for key, value in plate.items() if key != "各宫"}
    if "各宫" in plate:
        result["地支"] = "".join(row["地支"] for row in plate["各宫"])
        for row in plate["各宫"]:
            result[row["六亲"]] = row["宫"]
            result[row["六神"]] = row["宫"]
            result[row["六亲"] + "所临六神"] = row["六神"]
        result["身宫所临六神"] = result["自身所临六神"]
    return result
