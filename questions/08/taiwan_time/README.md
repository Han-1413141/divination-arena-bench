# 台湾 PTT 原盘和同案时刻卷

本批有 19 宗现代实占。17 宗能对到独立原问、原文字盘、事前回复或同题解盘和后来反馈，按同一个事实问题进入四法百题。其中 12 宗另有太乙盘。另两宗原样单列。钥匙案只按最后公开回报时是否找到计分。求职月份题留有作者的录取月份反馈，但缺少能核清它和原起卦先后的具体日期。

根据原图记载的公历时刻和四柱，用 UTC+08:00 自排大六壬、时家奇门、小六壬和梅花年月日时法，共 76 份。加太乙 12 份，总计 88 份时刻盘。19 案所载本卦、变卦与逐爻动静交叉核验后复排纳甲六爻。复排包括宫卦、六亲、伏神和爻间关系。原盘的所有附加神煞和版式没有逐项复核。原起卦与问事时刻用于排盘，发帖和回帖时间用于核对材料先后。

前一版的一宗 PTT 案与本批同一当事人。卷内有 11 个当事人组，跨版归属随[研究索引](index.json)记录。同一事件多次起卦和同一题转引已去重。结局依据为考生、求职者或原代问者的回报。原帖链接和结构化原始卦识别字段供研究者查验。

~~~powershell
python -X utf8 -B field_round8/taiwan_time/paper.py verify
python -X utf8 -B field_round8/taiwan_time/paper.py list
python -X utf8 -B field_round8/taiwan_time/paper.py paper --case F08-PTT-01 --method liuyao
python -X utf8 -B field_round8/taiwan_time/paper.py lookup --case F08-PTT-01 --method daliuren --field reference_calendar
python -X utf8 -B field_round8/taiwan_time/paper.py score --case F08-PTT-01 --method qimen_time --order alternate --opening <裁判开启.json> --choice A
~~~

原序和换序共用选择文字与事实。评分承诺先绑定 19 项事实答案和 88 份时刻盘，六爻盘另由总索引的文件摘要绑定，共用同题答案。选择结果留在裁判端，不进入出卷或查盘过程。[原始本变与动爻](original_hexagrams.json) · [原法目录](native_index.json) · [答案承诺](new_case_commitment.json) · [PTT 使用者条款](https://www.ptt.cc/index.ua.html)
