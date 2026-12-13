"""Check relative Markdown targets and exact path case without network access."""
from __future__ import annotations

import os
import posixpath
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit
try:
    from .layout import ROOT
except ImportError:
    from layout import ROOT

LINK = re.compile(r"\]\(([^()\n]+)\)")


def validate():
    paths = {"."}
    pages = []
    for folder, children, files in os.walk(ROOT, followlinks=False):
        children[:] = [n for n in children if not n.startswith(".") and n not in
                       ("__pycache__", "historical-releases", "private", "judge", "runs")]
        location = Path(folder).relative_to(ROOT)
        paths.add(location.as_posix())
        for name in files:
            label = (location/name).as_posix()
            paths.add(label)
            if name.lower().endswith(".md"):
                pages.append(label)
    broken = []
    total = 0
    for doc in pages:
        for match in LINK.finditer((ROOT/doc).read_text(encoding="utf-8-sig")):
            target = match[1].strip().split(" ",1)[0].strip("<>")
            if not target or target.startswith(("#","http:","https:","//","mailto:","data:")):
                continue
            parts = urlsplit(target)
            if parts.scheme or not parts.path:
                continue
            total += 1
            path = posixpath.normpath(posixpath.join(posixpath.dirname(doc),unquote(parts.path)))
            if path not in paths:
                broken.append((doc,target))
    return len(pages),total,broken


def check():
    n,total,broken = validate()
    if broken:
        first = "\n".join(f"{page} -> {target}" for page,target in broken[:10])
        raise ValueError(f"{len(broken)} broken paths\n{first}")
    print(f"已核对 {n} 份 Markdown 文档中的 {total} 个仓库内链接。")


if __name__=="__main__":
    check()
