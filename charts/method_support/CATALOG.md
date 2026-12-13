# 按术数查资料、工具与可评分赛事

[术数适配目录](catalog.json)把“需要什么输入”“能预排哪些字段”和“已有多少真实赛题”列在同一条目。按 `name_index[].name` 检索，再用匹配的 `id` 查 `entries`。同一字面名称可以属于多个传统。查询“铁板神数”可见田园派首条数的计算、八刻原卦录入和原始条文查找各自所需的资料。问事四柱、出生四柱、比赛开始时刻及投具结果各有用途，应按原案确定。

[按门类浏览覆盖与全部条目](术数分组目录.md)

| 字段 | 可查内容 |
|---|---|
| `id / name / parent_id / kind / entry_class` | 稳定编号、显示名、上位条目、性质和类别。术法、流派、典籍、共用历算、程序步骤、应用与待考术名分别标记。 |
| `name_index[].role` | `registered_name` 为登记名，`documented_alias` 为已确认异称。`book_or_text`、`subschool`、`step_or_rule`、`application_or_object` 分别标明书名、流派、程序与用途。`search_term` 和 `regional_or_related` 只作检索。 |
| `required_inputs / input_profile / input_reuse` | 取得原始资料时应保留的内容、输入类型、同案其他术法能否复用。本层记录描述门类，具体参数见该方法的接口。 |
| `prepared_fields / field_scope` | 有计算或录入程序时给出该版本的盘面字段。只有采集方案的条目标为 `collection_specification`，用来准备资料。 |
| `interpretive_material` | 可供本案判断的词表、盘位、历法、传本说明或事前实录。赛前提供的材料须得到授权并适用于本版。 |
| `accuracy_task / scored_sets` | 前者写可以独立判定的问法，后者逐份登记实际已有的题卷、方法条件及计分项。空数组表示当前没有发行题。 |
| `bibliographic_evidence / sources` | `specific_source` 表示有该术名、器物、传本或接口版本的专题来源；`classification_only` 只可追溯到其所属大类。每条链接另标它支持的范围。 |
| `local_interface_ids / public_interface_ids` | 分别列原研究环境的版本和本发行树可运行的版本。旧研究接口的规则、输入和限制在 `interfaces`；公开入口的版本、能力和检查位置在 `published_interfaces`。同一 ID 有多个实现时保留 `additional_routes`。 |
| `public_preparation / case_view_routes` | 逐个给出公开程序实际接收哪些输入、输出能力及范围。已有赛事盘查询另列，避免把按案读盘算作可从任意材料排盘。 |
| `coverage` | 条目、名称登记、程序键、能出题的类目、有人类冠军参照的类目和各分卷计分机会，各用本身的分母。 |

## 如何读题量

- `original` 来自[独立原赛分卷](../../questions/contests/editions.json)。`human.champion_correct / champion_covered` 是原赛冠军答对本版所问同一事实的数量。
- `paired` 来自[同案盘清单](../../benchmarks/paired/index.json)。按不同术法或同一术法的不同起盘条件分别统计。相同事件重复出现时沿用同一题号。新方法的人类冠军参照为空。
- `supplement` 来自[附卷登记](../../questions/contests/supplements.json)，保留原牌阵是否共用、人类是否为普通参与者、是否缺少原图等实际条件。题包和物件按[原簇](../../benchmarks/forms/supplement_clusters.json)去重。
- `jp_views` 来自[日本射覆分盘](../../benchmarks/jp_views/manifest.json)。本层为附卷同一批物件的不同排盘口径，和该附卷的原始题包共用事件。

总目录供编题者和研究者查阅，包含馆藏链接与汇总信息。组织者向模型提供已绑定方法和案号的题包，冻结资料由单案查询入口读取。目录中的原书校例、藏品、测试夹具及全部可能组合仅用作规则依据。实际准确率只从已判分的真人或模型作答产生。

## 查大六壬与西洋卜问的实题

| 发行方法 ID | 题源及盘面 | 用于比较的人答 |
|---|---|---|
| [`daliuren_recorded`](../../questions/contests/supplements/daliuren-recorded/manifest.json) | 元亨利贞国际站 9 案 9 项。使用题主刊出的四课、三传、天盘、地盘和十二天将，保留与复排程序不同的原盘记录。原附件未随卷发行。 | 每案第一份可以判定且早于揭晓的回答，合计 3/9。论坛未设冠军，答者使用何种方法也未全部说明。 |
| [`daliuren`](../../benchmarks/paired/daliuren/manifest.json) | 51 案 51 项，从其他赛事的同一事件按指定时刻重排大六壬盘。 | 原赛事未提供这些大六壬盘对应的冠军答卷。 |
| [`western_horary`](../../questions/contests/supplements/western-horary/manifest.json) | 莫斯科同一届 AstroPro 卜问赛的 2 案 2 项。按原问时刻、市中心位置重建。赛方没有公布宫制，卷内并列 Regiomontanus 和 Placidus 两盘。 | 第二名和第三名各答中 1/2。第一名空缺。 |

