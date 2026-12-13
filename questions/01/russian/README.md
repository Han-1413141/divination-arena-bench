# 俄语塔罗实物竞猜

本包保留两宗论坛实物藏物赛的完整四问，以及其中一宗获杯者实际使用的另一副牌。另有三宗遮图竞猜，供缺图条件下的单独诊断。所有模型输入均已包含事前记录的牌阵、牌位、朝向和中文牌义，无需重新抽牌。

| 分卷 | 原赛内容 | 案例 / 计分项 | 同一供盘者在原赛的准确率 |
|---|---|---:|---:|
| [实物藏物](physical/manifest.json) | 杯色与物品、物品类别与造型 | 2 / 4 | 首位完整记牌并给出可判回答的答手合计 0/4 |
| [同轮获杯者原盘](paired-round-reader/manifest.json) | 第一宗实物赛的同样两问，改用另一位答手的五张原牌 | 1 / 2，与上行重合 | 2/2，单轮三位获杯者中获题主肯定的一位 |
| [遮图诊断](photo-archive/manifest.json) | 从文字选项辨认被遮图片 | 3 / 3，单列 | 同一选人规则，合计 0/3 |

没有受试模型成绩。三份分卷都有历史人答记录。原答手能看到赛图及早先发帖，模型只能读到改写的文字提示和原牌。获杯者的选择参考了题主的赛后评价。原赛未公布可核的全场冠军成绩。

## 离线查盘

使用 Python 3.10 或更新版本。把整个 `russian` 文件夹复制到任意位置，进入该文件夹运行下列命令。无需安装依赖、联网、密钥或评分册。

```powershell
python -IB bench.py verify
python -IB bench.py list
python -IB bench.py paper --case RF-3F024C6DDADA
python -IB bench.py lookup --case RF-3F024C6DDADA chart by_question Q1
python -IB bench.py lookup --group cup-reader --case RF-3F024C6DDADA reference by_question Q2 0 cards
python -IB bench.py observation --case RF-E1D3CB99CBF6
python -IB bench.py list --group photo-archive
```

`paper` 输出一案可交给受试模型的全部内容。`lookup` 只读同一份输入，取数时用字段名和从 0 开始的序号。`observation` 供组织者查对短俄文牌名、记载朝向、牌序和题号之间的关系。未记朝向的牌不补正位。一副牌回答两问时，原始观测只存一次。

[总清单](manifest.json)给出每一份题面和观测文件的 SHA-256。[分卷证据](sources/rounds.json)保留原题、发牌和揭晓的核验条件，[人类成绩](sources/human_reference.json)记录分组分母和私有评分册的加盐承诺。正式答题仅向受试进程传入一案的 `paper` 输出，组织端保管个人角色、历史成绩和其他题目。答案、逐题人答与赛图都未发行。完整性检查同时比对文件字节、固定试卷、牌序、题号和同案关系。

[题源、筛选与许可](SOURCES_AND_RIGHTS.md)列出主办方索引、两个栏目、入选分母和再分发范围。
