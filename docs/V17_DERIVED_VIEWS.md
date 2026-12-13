# v1.7 的同案派生盘与西洋卜问三宫制

单案辅助中，六个西非地占原案可以选择原盘 `is.raml`、西方十五图 `western_15` 或伊斯兰十六图 `islamic_16`。原有两宗及 Astroland 七宗西洋卜问均可在原盘 `western_horary` 与印度盘 `jyotish_prashna` 之间选择。下列命令只显示所选原案。模型查询函数绑定该次选定的案号和术数，仅接受当前题包字段路径。

~~~sh
python -B assist.py paper --case EV-C87D6A52B4 --method western_15
python -B assist.py lookup --case EV-D065984EFF --method islamic_16 --order rotated '["chart","figures",15,"marks"]'
python -B assist.py paper --case AH47DC9E12 --method jyotish_prashna
python -B assist.py lookup --case AH47DC9E12 --method jyotish_prashna '["form","questions",0]'
~~~

两种地占的 `--order primary` 为默认的原选项顺序，`--order rotated` 为另行冻结的换序条件。案例 EV-D065984EFF 的伊斯兰盘第十六图按顶至底顺序为 `[2,1,1,2]`。以原配对构盘器重算后，十五图、十六图及其换序版的完整盘面、题干、选项次序均与单案辅助一致。原有两宗印度卜问为开放问答，没有可互换的选项。各视图保留其自身的字段释义、规则和来源条件。原赛人类使用这些派生方法的得分未见记录。

[出卷方式与新旧卷核验](../benchmarks/sampling/README.md) · [地占原盘与来源](../benchmarks/geomancy_pairs/README.md) · [印度卜问换盘条件](../benchmarks/prashna_pairs/README.md)

## Astroland 的七宗西洋卜问

两宗事前问卜、五宗问卜结果已由发帖者掌握的封题练习均保留三个宫制。原盘和查盘可直接取出 Regiomontanus、Placidus、EqualAsc 各自的宫头、宫主星与行星落宫。例如在仓库根目录运行以下命令，读取事前问卜 HW123CBEFEE 在等宫制下的第七宫。

~~~sh
python -B assist.py lookup --case HW123CBEFEE --method western_horary '["reference","分宫与落宫","EqualAsc","7"]'
python -B assist.py lookup --case HW123CBEFEE --method western_horary '["chart","时间地点精度与落宫"]'
~~~

每案还提供时间、经度和纬度在记录精度内变化的 27 个组合所对应的落宫变化。

同一来源层内，按匿名发帖人整组抽取。两层间有一位发帖人重合；将其任何一案作为已发案号排除时，同人的四案会一并移出候选。七个匿名案号对应七件记录的事件。发帖人有时转录别人的问题，记录里另行区分发帖人、当事人和历史答复者。十二宗未取得可比历史答卷的普通事后档案单独列存，不能通过这里的默认题库抽取。

七宗 Astroland 案例同时提供印度问盘。每案可查九曜、整宫本命盘 D1、九分盘 D9、月宿和时地精度变化结果。命令 `python -B assist.py paper --case HW197D49688 --method jyotish_prashna` 输出完整的退款案预排盘和原题。十二宗独立档案的印度盘见[同案清单](../benchmarks/horary_prashna_v17/README.md)。
