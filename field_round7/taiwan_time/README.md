# 台湾原盘与同案时刻换盘

从台湾 PTT 文字盘恢复了 **两宗新题的纳甲六爻原盘**。公务员考试和面试录取各计一问。两宗均附同期的盘面及同主题的晚期反馈，结果依据为发帖人回报。另有 3 道已发旧题补齐时刻换盘，其中 TW-KUA-02 与 TW-KUA-03 同属一位问事人，做抽样、误差估计或拆分数据时放在同组。

[原始文字盘的结构化观测](original_observations.json)记录原载公历时刻、六爻本变、动爻、六兽、纳甲、伏神、世应和原载附项。[研究目录](index.json)记录原帖、反馈位置、当事人分组和各盘指纹。原帖本卦与变卦按初爻到上爻录入，两个动爻位置与阴阳差异吻合，四柱和原载日旬空与历盘复算一致。

五宗使用原盘公历时刻核对四柱后，得到大六壬、时家奇门、小六壬和梅花年月日时法各 5 份。TW-KUA-02 另有通过十字段校核的太乙时计盘。重排采用原盘时刻及 UTC+08:00，干支日按现有历法模块的 23 时换日边界。新题另有本组六爻原盘 2 份。旧版的三道六爻原盘和原人答仍见[第四批台湾卷](../../field_round4/taiwan/)。冠军对照为零。

~~~powershell
python -X utf8 -B paper.py verify
python -X utf8 -B verify.py
python -X utf8 -B paper.py list
python -X utf8 -B paper.py paper --case F07-PTT-1316232197 --method liuyao
python -X utf8 -B paper.py lookup --case TW-KUA-02 --method taiyi
python -X utf8 -B paper.py lookup --case TW-KUA-02 --method taiyi --field reference_calendar
~~~

换序参数为 --order alternate，只改变选项顺序。两道新题使用[独立答案承诺](new_case_commitment.json)，可用上一级的 score.py --group taiwan-new 判分。旧题仍按第四批原评分承诺。提交给模型的是单案题面及可核历表。研究目录、链接、反馈和精确公历钟点保存在组织者一侧。
