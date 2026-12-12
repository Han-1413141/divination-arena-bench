"""Freeze one hundred independently registered league questions before opening grades."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from docs.modern100 import strict_champions as historical
from study_resources.modern100_paired import exam as paired
from study_resources.single_line_readings.engine import witness, yi
from community_cases.engine.yizhan import plate_yizhan
import bench

PLAN = HERE / "manifest.json"
HUMAN = HERE / "reference.json"
TEXT = HERE / "additional_passages.json"
DOMAIN = "tianji-modern-100-v1|"
METHODS = paired.METHODS
require = paired.require
digest = paired.canonical_sha
read = bench.read


def canon(data):
    return (json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)+"\n").encode()


def write_once(path, data):
    if path.exists():
        require(path.read_bytes() == canon(data), "Existing artifact differs")
    else:
        path.write_bytes(canon(data))


def order(case):
    return paired.sha((DOMAIN + case).encode("ascii"))


class League:
    def __init__(self):
        self.source = paired.Source(ROOT)
        self.groups = historical.question_set()
        self.owners = {k:edition for edition, rows in self.groups.items() for k in rows}
        self.legacy = {r["case_id"]:r for r in read(paired.PLAN)["rows"]}
        require(len(self.legacy.keys() & self.owners.keys()) == 94, "Wrong shared cohort")
        self.roster = sorted(self.owners, key=order)
        self.facts = {}
        for line in (ROOT/"docs/modern100/registry/events.jsonl").read_text("utf8").splitlines():
            row = json.loads(line)
            for case in set(row["case_ids"]) & self.owners.keys():
                require(case not in self.facts and row["strict_champion_question_ids"], "Unexpected edition")
                self.facts[case] = row["event_id"]
        require(len(set(self.facts.values())) == 102, "Duplicate event")

    def original(self, case):
        edition = self.owners[case]
        manifest = read(ROOT / edition / "manifest.json")
        row, = (x for x in manifest["cases"] if x["id"] == case)
        path = ROOT / edition / row["path"]
        require(paired.sha(path.read_bytes()) == row["sha256"], "Changed historical case")
        return row, read(path)

    def extracts(self, folder):
        lookup = witness.make_lookup(folder)
        entries = {}
        for case in self.roster:
            if case in self.legacy:
                continue
            chart = self.original(case)[1]["chart"]["input"]
            row = lookup(chart["base_hex"], chart["changed_hex"])
            require(row["header_status"] in {"same_name","variant_spelling"} and
                    not row["external_glyphs"], "Check source glyphs")
            entries[row["pair_key"]] = row
        return dict(edition=witness.FAMILY, volumes=witness.FILES, entries=entries)

    def render(self, case, method):
        require(method in METHODS and case in self.owners, "No such paper")
        if case in self.legacy:
            return paired.verified_paper(self.source, self.legacy[case], method)
        source = self.original(case)[1]
        prose, marker, _ = source["form"]["context"].partition("【六爻排盘】")
        require(marker and prose.strip(), "Cannot separate chart")
        form = dict(context=prose.strip(), questions=source["form"]["questions"])
        native = source["chart"]
        packet = dict(case_id=case, method=method, form=form)
        if method == "liuyao":
            return dict(packet, chart=native)
        inputs = native["input"]
        base, changed = inputs["base_hex"], inputs["changed_hex"]
        facts = yi.rebuild(base, changed, inputs["month_branch"])
        require(facts["moving_positions"] == native["moving_positions"], "Moving lines differ")
        cast = dict(line_order="自初爻至上爻", values=facts["line_values"],
                    evidence="按原盘本卦、之卦和动位回推爻值。")
        calendar = {key:value for key, value in native["calendar"].items()
                    if key not in ("month_element","month_clash","month_union","day_element","day_clash","day_union")}
        if method == "yizhan":
            chart = plate_yizhan(dict(base_hex=base, changed_hex=changed, moving_lines=native["moving_positions"]))
        elif method == "xiaochengtu":
            chart = facts[method]
        else:
            a,b = facts["yilin_pair"]
            proof = read(TEXT)["entries"][f"{a:02}-{b:02}"]
            require([proof["base_hex"],proof["changed_hex"]] == [base, changed] and
                    proof["chapter_row"] == facts["yilin_location"]["chapter_row"], "Passage mismatch")
            chart = {k:proof[k] for k in ("base_hex","changed_hex","king_wen","chapter_row","printed_target",
                                         "reference_passage","original_notes","source_leaf","header_status")}
        return dict(packet, casting=cast, calendar=calendar, chart=chart)

    def freeze(self):
        rows = []
        for rank,case in enumerate(self.roster, 1):
            base, original = self.original(case)
            edition = self.owners[case]
            question, = original["form"]["questions"]
            require(question["id"] == self.groups[edition][case] and not question.get("options"),
                    "Wrong question or unexpected list of options")
            papers = {m:self.render(case,m) for m in METHODS}
            for m,item in papers.items():
                bench.public_only(item)
                require(item["form"]==papers["liuyao"]["form"] and item["form"]["questions"]==[question]
                        and item["method"]==m and item["case_id"]==case, "Inconsistent common form")
            old = self.legacy.get(case, {})
            rows.append(dict(rank=rank, case_id=case, order_sha256=order(case), primary=rank<=100,
                             edition=edition, event_id=self.facts[case], question_id=question["id"],
                             kind=question["kind"], source_sha256=base["sha256"], same_as_paired=bool(old),
                             previous_pilot=old.get("old_pilot_roster"),
                             prior_local_request_or_stream=old.get("local_public_request_or_stream_found"),
                             paper_sha256={m:digest(p) for m,p in papers.items()}))
        return dict(selection_domain=DOMAIN, methods=list(METHODS), rows=rows,
                    commitments=[historical.binding(e) for e in sorted(self.groups)],
                    source_text_sha256=paired.sha(TEXT.read_bytes()))

    def paper(self, case, method):
        plan = read(PLAN)
        row, = (r for r in plan["rows"] if r["case_id"]==case)
        packet = self.render(case, method)
        require(digest(packet)==row["paper_sha256"][method], "Paper digest mismatch")
        return packet


def open_books(league, judge):
    grades, rules = {}, {}
    for edition, questions in league.groups.items():
        link = historical.binding(edition)
        grades.update(historical.historical_grades(judge, link, questions))
        if edition in historical.FOLLOWUPS:
            path = judge/"github_publication"/historical.FOLLOWUPS[edition][0]/"keys.json"
        else:
            path = judge/"github_release"/link["manifest_sha256"]/"holder_key.json"
        source = read(path)
        for case,slot in questions.items():
            rule = source["cases"][case][slot]
            require(rule["field"]==slot and not rule.get("requires_correct_slots"), "Wrong scoring unit")
            rules[case] = rule
    require(len(grades)==102 and sum(grades.values())==73, "Historical cohort mismatch")
    return grades, rules


def reference(league, grades):
    rows = read(PLAN)["rows"]
    chosen = [r for r in rows if r["primary"]]
    require([r["case_id"] for r in chosen]==league.roster[:100], "Wrong fixed cohort")
    return dict(manifest_sha256=paired.sha(PLAN.read_bytes()), method="liuyao", total=len(chosen),
                hits=sum(grades[r["case_id"]] for r in chosen), complete_registry_hits=sum(grades.values()),
                complete_registry_events=len(rows), shared_with_paired=sum(r["same_as_paired"] for r in chosen),
                primary_kinds=Counter(r["kind"] for r in chosen))


def evaluate(league, rules, submissions, decisions=None):
    method = submissions.get("method")
    require(method in METHODS and submissions.get("manifest_sha256")==paired.sha(PLAN.read_bytes()),
            "Wrong study version or method")
    responses = submissions["cases"]
    require(isinstance(responses,dict) and responses.keys()<=set(league.roster[:100]), "Unexpected event")
    if decisions is not None:
        require(decisions.get("submission_sha256")==digest(submissions), "Decisions linked to different submission")
    counts = Counter()
    for row in read(PLAN)["rows"][:100]:
        case = row["case_id"]
        qid = row["question_id"]
        record = responses.get(case, {"status":"missing"})
        require(isinstance(record,dict), "Expected one record")
        state = record.get("status", "completed")
        require(state in {"completed","missing","unsubmitted","abstained","invalid","interrupted",
                          "refused","unknown"}, "Unknown state")
        if state=="completed":
            packet = league.paper(case,method)
            answer = record.get("answers")
            require(record.get("paper_sha256")==row["paper_sha256"][method], "Answer belongs to a different paper")
            if not isinstance(answer,dict) or set(answer)-{qid,"依据"}:
                state = "invalid"
            elif answer.get(qid) in (None,""):
                state = "abstained"
            else:
                rule = rules[case]
                hit = bench.grade_slot(rule,answer,{qid:packet["form"]["questions"][0]})
                if hit is None and decisions:
                    hit = bench.adjudicate(decisions,None,case,qid,answer,rule)
                state = "pending_review" if hit is None else "correct" if hit else "incorrect"
        counts[state]+=1
    pending = sum(counts[k] for k in ("pending_review","unknown","missing","interrupted","unsubmitted"))
    return dict(method=method, total=100, correct=counts["correct"], unresolved=pending,
                accuracy=None if pending else counts["correct"]/100, states=counts)


def check(league, judge=None):
    require(PLAN.read_bytes()==canon(league.freeze()), "Frozen paper set changed")
    info = read(HUMAN)
    require(info["manifest_sha256"]==paired.sha(PLAN.read_bytes()) and info["total"]==100 and
            info["method"]=="liuyao" and info["complete_registry_hits"]==73 and
            71<=info["hits"]<=73 and info["complete_registry_events"]==102, "Wrong human reference")
    if judge:
        grades,rules = open_books(league,judge)
        require(info==reference(league,grades), "Incorrect aggregate")
        def exact(rule):
            if rule["kind"]=="all":
                return {k:exact(v) for k,v in rule["parts"].items()}
            return rule["expected"]
        for method in METHODS:
            answers = {r["case_id"]:dict(paper_sha256=r["paper_sha256"][method],
                       answers={r["question_id"]:exact(rules[r["case_id"]])})
                       for r in read(PLAN)["rows"][:100]}
            sample = dict(method=method,manifest_sha256=info["manifest_sha256"],cases=answers)
            require(evaluate(league,rules,sample)["correct"]==100, "Rule fixture failed")
            answers.pop(league.roster[1])
            answers[league.roster[0]] = dict(status="invalid")
            result = evaluate(league,rules,sample)
            require(result["accuracy"] is None and result["correct"]==98, "Incomplete submission accepted")
    print(json.dumps(dict(info, private_verification=bool(judge)),ensure_ascii=False))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=["freeze","reference","verify","list","paper","score"])
    parser.add_argument("--case")
    parser.add_argument("--method",choices=METHODS)
    parser.add_argument("--section",choices=["form","chart","calendar","casting"])
    for name in ("witness","judge","submission","decisions"):
        parser.add_argument("--"+name,type=Path)
    args = parser.parse_args()
    league = League()
    if args.action=="freeze":
        require(args.witness and not args.judge, "Supply the source edition only")
        write_once(TEXT,league.extracts(args.witness))
        write_once(PLAN,league.freeze())
        print(paired.sha(PLAN.read_bytes()))
    elif args.action=="list":
        print("\n".join(league.roster[:100]))
    elif args.action=="verify":
        if args.witness:
            require(league.extracts(args.witness)==read(TEXT),"Witness extracts differ")
        check(league,args.judge)
    elif args.action=="paper":
        require(args.case in league.roster[:100], "Case outside fixed 100")
        payload = league.paper(args.case,args.method)
        if args.section:
            require(args.section in payload,"Section unavailable for this chart")
            payload = payload[args.section]
        print(json.dumps(payload,ensure_ascii=False))
    else:
        require(args.judge and PLAN.read_bytes()==canon(league.freeze()),"Need matching plan and external records")
        grades,rules = open_books(league,args.judge)
        if args.action=="reference":
            write_once(HUMAN,reference(league,grades))
            print(read(HUMAN))
        else:
            require(args.submission,"Missing response ledger")
            report = evaluate(league,rules,read(args.submission),read(args.decisions) if args.decisions else None)
            print(json.dumps(report,ensure_ascii=False))
