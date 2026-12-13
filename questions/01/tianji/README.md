# 天机六爻联赛四个整题

这四案来自天机六爻联赛原帖。公开题包保留原问所要求的各项事实，按原问题全部答对计一项。与 v1.8 的 141 个不同六爻盘核对过四柱、本卦、动爻或变卦及原帖题位。已在旧库出现、仅有部分事实可判、两处金额或诉讼经过不一致的其他题位均未编入本卷。

[逐案来源和原图指纹](source_registry.json) · [原盘观测](source_chart_observations.json) · [四案题包](manifest.json) · [评分册承诺和证据分层](handoff.json)

**历史作答成绩分为三层。** 两案有同一届原答或同一账号收到写明冠军、第一名的原生奖励，整题答对 1/2。第 29 期依据当届榜图、站内奖励及跨届账号对照识别原答，整题 0/1。第 22 期依当届具名榜和跨届稳定账号识别，整题 0/1。这四份实际答卷来自三个账号，连同后两层共 1/4，不能将该比例写成四份同等证据强度的冠军答卷成绩。模型尚未作答。

参赛者提交在论坛揭晓之前，有些比赛让参赛者复断旧事。结局依据赛方反馈。题包按能辨认的原盘列出四柱、动爻、旬空、辅星及可得的时地资料，预排的六爻、世应、伏神和月日关系另列。分组同盘查询只开放当前案件。出题人、答手的完整文字与源图没有整件再授权，来源索引属于组织者资料，不能放入受试输入。

在仓库根目录执行以下命令。评分使用本地另行保存的评分册，自由文本依原定内容规则判定。

~~~powershell
python -B bench.py --root field_editions/tianji verify
python -B bench.py --root field_editions/tianji list
python -B bench.py --root field_editions/tianji paper --case <案号>
python -B bench.py --root field_editions/tianji lookup --case <同一案号> --section line --value 1
python -B bench.py --root field_editions/tianji score --method liuyao --key <隔离评分册> --answers <答卷>
~~~
