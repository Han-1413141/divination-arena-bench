# v1.4.0 的术数排盘与同案出题

本版在 209 条目录中为 129 条提供了公开可运行程序，共 137 个稳定程序 ID。目录里归为具体术法、观测法或历史类型的 104 条均有至少一个可用入口。另有 12/49 个体系、7/14 个分支、6/14 个步骤及共用规则有直接程序。现代卢恩占已按真实参赛者的投符和可查的释符资料编目，字名与史料另列。各项能力以指定版本为准。[全部条目与分母](../charts/method_support/术数分组目录.md)

### 输入怎样变成可用的盘

| 例子 | 原始资料与程序给出的内容 |
|---|---|
| 中国历占、简帛和民俗 | 以简上实录数字识别数卦，以具名传本的历日、时支、风向或声音计算查表所需位置。逆刺与十二时来占共用写本时沿用同案。相马、太素脉法按版本定位形态记录或古书词目。 [十二种历史资料](../charts/chinese_records_next/README.md) · [相马、太素与人体征兆](../charts/chinese_final_observations/README.md) |
| 朝鲜半岛、日本、中国地方及东南亚 | 越南金钱卜由六次实投排本卦变卦。韩国土亭秘诀查上中下数，巴塔克历占按博物图版定位。日本太占保存神社原载作物刻度。伊班鸟兆、彝族和斯高克伦骨卜使用本地见证的方向、部位及比较规则。 [地区历占](../charts/asia_records_next/README.md) · [鸟兆与骨卜](../charts/regional_final_observations/README.md) |
| 器物与其他地区传统 | 茶占给杯柄相对方位。灵摆读取轨迹及事前约定。米卦按原投数和流派计算。阿拉伯地占按四母图复现十六列，Hakata 依地区顺序读取四片木板，五距骨按整组面值查铭文。 [器物观察](../charts/object_records_next/README.md) · [世界各地原例](../charts/method_support/world_records_next/README.md) · [克雷姆纳距骨](../charts/method_support/astragal_sources.md) |
| 印度占星 | Tājika 可取原载年入时或复算太阳返照。Jaimini 按所选七星法排序。KP 按原问报数或原盘星度给出宿主、子主和对应区间。 [适用版本与校例](../charts/method_support/indic_next_sources.md) |
| 塔罗、铁板神数 | 韦特和马赛分别给出牌名、位序及牌义。西语牌图的显示方向和实体牌正逆位分别登记。铁板可按所核版本读刻、分和条号，原案未给足资料时列出缺项。 [两种塔罗牌义](../charts/reference_cards/README.md) · [铁板等术的输入](../charts/birth_support/README.md) |

组织者用 `chart.py list` 查版本及输入契约，使用 `chart.py build` 出盘、`chart.py query` 查单个字段。受试者只取得已绑定当前事件的资料和只读查询。没有真实抽牌、投掷、方位、地点或历日的案，按具体规则记录缺项。[排盘命令](CHART_CLI.md) · [出卷与同案辅助](METHOD_ASSISTANCE.md)

### 同案比较与独立事件

两份西洋卜问赛事原案各新增一个印度卜问盘，双方共用匿名题号、起问时地、题面和事实评分项。莫斯科原题只给城市，因此用市中心近似坐标。按时地精度扰动，到账案九分盘上升可能是室女或天秤，卷内同时提供两种宫位表。原赛两名西洋卜问选手的答案只归入原方法。两案同属一场比赛，分割样本时整体处理。[两案资料与接口](../benchmarks/prashna_pairs/README.md) · [印度卜问同案出卷](../benchmarks/sampling/prashna_example.json)

此外，有 718 份中国跨术法盘面和日本九案四法的 36 份盘。按术数计准确率时使用相应盘的答卷。计算独立样本量时回到同一事件。整库 211 个题包、248 个计分项按关联事实合并后为 208 个事件组。15 条目录已有断事计分材料，包括同案迁移。其他方法的馆藏物件、校例和软件测试只验证盘面。

另备一份九种原题方法的百项示范卷，排除既有冻结百题所含的 91 案；所得 81 个事件组和 74 个抽样组共 100 项。由各方法的可得样本决定组别大小。工具在合成数据上另跑通 1,000 项，现有真实题量仍为 248 项。[分层抽卷与复现](../benchmarks/sampling/PUBLICATION.md)

### 题源与人类成绩

原始方法分布为六爻 132 案/132 项，奇门 6/29，小雷诺曼 20/22，塔罗 31/41，周易射覆 9/9，大六壬 9/9，西洋卜问 2/2，卢恩 1/3，满月神谕卡 1/1。赛事主卷 139 案/162 项有可复核的第一名答卷。附卷 72 案/86 项保留赛事优胜者、普通读者、事后自述和盘面转写等各自适用条件。波兰语与西班牙语塔罗两卷共新增 10 案/11 项。两份新卷均无冠军同题记录。[赛事首名与分母](../results/human_reference.json) · [附卷及分组条件](../results/international_human_reference.json) · [来源与权利](../LICENSE.md)

原始栏目可在 [Gazeta.pl 塔罗练习](https://forum.gazeta.pl/forum/t,zagadki,46867,Szkolka_Tarota.html)与 [FOROTAROT 练习区](https://www.forotarot.net/foro-ejercicios)查阅。[新增题主关联组](../benchmarks/forms/v14_source_blocks.json)按七名发题人登记。
