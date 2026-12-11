"""Optionally verify only five pre-reveal forum opening posts, without reading answer fields."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
EXPECTED={
"LN372246CC79":(19,15,189813,"606374f45b739141113546a2e45a163dbd67e2af80b0962f9f1470015c513fd8","指定次日的看房者会买下公寓吗；这些人次日会来吗。"),
"LNCC9D66004D":(22,17,207698,"cf01e103cdc9f95c14746ce89a71475f53990ca0001296da7673a6f27bf43168","这个家庭会买这套公寓吗。"),
"LNDE6B63D527":(23,18,208245,"9e233eadc90ca38bb367d8eba621f0f5e051ddd3938bc9624feb3481f109f7a4","另发房产练习，询问次日是否签买房合同；括号提及购买。"),
"LN136E7884A9":(31,21,439553,"e567deb7d5ee4839a80566a527db223200d905cd68449563e8d27e6908cf6a5b","问发题人当天是否收到一笔汇款。"),
"LN86B85DAD49":(34,23,443599,"b40b7b573e2ff23fe96639b019055b8fc56cec57e7407135a206835fe01ba7ac","问发题人是否收到汇款，注明是国际汇款；没有重申第 31 题的当日限定。"),
}
def public_records():
    return [{'case':case,'exercise':num,'url':f'https://spasateli.ucoz.ru/forum/38-642-{page}#post{post}','native_post':post,'question_element_sha256':sha,'question_scope_zh':scope} for case,(num,page,post,sha,scope) in EXPECTED.items()]

def verify(item):
    import bs4
    import requests
    nofragment,anchor=item['url'].split('#')
    resp=requests.get(nofragment,timeout=25);resp.raise_for_status()
    node=bs4.BeautifulSoup(resp.content,'html.parser').select_one(f'#{anchor} .ucoz-forum-post')
    if node is None or hashlib.sha256(str(node).encode()).hexdigest()!=item['question_element_sha256']:
        raise ValueError(item['case'])
    return item['case']
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--live',action='store_true');ap.add_argument('--write',action='store_true');a=ap.parse_args();rows=public_records()
    if a.live:
        with ThreadPoolExecutor(max_workers=3) as ex: print('Verified opening posts:',*ex.map(verify,rows))
    doc=(json.dumps(rows,ensure_ascii=False,indent=2)+'\n').encode()
    if a.write:(HERE/'opening_posts.json').write_bytes(doc)
    elif (HERE/'opening_posts.json').read_bytes()!=doc:raise ValueError('opening_posts.json differs')
