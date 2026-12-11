"""从旧版公开提交和四组公开题面复核增量。只读 Git，输出同目录的无答案索引。"""
import csv
import hashlib
import io
import json
import re
import subprocess
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
def published_file(relative):
    mapping = {
        "european_cards_field03/release/":"field_round3/european-cards/",
        "horary_field03/":"field_round3/horary/",
        "chinese_contests_field03/release/":"field_round3/tianji/",
        "jp_tournament_field03/":"field_round3/japan/",
        "cross_release_field03/":"raw_data/field_sources/cross_release/",
    }
    for prefix, folder in mapping.items():
        if relative.startswith(prefix):
            return REPO/folder/relative[len(prefix):]
    raise ValueError(relative)
COMMITS = {
    "base": "8ab9a54b5cc1a7b4b509074e20408f5ac40c196c",
    "base_sources": "1583dc06a8336d433b885fa5f9293b738f18d8f9",
    "field1": "3d50a33cf068cafd9d5b9fa2323ec790fd342799",
    "field2": "f3015c27e4df31bb24b8f6e7d48d818ac8d07deb",
}

def load(path):
    return json.loads(path.read_bytes())

def output(name, data):
    expected=(json.dumps(data, ensure_ascii=False, indent=2)+"\n").encode("utf-8")
    if (HERE/name).read_bytes() != expected:
        raise ValueError("Published evidence does not match: "+name)

def git(*args, stdin=None):
    return subprocess.run(["git","-C",str(REPO),*args], input=stdin, capture_output=True, check=True).stdout

def old_file(name):
    return git("show", COMMITS["field2"]+":"+name).decode("utf-8-sig")

def eligible(path):
    path_parts = set(path.lower().split("/"))
    excluded = {"judge","results","blind_keys","rubrics","receipts",".github","tests","answers","answer_keys"}
    return (path.lower().endswith((".json",".jsonl",".md",".csv",".tsv"))
            and not excluded.intersection(path_parts)
            and not re.search(r"answer.?key|scorebook|答案|得分密本", path, re.I))

def old_materials():
    blobs = {}
    for label,commit in COMMITS.items():
        for item in git("ls-tree","-r","-z",commit).split(b"\0"):
            if not item: continue
            left,right=item.split(b"\t",1)
            path=right.decode("utf-8")
            if not eligible(path):continue
            _,typ,sha=left.decode("ascii").split()
            if typ!="blob":continue
            blobs.setdefault(sha,set()).add(path)
    block=git("cat-file","--batch",stdin=("\n".join(blobs)+"\n").encode())
    stream=io.BytesIO(block)
    for sha,paths in blobs.items():
        digest,typ,size=stream.readline().decode().split()
        if digest!=sha or typ!="blob":raise ValueError(sha)
        data=stream.read(int(size));stream.read(1)
        doc=unquote(data.decode("utf-8-sig",errors="replace"))
        yield sorted(paths),doc

