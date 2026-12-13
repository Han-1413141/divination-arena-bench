"""Offline fixtures for the knowledge track; no API call or external judge."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json

from exam import Bank, LETTERS, ORDERS, HERE, TRACK, canon, read, require, sha, trial
import score


def rejects(func):
    try:
        func()
    except (ValueError,KeyError,TypeError,FileNotFoundError):
        return
    raise AssertionError("Unexpected acceptance")


def response(provider,nonce,text):
    model=trial.MODEL_IDS[provider][0]
    def frame(packet):
        return b"data: "+canon(packet)+b"\n"
    if provider=="astra":
        final=dict(id=nonce,model=model,status="completed",output=[{
            "type":"message","role":"assistant","content":[{"type":"output_text","text":text}]}])
        return (frame(dict(type="response.output_text.delta",delta=text))+
                frame(dict(type="response.completed",response=final)))
    final={"id":nonce,"model":model,"choices":[{"index":0,"delta":{"content":text},"finish_reason":"stop"}]}
    return frame(final)+b"data: [DONE]\n\n"


def smoke(bank):
    seen=set()
    for i in bank.cases:
        original = bank.paper(i,"main")
        swapped = bank.paper(i,"reordered")
        assert set(original)==set(swapped)=={"question","options"}
        assert original["question"]==swapped["question"] and set(original["options"].values())==set(swapped["options"].values())
        assert all(original["options"][k]!=swapped["options"][k] for k in LETTERS)
        for order in ORDERS:
            opts=bank.paper(i,order)["options"]
            target=original["options"]["A"]
            selected=next(k for k,v in opts.items() if v==target)
            texts=[]
            for provider in trial.PROVIDERS:
                wire=bank.request(i,order,provider)
                assert sha(wire) not in seen
                seen.add(sha(wire))
                env=json.loads(wire)
                assert not set(env)&{"instructions","tools","previous_response_id","conversation","metadata"}
                messages=env.get("input",env.get("messages"))
                assert [m["role"] for m in messages]==["user"]
                content=messages[0]["content"]
                text=content if isinstance(content,str) else content[0]["text"]
                assert "://" not in text and i not in text and bank.sources[i]["source_group"] not in text
                assert json.loads(text.split("\n",1)[1])==bank.paper(i,order)
                texts.append(text)
                raw=response(provider,"offline-"+str(len(seen)),json.dumps({"choice":selected},ensure_ascii=False))
                recovered=score.recover(bank,i,order,provider,wire,raw)
                assert recovered["option_content"]==target
            assert len(set(texts))==1
    assert len(seen)==len(bank.index)*len(trial.PROVIDERS)
    for provider in trial.PROVIDERS:
        i=next(iter(bank.cases))
        wire=bank.request(i,"main",provider)
        def decode(text):
            return score.recover(bank,i,"main",provider,wire,response(provider,"offline",text))
        assert decode('{"choice":"A","choice":"B"}')["state"]=="invalid_format"
        assert decode('{"choice":"A","why":false}')["state"]=="invalid_format"
        assert decode("A、B")["state"]=="invalid_choice" and decode("弃答")["state"]=="abstained"
        assert decode(bank.paper(i,"main")["options"]["B"])["option_letter"]=="B"
        raw=response(provider,"synthetic","A")
        rejects(lambda:score.recover(bank,i,"reordered",provider,wire,raw))
        for bad in (raw[:-10],raw.replace(trial.MODEL_IDS[provider][0].encode(),b"wrong-model"),
                    b"data: {",b"",raw+raw):
            assert score.recover(bank,i,"main",provider,wire,bad)["state"] not in score.FINAL


def archive_test(bank,method):
    with TemporaryDirectory() as td:
        folder=Path(td)
        ids=sorted(i for i,r in bank.cases.items() if r["method"]==method)
        index=folder/"index.json"
        rows=[]
        contents={}
        for i in ids:
            contents[i]=bank.paper(i,"main")["options"]["A"]
            for order in ORDERS:
                stem=i+"-"+order
                req=bank.request(i,order,"astra")
                answer="弃答" if i==ids[0] else contents[i]
                raw=response("astra",stem,answer)
                (folder/(stem+".in")).write_bytes(req)
                (folder/(stem+".sse")).write_bytes(raw)
                rows.append(dict(case_id=i,order=order,request=stem+".in",receipt=stem+".sse",
                                 request_sha256=sha(req),receipt_sha256=sha(raw)))
        data=dict(track=TRACK,manifest_sha256=bank.manifest,method=method,provider="astra",
                  attempt="first",orders=list(ORDERS),rows=rows)
        def inspect(**changes):
            index.write_bytes(canon({**data,**changes}))
            _,_,result=score.inventory(bank,index)
            return score.score_orders(bank,result,contents)
        expected=inspect()
        assert expected["main"]["correct"]==len(ids)-1 and expected["main"]["accuracy"]==(len(ids)-1)/len(ids)
        assert expected["stability"]["rate"]==1 and expected["stability"]["both_correct"]==len(ids)-1
        assert inspect(rows=rows[1:])["main"]["accuracy"] is None
        rejects(lambda:inspect(rows=rows+rows[:1]))
        rejects(lambda:inspect(attempt="supplement"))
        rejects(lambda:inspect(track="outcome"))
        rejects(lambda:inspect(rows=[dict(rows[0],receipt="../out")]))
        rejects(lambda:inspect(rows=[dict(rows[0],receipt=rows[1]["receipt"],
                                        receipt_sha256=rows[1]["receipt_sha256"]),rows[1]]))
        (folder/rows[0]["receipt"]).write_bytes(b"changed")
        rejects(inspect)
        rejects(lambda:score.opening(index,bank))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--opening",type=Path)
    args=parser.parse_args()
    bank=Bank().bind()
    smoke(bank)
    for method in sorted(bank.protocol['methods']):
        archive_test(bank,method)
    if args.opening:
        gold=score.opening(args.opening,bank)
        require(score.controls(bank,gold)==read(HERE/"baselines.json"),"Different baseline measurements")
    print("Knowledge fixtures only:",len(bank.cases),"questions,",len(bank.index),"forms,",
          len(trial.PROVIDERS)*len(bank.index),"requests. Private commitment checked:",bool(args.opening))


if __name__=="__main__":
    main()
