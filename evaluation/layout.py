"""Map frozen edition identifiers to public paths without changing question files."""
from __future__ import annotations

import json
import os
import posixpath
from pathlib import Path, PurePosixPath
import re
import shutil
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
LAYOUT = json.loads((Path(__file__).with_name("paths.json")).read_bytes())
INVERSE = sorted(((v, k) for k, v in LAYOUT.items()), key=lambda x: len(x[0]), reverse=True)
CACHE = ROOT / "evaluation" / ".runtime"
FORBIDDEN = {"__pycache__", ".git", ".venv", "_private", "private", "judge", "secrets", "runs"}
# Old archives also contain local copies of a top-level licence.
LICENSE_COPIES = {"field_followups/tianji/engine/LICENSE.md",
                  "field_round3/runtime/LICENSE.md", "field_round3/tianji/engine/LICENSE.md"}


def safe(value):
    parts = PurePosixPath(value).parts
    if not parts or ".." in parts or PurePosixPath(value).is_absolute() or "\\" in value or ":" in value:
        raise ValueError(f"Invalid local path {value!r}")
    return parts


def edition_name(index: int) -> str:
    return {1:"field_editions", 2:"field_followups"}.get(index, f"field_round{index}")


def public_path(logical: str) -> str:
    """Return the GitHub path of a path used by an immutable record or manifest."""
    name, *rest = safe(logical)
    matched = re.fullmatch(r"field_round([1-9]\d*)", name)
    index = int(matched[1]) if matched else {"field_editions":1, "field_followups":2}.get(name)
    directory = f"questions/{index:02}" if index else LAYOUT.get(name, name)
    return "/".join([directory, *rest])


def legacy_path(public: str) -> str | None:
    """Return None for navigation and tools which were never part of a frozen edition."""
    parts = safe(public)
    if len(parts) > 1 and parts[0]=="questions" and parts[1].isdigit():
        return "/".join([edition_name(int(parts[1])), *parts[2:]])
    for now, previous in INVERSE:
        if public == now or public.startswith(now+"/"):
            return previous + public[len(now):]
    return None


def restored_markdown(name: str, raw: bytes) -> bytes:
    """Translate local navigation back to the layout used in signed edition files."""
    folder = posixpath.dirname(public_path(name))
    previous = posixpath.dirname(name) or "."

    def replace(match):
        href = match[1]
        if href.startswith(("#","/")) or ":" in href:
            return href
        path, marker, fragment = href.partition("#")
        if not path:
            return href
        relative = posixpath.normpath(posixpath.join(folder, path))
        if relative in (".","..") or relative.startswith("../"):
            return href
        target = legacy_path(relative)
        if target is None:
            return href
        # Two long-running indexes switched from root-relative to local links at batch 21.
        before_link = match.string[match.string.rfind("\n", 0, match.start()) + 1:match.start()]
        if name in LICENSE_COPIES:
            location = target.removeprefix("field_round3/runtime/")
        elif name == "docs/WEST_AFRICAN_GEOMANCY.md" and target == "docs/CHART_CLI.md":
            location = "../" + target
        elif (name == "docs/modern100/README.md" and target == "docs/modern100/registry"
              and not re.search(r"questions/(?:1\d|2[01])/", before_link)):
            location = "../../" + target
        elif (name == "study_resources/README.md" and target.startswith("study_resources/")
              and re.search(r"questions/(?:2[2-9]|3[01])/|^\[西比拉牌百题\]", before_link)):
            location = "../" + target
        elif name=="field_editions/japan-zhucha/RIGHTS.md" and target=="LICENSE.md":
            location = "../LICENSE.md"
        elif name=="study_resources/qimeng_100/README.md" and target=="LICENSE.md":
            location = "../modern100_paired/RIGHTS.md"
        elif name.startswith("field_round3/runtime/method_support/") and target.startswith("method_support/"):
            location = target.partition("/")[2]
        else:
            location = posixpath.relpath(target,previous)
        return location + ("/" if path.endswith("/") else "") + marker + fragment

    return re.sub(r"(?<=\]\()([^()\n]+)(?=\))",replace,raw.decode("utf8")).encode("utf8")