用下列命令查询。输目录编号 `cn.liuren` 或中文“大六壬”可看这一术法的全部条件。输发行方法 ID 时，`matching_scored_sets` 另列这个 ID 的题量和盘面来源。程序生成新盘的范围见 `interfaces`，只查已冻结题盘的入口见 `case_view_routes`。目录供组织者查看，正式答题只向受试开放指定单案。

```console
python method_intake.py describe daliuren_recorded
python method_intake.py describe western_horary
```

## v1.3 新版排盘的适用资料

| 方法 | 可预排的内容及实际输入 |
|---|---|
| 印度本命、卜问、择时占星 | 三个接口分别接收出生、问时和候选时刻。依 Lahiri 恒星黄道及此版宫制排九曜、D1/D9、月宿和历法资料。本命另给大运余额，卜问给十二宫主、月亮与上升主星，择时按当地白昼八段给三类时段。 |
| 七政四余 | 可由本版星历输出十一曜黄经和运动。原盘给足宿界与命度时，可分别补出相应宿度、宫位；只具备一般历时的案按已有字段处理。 |
| 占察木轮 | 读取同一次问占实投的轮面。按三个阶段分别保留原次序、计数、查对应轮相。第三组所取经文有独立授权说明。 |
| 五音姓利 | 用本案采用的姓音或传本可核的例姓，查五行、方位及生克。只有角音收录了所据本八将六对，异归另记。 |
| 六壬神课金口诀 | 用原案的日干支、时支、地分和月将排人元、贵神、将神、地分。地分必须有原始资料。校例中与传本所载不同的字段单列。 |

以上七个接口使用原来的术数编号。程序校例及古本核对不会增加独立赛题。新增两份附卷各自有本节上方列明的人答条件，完整结果及原卷摘要见[国际附卷人答记录](../../results/international_human_reference.json)。[星历与参考资料](indic_charts_sources.md) · [木轮经文、五姓宅法及金口诀的权利说明](../chinese_special_v13/RIGHTS.md)

## 编目依据与适用边界

中国部分逐门对照《汉书·艺文志》六门、《四库全书总目》正文及存目七属和台湾国图分类法290至299十类。按传统另登记东巴、水书、蒙古、藏地、日本、朝鲜半岛、南亚、西亚、欧洲、美洲、非洲及太平洋地区的方法。本次能逐项确认的是已登记的文献、流派和实物记录；地方口传、新发现文献以及同名异法仍可增订。[《汉书》术数略](https://zh.wikisource.org/wiki/漢書/卷030) · [《四库全书》子部](https://zh.wikisource.org/zh-hant/四庫全書/子部) · [台湾国图分类法](https://catweb.ncl.edu.tw/class2007/b10_200.pdf#page=28)

例如《大唐开元占经》支持星占文献的定位，明代通书支持择日本的定位。两类文献都可用于核版本与字段。伊法双列签形、玛雅种子占、阿赞德摩板与库巴摩擦占分别登记原资料；相似器物可以有不同读法。[《大唐开元占经》](https://www.loc.gov/item/2021666403/) · [明代通书](https://www.loc.gov/resource/lcnclscd.2012402919/) · [UNESCO 伊法](https://ich.unesco.org/en/RL/ifa-divination-system-00146) · [库巴摩擦占馆藏](https://africa.si.edu/collection/object/nmafa_98-15-7)

新增美洲与大洋洲来源包括因努肩胛骨占及毛利 niu。遗存、田野照片及现代译文权利分别属于相应持有人。这里链接出处、记录可核的输入与资料类型。实际赛题另行核定输入、揭晓、参加者身份、图像使用和授权范围。[因努教育机构的民族志](https://innueducation.ca/wp-content/uploads/2022/11/The-Innu_Armitage-1.pdf#page=41) · [新西兰国家图书馆 niu](https://natlib.govt.nz/librarians/nga-upoko-tukutuku/niu) · [发行权利说明](../../LICENSE.md)

## 更新与检查

在发行仓库根目录运行以下命令。只需 Python 标准库。第一行读取发行目录中登记的各层卷目与接口，检查 ID 归属、名称关联、跨法冠军隔离、来源范围和摘要。第二行可在合法取得新的卷目或接口后刷新目录。研究数据持有人还可用第三行从 202 条基础登记及 68 个研究版接口重新编目。

```console
python -B method_support/build_catalog.py --check
python -B method_support/build_catalog.py
python -B method_support/build_catalog.py --research-root PATH_TO_RESEARCH_PROJECT
```
