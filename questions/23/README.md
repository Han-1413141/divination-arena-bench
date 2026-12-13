# 第 23 批 · 71 宗现代断事

[47 宗主卷题源](source_index.json) · [24 宗梅花增补](plum/) · [原始结构化记录](cases.json) · [人工答帖](HUMAN_REFERENCE.md) · [证据和许可](RIGHTS.md)

| 原始术数 | 新增事件 | 结果来源 |
|---|---:|---|
| 梅花易数 | 47 | 23 宗主卷、24 宗多人长帖增补，均有发帖人回报 |
| 现代卢恩 | 11 | 限时问事后的回报 |
| 吉普赛神谕牌，版次未定 | 4 | 问事人公开回报 |
| 斯拉夫刻符 | 2 | 逐枚原名与回报 |
| Symbolon | 2 | 主持人文字揭晓 |
| 吉普赛塔罗 | 2 | 主持人文字揭晓 |
| 印度 KP 报数问事 | 3 | 一宗有反馈前原答，两宗由占者事后记述 |

71 宗共 46 个已识别分组。二、三、四、五选题各 56、9、5、1 宗。数据集登记每宗一次。主卷和增补卷使用独立冻结清单，增补的 24 宗进入[梅花原卦百题](../../benchmarks/study_resources/native_meihua_100/)，按该卷顺序出题。若同时下载两个包，F23P 开头的案号完全重合。

## 给模型的信息

- 主卷的 23 宗梅花易数从原卦再生成 92 份题面，分别为纳甲六爻、小成图、周易动爻、焦氏易林。另按 UTC+8 假设生成 197 份时间起盘资料，含八种方法各 23 份和太乙 13 份。假定时区单列，不能与原录卦混算。
- 21 宗俄文资料逐位提供名称、方向、顺序、中文解释和延伸联想。没有写方向的记录保持 unmarked。新增[40 张斯拉夫刻符索引](rezy_reference/)和[俄中牌义辨析](cardlook/)。只给定读者实际使用的牌或符，不根据回报选牌。
- 三宗 KP 报数原案提供宫头、九曜、星宿主和次主等资料。每案另以制盘所在地和时刻重排印度问占及西方卜问，共 6 份。换盘使用地平上升点，保留原报数上升与重排的区别。具体坐标范围与复核见[星盘核对](astro/chart_check.json)。

主卷合计 342 份，另有 342 份换序卷。增补另给 24 份原盘和 24 份换序卷。每案主卷只计一次。不同题面、假设和顺序分开报告，不累加成新事件。

## 复现

仓库根目录使用 Python 3.12。以下命令从公开资料生成模型所见题面和请求，评分需另置答案。

```sh
python -m pip install -r chart_plugins/requirements.txt
python -X utf8 -B field_round23/verify.py
python -X utf8 -B field_round23/symbols.py slavic_rezy Морена
python -X utf8 -B field_round23/exam.py lookup --case F23-SR-001
python -X utf8 -B field_round23/exam.py paper --case P23C51A --view jyotish_prashna
python -X utf8 -B field_round23/exam.py paper --case F23M001 --view zhouyi_recorded_line --order reordered
python -X utf8 -B field_round23/exam.py request --case F23-RU-001 --provider step --out sample.json
python -X utf8 -B field_round23/exam.py score --case F23-RU-001 --answer A --opening /judge/field23/opening.json
python -X utf8 -B field_round23/exam.py summary --receipts archive/index.json --opening /judge/field23/opening.json
```

[manifest.json](manifest.json) 固定主卷请求和答案承诺。索引包含 manifest_sha256、cohort（field23）、rows。每行记录 provider、case_id、order、request 和 receipt，含换盘时使用清单中的完整 case_id。使用独立进程、独立会话、单轮匿名请求，无附加系统提示、无工具和搜索。来源、原答与答案不进入受试环境。按选项内容评分，以每个方法的计划数为分母，另列换序一致性和收件情况。发布时没有本卷的真实模型成绩。