def files():
    """Visit explicitly mapped directories. Do not walk the evaluator's answer store."""
    mapped = set(LAYOUT.values())
    roots = [s for s in mapped if s.partition("/")[0] not in mapped or "/" not in s]
    roots += [p.relative_to(ROOT).as_posix() for p in (ROOT/"questions").iterdir()
              if p.name.isdigit() and p.is_dir()]
    for relative in sorted(roots):
        source = ROOT/relative
        if not source.exists():
            raise FileNotFoundError(source)
        if source.is_symlink():
            raise ValueError(f"Unexpected linked directory {relative}")
        if source.is_file():
            yield source, legacy_path(relative)
            continue
        for parent, folders, names in os.walk(source, followlinks=False):
            folders[:] = sorted(x for x in folders if x not in FORBIDDEN and not x.startswith("."))
            for name in sorted(names):
                if name.startswith(".") and name not in {".gitattributes", ".gitignore"}:
                    continue
                if name.endswith((".pyc", ".pem", ".key", ".sse", ".dpapi")):
                    continue
                path = Path(parent)/name
                if path.is_symlink():
                    raise ValueError(f"Unexpected linked file {path}")
                logical = legacy_path(path.relative_to(ROOT).as_posix())
                if logical is not None:
                    yield path, logical


def prepare(destination: Path = CACHE, *, refresh: bool = False) -> Path:
    """Create an isolated offline copy of runnable public files, keeping originals intact."""
    if destination.is_symlink() or (hasattr(destination,"is_junction") and destination.is_junction()):
        raise ValueError("The execution directory must not be a link")
    dest = destination.resolve()
    if dest != CACHE and (dest == ROOT or dest.is_relative_to(ROOT)):
        raise ValueError("Use the standard cache or a separate empty directory")
    marker = dest/".divination-arena"
    if dest.exists() and not marker.exists() and any(dest.iterdir()):
        raise ValueError("This folder does not belong to the benchmark")
    dest.mkdir(exist_ok=True, parents=True)
    if not marker.exists():
        marker.write_text("divination-arena-bench/1\n",encoding="ascii")
    if marker.read_text("ascii")!="divination-arena-bench/1\n":
        raise ValueError("Unknown runtime format")
    seen = set()
    checked = set()
    for path, name in files():
        if not name or name in seen:
            raise ValueError(f"Conflicting projection for {name}")
        seen.add(name)
        target = dest/name
        if target.parent not in checked:
            if not target.parent.resolve().is_relative_to(dest):
                raise ValueError(f"Unsafe path {name}")
            checked.add(target.parent)
        if target.is_symlink():
            raise ValueError(f"Unexpected file link {name}")
        original = path.stat()
        if not refresh and target.exists():
            current = target.stat()
            if original.st_mtime_ns == current.st_mtime_ns and original.st_size == current.st_size:
                continue
        target.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=target.parent, delete=False) as temp:
            if name.endswith(".md"):
                temp.write(restored_markdown(name, path.read_bytes()))
            else:
                with path.open("rb") as stream:
                    shutil.copyfileobj(stream, temp, length=128*1024)
        os.replace(temp.name, target)
        os.utime(target, ns=(original.st_atime_ns,original.st_mtime_ns))
    (dest/".snapshot").write_text(revision() or "archive", encoding="ascii")
    return dest


def revision() -> str | None:
    """Get an immutable snapshot id when running from a Git checkout."""
    if not (ROOT/".git").exists():
        return None
    import subprocess
    try:
        value = subprocess.check_output(["git","rev-parse","--verify","HEAD"],cwd=ROOT,
                                        stderr=subprocess.DEVNULL).decode("ascii").strip()
    except (OSError, subprocess.CalledProcessError):
        return None
    return value if re.fullmatch("[0-9a-f]{40,64}", value) else None


def ready(destination: Path) -> Path:
    """Reuse the checked-out release. After local edits, prepare again explicitly."""
    stamp = destination/".snapshot"
    current = revision()
    if current and stamp.is_file() and stamp.read_text("ascii").strip()==current:
        return destination.resolve()
    return prepare(destination)
