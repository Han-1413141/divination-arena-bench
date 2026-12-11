# Divination Arena Bench · 赛事断事基准

v1.5.0 收录 **223 个案例题包、261 个计分项**，按相关事件合并为 **220 个事件组**。其中完整赛事主卷有 139 案、162 项，19 份附卷有 84 案、99 项。本次新增两卷。六宗西非地占生活问事共七项，按原问时限核对的普通读者命中 3/3，覆盖 3/7。六届天机赛事各取一个是非首问，原冠军按明确结论评分为 4/6。[西非地占](docs/WEST_AFRICAN_GEOMANCY.md) · [天机六爻首问](docs/LIUYAO_FIRST_QUESTION.md) · [数据卡](DATA_CARD.md)

[西洋卜问应期档案](archives/horary-timing/README.md)单列 8 个原问和 1 个改编案例，采用 CC BY 4.0，另行统计。

[统一离线排盘](docs/CHART_CLI.md)接受已登记版本的原始观测。[多术数出卷器](sampling/PUBLICATION.md)按证据等级、术数和完整事件组抽取固定数量的计分项。已从原固定百题以外的材料编出一份九术百题示例。程序的千项规模检验使用合成数据。

[各术数的单案自动辅助](docs/METHOD_ASSISTANCE.md) · [术数目录](method_support/catalog.json) · [牌义资料](reference_cards/README.md) · [已验证的排盘程序](chart_plugins/public_registry.json)

v1.3 也公开了七个此前仅在研究目录内可用的入口。印度本命、卜问和择时均按相应时刻预排，七政四余的命度及宿界依原件给定。占察木轮可按原投结果索引 189 条轮相，金口诀可对照原载四位，五姓宅法提供已核姓音及方位。各门的输入精度、可计算部分及版本依据见[印度星盘与七政四余](method_support/indic_charts_sources.md)和[中国三法说明](chinese_special_v13/README.md)。

### 赛事卷

| 原赛方法 | 案例 | 计分项 | 原赛第一名在对应事实上的命中 | 固定首测中的命中 |
|---|---:|---:|---:|---:|
| 六爻 | 132 | 132 | 90/132（68.18%） | 68/89 |
| 奇门遁甲 | 6 | 29 | 13/29（44.83%） | 6/11 |
| 小雷诺曼 | 1 | 1 | 1/1 | 未纳入 |

[固定首测](forms/pilot100.json)仍是 91 案、100 个计分项。v1.2.0 新增的小雷诺曼赛事题由题主明确点名第一名；另有一名答者同样命中。1/1 只描述这一题。奇门有两道印出的后续问题择一计分，所以全套赛事卷印出 163 问、计 162 项。[赛事清单](editions.json) · [赛事人类成绩](results/human_reference.json)

### 按历史作答条件分别使用附卷

| 附卷 | 案例 / 计分项 | 人类参照 |
|---|---:|---|
| 小雷诺曼，早期共用牌阵 | 2 / 2 | 两案能够明确判定的公开回答分别为 1/4、5/6 |
| 小雷诺曼，后期共用牌阵 | 15 / 17 | 在同等题情下，55 次参与者作答有 21 次整案全对；逐问为 24/64 |
| 小雷诺曼，另外两场统一牌阵 | 2 / 2 | 普通答者分别为 1/4、4/4 |
| 塔罗，三张光盘竞猜 | 1 / 3 | 当轮冠军 2/3；模型用文字转写及冠军自抽牌 |
| 塔罗，屋内藏物赛 | 1 / 1 | 按本研究的精确藏处判据，原赛优胜者 0/1 |
| 塔罗，两场个人抽牌 | 2 / 2 | 两位被选答者各 0/1；其他人的牌与这两份试卷不同 |
| 俄语周年赛和会员赛，自抽牌或符文 | 10 / 19 | 周年赛总冠军 3/6，会员赛冠军 5/8，指定并列冠军 3/5 |
| 俄语实物比赛，当轮获杯或最接近者 | 5 / 5 | 获杯者 3/4，被评为描述最接近者 0/1 |
| 俄语生活与实物练习，普通参与者 | 4 / 4 | 原场有图 0/2，文字题 0/2。含一份满月神谕卡原牌 |
| 日本周易实物射覆 | 9 / 9 | 三名普通参与者，每场取一份原答，5/9 |
| 元亨利贞大六壬射覆 | 9 / 9 | 每帖首份可判定的揭晓前回答合计 3/9，来自 6 个账号 |
| 塔罗，西班牙语与波兰语的共用牌阵 | 10 / 11 | 西班牙语首答者 2/6，波兰语首答者 1/5 |
| 法语西非地占，问事人反馈 | 6 / 7 | 原问时限命中 3/3，覆盖 3/7。纳入家属随访改问后为 4/4，覆盖 4/7 |
| 天机六爻，原复合题的独立首问 | 6 / 6 | 六份冠军原答按明确结论计 4/6，恒答“是”为 5/6 |
| 莫斯科西洋卜问赛事 | 2 / 2 | 第一名空缺，第二名和第三名各自 1/2。按结局与应期等事实重新判分 |

84 份附卷题包归入 81 个事件组。新收的大六壬九案分属三位题主（7、1、1案），两道西洋卜问题来自同届赛事；可按[案源分组](forms/v13_source_blocks.json)复核。后期雷诺曼中同一出题者的房产题或汇款题分别合组。日本九次活动另有[同案四法视图](jp_views/README.md)，不会增加事件数。附卷分别记录普通答者、赛方点名者和赛后按明确事实重评的优胜者，不能把各行加成一项冠军正确率。本版新增题没有随包发布模型成绩。

[附卷清单](supplements.json) · [大六壬与西洋卜问的题源及条件](docs/V13_EVENT_SOURCES.md) · [国际档案与比较条件](docs/INTERNATIONAL_SOURCES.md) · [附卷人类分子和分母](results/international_human_reference.json)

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
python -B verify_supplements.py
python -B bench.py --root supplements/daliuren-recorded list
python -B assist.py paper --method western_horary --case AH8A50D28C
python -B bench.py --root supplements/lenormand-late list
python -B bench.py --root supplements/jp-shooting verify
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

[完整适配范围与同案迁移](docs/V14_RELEASE.md)列出 v1.4 的 137 个程序 ID 的适用范围、可运行的版本和赛事成绩条件。v1.5 新增西非地占排盘程序，现有 138 个公开程序 ID。
