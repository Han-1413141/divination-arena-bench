"""用发行仓内的匿名原盘逐案对照派生字段。可从任意目录运行。"""
from __future__ import annotations

from collections import Counter
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re

from yi_rules import BRANCHES, civil_time, lunar_time, native_board, rebuild_native

ROOT = Path(__file__).resolve().parents[1]
PAIRED = ("yizhan","xiaochengtu","yilin","meihua_single","meihua_time","xiaoliuren")

def read_json(path, expected=None):
    data=path.read_bytes()
    if expected is not None and sha256(data).hexdigest()!=expected:
        raise ValueError("公开文件 SHA-256 不一致 "+str(path))
    return json.loads(data)

def compare(actual, expected, label):
    if actual != expected:
        raise ValueError("派生结果不一致 "+label)

def projected(value, keys):
    return {k:value[k] for k in keys}

def compare_hex(result, source, keys, label):
    compare(projected(result,keys),projected(source,keys),label)

def all_native(root):
    publications = read_json(root/"editions.json")["editions"] + read_json(root/"supplements.json")["editions"]
    events={}
    for edition in publications:
        home=root/edition["root"]
        for row in read_json(home/"manifest.json",edition["manifest_sha256"])["cases"]:
            if row["method"]!="liuyao": continue
            doc=read_json(home/row["path"],row["sha256"])
            case=doc["case_id"]
            if case!=row["id"] or case in events:
                raise ValueError("重复或错误案例号 "+case)
            events[case]=(row["sha256"],edition["root"],doc)
    return events

def paired_indices(root):
    registry=read_json(root/"paired/index.json")["methods"]
    indices={}
    for method in PAIRED:
        spec=registry[method]
        rows=read_json(root/spec["manifest"],spec["sha256"])["cases"]
        index={r["event_id"]:r for r in rows}
        if len(rows)!=len(index) or len(rows)!=spec["cases"]:
            raise ValueError("派生视图清单计数不符 "+method)
        indices[method]=index
    return indices

def original_fields(result, raw):
    keys=("name","full_name","upper","lower","bits_bottom_up")
    for name in ("base","changed"):
        compare_hex(result[name],raw[name],keys,"六爻/"+name)
    compare(result["moving_positions"],raw["moving_positions"],"六爻动位")

def verify_yizhan(result, view):
    board=view["chart"]
    for name in ("base","changed","nuclear","complement","reversed"):
        compare(result[name],board[name],"周易/"+name)
    compare(result["line_values"],view["casting"]["values"],"周易/反推六值")
    compare(result["moving_positions"],board["moving_positions"],"周易/动位")
    for i,(row,value) in enumerate(zip(board["lines"],result["line_values"]),1):
        before=result["base"]["bits_bottom_up"][i-1]
        after=result["changed"]["bits_bottom_up"][i-1]
        compare((row["position"],row["usual_6_to_9_value"],row["polarity"],row["changed_polarity"],row["moving"]),
                (i,value,"阳" if before=="1" else "阴","阳" if after=="1" else "阴",value in (6,9)),"周易/第"+str(i)+"爻")

def verify_yilin(result, view):
    board=view["chart"]
    compare(board["hexagram_pair_numbers"],result["yilin_pair"],"易林/卦对")
    compare(projected(board,("source_chapter","chapter_row")),result["yilin_location"],"易林/篇栏编号")
    compare(board["differing_lines_bottom_up"],result["moving_positions"],"易林/动爻")
    for role,target in (("base","base"),("changed","target")):
        h=result[role]
        expected={"name":h["name"],"king_wen":h["king_wen"],"full_name":h["full_name"],
                  "upper_trigram":h["upper"],"lower_trigram":h["lower"],
                  "lines_bottom_up":[int(v) for v in h["bits_bottom_up"]]}
        compare(expected,board[target],"易林/"+target)
    return board["six_values_bottom_up"] is None

def verify_single(result, view):
    board=view["chart"]
    for key,calc in result["meihua_single"].items():
        if key=="month_qi" and calc is not None:
            compare(calc,projected(board[key],calc),"梅花单动爻/月气")
        else:
            compare(calc,board[key],"梅花单动爻/"+key)

