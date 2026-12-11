# 天机六爻整题补卷 field02

这份独立卷有5道整题，来自主办方在2020年举行的4场比赛。题目、还原后的盘、查盘工具和验证脚本均可离线使用，只需 Python 3.10 或更新版本。

| 期次 | 整题内容 | 同期冠军答对 / 可判 |
|---|---|---:|
| 第4期 | 同桌四人输赢；员工现职及调动结果 | 1/2 |
| 第5期 | 牌局输赢及净额 | 0/1 |
| 第6期 | 同桌四人输赢 | 0/1 |
| 第17期 | 研究生考试结果、分差、专业及备考情况 | 0/1 |
| 合计 | 4场，5道整题，3个冠军账号 | **1/5（20%）** |

5题都有当届榜首原答、主办方对同一账号发放的冠军奖励和赛后事实反馈。第4期的岗位调动结论写在原答的下一楼，两楼同属该届冠军。按照赛题所要求的事实整题全对才得分。第17期若接受冠军给出的两点分差范围，成绩变为2/5；正式口径要求人和模型都给一个分数。赛方当年的积分还奖励推断理由，与这里的整题准确率分别保留。尚无模型成绩。

[题卷](edition/manifest.json)供正式出题。[researcher](researcher/)目录仅供研究者核查，含逐案匿名事前原始观测、来源链接、原图指纹和抽样分组。受试进程只传入当前一案的题面或查询返回，不将来源和本说明放入系统提示或上下文。源帖含揭晓，公开可检索，存在训练污染风险。

从题库数量看，和 v1.8、field-v0.1.0 及上一批天机候选卷的146个不同六爻盘比对，5题均不重盘。在本地既有存档中，三道牌局曾化简为问事人个人净输赢；本批恢复原问所需的四人方向或净额，统计历史来源时仍是同三个事件。其余两题是本轮新增整理的整题。本卷不改变原有百题、既有模型答卷或任何旧得分。

## 离线执行

在本目录运行：

```powershell
python verify.py
python engine/bench.py --root edition list --method liuyao
python engine/bench.py --root edition paper --case TF6A9B44579C7B
python engine/bench.py --root edition lookup --case TF6A9B44579C7B --section hexagrams
python engine/bench.py --root edition lookup --case TF6A9B44579C7B --section line --value 3
```

评分册保存在卷外。持有人可替换以下两个路径使用同一引擎评分：

```powershell
python engine/bench.py --root edition score --key "评分端/keys.json" --answers "收件端/answers.json" --method liuyao --include-champion
```

[冻结清单和评分册承诺](freeze.json)固定在本目录，验证只读。原始采集凭据是赛事公开楼主帖、比赛当时提交的原答和事后反馈，未取得独立的牌桌账本、单位人事档案或学校成绩单。[许可范围](RIGHTS.md)说明哪些原件可公开。
