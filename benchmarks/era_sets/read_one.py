"""Read one staged paper or its optional fixed lookup table. Python standard library only."""

import argparse
import json
from pathlib import Path
import re
import sys


def select(document, pointer):
    if pointer == "":
        return document
    if not pointer.startswith("/"):
        raise ValueError("字段路径须为 JSON Pointer")
    for raw in pointer[1:].split("/"):
        if re.search(r"~(?:[^01]|$)", raw):
            raise ValueError("字段路径转义错误")
        token = raw.replace("~1", "/").replace("~0", "~")
        if (
            isinstance(document, list)
            and re.fullmatch(r"0|[1-9][0-9]*", token)
            and int(token) < len(document)
        ):
            document = document[int(token)]
        elif isinstance(document, dict) and token in document:
            document = document[token]
        else:
            raise ValueError("本案无这一字段")
    return document


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("part", choices=("paper", "aids"))
    cli.add_argument("--pointer", default="")
    args = cli.parse_args()
    folder = Path(__file__).resolve().parent
    file = folder / (args.part + ".json")
    if not file.is_file() or file.is_symlink() or file.resolve().parent != folder:
        raise SystemExit("本案无此材料")
    item = select(json.loads(file.read_bytes()), args.pointer)
    sys.stdout.buffer.write(
        (
            json.dumps(item, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
            + "\n"
        ).encode()
    )


if __name__ == "__main__":
    try:
        main()
    except ValueError as exc:
        raise SystemExit(str(exc))
