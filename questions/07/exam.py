"""Public reader for three installed field_round7 groups."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
SOURCES = {"astro":"field07_astro", "cards":"field07_cards", "oracles":"field07_rare"}
EXPECTED = {"western_horary":7, "kp_prashna":2, "petit_lenormand":6, "oracle_lots":6}
LOTS_LAYERS = {"F07-OR-001":"public_advice_then_outcome"}
HUMANS = {
    "astro":{"scorable_public":0,"reported_kp_matches":2,"reported_kp_cases":2,
             "condition":"七案为西洋执业档案；两案为原占者事后刊物自述"},
    "cards":{"same_condition":0,"condition":"3 案有公开事前解读；2 案是可编辑同条留言；1 案只有反馈"},
    "oracles":{"same_condition":0,"condition":"1 案有事前寻物建议，无对应的二元判断；5 案为事后发表"},
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def document(data):
    return json.loads(data)


class Catalog:
    def __init__(self, source_mode):
        self.source_mode = source_mode
        self.entries = document((ROOT / "INSTALL_FILES.json").read_bytes())["files"]
        self.installed = {entry["install"]:entry for entry in self.entries}

    def read(self, group, filename, expected=None):
        relative = f"{group}/{filename}"
        require(relative in self.installed, f"路径无许可：{relative}")
        entry = self.installed[relative]
        path = ROOT.parent / entry["source"] if self.source_mode else ROOT / relative
        raw = path.read_bytes()
        require(digest(raw) == entry["sha256"], f"安装文件摘要不符：{relative}")
        require(expected is None or entry["sha256"] == expected, f"分卷来源摘要不符：{relative}")
        return raw

    def registry(self, group):
        if group == "astro":
            checksum = self.read(group, "manifest.sha256").decode().strip()
            manifest = document(self.read(group, "manifest.json", checksum))
            return {
                case:{"method":row["method"],"question_id":row["question_id"],
                      "source_layer":row["source_layer"],"event_group":row["event_group"],
                      "files":{"base":f"papers/{case}.json","rotate":f"papers/{case}.json"},
                      "hashes":{"base":row["sha256"],"rotate":row["sha256"]}}
                for case,row in manifest["questions"].items()
            }
        if group == "cards":
            commit = document(self.read(group, "public/commitment.json"))
            manifest = document(self.read(group, "public/manifest.json", commit["manifest_sha256"]))
            return {
                row["case_id"]:{"method":row["method"],"question_id":row["question_ids"][0],
                                "event_group":row["event_id"],"source_layer":row["evidence_tier"],
                                "files":{order:"public/"+row["forms"][index]["path"]
                                         for order,index in (("base","A"),("rotate","B"),("ablation","C"))},
                                "hashes":{order:row["forms"][index]["sha256"]
                                          for order,index in (("base","A"),("rotate","B"),("ablation","C"))}}
                for row in manifest["case_rows"]
            }
        commit = document(self.read(group, "commitment.json"))
        rows = document(self.read(group, "exam.json", commit["exam_sha256"]))
        swapped = document(self.read(group, "exam_swapped.json", commit["exam_swapped_sha256"]))
        require(len(rows) == len(swapped) and sorted(row["id"] for row in rows) == sorted(row["id"] for row in swapped),
                "签占双卷案号不一致")
        return {
            row["id"]:{"method":"oracle_lots","question_id":row["id"],"event_group":row["id"],
                       "source_layer":LOTS_LAYERS.get(row["id"],"retrospective"),
                       "files":{"base":"exam.json","rotate":"exam_swapped.json"},
                       "hashes":{"base":commit["exam_sha256"],"rotate":commit["exam_swapped_sha256"]}}
            for row in rows
        }

    def paper(self, group, case, order, rows=None):
        require(order != "ablation" or group == "cards", "消融卷只用于牌占")
        rows = self.registry(group) if rows is None else rows
        require(case in rows, "未知案号")
        row = rows[case]
        packet = document(self.read(group, row["files"][order], row["hashes"][order]))
        if group == "astro":
            require(packet["case_id"] == case and packet["form"]["question_id"] == row["question_id"], "题面身份不符")
            if order == "rotate":
                packet["form"]["options"].reverse()
        elif group == "cards":
            require(packet["case_id"] == case and packet["method"] == row["method"], "题面身份不符")
        else:
            record = next(item for item in packet if item["id"] == case)
            reference = document(self.read(group, "lot_lookup.json"))[case]
            lots = reference["签文"]
            require([lot["签号"] for lot in lots] == record["plate"]["签号（原帖刊载顺序）"] and
                    all(len(lot["原诗"]) == 4 for lot in lots), "签号或原诗与登记不符")
            packet = {"case_id":case,"method":row["method"],"chart":record["plate"],
                      "lot_reference":reference,
                      "question":{"id":row["question_id"],"stem":record["question"],
                                  "options":[record["options"][key] for key in ("A","B")]}}
        packet["option_order"] = order
        return packet

    def verify(self):
        for entry in self.entries:
            group, filename = entry["install"].split("/", 1)
            self.read(group, filename)
        cases, events, methods = set(), set(), Counter()
        option_checks = 0
        ablation_checks = 0
        for group in SOURCES:
            rows = self.registry(group)
            for case,row in rows.items():
                require(case not in cases and row["event_group"] not in events, "重复事件")
                cases.add(case)
                events.add(row["event_group"])
                methods[row["method"]] += 1
                base, shifted = (self.paper(group,case,order,rows) for order in ("base","rotate"))
                label = "form" if group == "astro" else "question"
                base_options = base[label].pop("options")
                shifted_options = shifted[label].pop("options")
                require(len(base_options) == len(set(base_options)) >= 2 and
                        set(base_options) == set(shifted_options) and base_options != shifted_options,
                        f"{case} 选项未有效换序")
                for packet in (base,shifted):
                    packet.pop("option_order",None)
                    if group == "cards":
                        packet.pop("form",None)
                require(base == shifted, f"{case} 换序改变了非选项字段")
                if group == "cards":
                    control = self.paper(group,case,"ablation",rows)
                    require(control["question"]["options"] == base_options, f"{case} 消融卷改变了选项")
                    base[label]["options"] = base_options
                    control.pop("option_order",None)
                    control.pop("form",None)
                    original_chart = base.pop("chart")
                    reversed_chart = control.pop("chart")
                    def positions_removed(items):
                        return [{key:value for key,value in item.items() if key != "position"} for item in items]
                    require(base == control and positions_removed(original_chart[::-1]) == positions_removed(reversed_chart),
                            f"{case} 消融卷改变了牌序之外的数据")
                    ablation_checks += 1
                option_checks += 1
        require(dict(methods) == EXPECTED,"四术数量不符")
        evidence = Counter(row["source_layer"] for row in self.registry("cards").values())
        require(evidence == {"public_reader_then_outcome":3,"same_comment_edited":2,"feedback_only":1},
                "牌占证据分层数量不符")
        return {"events":len(events),"method_counts":dict(methods),"option_order_checks":option_checks,
                "cards_ablation_checks":ablation_checks,"cards_evidence_layers":dict(evidence)}


def pointer(value, path):
    if path == "":
        return value
    require(path.startswith("/"), "RFC 6901 指针须以 / 开头")
    for token in path[1:].split("/"):
        require(not re.search(r"~(?![01])", token), "RFC 6901 转义无效")
        key = token.replace("~1", "/").replace("~0", "~")
        if isinstance(value,list):
            require(re.fullmatch(r"0|[1-9][0-9]*", key), "数组索引无效")
            value = value[int(key)]
        elif isinstance(value,dict):
            value = value[key]
        else:
            raise ValueError("指针越过叶节点")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-mode",action="store_true",help="直接读相邻的待安装公开文件")
    parser.add_argument("action",choices=("groups","list","verify","paper","lookup"))
    parser.add_argument("--group",choices=SOURCES)
    parser.add_argument("--case")
    parser.add_argument("--order",choices=("base","rotate","ablation"),default="base")
    parser.add_argument("--pointer",default=None)
    args = parser.parse_args()
    catalog = Catalog(args.source_mode)
    if args.action == "groups":
        result = {group:{"events":len(catalog.registry(group)),"humans":HUMANS[group]} for group in SOURCES}
    elif args.action == "verify":
        result = catalog.verify()
    else:
        require(args.group is not None, "需要 --group")
        if args.action == "list":
            result = catalog.registry(args.group)
        else:
            require(args.case is not None,"需要 --case")
            result = catalog.paper(args.group,args.case,args.order)
            if args.action == "lookup":
                path = "/chart" if args.pointer is None else args.pointer
                result = pointer(result,path)
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
