"""小亚细亚克雷姆纳五距骨法。输入已观察到的五个面值。"""
import argparse
import json
from collections import Counter

FACES = (1, 3, 4, 6)
WITNESS = "IK Central Pisidia 5"
# 组合是检索键，碑刻条次和行数是原文定位。释义为自译撮要。
HEADINGS = {
    (1, 1, 1, 4, 6): ("XI", 56, "阿佛洛狄忒", "出行、归返与所求之事。"),
    (1, 3, 3, 3, 3): ("XII", 61, "宙斯与雅典娜", "可以着手，神意护持。"),
    (1, 1, 3, 4, 4): ("XIII", 66, "时序女神", "等待时机，卷入争讼不利。"),
    (1, 3, 3, 3, 4): ("XIV", 71, "波塞冬", "事情有阻，暂缓行动。"),
    (1, 3, 3, 4, 4): ("XVII", 86, "救主宙斯", "可以着手所计划之事。"),
    (1, 1, 1, 6, 6): ("XVIII", 91, "宙斯·阿蒙", "可以放心出行。"),
    (1, 3, 3, 3, 6): ("XXI", 106, "赫拉克勒斯", "时机尚早，静候再议。"),
    (1, 1, 4, 4, 6): ("XXII", 111, "阿瑞斯", "眼下应等待，稍后再办。"),
    (3, 3, 3, 3, 4): ("XXIII", 116, "克洛诺斯", "途中有阻，交易宜缓。"),
}


def chart(observation):
    if not isinstance(observation, dict) or set(observation) != {"witness", "faces"}:
        raise ValueError("仅接收传本 witness 和同一次实投的五个 faces")
    if observation["witness"] != WITNESS:
        raise ValueError("本程序只收克雷姆纳五距骨版本")
    faces = observation["faces"]
    if not isinstance(faces, list) or len(faces) != 5:
        raise ValueError("需要恰好五个距骨面值")
    if any(type(face) is not int or face not in FACES for face in faces):
        raise ValueError("此传本的面值只有整数 1、3、4、6")
    signature = tuple(sorted(faces))
    counts = Counter(faces)
    entry = HEADINGS.get(signature)
    reference = None
    if entry is not None:
        number, line, heading, gloss = entry
        reference = {"section": number, "line_start": line, "divinity_zh": heading,
                     "traditional_gloss_zh": gloss}
    return {"witness": WITNESS, "observed_faces": list(faces), "lookup_faces": list(signature),
            "counts": {str(face): counts[face] for face in FACES}, "total": sum(faces),
            "edition_entry": reference, "entry_available": reference is not None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("witness", choices=[WITNESS])
    parser.add_argument("faces", nargs=5, type=int)
    args = parser.parse_args()
    print(json.dumps(chart({"witness": args.witness, "faces": args.faces}), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