def checked():
    eu = load(published_file("european_cards_field03/release/sources.json"))["cases"]
    fr = load(published_file("horary_field03/sources.json"))
    cn = load(published_file("chinese_contests_field03/release/researcher/source_registry.json"))
    jp = load(published_file("jp_tournament_field03/source_rounds.json"))
    refs={}
    for c in eu:
        k=c["case_id"]; z=c["ask"]
        # Same primary post numbers are distinctive only in their corresponding forum.
        if "ezoforum" in z["url"]:
            ref=rf"(?i)ezoforum\.pl/[^\s\x22<>)]{{0,300}}#comment-{z['post_id']}(?!\d)"
            weak=r"(?i)ezoforum\.pl/topic/75762\b"
        else:
            ref=rf"(?i)tarot\.my1\.ru/forum/[^\s\x22<>)]{{0,100}}#(?:post)?{z['post_id']}(?!\d)"
            weak=r"(?i)tarot\.my1\.ru/forum/2-2649\b"
        refs[k]=(ref,weak)
    for k,z in fr.items():
        topic=z["topic"]
        refs[k]=(rf"(?i)astro-ciel\.(?:com|org)/t{topic}(?:p\d+)?[-/#\s\x22]",None)
    for z in cn:
        k=z['case_id']; issue=z["source_id"].split("-")[1]; slot=z["original_slot"]
        refs[k]=(rf"(?:TJL-|TIANJI-LEAGUE-){issue}-{slot}(?!\d)|{z['native_chart_sha256']}",rf"(?<!\d){issue}(?!\d)")
    for z in jp:
        k=z["cluster"]; thread=z["thread_id"];post=z["opening"].rstrip("/").split("/")[-1]
        refs[k]=(rf"(?i)/uranai/{thread}/{post}(?!\d)",rf"(?i)/uranai/{thread}(?:[/\s\x22#])")
    compiled={k:(re.compile(a),re.compile(b) if b else None) for k,(a,b) in refs.items()}
    matches={k:{"event_source":[],"shared_thread_or_catalog":[]} for k in refs}
    candidate=set()
    for z in eu:
        candidate.add(str(z["ask"]["post_id"]))
    candidate.update(v["topic"] for v in fr.values())
    candidate.update("TJL-"+z["source_id"].split("-")[1] for z in cn)
    candidate.update(z['source_id'].split("-")[1] for z in cn)
    candidate.update(z["thread_id"] for z in jp)
    candidate.update(z["native_chart_sha256"] for z in cn)
    candidate.update(["75762","2-2649"])
    quick=re.compile("|".join(re.escape(x) for x in candidate))
    blob_count=0;all_paths=set()
    for paths,doc in old_materials():
        blob_count+=1;all_paths.update(paths)
        if not quick.search(doc):continue
        for k,(strong,weak) in compiled.items():
            if strong.search(doc):matches[k]["event_source"].extend(paths)
            if weak and weak.search(doc):matches[k]["shared_thread_or_catalog"].extend(paths)
    for m in matches.values():
        for k in m:m[k]=sorted(set(m[k]))
    # Published notes identify exact previous rounds even if a previously screened thread exists.
    previous_jp=json.loads(old_file("field_followups/japan/records/events.json"))
    old_jp_by_thread={}
    for z in previous_jp:
        thread, position=z["question_post"].split("/")[-2:]
        old_jp_by_thread.setdefault(thread,[]).append(int(position))
    old_tianji=list(csv.DictReader(io.StringIO(old_file("field_followups/tianji/researcher/period_screen.csv"))))
    cj={z["source_id"].split("-")[1] for z in cn}
    cn_screen=[{k:v for k,v in z.items() if k in ("thread_id","v18_slots","this_edition_slots","field_v01_tianji_slots","earlier_whole_candidate_slots","screening")} for z in old_tianji if z["thread_id"] in cj]
    assert all(not z[k] for z in cn_screen for k in ("v18_slots","this_edition_slots","field_v01_tianji_slots","earlier_whole_candidate_slots"))
    plate_check=load(published_file("chinese_contests_field03/release/researcher/overlap.json"))
    assert plate_check["prior_exact_source_id_matches"]==0 and all(m.get("exact_matches",m.get("matches_on_all_available_fields",0))==0 for m in plate_check["manifests"])
    old_fr_check=load(published_file("horary_field03/deduplication.json"))
    assert not old_fr_check["topic_or_local_utc_hits"] and not old_fr_check["previous_horary_matching_source_utc"]
    rows=[]
    def add(k,group,source,state,q,views,note,**details):
        rows.append(dict(case_id=k,group=group,opening=source,asker_state=state,
            question_count=q,representation_question_count=views,note=note,**details))
    for z in eu:
        k=z["case_id"]; method="kipper" if "ezoforum" in z["ask"]["url"] else "russian_oracle"
        state="asker_awaiting_possibly_already_decided" if k=="EU-461" else "asker_awaiting_feedback"
        notes={"EU-461":"申请计划在发题当天审议，问事人预计一至两周获通知，同日决定和其本人获知的时间不同。与 EU-849 为同一可见问事账户，缺同一标的证据。",
               "EU-725":"问事人计划申请，询问此笔贷款决定。事前援引另一遍看牌，后者不另计。",
               "EU-308":"发题时论文尚待修改。只判原问的星期六期限。",
               "EU-173":"赠礼者可能已选定礼品。问事人只知对方承诺赠礼。原问另问多久收到，本卷只计礼物类别。",
               "EU-849":"会谈原定次日。与 EU-461 共享问事账户。",
               "EU-564":"主管在发题前已经表示怀疑。原问为三月内是否代交以及上级是否批准，本卷只判本次代交请求得到的答复，其最终长时限不另计。",
               "EU-287":"当期工资入账日，原发楼未取得，源链接为揭晓前读者引用。",
               "EU-632":"猫已经走失，原问的一周归家结果尚待揭晓。",
               "EU-954":"外套已下单，原问的当日送达尚待核实。",
               "EU-396":"题主知道活动日期，发题时未获邀，回报发生在活动当晚。"}
        add(k,method,z["ask"]["url"],state,1,1,notes[k],
            source_condition=z["source_condition"],reader_chart=z["reader_chart"]["url"])
    for k,z in fr.items():
        same=k=="HF18525A385"
        add(k,"french_horary",z["opening_url"],"asker_already_knows" if z["known_before_public_exercise"] else "asker_awaiting_feedback",1,2 if same else 1,"同一个升学问题另有印度占法事前人答及重排问盘。" if same else "依原问与出题方式分层。",questioner_block=z["questioner_block"])
    for z in cn:
        k=z["case_id"]
        add(k,"tianji",z["organizer_post"],"organizer_knowledge_unestablished",1,1,"赛事主办方后来转述当事人反馈，公开次序能确认答手先提交。主办方何时从原问事人获知结果未见证据。整题所有要求按一个问题计分。",issue=z["round"],slot=z["original_slot"])
    for z in jp:
        qs=z["questions"];k=z["cluster"]
        notes="事前标记可复算，主持人已知选择，物理行为仅据其自述。"
        if len(qs)>1:notes+="同一发题帖有两问和不同代表卦，保持一组切分。"
        if k=="JE-4D83071F":notes+="两问是否同一物不详；揭晓显示名不同，原标记可对上。"
        if k=="JE-500EBDBC":notes+="部分播放窗口在发题后，已承诺的曲目仍是预选目标。"
        if k in {"JE-4548EF71","JE-0F628D1B"}:notes+="随机翻词典由主持人完成后出题，缺第三方抽取录像，不作未来预测。"
        add(k,"japan_"+z["partition"],z["opening"],"host_preselected_hidden",len(qs),len(qs),notes,
            question_ids=[q["id"] for q in qs],published_commitment_verified=z["opening_commitment_verified"])
    output("overlap.json",dict(commits=COMMITS,unique_public_document_blobs=blob_count,public_document_paths=len(all_paths),case_matches=matches,old_japanese_opening_positions=old_jp_by_thread,previously_screened_tianji_threads=cn_screen))
    output("case_states.json",rows)
    aggregates={}
    for r in rows:
        a=aggregates.setdefault(r["group"],[0,0,0]);a[0]+=1;a[1]+=r["question_count"];a[2]+=r["representation_question_count"]
    source_position_catalog = "raw_data/organizer_index/tianji_original_positions.jsonl"
    catalog_only = [k for k,m in matches.items() if m["event_source"] == [source_position_catalog]]
    other_exact = [k for k,m in matches.items() if m["event_source"] and k not in catalog_only]
    assert sorted(catalog_only) == sorted(z["case_id"] for z in cn)
    assert not other_exact
    previous_rounds = {(z["thread_id"], z["opening"].rstrip("/").split("/")[-1]) for z in jp}
    assert all((t,str(p)) not in previous_rounds for t,posts in old_jp_by_thread.items() for p in posts)
    assert all(r["published_commitment_verified"] for r in rows if r["group"].startswith("japan_"))

    assert len(matches)==len(rows)==33
    baseline=load(published_file("cross_release_field03/counts.json"))["totals"]
    old_groups=baseline["registered_sampling_groups"]
    old_questions=baseline["registered_scoring_positions_without_method_reissues"]
    question_total=sum(r["question_count"] for r in rows)
    assert (old_groups,old_questions)==(378,425)
    sources=["european_cards_field03/release/sources.json","european_cards_field03/release/manifest.json","horary_field03/sources.json","horary_field03/editions.json","chinese_contests_field03/release/researcher/source_registry.json","chinese_contests_field03/release/researcher/overlap.json","jp_tournament_field03/source_rounds.json","jp_tournament_field03/raw_chart_facts.json","cross_release_field03/counts.json"]
    check={"baseline_sampling_groups":old_groups,"baseline_registered_questions":old_questions,
           "prior_ambiguous_question_pairs":1,"case_groups":len(rows),"question_slots":sum(r["question_count"] for r in rows),
           "method_question_slots":sum(r["representation_question_count"] for r in rows),"groups_questions_methodrows":aggregates,
           "asker_state_groups":dict(Counter(r["asker_state"] for r in rows)),"old_catalog_positions_first_scored_here":catalog_only,"other_exact_source_matches":other_exact, "visible_previous_scored_case_matches":0,"conditional_cumulative_sampling_groups":old_groups+len(rows),"conditional_cumulative_registered_questions":old_questions+question_total,"conditional_cumulative_question_target_range":[x+question_total for x in baseline["question_target_range_if_only_known_ambiguity"]],
           "source_manifest_sha256":{name:hashlib.sha256(published_file(name).read_bytes()).hexdigest() for name in sources},
           "model_requests":0}
    output("counts.json",check)
    print(json.dumps(check,ensure_ascii=False))
if __name__ == "__main__": checked()
