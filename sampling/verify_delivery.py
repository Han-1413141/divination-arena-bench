"""核对公开出卷工具清单中各文件的 SHA-256 摘要。"""
from hashlib import sha256
import json
from pathlib import Path


def verify(root):
    manifest = json.loads((root / "public_files.json").read_bytes())
    for name, expected in manifest["files"].items():
        file = (root / name).resolve()
        if not file.is_relative_to(root) or sha256(file.read_bytes()).hexdigest() != expected:
            raise ValueError(f"抽卷文件摘要不符: {name}")
    return len(manifest["files"])


if __name__ == "__main__":
    print(json.dumps({"verified_files": verify(Path(__file__).resolve().parent)}))
