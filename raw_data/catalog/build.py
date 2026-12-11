"""Build the source register from public release manifests and authored source notes; no judge files."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from provenance import provenance

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
METHODS = {"liuyao":"六爻","qimen":"奇门遁甲","petit_lenormand":"小雷诺曼","tarot":"塔罗",
           "yizhan_recorded":"日本周易实物射覆","daliuren_recorded":"大六壬原课","western_horary":"西洋卜问占星",
           "runes":"卢恩符文","oracle_cards":"满月神谕卡","is.raml":"西非地占"}

def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def checksum(path):
    return sha256(path.read_bytes()).hexdigest()

def ensure(condition, reason):
    if not condition:
        raise ValueError(reason)

def repo_path(path):
    resolved = path.resolve()
    ensure(resolved.is_relative_to(ROOT), "路径不在当前仓库")
    return resolved.relative_to(ROOT).as_posix()

def collect():
    source_rows = []
    case_rows = []
    clusters = read(ROOT / "forms/supplement_clusters.json")
    ids = set()
    versions = set()
    edition_count = 0
    for filename,tier in [("editions.json","赛事主卷"),("supplements.json","分级附卷")]:
        registry = read(ROOT/filename)
        versions.add(registry["version"])
        for entry in registry["editions"]:
            edition_count += 1
            directory = ROOT/entry["root"]
            manifest = directory/"manifest.json"
            mh = checksum(manifest)
            ensure(mh==entry["manifest_sha256"],str(manifest))
            records = read(manifest)["cases"]
            ensure(len(records)==entry["cases"] and sum(len(r["qids"]) for r in records)==entry["scored_targets"],entry["name"])
            groups = defaultdict(list)
            for rec in records:
                path=directory/rec["path"]
                ensure(checksum(path)==rec["sha256"],str(path))
                case=rec["id"]; method=rec["method"]
                ensure(case not in ids and read(path)["case_id"]==case,case)
                ensure(read(path)["method"]==method,case)
                event=case if tier=="赛事主卷" else clusters[case]
                ensure(len(set(rec["qids"]))==len(rec["qids"]),case)
                ids.add(case)
                groups[method].append(rec)
                case_rows.append(dict(case_id=case,event_group=event,edition_root=entry["root"],method=method,
                    qids=rec["qids"],source_group=entry["root"]+"#"+method,unit=repo_path(path),unit_sha256=rec["sha256"]))
            for method,rows in groups.items():
                ensure((directory/"data"/method).is_dir(), "缺少分卷数据目录")
                info=provenance(entry["root"],method)
                ensure(all((ROOT/p).is_file() for p in info["evidence_docs"]),entry["name"])
                ensure(all(u.startswith("https://") for u in info["upstream_urls"]+info["publisher_terms"]),entry["name"])
                source_rows.append(dict(source_group=entry["root"]+"#"+method,edition_root=entry["root"],
                    registry=filename,edition_name=entry["name"],tier=tier,method=method,method_zh=METHODS[method],
                    cases=len(rows),score_items=sum(len(r["qids"]) for r in rows),manifest=repo_path(manifest),
                    manifest_sha256=mh,published_files=dict(manifest=repo_path(manifest),data=repo_path(directory/"data"/method)),
                    files_withheld=["第三方帖文与图片原件（含缺失或未获开放再发行许可的部分）","真实结果、逐案来源与揭晓映射、个人完整答卷与隔离评分册"],
                    rights_document="LICENSE.md",**info))
    ensure(len(versions)==1,"分卷版本不一致")
    version=versions.pop()
    count=dict(edition_count=edition_count,source_method_groups=len(source_rows),case_packets=len(ids),
               event_groups=len({r["event_group"] for r in case_rows}),score_items=sum(len(r["qids"]) for r in case_rows))
    coverage=read(ROOT/"results/coverage.json")
    ensure((count["case_packets"],count["event_groups"],count["score_items"])==(coverage["all_case_packets"],coverage["all_event_clusters"],coverage["all_scored_slots"]),"题源和正式覆盖不一致")
    for tier in ("赛事主卷","分级附卷"):
        subset=[r for r in source_rows if r["tier"]==tier]
        count[tier]={"cases":sum(r["cases"] for r in subset),"score_items":sum(r["score_items"] for r in subset)}
    return {"format":"divination.source-catalog/1","data_version":version,"totals":count,
            "public_scope":"逐分卷的来源与可核记录。URL 供组织者考后核查，可能包含揭晓，不能作为受试输入。",
            "source_groups":source_rows},case_rows

def build_text(register):
    total=register["totals"]
    lines=["# 逐卷题源、原始材料与使用范围","",
        f"本目录覆盖 v{register['data_version']} 的全部 {total['edition_count']} 个原题分卷，共 **{total['case_packets']} 案、{total['score_items']} 个计分项、{total['event_groups']} 个事件组**。按分卷和原答术数拆成 {total['source_method_groups']} 行。同一目录根下的六爻和奇门来自不同赛事，分别列出。派生盘、语言变体、换序卷、诊断档案不增加原题数量。",
        "","[机器可读题源目录](catalog.json)记录每行的分卷 SHA-256、原站地址、原件类型、揭晓时序、原始材料保管方式和核查文档。[逐案索引](cases.csv)按匿名案号列出原盘题包、文件 SHA-256、计分项编号和事件组。要查某一项，先按案号在逐案表定位，再按来源组查本目录。",
        "","原赛方公开的档案、题主自己报告的结局和本站对旧帖的迁移分别标注。主办人确认事实、客户事后回访与第三方独立凭证属于不同证据。部分原帖在早期揭晓后曾编辑，读者也可能见过先前回复。公开老帖可能进入模型训练材料。",
        "","所有分卷都公开本项目整理的匿名题包和盘面。原站的全文、榜单图片、牌卡美术和个人答卷没有查到覆盖整批的开放再发行授权。仅保存了定位和核查记录的图片不视为已有完整副本。真实答案和身份映射在评分端保管。链接的范围按实际核验位置标明，列栏目不表示每个帖子都已入卷。[本库权利说明](../../LICENSE.md)",
        "","此表供组织者使用。来源链接和研究说明可通向揭晓。受试模型只接收单案题面与允许查询的盘面。",""]
    for tier in ("赛事主卷","分级附卷"):
        count=total[tier]
        lines.extend([f"## {tier}（{count['cases']} 案，{count['score_items']} 项）","",
            "| 分卷 · 原答术数 | 案 / 项 | 原始出处 | 作答与揭晓 | 原始材料及核查说明 |","|---|---:|---|---|---|"])
        for row in (r for r in register["source_groups"] if r["tier"]==tier):
            source_link=" · ".join(f"[{row['publisher'] if i==0 else '来源'+str(i+1)}]({url})" for i,url in enumerate(row["upstream_urls"]))
            documents=" · ".join(f"[{('核查说明' if i==0 else '补充资料')}]({'../../'+url})" for i,url in enumerate(row["evidence_docs"]))
            lines.append(f"| [{row['edition_name']}](../../{row['manifest']}) · {row['method_zh']} | {row['cases']} / {row['score_items']} | {source_link}<br>{row['locator_scope']} | {row['evidence_type']} {row['outcome_timing']} | {row['original_material_observed']} {documents} |")
        lines.append("")
    lines+=["## 复现目录","","从仓库根目录运行下列命令。校验只读取公开清单、题包和证据说明，对照每个分卷及单案摘要，同时比较案例数、计分项数和事件组数。","","```sh","python -B raw_data/catalog/build.py --check","```",""]
    return "\n".join(lines)

def case_table(rows):
    fields=["case_id","event_group","edition_root","method","source_group","qids","unit","unit_sha256"]
    text=io.StringIO(newline="")
    writer=csv.DictWriter(text,fieldnames=fields,lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({**row,"qids":" | ".join(row["qids"])})
    return text.getvalue()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    args=parser.parse_args()
    register,cases=collect()
    files={"catalog.json":json.dumps(register,ensure_ascii=False,indent=2)+"\n",
           "cases.csv":case_table(cases),"README.md":build_text(register)}
    for name,value in files.items():
        path=HERE/name
        if args.check:
            ensure(path.read_text(encoding="utf8")==value,"请先重建 "+name)
        else:
            path.write_bytes(value.encode("utf8"))
    print(json.dumps(register["totals"],ensure_ascii=False))
if __name__=="__main__":
    main()
