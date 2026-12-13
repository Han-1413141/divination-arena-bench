# 同案时刻换盘准确率

每宗现代问事共享一个真实结果，按原始起卦时刻预先排出各法盘面。题干、选项文字和共有历表在该案各法一致。只发送当前方法的盘及其辅助材料。原始盘的术数、地点和历法证据均可核。

| 卷组 | 案例与计分项 | 当事人或原事件组 | 比较条件 |
|---|---:|---:|---|
| four-derived | 100 | 90 | 大六壬、时家奇门、小六壬、梅花年月日时法均按可核时刻程序预排 |
| five-derived | 52 | 49 | 四法均可排，并有通过现有传本核对的太乙时计 |
| four-with-recorded | 108 | 98 | 前四法，另允许同案的大六壬使用所载原课 |
| five-with-recorded | 56 | 53 | 五法，另允许同案的大六壬使用所载原课 |

四组相互重叠。合计为 108 个案例、98 个当事人或事件组。共冻结 488 份主序题面与 189 份换序题面。开放题原样保留。换序卷只旋转可选项，沿用原案。四法和五法组分别有 28 宗及 19 宗也列在公开的早期百题计划，清单可据此分层。该字段记录入选原计划，实际派发和答卷须按模型运行凭证核对。

## 出卷与查盘

在本目录运行 Python 3.10 或更新版本。完整仓库包含[历史原案](../../era_sets/)、[较早的时刻重排](../modern_time_charts/)、[第七批台湾时刻证据](../../../questions/07/taiwan_time/)及[第八批台湾时刻证据](../../../questions/08/taiwan_time/)。可离线重建所有试卷并比对 [SHA-256](manifest.sha256)。同案有原始大六壬课的扩展组在清单按来源标记。第八批按同一当事人跨版合组。两道时间及结果证据受限的 PTT 题仅保留在第八批原卷。

~~~powershell
python -X utf8 -B exam.py verify
python -X utf8 -B exam.py list --cohort four-derived
python -X utf8 -B exam.py paper --cohort four-derived --case F07-PTT-1316232197 --method daliuren --order original
python -X utf8 -B exam.py lookup --cohort five-derived --case TW-KUA-02 --method taiyi --pointer /chart
python -X utf8 -B exam.py choice-content --cohort four-derived --case TW-KUA-03 --method qimen_time --order alternate --question TW-KUA-03 --position 1
~~~

全部术数按相同事实和选项文字交由原案裁判。旧卷含开放问项，沿用原裁判判据。组织者开盲后可调用 exam.py score-summary --judgments <判分状态.json>。文件需注明 manifest_sha256、cohort、method、order、judgments，最后一项为案号到问项状态的映射。已判状态可用 correct、incorrect、partial、abstained、invalid。not_received 与 pending_review 只记录完成程度，含这两种状态时暂不计算完整卷准确率。抽样和置信区间按目录中的 event_group 使用聚类。目前没有此卷的正式模型答卷或人类冠军同卷结果。
