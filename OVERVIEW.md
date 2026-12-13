# 按术数找原盘、题卷和人类成绩

现代实占按已核到的同案合并，共 **2,214 宗事件**，37 个原始术数标签中有 **16 个达到百宗**。另有 **476 道知识题**，分属 12 个知识科目。两类成绩分开报告。

最新两卷为[现代实占 field-v0.44.0](field_round44/) 与[知识卷 knowledge-v0.5.0](knowledge/edition5/)。

## 现代实占

同一事件在原始记录中用过多种术数的有 8 宗。各行合计 2,222 个术数与事件的组合。换序、换算法和同一问题的其他回答均不增加事件数。按已知的同人、同场或同一活动分组后，可独立抽样的组数还会减少。

原盘数按题源标注，包括事前留档、题主事后回报和作者回顾等不同证据。原始术数标签保留牌系和起法的区别。下表的百题链接指已专门整理的卷，空栏可按标签查分批原卷。原题版本、可比条件、具体盲测题量和授权见各卷说明。

| 原始术数 | 检索标签 | 事件数 | 距百宗 | 固定百题 |
|---|---|---:|---:|---|
| 塔罗 | `tarot` | 205 | 0 | [百题卷](study_resources/native_tarot_100/) |
| 纳甲六爻 | `liuyao` | 184 | 0 | [百题卷](study_resources/tianji_strict_100/) |
| 卢恩符文 | `runes` | 149 | 0 | — |
| 签占 | `lot_oracle` | 135 | 0 | [百题卷](study_resources/native_lots_100/) |
| 易占 | `yizhan` | 132 | 0 | [百题卷](study_resources/native_yi_100/) |
| 小雷诺曼 | `petit_lenormand` | 121 | 0 | [百题卷](study_resources/native_lenormand/) |
| 奇门遁甲 | `qimen` | 115 | 0 | [百题卷](study_resources/clock_matched_v2/) |
| 大六壬 | `daliuren` | 113 | 0 | [百题卷](study_resources/daliuren_100/) |
| 法式普通纸牌 | `french_cartomancy` | 110 | 0 | [百题卷](field_round30/) |
| Vera Sibilla | `vera_sibilla` | 108 | 0 | [百题卷](study_resources/native_sibilla_100/) |
| 金口诀 | `jinkoujue` | 107 | 0 | [百题卷](study_resources/native_jinkou_100/) |
| 印度 KP 报数问事 | `kp_prashna` | 107 | 0 | [百题卷](field_round44/) |
| 西班牙纸牌 | `baraja_espanola` | 104 | 0 | [百题卷](field_round38/) |
| 梅花易数 | `meihua` | 104 | 0 | [百题卷](study_resources/native_meihua_100/) |
| 测字 | `wordtell` | 103 | 0 | [百题卷](study_resources/native_wordtell_100/) |
| 西洋卜问占星 | `western_horary` | 100 | 0 | [百题卷](study_resources/native_western_100/) |
| 占星骰子 | `astrology_dice` | 62 | 38 | — |
| 基珀牌 | `kipper` | 62 | 38 | — |
| 地占（按地区分卷） | `is.raml` | 31 | 69 | — |
| 皙墨星标射覆 | `ximo_star_marker_shefu` | 12 | 88 | — |
| 那不勒斯牌 | `napoletane` | 11 | 89 | — |
| 江氏小六壬 | `xiaoliuren_jiang` | 11 | 89 | — |
| 吉普赛神谕牌（版次未定） | `tsyganskiy_orakul_unspecified_edition` | 8 | 92 | — |
| Symbolon | `symbolon` | 6 | 94 | — |
| 诸葛神数 | `zhuge_shenshu` | 4 | 96 | — |
| 太乙时计 | `taiyi_hourly` | 3 | 97 | — |
| The Abandoned Oracle | `abandoned_oracle` | 2 | 98 | — |
| 印度卜问占星 | `jyotish_prashna` | 2 | 98 | — |
| 吕祖太极生生 | `luzu_taiji_shengsheng` | 2 | 98 | — |
| 斯拉夫刻符 | `slavic_rezy` | 2 | 98 | — |
| 阿尔泰女巫神谕牌 | `altai_witch_oracle` | 1 | 99 | — |
| Corti d’Amore | `corti_damore` | 1 | 99 | — |
| Facile Sibilla 地方版 | `facile_sibilla_regionale` | 1 | 99 | — |
| 其他神谕牌 | `oracle_cards` | 1 | 99 | — |
| 皮亚琴察牌 | `piacentine` | 1 | 99 | — |
| 小六壬扩展六宫 | `xiaoliuren_extended_six_palaces` | 1 | 99 | — |
| 小六壬报数 | `xiaoliuren_number_cast` | 1 | 99 | — |

[逐宗公开登记](docs/modern100/registry/events.jsonl) · [各批净增](docs/modern100/registry/counts.json) · [年代与原始资料](era_sets/) · [出卷和同案复排](study_resources/) · [完整版本记录](RELEASE_HISTORY.md)

在仓库根目录运行下列命令。查询只输出事件号、原案号、版本、证据层及公开记录位置。旧卷缺少证据层或行号时保留空值，可按案号查分卷。查询和查看题源限研究侧使用。

```sh
python -X utf8 -B overview.py --method kp_prashna --limit 3
python -X utf8 -B overview.py --event CF-E01
python -X utf8 -B overview.py
```

## 可以怎样比较准确率

1. [天机六爻固定百题](study_resources/tianji_strict_100/)的历届冠军同题命中 71/100。[同一范围内的完整可比池](docs/modern100/HUMAN_REFERENCE.md)为 73/102。四法同案试验只给六爻条件标注原赛冠军率。
2. [大六壬射覆](field_round39/)保留首答者与题主揭晓，[法式纸牌](field_round30/)保留可判定的问事回复，[卢恩工作坊](field_round34/)按场次优胜者作答条件分层。这三类人答分开统计。
3. [早期混合百题](raw_data/field_sources/legacy_pilot/)中有 94 道现代问事。gpt-6.2-astra/max 命中 52/94（55.32%），其中纳甲 33/62、易占 8/16、梅花 11/16。另 6 道诊断题不进分母。此卷与上述冠军百题的选题和作答条件不同。

同案试验按同一个事实比较原盘、程序重排或删去盘面的条件，逐法给出正确数与分母。同一人、原盘或原帖群组应整体留出。正式盲测只向受试模型提供当次题面及该卷允许的查盘资料。

## 独立知识卷

知识题按指定版本的来源分组。每题的主序与换序只计一道。表内组数按各卷协议计算，跨卷复用典籍时还应按书目检查泄漏。

| 版本 | 科目与题数 | 题数 | 卷内来源组 |
|---|---|---:|---:|
| [knowledge-v0.1.0](knowledge/edition1/) | 纳甲六爻 36、西洋卜问占星 40、周易 40 | 116 | 86 |
| [knowledge-v0.2.0](knowledge/edition2/) | 塔罗 40、西方地占 40 | 80 | 34 |
| [knowledge-v0.3.0](knowledge/edition3/) | 大六壬 40、梅花易数 40、奇门遁甲 40 | 120 | 81 |
| [knowledge-v0.4.0](knowledge/edition4/) | 金口诀 40、测字 40 | 80 | 59 |
| [knowledge-v0.5.0](knowledge/edition5/) | 灵棋经 40、太乙数 40 | 80 | 59 |

[题源与授权](LICENSE.md) · [相关论文和基准](docs/RELATED_WORK.md) · [数据卡](DATA_CARD.md)

本页由 `overview.py --write` 从现代登记表和各卷公开题库生成。
