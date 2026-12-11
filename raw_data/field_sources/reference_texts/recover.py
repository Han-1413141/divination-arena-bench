"""Download only pinned, redistributable reference texts used by the frozen charts."""
import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
REFS = REPO / "community_cases" / "raw"
COMMIT = "764e995ce74aa249081918ca1b0c23bbca62bec8"
USER_AGENT = "DivinationArenaBench/1.0 (https://github.com/Han-1413141/divination-arena-bench)"

def get(url):
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=30) as response:
        return response.read()

def save(name, data, expected):
    digest = hashlib.sha256(data).hexdigest()
    if digest != expected:
        raise ValueError(f"Upstream content differs from the chart witness: {name}")
    path = HERE / name
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_bytes(data)
    return {"path": name, "sha256": digest, "bytes": len(data)}

def main():
    pairs = json.loads((REFS / "yilin_passages.json").read_bytes())["pairs"]
    volumes = {row["volume"]: row["source_volume_sha256"] for row in pairs.values()}
    files = []
    tree_url = f"https://api.github.com/repos/kanripo/KR3g0029/git/trees/{COMMIT}"
    tree = json.loads(get(tree_url))
    if tree["sha"] != COMMIT or tree["truncated"]:
        raise ValueError("Unexpected upstream commit tree")
    blobs = {obj["path"]: obj["sha"] for obj in tree["tree"]}
    for number, expected in sorted(volumes.items()):
        name = f"KR3g0029_{number:03}.txt"
        url = f"https://raw.githubusercontent.com/kanripo/KR3g0029/{COMMIT}/{name}"
        data = get(url)
        blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        if blob != blobs[name]:
            raise ValueError(name)
        files.append(dict(save("yilin/" + name, data, expected), source=url, git_blob=blob,
                          source_kind="whole_git_blob", license="CC-BY-SA-4.0"))
    revisions = list(json.loads((REFS / "zhouyi_revisions.json").read_bytes())["records"].values())
    for offset in range(0, len(revisions), 15):
        group = revisions[offset:offset+15]
        params = {"action":"query","format":"json","formatversion":2,"prop":"revisions",
                  "revids":"|".join(str(row["revid"]) for row in group),
                  "rvprop":"ids|content","rvslots":"main"}
        response = json.loads(get("https://zh.wikisource.org/w/api.php?" + urlencode(params)))
        returned = {v["revid"]: (p["title"],v["slots"]["main"]["content"])
                    for p in response["query"]["pages"] for v in p["revisions"]}
        for row in group:
            rev = row["revid"]
            title, markup = returned[rev]
            if title != row["title"]:
                raise ValueError(f"Unexpected title for revision {rev}: {title}")
            data = markup.encode("utf-8")
            files.append(dict(save(f"zhouyi/{rev}.wiki", data, row["sha256_wikitext"]),
                              source=row["url"], title=title, revision=rev,
                              source_kind="complete_main_slot_utf8", license="CC-BY-SA-4.0"))
    (HERE/"files.json").write_bytes((json.dumps({"format":1,"files":files}, ensure_ascii=False,indent=2)+"\n").encode())
    print(f"{len(files)} pinned source texts recovered")

if __name__ == "__main__":
    main()
