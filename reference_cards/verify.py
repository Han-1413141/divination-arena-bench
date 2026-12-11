"""检查词表、牌位和已发布单案。只读公开清单及其中的单案，不加载评分文件。"""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
from reference_cards import card_entry, explain_unit, inventory, MOON_WORDS
from reference_cards import recorded_forum


def assertions():
    docs, aliases=inventory()
    assert len(docs["tarot"])==78 and len(docs["petit_lenormand"])==36 and len(MOON_WORDS)==5
    assert len({r["name_zh"] for r in docs["tarot"].values()})==78
    sources=json.loads((HERE/"sources.json").read_bytes())
    for method,data in docs.items():
        for r in data.values():
            for mark in ("upright","reversed","not_recorded","not_used"):
                row=card_entry(method,r["name_en"],mark)
                assert row["resolution"]=="identified" and row["core_meaning"] and row["extended_meaning"]
                assert set(row["source_ids"])<=sources.keys()
                assert row["orientation"]=={"upright":"正位","reversed":"逆位","not_recorded":"未记正逆","not_used":"原例不分正逆"}[mark]
                if method=="tarot" and mark=="not_recorded":assert set(row["orientation_alternatives"])=={"正向参考","逆向参考"}
            assert card_entry(method,r["name_zh"])["key"]==row["key"]
    assert card_entry("tarot","宝剑宫廷牌（原简写К），逆位")["resolution"]=="court_rank_unspecified"
    assert card_entry("tarot","长矛九（9 копий）",deck="Таро Роща Фей")["key"]=="w9"
    assert card_entry("tarot","石之王后",deck="Таро Роща Фей")["key"]=="pq"
    assert card_entry("tarot","星币一")["key"]=="p1"
    assert card_entry("tarot","Четвёрка мечей")["key"]=="s4"
    assert card_entry("tarot","Eight of Wands","reversed")["orientation"]=="逆位"
    assert card_entry("tarot","King of Pentacles","not marked reversed")["orientation"]=="未标逆位"
    assert card_entry("petit_lenormand","猫头鹰")["number"]==12
    assert "literal_meaning" in card_entry("moon_oracle","锚") and "number" in card_entry("petit_lenormand","锚")
    assert all(card_entry("moon_oracle",name)["resolution"]=="title_only" for name in MOON_WORDS)
    assert card_entry("tarot","未能识别的其他牌")["resolution"]=="unresolved"
    synthetic={"method":"tarot","form":{"questions":[{"id":"A"},{"id":"B"}]},"chart":{"A":{"deck":"甲","cards":["权杖二"],"bottom_card":"星币三"},"B":{"deck":"乙","cards":["女祭司"]}}}
    out=explain_unit(synthetic)
    assert [g["cards"][0]["name_zh"] for g in out["by_question"]["A"]]==["权杖二","星币三"]
    assert out["by_question"]["B"][0]["cards"][0]["name_zh"]=="女祭司"
    altered=deepcopy(synthetic)
    altered["form"].update(context="irrelevant")
    altered["form"]["questions"][0].update(prompt="irrelevant",options=["x","y"])
    altered["case_id"]="another-id"
    assert explain_unit(altered)==out


def measure(manifests):
    seen=set()
    methods=Counter(); items=Counter(); statuses=Counter(); card_keys={}
    for man_file in manifests:
        man=json.loads(man_file.read_bytes())
        if not isinstance(man.get("cases"),list):continue
        for r in man["cases"]:
            if not isinstance(r,dict) or r.get("method") not in ("tarot","tarot_rws","petit_lenormand","oracle_cards","moon_oracle"):
                continue
            p=man_file.parent/r["path"]
            if not p.is_file():raise ValueError("清单所列单案文件缺失")
            raw=p.read_bytes();sha=hashlib.sha256(raw).hexdigest()
            if r.get("sha256") and sha!=r["sha256"]:raise ValueError("单案文件 SHA-256 不符")
            if sha in seen:continue
            seen.add(sha);unit=json.loads(raw)
            reader = recorded_forum.explain_unit if man.get("edition") in recorded_forum.EDITIONS else explain_unit
            out=reader(unit);method=out["method"]
            methods[method]+=1
            assert set(out["by_question"])=={q["id"] for q in unit["form"]["questions"]}
            for q,groups in out["by_question"].items():
                assert groups and all(g["cards"] for g in groups)
                for group in groups:
                    for card in group["cards"]:
                        if card["resolution"] in ("unresolved","specific_suit_unresolved"):
                            raise ValueError(f"{p.name} 未校对的牌名 {card['source_card']}")
                        statuses[card["resolution"]]+=1;items[method]+=1
                        card_keys.setdefault(method,set()).add(card.get("key",card.get("name_ru",card["source_card"])))
    return dict(unique_unit_files=len(seen),units_by_method=methods,card_occurrences=items,
                distinct_card_entries={k:len(v) for k,v in card_keys.items()},identification=statuses)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--extra-edition",action="append",type=Path,default=[],help="可追加已审核公开分卷的目录")
    parser.add_argument("--save",action="store_true",help="将本次结果写入工具目录的 validation.json")
    args=parser.parse_args()
    assertions()
    files=[p for part in ("editions","supplements") for p in (ROOT/part).glob("*/manifest.json")]
    for edition in args.extra_edition:files.append(edition/"manifest.json")
    report=dict(status="passed",catalogue={"tarot":78,"petit_lenormand":36,"moon_oracle_title_glosses":5},
                checked=measure(files),invariance_to_case_id_question_text_and_options=True,model_submissions=0)
    message=json.dumps(report,ensure_ascii=False,indent=2)
    if args.save:(HERE/"validation.json").write_bytes((message+"\n").encode("utf8"))
    print(message)


if __name__=="__main__":main()
