# Divination Arena Bench · 赛事断事基准

v1.1.0 收录天机六爻联赛和龙隐奇门联赛的 **138 个真实事件、161 个可判对错的事实项**。本次新增 35 个事件、49 个事实项。给模型的材料是匿名赛前问题、程序预排的盘和本案可查的信息。按术数分别计算结果准确率。

| 原赛事所用术数 | 独立事件 | 计分项 | 冠军同一事实命中 | 固定百题中的冠军命中 |
|---|---:|---:|---:|---:|
| 六爻 | 132 | 132 | 90/132（68.18%） | 68/89（76.40%） |
| 奇门遁甲 | 6 | 29 | 13/29（44.83%） | 6/11（54.55%） |

固定首测为 91 个事件、100 个计分项。新版新增原案和迁移盘均留在首测之外。冠军数据按其赛前原答与赛后结果逐项核对；并列冠军的取法、题意收窄及严格计分条件见[数据卡](DATA_CARD.md)。

## 相同事件可以怎样换盘

原赛中有 132 个事件具备用其他方法排盘的原始资料。已生成 9 种规则版本的 **718 份同案题盘**。每份沿用原事件编号、问题和事实答案。原赛冠军只在原方法下作答，九种迁移条件均无同法冠军成绩。

| 同案排盘方法 | 可答事件数 |
|---|---:|
| 周易卦爻占 | 132 |
| 小成图 | 132 |
| 焦氏易林 | 132 |
| 梅花易数·成卦单动爻 | 56 |
| 梅花易数·时间起卦 | 52 |
| 大六壬 | 51 |
| 小六壬 | 52 |
| 时家奇门·拆补转盘 | 51 |
| 太乙时计 | 60 |

[同案迁移与十神查询](docs/CHART_TRANSFERS.md) · [公开排盘程序](rules/README.md) · [各方法分卷](paired/index.json) · [题量明细](results/coverage.json) · [怎样增加赛事原案](docs/ADDING_CASES.md)

## 从这里使用

出卷、查盘、评分和从原卦复算使用 Python 3.10 或以上，无第三方依赖。另用公历时刻转农历时才需要 lunar_python 1.4.8。在仓库根目录运行下列命令。

```sh
python -B verify_suite.py
python -B rules/rebuild.py verify
python -B pilot.py verify
python -B paired.py verify
python -B pair_coverage.py liuyao meihua_single --counts-only
python -B paired.py paper --method xiaochengtu --case XB3F536A6C8
python -B paired.py lookup --method yizhan --case XB3F536A6C8 --section ten_gods
python -B pilot.py paper --case XB3F536A6C8
python -B pilot.py lookup --case XB3F536A6C8 --section line --value 2
python -B pilot.py lookup --case LC12 --section palace --value 8
python -B -m unittest discover -s tests -p "test_*.py" -v
```

[首测百题清单](forms/pilot100.json)锁定题号、案例、卷面摘要和固定顺序。每次只交给受试者当前案例。持有私有答案的组织者可用 `python -B pilot.py score --answers answers.json --key holder_key.json` 核分，开放题的双人盲审裁决用 `--decisions` 传入。公开测试附合成样本；真实金标、冠军原答、参赛者身份与模型原始回执不随仓库分发。

这是**公开历史档案的回溯层**。排除了欧洲杯等知名事件、教材原例和已发现的明显反查线索。小众原帖仍可能曾被模型见过，部分也可用关键词找到。全库没有以“未进入训练集”为名义收录的题。

[数据卡](DATA_CARD.md) · [全库分卷索引](editions.json) · [冠军准确率](results/human_reference.json) · [题源与权利](docs/SOURCES_AND_RIGHTS.md) · [记忆风险](docs/MEMORY_RISK.md) · [实测与隔离](docs/RUNNING.md) · [评分细则](docs/EVALUATION.md) · [与其他基准的关系](docs/RELATED_WORK.md)
