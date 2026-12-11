"""All data and all decisions below are invented for testing the public software."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import bench


def write(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


class SyntheticEdition(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.rows=[]
        self.add("SYN1","liuyao",["Q1","Q2","Q3"],[
            {"id":"Q1","prompt":"合成分类","options":["乙类","甲类"]},
            {"id":"Q2","prompt":"合成开放描述"},
            {"id":"Q3","prompt":"填写两个合成组成部分"}],{"lines":[{"pos":n} for n in range(1,7)]})
        self.add("SYN2","qimen",["Q4","Q_BRANCH"],[
            {"id":"Q4","prompt":"合成路线","options":["北线","南线"]},
            {"id":"Q5","prompt":"北线的终点","options":["松站","竹站"]},
            {"id":"Q6","prompt":"南线的终点","options":["东站","西站"]}],{"palaces":[{"palace":i} for i in range(1,10)]})
        self.add("SYN3","astrology",["Q"],[{"id":"Q","prompt":"合成二元事实"}],{"synthetic":[3,2,1]})
        self.manifest={"case_count":3,"question_count":6,"printed_question_count":7,
                       "methods":{"liuyao":3,"qimen":2,"astrology":1},"cases":self.rows}
        self.publish()
        self.key={"manifest_sha256":self.edition.sha256,"cases":{
            "SYN1":{"Q1":{"kind":"choice","expected":"甲类"},
                    "Q2":{"kind":"open","expected":"合成圆形","aliases":["圆"]},
                    "Q3":{"kind":"all","parts":{"形状":{"expected":"方"},"颜色":{"expected":"蓝"}}}},
            "SYN2":{"Q4":{"kind":"choice","expected":"南线"},
                    "Q_BRANCH":{"kind":"choice","field":"Q6","when":{"Q4":"南线"},"exclusive_fields":["Q5","Q6"],"expected":"东站"}},
            "SYN3":{"Q":{"kind":"exact","expected":"-3"}}}}
        self.answers={"manifest_sha256":self.edition.sha256,"cases":{
            "SYN1":{"answers":{"Q1":"B","Q2":"圆","Q3":{"颜色":"蓝","形状":"方"}}},
            "SYN2":{"answers":{"Q4":"B","Q5":None,"Q6":"A"}},
            "SYN3":{"answers":{"Q":"-3"}}}}

    def add(self,cid,method,slots,qs,chart):
        rel=f"data/{method}/{cid}.json";path=self.root/rel
        write(path,{"case_id":cid,"method":method,"form":{"instructions":"这是软件测试数据","questions":qs},"chart":chart})
        self.rows.append(dict(id=cid,method=method,qids=slots,path=rel,sha256=bench.bytes_hash(path.read_bytes()),question_count=len(slots)))

    def publish(self):
        write(self.root/"manifest.json",self.manifest)
        self.edition=bench.Edition(self.root)

    def scores(self,decisions=None):
        return bench.score(self.edition,self.answers,self.key,decisions)["by_method"]

    def test_single_case_and_lookup(self):
        self.assertEqual(self.edition.verify()["counts"],{"cases":3,"questions":6,"printed":7})
        paper=self.edition.paper("SYN2")
        self.assertEqual(paper["case_id"],"SYN2");self.assertNotIn("qids",paper)
        self.assertEqual(bench.lookup(paper,"palace","坎宫"),{"palace":1})
        self.assertEqual(bench.lookup(self.edition.paper("SYN1"),"line","6")["line"],{"pos":6})
        self.assertEqual(bench.lookup(self.edition.paper("SYN3"),"synthetic"),[3,2,1])
        with self.assertRaises(bench.BenchError):bench.lookup(paper,"../private")
        with self.assertRaises(bench.BenchError):self.edition.paper("../SYN1")

    def test_options_scored_by_content(self):
        self.assertEqual(self.scores()["liuyao"]["correct"],3)
        file=self.root/self.rows[0]["path"];doc=bench.read(file);doc["form"]["questions"][0]["options"].reverse();write(file,doc)
        self.rows[0]["sha256"]=bench.bytes_hash(file.read_bytes());self.publish()
        for x in (self.key,self.answers):x["manifest_sha256"]=self.edition.sha256
        self.assertEqual(self.scores()["liuyao"]["correct"],2)
        self.answers["cases"]["SYN1"]["answers"]["Q1"]="甲类"
        self.assertEqual(self.scores()["liuyao"]["correct"],3)

    def test_wrong_route_and_both_routes(self):
        self.assertEqual(self.scores()["qimen"]["correct"],2)
        q=self.answers["cases"]["SYN2"]["answers"]
        q["Q5"]="B"
        self.assertEqual(self.scores()["qimen"]["correct"],1)
        q["Q4"]="北线"
        self.assertEqual(self.scores()["qimen"]["correct"],0)
        self.assertEqual(self.scores()["qimen"]["opportunities"],2)

    def test_compound_and_signed_numbers(self):
        del self.answers["cases"]["SYN1"]["answers"]["Q3"]["颜色"]
        self.answers["cases"]["SYN3"]["answers"]["Q"]="3"
        self.assertEqual(self.scores()["liuyao"]["correct"],2)
        self.assertEqual(self.scores()["astrology"]["correct"],0)
        self.answers["cases"]["SYN1"]["answers"]["Q3"]="蓝色方块"
        self.assertIsNone(self.scores()["liuyao"]["accuracy"])

    def test_new_open_wording_requires_two_distinct_decisions(self):
        row=self.answers["cases"]["SYN1"]["answers"];row["Q2"]="这是一个合成的新说法"
        report=self.scores()["liuyao"];self.assertEqual(report["pending_review"],1);self.assertIsNone(report["accuracy"])
        rule=dict(self.key["cases"]["SYN1"]["Q2"],field="Q2")
        votes={"manifest_sha256":self.edition.sha256,"cases":{"SYN1":{"Q2":{
            "rule_sha256":bench.digest(rule),"answer_sha256":bench.digest(row),"reviews":[
            {"reviewer":"合成盲审甲","receipt_sha256":"a"*64,"blinded":True,"hit":True},
            {"reviewer":"合成盲审乙","receipt_sha256":"b"*64,"blinded":True,"hit":True}]}}}}
        self.assertEqual(self.scores(votes)["liuyao"]["correct"],3)
        reviews=votes["cases"]["SYN1"]["Q2"]["reviews"];reviews[1]["hit"]=False
        self.assertEqual(self.scores(votes)["liuyao"]["pending_review"],1)
        reviews[1]["reviewer"]=reviews[0]["reviewer"]
        with self.assertRaises(bench.BenchError):self.scores(votes)
        reviews[1]["reviewer"]="乙"; row["Q1"]="A"
        with self.assertRaises(bench.BenchError):self.scores(votes)

    def test_method_denominators_and_missing_cases(self):
        del self.answers["cases"]["SYN2"]
        self.answers["cases"]["SYN3"]={"status":"invalid"}
        reports=self.scores();self.assertEqual(set(reports),{row["method"] for row in self.rows})
        self.assertEqual(reports["qimen"]["unfinished"],2);self.assertIsNone(reports["qimen"]["accuracy"])
        self.assertEqual(reports["astrology"]["accuracy"],0.0)
        self.assertEqual(reports["liuyao"]["accuracy"],1.0)

    def test_partial_champion_evidence_keeps_its_own_denominator(self):
        self.key["cases"]["SYN1"]["Q1"]["champion_hit"]=True
        self.key["cases"]["SYN1"]["Q3"]["champion_hit"]=False
        result=bench.score(self.edition,self.answers,self.key,None,"liuyao",True)["by_method"]["liuyao"]["champion_reference"]
        self.assertEqual((result["correct"],result["covered"],result["opportunities"]),(1,2,3))
        self.assertIsNone(result["accuracy_on_all_matched_source_facts"]);self.assertEqual(result["accuracy_on_covered"],.5)

    def test_calendar_and_plain_numbers_have_explicit_units(self):
        rule={"kind":"calendar_day","expected":"2032-02-29","year":2032}
        self.assertTrue(bench.short_hit("二月二十九日",rule,{}))
        for other in ("三月一日","2031年2月29日","二月二十九日或三月一日","二月底"):
            self.assertFalse(bench.short_hit(other,rule,{}))
        self.assertTrue(bench.short_hit("十二人",{"kind":"integer","expected":12,"units":["人"]},{}))
        self.assertFalse(bench.short_hit("不到十二人",{"kind":"integer","expected":12,"units":["人"]},{}))

    def test_free_response_branch_and_unconfirmed_selector(self):
        options=self.key["cases"]["SYN2"];rules={"Q4":{"field":"Q4","kind":"open","expected":"南线","rejected":["北线"]},
                    "Q_BRANCH":{"field":"Q6","kind":"open","expected":"东站","exclusive_fields":["Q5","Q6"],"requires_correct_slots":["Q4"]}}
        self.key["cases"]["SYN2"]=rules
        a=self.answers["cases"]["SYN2"]["answers"];a.update(Q4="别称",Q5=None,Q6="东站")
        self.assertEqual(self.scores()["qimen"]["pending_review"],2)
        a["Q4"]="北线";self.assertEqual(self.scores()["qimen"]["correct"],0)
        a["Q4"]="南线";self.assertEqual(self.scores()["qimen"]["correct"],2)

    def test_integrity_and_leak_checks(self):
        p=self.root/self.rows[0]["path"];d=bench.read(p);d["gold"]="完全合成的答案";write(p,d)
        with self.assertRaisesRegex(bench.BenchError,"SHA"):self.edition.verify()
        self.rows[0]["sha256"]=bench.bytes_hash(p.read_bytes());self.publish()
        with self.assertRaisesRegex(bench.BenchError,"答案侧"):self.edition.verify()

    def test_group_counts_and_manifest_binding(self):
        self.manifest["methods"]["liuyao"]=4;self.publish()
        with self.assertRaisesRegex(bench.BenchError,"计数不符"):self.edition.verify()
        with self.assertRaisesRegex(bench.BenchError,"未绑定"):self.scores()

    def test_command_in_clean_process_with_no_network(self):
        env={**os.environ,"PYTHONIOENCODING":"utf-8","PYTHONDONTWRITEBYTECODE":"1"}
        expression=("import runpy,sys;"
                    "sys.addaudithook(lambda name,args: (_ for _ in ()).throw(RuntimeError('network-forbidden')) "
                    "if name in ('socket.connect','socket.getaddrinfo','socket.bind') else None);"
                    "runpy.run_path(sys.argv.pop(1),run_name='__main__')")
        cmd=[sys.executable,"-I","-B","-X","utf8","-c",expression,str(Path(bench.__file__).resolve()),"--root",str(self.root)]
        write(self.root/"synthetic-answers.json",self.answers)
        write(self.root/"synthetic-key.json",self.key)
        for args in (["verify"],["paper","--case","SYN1"],["lookup","--case","SYN2","--section","palace","--value","1"],
                     ["score","--method","qimen","--answers","synthetic-answers.json","--key","synthetic-key.json"]):
            r=subprocess.run(cmd+args,cwd=self.root,capture_output=True,env=env,timeout=15)
            self.assertEqual(r.returncode,0,r.stderr);self.assertIsNotNone(json.loads(r.stdout.decode("utf-8")))


if __name__=="__main__":unittest.main()
