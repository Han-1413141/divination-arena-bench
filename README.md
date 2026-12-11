# Divination Arena Bench · 赛事断事基准

给模型匿名赛题和预排盘，评它能否说对后来发生的事。首版收录天机六爻联赛和龙隐奇门遁甲联赛的 **103 个真实事件、112 个计分项**。首测已固定为 **91 个事件、100 题**，另外 12 案留作扩展。两种术数分别计分。

| 术数 | 全库事件 / 题 | 固定首测事件 / 题 | 当期冠军在首测相同事实上的命中 |
|---|---:|---:|---:|
| 六爻 | 101 / 101 | 89 / 89 | 68/89（76.40%） |
| 奇门遁甲 | 2 / 11 | 2 / 11 | 6/11（54.55%） |

冠军来自各期原赛。其原答按相同事实目标复核，没人重答改写后的公开卷。本版只给事实命中记分。奇门的11项集中在两案，不能按11个独立事件估算比较精度。首发未附在这张卷上完成的模型得分。

## 从这里使用

需要 Python 3.10 或以上，无第三方运行依赖。在仓库根目录运行：

```sh
python -B verify_suite.py
python -B pilot.py verify
python -B pilot.py paper --case XB3F536A6C8
python -B pilot.py lookup --case XB3F536A6C8 --section line --value 2
python -B pilot.py lookup --case LC12 --section palace --value 8
python -B -m unittest discover -s tests -p "test_*.py" -v
```

[首测百题清单](forms/pilot100.json)锁定题号、案例、卷面摘要和固定顺序。每次只交给受试者当前案例。持有私有答案的组织者可用 `python -B pilot.py score --answers answers.json --key holder_key.json` 核分，开放题的双人盲审裁决用 `--decisions` 传入。公开测试附合成样本；真实金标、冠军原答、参赛者身份与模型原始回执不随仓库分发。

这是**公开历史档案的回溯层**。排除了欧洲杯等知名事件、教材原例和已发现的明显反查线索。小众原帖仍可能曾被模型见过，部分也可用关键词找到。全库没有以“未进入训练集”为名义收录的题。

[数据卡](DATA_CARD.md) · [全库分卷索引](editions.json) · [冠军准确率](results/human_reference.json) · [题源与权利](docs/SOURCES_AND_RIGHTS.md) · [记忆风险](docs/MEMORY_RISK.md) · [实测与隔离](docs/RUNNING.md) · [评分细则](docs/EVALUATION.md) · [与其他基准的关系](docs/RELATED_WORK.md)
