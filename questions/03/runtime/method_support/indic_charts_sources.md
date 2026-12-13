# 印度本命、卜问、择时与七政四余

四种方法都在本地运行。选用出生时、问事时或候选时，应有赛前记录。此模块没有附带断事题、现实结果或冠军成绩。[样例和离线对照](../../../../charts/method_support/indic_fixtures/)中的时刻只用于程序验证，比赛主办方可取用自己的案例。

| 方法标识 | 时刻角色 | 公开程序可给出 |
|---|---|---|
| jyotish_natal | birth | 印度本命盘的九曜、整宫 D1、D9、月宿四足、五支和 120 个 Vimshottari 年内的主运 |
| jyotish_prashna | question | 以原问提出或占者按该流派正式受理的时地排九曜、D1/D9 和五支。按比赛约定选定一种时间定义 |
| jyotish_muhurta | candidate_time | 为每一个赛前指定的候选时刻独立排盘，保留候选时刻身份。程序不从事后结果反选时间 |
| qizheng_siyu | birth | 计算七政与四余的黄经、日行度、十二地支度和月身。可从原件所载命度导出十二宫，从所载二十八宿界导出各曜所属宿及宿内度 |

## 输入、输出与查盘

入口是 `method_support.indic_charts.build(method, inputs)`，输出包含 `method`、`edition` 和 `chart`。所有时地计算可用数字 UTC 偏移，`site_timezone` 可额外给 IANA 时区以核对当时的当地钟表。历史夏令时和地域用什么时制，应在案例材料中说明。时地路由取 1901—2099 公历年、南北纬 65°以内，地点为东经和北纬取正。

```sh
python -X utf8 -m method_support.indic_charts list
python -X utf8 -m method_support.indic_charts jyotish_natal method_support/indic_fixtures/new_delhi.json
python -X utf8 -m method_support.indic_charts qizheng_siyu method_support/indic_fixtures/qizheng_recorded.json
python -X utf8 tests/test_indic_charts.py -v
```

单案按 JSON 字段查阅，无须模型自行换算。下例的 `inputs` 来自当前案的冻结输入。

```python
from method_support.indic_charts import build, lookup

packet = build("jyotish_natal", inputs)
moon = lookup(packet, ["grahas", "Moon"])
first_period = lookup(packet, ["vimshottari", "mahadasha", 0])
```

`computed_from_time_place` 接收 `datetime`、`latitude`、`longitude`、`time_role`。三个印度方法共用星历与分盘公式，起盘时刻的依据不同。印度的 `recorded_degrees` 接收原载恒星黄经 `grahas`、`zodiac="sidereal"`、`house_system="whole_sign"`、`ayanamsa`、`node_type` 与相应角色。每曜至少给 `longitude`，可给 `latitude`、`speed`。可选的 `lagna_deg`、`vara`、`ayanamsa_deg` 分别表示原载上升度、星期与岁差角。未载上升度时宫位留空。若只载一个交点，保留缺项。原盘只写恒星黄道而没有注明岁差版本时可标 `unspecified_in_source`。已给恒星黄经不重复扣岁差。原记录的出处、权限和记录时点应由出题方另存，题面不带能查到答案的链接。

七政的 `recorded_degrees` 接收 `zodiac="tropical"`、`school="moira_node_north_jidu"`、`stars`、`time_role="birth"`。原件须与这个 360 度制及罗计命名相符。仅载部分星位也可录入。命度用 `life_deg_as_recorded`，宿界用依原顺序恰好绕一圈的 `mansion_starts_as_recorded`。两个字段在时地路径也可作为原盘补充。两路均不推断没有给出的命度、二十八宿界、神煞、化曜和限运。七政的 `partial` 说明这些范围；不能用传统命身技法有缺项的盘代替一张证据齐全的比赛原盘。

## 历元与算法版本

