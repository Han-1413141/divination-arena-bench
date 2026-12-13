"""Optional collation. Read two user-provided Mandoku WYG volumes. Never fetch from the network."""
import argparse
from pathlib import Path
import re

from .lingqi_table import index

NORMAL = str.maketrans(
    "昇騰漸時風東慶樂驚離豐達遊憂徳冦賊將損戰敗䕶兌蠱亂澤還竄貪賁園興財餘惡獲復災發䝉計窮陽逹貴禱賚貨無難農違貞壽隠剛長衆輔麗隂運滯聖貧龍徃極觧禍從兊暢醫㣲㓙節懽悅遲終恥負乗進絞積顛錯後㑹寕傾賢蕩逺動術諧習勞來處襲竊牽繫黨遷㝎嵗業",
    "升腾渐时风东庆乐惊离丰达游忧德寇贼将损战败护兑蛊乱泽还窜贪贲园兴财余恶获复灾发蒙计穷阳达贵祷赉货无难农违贞寿隐刚长众辅丽阴运滞圣贫龙往极解祸从兑畅医微凶节欢悦迟终耻负乘进绞积颠错后会宁倾贤荡远动术谐习劳来处袭窃牵系党迁定岁业",
)
TITLE = re.compile(r"^第[零一二三四五六七八九十百]+(.{2})卦\(.+/(.{4})\)([一二三四上中下]+)(.{2})之象¶")
PAGE = re.compile(r"<pb:KR3g0028_WYG_00[12]-(\d+[ab])>")


def compare(upper, lower):
    witnessed = {}
    table = index()
    for volume, text in enumerate([upper, lower], 1):
        page = None
        for line in text.splitlines():
            if match := PAGE.search(line):
                page = match.group(1)
            if not (heading := TITLE.match(line)):
                continue
            label, attribute, raw, image = heading.groups()
            positions = {place: "零一二三四".index(digit)
                         for digit, place in re.findall("([一二三四])([上中下])", raw)}
            key = tuple(positions.get(place, 0) for place in "上中下")
            if key in witnessed or not page or len(positions) * 2 != len(raw):
                raise ValueError("Duplicate or ambiguous source counts")
            data = table[key]
            normalized = [w.translate(NORMAL) for w in (label, image, attribute)]
            if normalized != [data["name"], data["image"], data["attribute"]]:
                raise ValueError(f"Text differs at volume {volume} leaf {page}")
            if (data["leaf"], int(data["volume"]), int(data["index"])) != (page, volume, len(witnessed)+1):
                raise ValueError("Order or pointer differs")
            witnessed[key] = page
    if set(witnessed) != set(table)-{(0,0,0)} or "純隂鏝卦¶" not in lower or "十二棋皆覆無文字" not in lower:
        raise ValueError("Incomplete source")
    print("Verified 124 headings and the all-covered passage against the supplied WYG text.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Local directory containing KR3g0028_001.txt and KR3g0028_002.txt")
    path = parser.parse_args().directory
    compare(*[(path/f"KR3g0028_00{i}.txt").read_text("utf-8-sig") for i in (1, 2)])
