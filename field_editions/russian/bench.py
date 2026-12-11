"""离线校验及读取本目录的匿名塔罗比赛输入。Python 3.10+，仅使用标准库。"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath, PureWindowsPath
import sys

ROOT = Path(__file__).resolve().parent
GROUPS = ("physical", "photo-archive", "cup-reader")
INVENTORY = "files.sha256.json"
PRIVATE_KEYS = {"expected", "aliases", "answer", "answers", "correct", "gold", "correct_answer",
                "outcome", "scorebook", "official_key", "response_id", "api_key", "reveal_url"}
COUNT = {"physical": (2, 4), "photo-archive": (3, 3), "cup-reader": (1, 2)}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def local(name):
    path = PurePosixPath(name)
    require(not (path.is_absolute() or PureWindowsPath(name).drive or "\\" in name or ".." in path.parts), "不允许该文件路径")
    full = ROOT.joinpath(*path.parts).resolve()
    require(full.is_relative_to(ROOT) and full.is_file(), f"缺少本地文件 {name}")
    return full


def sha_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def digest(doc):
    raw = json.dumps(doc, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return sha_bytes(raw)


def read(name, fingerprint=None):
    raw = local(name).read_bytes()
    if fingerprint is not None:
        require(sha_bytes(raw) == fingerprint, f"文件摘要不符 {name}")
    return json.loads(raw)


def visible(value):
    if isinstance(value, dict):
        require(not PRIVATE_KEYS.intersection(value), "受试材料中出现评分或原答字段")
        for item in value.values():
            visible(item)
    elif isinstance(value, list):
        for item in value:
            visible(item)
    elif isinstance(value, str):
        require("https://" not in value and "http://" not in value, "受试材料中出现外部链接")


def get_case(header, group, case, field="paper"):
    rows = header["editions"][group]["cases"]
    require(case in rows, f"该分卷没有 {case}")
    binding = rows[case]
    hash_field = "file_sha256" if field == "paper" else "observation_sha256"
    doc = read(binding[field], binding[hash_field])
    visible(doc)
    return doc


def verify_draws(group, paper, obs):
    require(set(paper) == {"case_id", "method", "form", "chart", "reference"}, "题面顶层字段不符")
    require(obs["case_id"] == paper["case_id"] and obs["method"] == paper["method"] == "tarot"
            and obs["view"] == group and obs["answer_text_included"] is False, "观测归属不符")
    questions = paper["form"]["questions"]
    require(obs["pre_reveal_context_zh"] == paper["form"]["context"]
            and obs["original_question_facts"] == questions, "赛前题面不符")
    ids = [q["id"] for q in questions]
    boards = paper["chart"]["by_question"]
    lookup = obs["question_to_draw"]
    require(len(ids) == len(set(ids)) and set(ids) == set(lookup) == set(boards) == set(paper["reference"]["by_question"]),
            "题号与牌阵、参考表不匹配")
    require(set(lookup.values()) == set(obs["draws"]), "观测含未关联牌阵")
    for qid, board in boards.items():
        original = obs["draws"][lookup[qid]]
        require(original["deck_as_transcribed"] == board["deck"], "牌组不符")
        rows = original["cards"]
        require(all(isinstance(row.get("original_name"), str) and row["original_name"] for row in rows), "缺原记牌名")
        normalized = [{k: v for k, v in row.items() if k != "original_name"} for row in rows]
        require(normalized == board["cards_in_source_order"], "牌位、朝向或次序不符")
    return ids


def verify():
    files = read(INVENTORY)["files"]
    present = {p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    require(present == set(files) | {INVENTORY}, "公开包的文件清单与实际文件不符")
    for name, row in files.items():
        raw = local(name).read_bytes()
        require(len(raw) == row["bytes"] and sha_bytes(raw) == row["sha256"], f"完整性错误 {name}")
    header = read("manifest.json")
    require(set(header["editions"]) == set(GROUPS) and header["primary_stratum"] == "physical"
            and header["paired_event_increment"] == 0, "分层或同案计数不符")
    checked = {}
    for group in GROUPS:
        ed = header["editions"][group]
        manifest = read(ed["manifest"], ed["manifest_sha256"])
        folder = PurePosixPath(ed["manifest"]).parent
        def inside(name):
            return (folder / name).as_posix()
        total = 0
        if group != "cup-reader":
            frozen = read(inside("assisted_inputs.json"))
            require(frozen["manifest_sha256"] == ed["manifest_sha256"], "辅助卷绑定错误")
            source_rows = {r["id"]: r for r in manifest["cases"]}
            require(len(source_rows) == len(manifest["cases"]) and set(source_rows) == set(ed["cases"]) == set(frozen["cases"]),
                    "清单原案例不符")
        for case in ed["cases"]:
            paper = get_case(header, group, case)
            obs = get_case(header, group, case, "observation")
            ids = verify_draws(group, paper, obs)
            require(case == paper["case_id"], "卷内案例标识不符")
            total += len(ids)
            if group == "cup-reader":
                first = get_case(header, "physical", case)
                require(manifest["case"] == case and manifest["paper_sha256"] == digest(paper)
                        and manifest["original_manifest_sha256"] == header["editions"]["physical"]["manifest_sha256"]
                        and manifest["printed_qids"] == ids
                        and first["form"]["questions"] == paper["form"]["questions"]
                        and first["chart"] != paper["chart"] and manifest["original_units_added"] == 0
                        and manifest["same_original_events_added"] == 0, "获杯者同案或原盘绑定错误")
            else:
                row = source_rows[case]
                unit = read(inside(row["path"]), row["sha256"])
                require({k: v for k, v in paper.items() if k != "reference"} == unit
                        and digest(paper) == frozen["cases"][case] and row["qids"] == ids
                        and row["question_count"] == len(ids), "原题和附牌义卷不匹配")
        require((len(ed["cases"]), total) == COUNT[group], "计数不符")
        if group != "cup-reader":
            require((manifest["case_count"], manifest["question_count"]) == COUNT[group], "原分卷计数不符")
        checked[group] = {"case_views": len(ed["cases"]), "items": total}
    primary = header["editions"]["physical"]["cases"]
    diagnostics = header["editions"]["photo-archive"]["cases"]
    alternates = header["editions"]["cup-reader"]["cases"]
    require(not set(primary).intersection(diagnostics) and set(alternates).issubset(primary), "同案计数冲突")
    return {"ok": True, "checked_files_excluding_inventory": len(files), "groups": checked, "new_items_from_cup_reader": 0}


def resolve(value, keys):
    for key in keys:
        if isinstance(value, list):
            require(key.isascii() and key.isdecimal(), "序号必须是非负整数")
            index = int(key)
            require(index < len(value), "该列表没有这个序号")
            value = value[index]
        else:
            require(isinstance(value, dict) and key in value, f"本题没有字段 {key}")
            value = value[key]
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    commands.add_parser("verify", help="校验公开包与三份冻结卷")
    for command in ("list", "paper", "lookup", "observation"):
        sub = commands.add_parser(command)
        sub.add_argument("--group", choices=GROUPS, default="physical")
        if command != "list":
            sub.add_argument("--case", required=True)
        if command == "lookup":
            sub.add_argument("keys", nargs="+", help="逐级字段名或从 0 开始的列表序号")
    args = parser.parse_args()
    if args.cmd == "verify":
        result = verify()
    else:
        header = read("manifest.json")
        if args.cmd == "list":
            result = sorted(header["editions"][args.group]["cases"])
        else:
            field = "observation" if args.cmd == "observation" else "paper"
            result = get_case(header, args.group, args.case, field)
            if args.cmd == "lookup":
                result = resolve(result, args.keys)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        main()
    except (ValueError, KeyError, OSError) as error:
        print(f"错误：{error}", file=sys.stderr)
        raise SystemExit(2)