- 印度时地盘以地心视黄经与日期真春分点为基准。Lahiri 岁差采用 IAE 修订历元 JD 2435553.5 TT（1956-03-21 00:00 TT），真黄道偏移 23°15′00.658″。独立实现把历元的零点投影为固定 J2000 方向，再用 Astronomy Engine 的 P03 岁差及 IAU 2000B 章动算到日期真黄道。每盘保存使用的历元、模型与实际扣除的岁差。Swiss Ephemeris 的岁差投影和章动模型存在细微差异；另有 Raman、Krishnamurti 及严格以角宿一为零点的派别。本版不将这些派别视为同一重算盘。[历元定义与版本说明](https://www.astro.com/ftp/swisseph/doc/swisseph.htm)
- 平北交点用月球平均升交点多项式，转至日期真黄道；南交点取对宫。九曜按整宫排列，27 宿各 13°20′，每宿四足，每足 3°20′，D9 分段从白羊座依次循环。五支给月日、半月日、日月合度的瑜伽、月宿及日出换日的星期。日轮上缘按海平面标准大气求升起时刻；原课指定其他日出定义时要保留其原记。Vimshottari 大运按原月宿剩余比例给出从出生起的年龄区间，未将传统年数换算成公历日期。
- 七政按相同自由星历给太阳、太阴和五星。采用 Moira 的命名约定，计都取月球瞬时轨道真升交点，罗睺在对宫。月孛取平均远地点，按月轨倾角 5.1453964°投影到黄道。紫炁按 1975-03-13 16:00 UT 黄经 230.5°起算，用 10227.1792 日正行一周。四余分别注明模型，紫炁为该流派的约定点。命度与宿界仅接受同一盘的原载数值。[Moira 公布的四余与宿界取法](https://xunq.chat/qizheng/licenses.html)；[固定版本及轨道参数](https://github.com/Horace-Maxwell/Moira_APP_MacOS_ARM/tree/cef5425283a330c41db8860d0153ff9f53dba969)；[月球平交点和远近地点的公开公式](https://github.com/soniakeys/meeus/blob/master/v3/moonposition/moonposition.go)。

- 卜问保留十二整宫的[传统宫主对应](https://www.rarebooksocietyofindia.org/book_archive/196174216674_10152023817701675.pdf#page=46)，列各宫主的落座、落宫与顺逆，给出上升主星及月亮落宫。占哪个宫要看原题，本接口不替占者指定。
- 择时根据[南印度民历常用的星期次序](https://vinaymangal.com/wisdom/panchang/rahu-kaal/)把当地日出至日落平分八段，列出 Rahu、Yamaganda、Gulika 三段的起讫和候选时刻是否在内。表中取候选时刻所在民用日期的白昼，夜间标在白昼之外。没有实录日出日落的录盘保留空值。三段是各候选的公开历法资料，程序不据此给出成败答案。

## 来源与分发范围

采用仓库已有的 [Astronomy Engine 2.1.19](https://github.com/cosinekitty/astronomy) 和[随库 MIT 许可](world_vendor/ASTRONOMY_ENGINE_LICENSE.txt)，Python 文件 SHA-256 为 `5f3a17c0b14290d084eeb0d29b00b3139cd1703a8d30fa5eb141398a24719261`。本模块使用原库的公开坐标转换与地平事件函数；读取固定版本的章动数值以将月球平均轨道元素换到日期真黄道。无需安装可执行扩展，也无需网络获取数据。

本项目编写的排盘流程和输入输出代码适用项目 [LICENSE.md](../LICENSE.md)。本版没有分发 Swiss Ephemeris、Moira Java、第三方星历文件、官网图文、参赛者资料或选手答案。对照文件中的数值是构建方在指定时刻计算并抽取的数学结果；外部网页只引用检验所需的日期、星位和历日事实。

六组时地向量分别选在 1901、1956、1995、2000、2024 和 2099 年。印度 54 个星位、6 个上升点和 6 个岁差数值与本地 Swiss Ephemeris / Moshier 的标准 Lahiri 比较。七政四余 66 个星位与本地 Moira 原生输出比较。1995 年的原载宿界和命度另核 11 曜归宿及 12 宫名。在 [2000 年 1 月 1 日新德里公开日出盘](https://www.astrologydivine.com/1-january-2000-daily-panchang?country=India&lat=28.6139&lon=77.1025&place=New+Delhi%2C+Delhi%2C+IN)核验九曜及上升点的角分值，[印度民历](https://shreesaketpanchang.com/home/panchang?mydate=01%2F01%2F2000)另核五支。这些时刻的误差不构成整个年代区间的误差上界。

