# 天机六爻赛事首问附卷

六届原赛各提供一宗新事件，共六个计分项。每宗原题含不止一个问题，本卷只保留原已明问、可独立判定的是非首问。候选先按原盘、原问、榜单、冠军原答和反馈筛选，再按预先登记的明确结论规则评分。保留含糊的原答。每题据原四柱、卦与动爻复排六亲、世应、旬空等信息，并给出原图上的农历月日与辅助标记。[六份题包](../questions/contests/supplements/liuyao-first-question/manifest.json)

原冠军在原赛面对完整的复合题，模型在本卷面对精简的是非首问。六份原冠军答卷来自五个账号。在同一严格判据下，其中四份对首问作出唯一且命中的判断，两份只表倾向，合计 **4/6**，明确承诺结论的覆盖为 **4/6**。恒答“是”可得 **5/6**。六项均据主办方汇录的问事人反馈判定。冠军原赛总分涉及其他问题或论证，本卷只计这个事实项。[分母与条件](../results/international_human_reference.json)

重复担任冠军的账号、与旧题同届的原题都有匿名来源组。排除一个关联案例时，统一出卷器会同时排除与它相连的题包。六案的原盘签名和事件均已与原有 132 个六爻赛事题包逐一比对。这份附卷单列，v1.5 完整赛事主卷为 139 案、162 项，v1.6 恢复的两道整题另入完整主卷。[来源分组](../benchmarks/forms/v15_source_blocks.json)

```text
python -B bench.py --root supplements/liuyao-first-question verify
python -B assist.py paper --method liuyao --case FQ7A555E6312BE
python -B order_check.py --root supplements/liuyao-first-question --case FQ7A555E6312BE --question FQ7A555E6312BEQ --order rotate --decode A
python -B bench.py --root supplements/liuyao-first-question score --method liuyao --include-champion --key /path/to/holder_key.json --answers /path/to/submissions.json
```

公开材料为原创匿名问法、原图可核的事实字段与程序重算盘。原帖、盘图、反馈图、选手答卷和榜单没有取得开放转载授权，均由研究方分开核存。公开档案有被模型记忆的可能，正式测评应使用离线同卷条件。[项目权利说明](../LICENSE.md)

## v1.6 的四柱辅助资料

六道首问原盘都保留年、月、日、时四柱。v1.6 的答题接口按起卦日干列出十神和藏干，辅助题面的摘要见[本版清单](../benchmarks/forms/v16_first_question_inputs.json)。去掉这一栏即可逐案复现 [v1.5 的辅助题面摘要](../benchmarks/forms/v15_first_question_inputs.json)。
