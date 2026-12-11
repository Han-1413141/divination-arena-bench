# 天机综合论卦联赛 · 两道失物整题

本卷恢复了 2020 年第 19 期和第 25 期各自的第三道整题。两个案例均未公开可跨帖比对的问事人身份，来源分别给出了不同日期、不同卦盘的失物事件。每宗一题，共 2 个整题计分项。两题各有主办方发布的原盘、赛前提交的答复和赛后转述的当事人反馈。第 19 期的揭晓记录位于原帖楼中楼。

| 冠军身份凭证 | 题数 | 按本卷整题标准答对 |
|---|---:|---:|
| 当届榜单及同账号当届状元奖赏 | 1 | 0/1 |
| 当届榜单及跨届同账号改名记录 | 1 | 1/1 |
| 合计 | 2 | 1/2（50%） |

答对率只评价这两名当届榜首在上述两题的表现。全部应答字段均按事实答对才计 1 分，不单独计算理由分。这两人由赛事全轮积分选出。样本都属寻失物；本版未运行模型。

## 隔离与排盘

[两份单元及清单](edition/manifest.json)只包含重写后的匿名题面、结构化卦盘与查询表。原图可见的年月日时干支、本卦、变卦、动爻、六神、世应、伏神及神煞都有记录。公历及分钟能从原图读出的一题附有六十日干支表；另一张原图的日期被遮盖，保留图上可辨的四柱。模型无须自行推历或排爻。

[逐题来源](researcher/source_registry.json)、[原始观测与程序推导](researcher/initial_observations.json)、[事件和人类选手分组](researcher/groups.json)供研究人员赛后复核。第三方原站同时有原题及揭晓，来源目录、既往成绩、答卷和评分册均不得进入被试进程。公开网页已有收录机会，无法排除训练污染。

[重合检查](researcher/overlap.json)覆盖 v1.8、field-v0.1.0 的四宗天机赛题及一宗煮茶卦、field-v0.2.0 的五宗天机赛题，以及社区卷的 52 个原生六爻案例。共比对 11 份六爻清单、203 条卦盘记录，两题均无相同六字段原盘。重复清单项不能当作不同事件。两题也没有与之前 9 个天机整题来源编号重合。问事人身份未公开，无法依据帐号跨站排查改盘重述。[其他中文比赛渠道](researcher/other_contests_screen.json)另列未纳入原因。

## 离线使用

将整个目录复制到本地。Python 3 环境下，以下命令从本目录执行。

```powershell
python -B verify.py
python -B engine/bench.py --root edition paper --case TC0E7BBA1F89D3
python -B engine/bench.py --root edition lookup --case TC0E7BBA1F89D3 --section hexagrams
python -B engine/bench.py --root edition lookup --case TC0E7BBA1F89D3 --section line --value 3
python -B engine/bench.py --root edition lookup --case TC0E7BBA1F89D3 --section day_cycle
python -B engine/bench.py --root edition score --method liuyao --key <隔离评分册> --answers <盲态答卷>
```

出卷和查盘只需公开目录。计分使用版本绑定的私有评分册；遇到未登记的等义表述可按引擎要求提交两名独立审阅者的盲审结果。[冻结记录](freeze.json)含题卷摘要及加盐的评分册承诺。[离线验证回执](verification.json)记录两次出卷、两次卦象查询及十二次逐爻查询。