def time_inputs(document, include_civil):
    """仅使用原案例纸面公开的日历字段。农历年份分界按春节，不改用立春年支。"""
    obs=document["form"].get("source_chart_observations",{})
    raw=native_board(document)
    stamp=obs.get("civil_datetime_as_printed") or raw["calendar"].get("cast_local_civil_datetime")
    dt=datetime.fromisoformat(stamp) if stamp else None
    if include_civil and dt:
        if dt.tzinfo is None: stamp+="+08:00"
        return civil_time(stamp)
    printed=obs.get("lunar_month_day_as_printed","")
    match=re.fullmatch(r"(闰)?(正|冬|腊|十一|十二|十|[一二三四五六七八九])月(初[一二三四五六七八九十]|十[一二三四五六七八九]|二十[一二三四五六七八九]?|廿[一二三四五六七八九]|三十)",printed)
    if not match: return None
    leap,month,day=match.groups()
    digits="一二三四五六七八九十"
    month_number={"正":1,"冬":11,"腊":12,"十一":11,"十二":12}.get(month,0) or digits.index(month)+1
    if day.startswith("初"): day_number=digits.index(day[1:])+1
    elif day=="三十": day_number=30
    elif day=="二十": day_number=20
    else: day_number=(10 if day.startswith("十") else 20)+digits.index(day[-1])+1
    # In Jan/Feb, an observed eleventh/twelfth lunar month belongs to the previous Gregorian year.
    if dt:
        lunar_year=dt.year-int(dt.month<=2 and month_number>=11)
        year_branch=BRANCHES[(lunar_year-4)%12]
    elif 2<=month_number<=10:
        # Lunar months 2–10 are clear of both Lunar New Year and the Start of Spring.
        year_branch=raw["calendar"]["year_branch"]
    else:
        return None
    return lunar_time(year_branch,month_number,day_number,raw["calendar"]["hour_branch"],bool(leap))

def verify_meihua_time(calc, view):
    chart=view["chart"]
    compare(chart["moving_line"],calc["moving_line"],"梅花时间/动位")
    result=calc["structural_chart"]
    for key in ("base","changed","mutual"):
        compare_hex(result[key],chart["hexagrams"][key],result[key],"梅花时间/"+key)
    compare(result["mutual_basis"],chart["hexagrams"]["mutual_basis"],"梅花时间/取互依据")
    roles=chart["relations"]
    compare([result["roles"][key]["trigram"] for key in ("body","use","changed_use")],
            [roles[key] for key in ("body","use","changed_use")],"梅花时间/体用变用")

def verify(root=ROOT, include_civil=False):
    root=Path(root)
    native=all_native(root)
    indices=paired_indices(root)
    for method in ("yizhan","yilin","xiaochengtu"):
        compare(set(native),set(indices[method]),method+" 与原六爻案号集合")
    total=Counter()
    editions=Counter()
    histogram=Counter()
    cases=[]
    for case,(digest,edition,doc) in native.items():
        try:
            original=native_board(doc)
            calc=rebuild_native(doc)
            original_fields(calc,original)
            units={}
            for method,register in indices.items():
                if case not in register: continue
                record=register[case]
                compare(record["source_sha256"],digest,method+" 原案例绑定")
                unit=read_json(root/record["path"],record["sha256"])
                compare((unit["case_id"],unit["method"]),(case,method),method+" 身份")
                units[method]=unit
            verify_yizhan(calc,units["yizhan"])
            compare(calc["xiaochengtu"],units["xiaochengtu"]["chart"],"小成图全部字段")
            compare(calc["line_values"],units["xiaochengtu"]["casting"]["values"],"小成图/爻值")
            yilin_unknown=verify_yilin(calc,units["yilin"])
            compare(calc["meihua_single"] is not None,"meihua_single" in units,"单动爻准入")
            if calc["meihua_single"] is not None:
                verify_single(calc,units["meihua_single"])
                total["meihua_single"]+=1
            if yilin_unknown: total["yilin_reported_without_cast_values"]+=1
            checked_time=None
            if "meihua_time" in units and "xiaoliuren" in units:
                t=time_inputs(doc,include_civil)
                if t:
                    verify_meihua_time(t["meihua_time"],units["meihua_time"])
                    small_board=units["xiaoliuren"]["chart"]
                    compare(t["xiaoliuren"],projected(small_board,t["xiaoliuren"]),"小六壬/六宫")
                    if "leap_month_rule" in small_board:
                        compare(t["inputs"]["is_leap_month"],True,"小六壬/闰月说明")
                    total["time_inputs_publicly_reconstructible"]+=1
                checked_time=bool(t)
                total["paired_time_cases"]+=1
            for method in ("yizhan","xiaochengtu","yilin"):
                total[method]+=1
            total["native_liuyao"]+=1
            total["original_lines_checked"]+=6
            histogram[len(calc["moving_positions"])]+=1
            editions[edition]+=1
            cases.append({"case":case,"source_edition":edition,"source_sha256":digest,
                          "moving_count":len(calc["moving_positions"]),"time_checked":checked_time})
        except (KeyError,ValueError,TypeError,IndexError) as exc:
            raise ValueError(case+"："+str(exc)) from exc
    for m in ("meihua_single","meihua_time","xiaoliuren"):
        if not set(indices[m]).issubset(native): raise ValueError(m+" 含无来源事件")
    compare(set(indices["meihua_time"]),set(indices["xiaoliuren"]),"两种时间盘案号")
    return {"input_editions_sha256":sha256((root/"editions.json").read_bytes()).hexdigest(),
            "input_paired_index_sha256":sha256((root/"paired/index.json").read_bytes()).hexdigest(),
            "time_input_mode":"优先用公开公历时刻，其他案用明载农历" if include_civil else "原盘明载农历月日",
            "counts":dict(total),"by_source_edition":dict(editions),"moving_count_histogram":dict(sorted(histogram.items())),
            "case_results":cases}
