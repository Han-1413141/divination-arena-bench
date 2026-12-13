# 梅花易数单动爻现代百题

100 个不同现代原案，各保留原卷的第一个可计分问项。来源包括天机六爻 43 案、现代社区实占 35 案、日本公开射覆档案 21 案，以及[事前登记后揭晓的日本射覆](../../../questions/04/japan/) 1 案。它们原有 103 个计分项。三个次问保存在原版，每个事件在本卷只答一次。

本卷使用观察到的本卦和唯一动爻，随题提供变卦、互卦、体卦、用卦、五行关系及能从原盘确定的月令。原盘未给月令时保留缺项。台湾和天机源案采用原卷已核的换盘。日本新案从答手当时公布的鼎卦初动恢复，复算得到火天大有，与冻结原盘结果一致。它们是同一原案下的梅花读法。原作者选用的术数、旧成绩、揭晓与原始记录仍归各自分卷。这里暂无正式的梅花同盘人答成绩或模型成绩。

## 单案出卷和查盘

Python 3.10+，使用该仓库的冻结题面和已审算法，出卷及复验均离线。在仓库根目录运行。

~~~powershell
python -X utf8 -B study_resources/modern_meihua_100/exam.py verify
python -X utf8 -B study_resources/modern_meihua_100/exam.py list
python -X utf8 -B study_resources/modern_meihua_100/exam.py paper --case YZ-K804F2
python -X utf8 -B study_resources/modern_meihua_100/exam.py paper --case YZ-K804F2 --order alternate
python -X utf8 -B study_resources/modern_meihua_100/exam.py lookup --case YZ-K804F2 --pointer /chart/roles
~~~

[清单](manifest.json)包含来源和两种顺序的题面指纹，[SHA-256](manifest.sha256)绑定整卷。只交付 `paper` 的单案结果给受试者，查盘限制在该案字段。55 道选择题另冻结一份轮换选项的检查卷。其余 45 道是开放题。换序卷按原事件和内容计分，并单独报告准确率。

## 评分

判分以原版外置答案和评分规则为准。按清单的 source_release、source_group、case_id 和 question_id 找原案及原问。对显示位置作答的模型，用以下命令先解析出选项内容。

~~~powershell
python -X utf8 -B study_resources/modern_meihua_100/exam.py choice-content --case YZ-K804F2 --order alternate --position 1
~~~

组织者把已按原卷内容规则判定的结果写到外置 JSON，记录 manifest_sha256、order（original 或 alternate）和 case_states（案号到裁决状态）。允许的状态是 correct、incorrect、partial、abstained、invalid、pending_review、not_received。完整命中才计答对。仍有待判或未收时，只显示已确认正确数与覆盖，固定分母准确率留空。不同来源组的结果同时分列。

~~~powershell
python -X utf8 -B study_resources/modern_meihua_100/exam.py score-summary --judgments <裁判记录.json>
~~~

[原六爻换盘索引与许可](../../paired/) · [实占附卷及体用](../../../questions/02/) · [日本档案的梅花原始盘](../hexagram_views_by_source/) · [古今资料及许可](../../../docs/era/SOURCES_AND_RIGHTS.md)
