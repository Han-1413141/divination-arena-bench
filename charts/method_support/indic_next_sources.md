# Tājika 年盘、Jaimini 七征象星和 KP 星宿子主

三个方法只使用已登记的时地或原盘数值。它们分别占用独立的方法标识，不自动继承印度本命、卜问或择时的题量和成绩。以下原例仅供验算，不能计入事实预测准确率。

| 方法标识 | 原始材料 | 程序给模型的字段 |
|---|---|---|
| `tajika_annual` | 出生时地、经过的完整周年数、返照地点及当时的 UTC 偏移。原书另载年入时的，采用实录模式 | 返照 UTC 和当地时刻，出生与返照太阳的角度差，两个上升点，返照九曜的黄经、落座及整宫位置，十二整宫，Muntha 所在星座、宫位、主星与主星落宫 |
| `jaimini_chara_karaka7` | 出生时地，或带岁差版本的原盘七曜恒星黄经 | 七曜宫内度数、按度数降序的七种征象星职、各曜落入的九分盘星座，以及最高度数者的 Karakamsha |
| `kp_star_sub` | 原问实际报数；原盘的恒星黄经；或有据的时地、当次 KP 岁差角与交点取法 | 星座及宫主星、月宿及宿主、子主、子区起讫与报数区间。时地路由给七曜、两交点及上升点；已记载的宫头可独立录入查询 |

## 离线使用

```sh
python -X utf8 -m method_support.indic_next list
python -X utf8 -m method_support.indic_next tajika_annual method_support/indic_next_fixtures/annual_charak.json
python -X utf8 -m method_support.indic_next jaimini_chara_karaka7 method_support/indic_next_fixtures/jaimini_manual.json
python -X utf8 -m method_support.indic_next kp_star_sub method_support/indic_next_fixtures/kp_recorded.json
python -X utf8 -m method_support.indic_next kp_star_sub method_support/indic_next_fixtures/kp_j2000.json
python -X utf8 tests/test_indic_next.py -v
```

`build(method, inputs)` 排单案，`lookup(packet, path)` 在该盘内查字段。例如可查 `["muntha","lord"]`、`["karakas",0]` 或 `["points","Cusp1","sub_lord"]`。报数模式示例为 `{"mode":"recorded_horary_number","time_role":"numbered_question","horary_number":150}`。程序没有投数或随机生成输入的步骤。方位坐标取东经、北纬为正。适用时地范围沿用公开印度星历的 1901—2099 公历年、南北纬 65°以内。

## Tājika 的历法与原例

参考 [Balabhadra《Hāyanaratna》校译本](https://wellcomecollection.org/works/xtr24m57)及[第五章第一节的梵文释例](https://www.wisdomlib.org/hinduism/book/hayanaratna-the-jewel-of-annual-astrology/d/doc1500929.html)。书载每过一整年，从出生上升星座顺行一个星座求 Muntha。不同注家还讨论度数和不同宫制，本版只推出 Muntha 星座和返照图中的整宫位置，不给它附会上升度数。没有计算年主、十六种组合、分期或吉凶。

[K. S. Charak《A Textbook of Varshaphala》第三、四章](https://storage.yandexcloud.net/j108/library/l2nnkwz1/K.S._Charak_-_A_Textbook_of_Varshaphala.pdf#page=21)载 1944 年孟买出生、1984 年返照一例。使用书中注明的印度标准时 07:11，原书脚注另列出生地当时的战时 08:11。书中用常数表得到当地 1984-08-20 13:17:29。本程序的 `published_return_instant` 重排该时，七曜黄经与书载度数逐项相差不到 0.06°，上升差约 0.0132°。Muntha 为射手座，落返照第二整宫。书载两交点的度数与程序均值交点之差约 0.33°，未把这两点算入七曜吻合数。书中其余宫头按其宫法，此接口只给整宫位置。

`exact_lahiri_solar_return` 在相应周年附近，按固定的 Lahiri 恒星黄道求解太阳与出生时同度的瞬间。它与原书表算各有独立输出，不把只求得日期的记录冒充精确钟点。这个例子的精确解为当地 13:18:39，较书载时晚约 70 秒；独立用 Swiss Ephemeris/Moshier 标准 Lahiri 求解得 13:18:22.75，两程序相差约 16.53 秒。两者的星历与岁差算法不同。返照地可选出生地或原案记录的返照地。后一路必须提供坐标及当时偏移，不能用住址猜测。两地采用何种规则应由出题人随题源登记。

## Jaimini 的版本与原例

[Suryanarain Rao 译、B. V. Raman 校订的《Jaimini Sūtras》第一章第一足](https://www.vedische-astrologie-schule.de/index_htm_files/Jaimini%20Sutras%20gegliedert.pdf#page=8)区别七曜与加入罗睺的八星取法，并讨论同度的处理。本入口只用日月和五星，比较各自黄经在本星座内的度数。最高至最低按 Atma、Amatya、Bhratri、Matri、Putra、Gnati、Dara 顺序配职，不设独立父星角色。定位最高度数者所在的九分盘星座。若原载精度下同度，程序拒绝强分名次。未验证的八星、并职递补、Arudha、Argala、大运和解读均未实现。

[Iranganti Rangacharya《A Manual of Jaimini Astrology》第三章的示例](https://www.manuallib.com/download/2023-10-20/Sri%20Hayagriva%20Kavacha%20Jnanamrita%20-%20A%20Manual%20of%20Jaimini%20Astrology%20%28Made%20Easy%29.pdf#page=31)给出七曜宫内度数。按该组数值，七职依次为火、金、土、日、水、木、月；原文列明六职，水星的第五职由已列七曜与规则确定。另取[新德里 1990-08-15 10:30 的公开计算例](https://nakshtratak.com/en/calculators/jaimini)，其注明采用 Swiss Ephemeris 和 Lahiri。按本地自由星历重排，七个名次全同，七个宫内度数的最大差小于 0.025°。本命星座数据须先有明确黄道，录盘模块不替原书选择岁差流派。

## KP 的星宿、子主与报数

[K. S. Krishnamurti《Horary Astrology》有关子主的原说明](https://storage.yandexcloud.net/j108/library/3sf9ydin/K.S._Krishnamurti_-_Horary_Astrology_Krishnamurti_Padhdhati_Advanced_Stellar_System.pdf#page=53)规定每宿 13°20′，九子区以 Vimshottari 年数 7、20、6、10、7、18、16、19、17 对 120 的比例分配，从该宿的主星开始。程序用整数角秒计算每段起讫，边界归向后段。27 宿共有 243 个子区，其中六段跨星座，再分为 249 个报数段。一个子区跨界后，两部分的子主相同，星座主和报数编号会变化。

[《Progeny and Romance》原载 Nativity No. 3，印刷页 8—9](https://astrofoxx.wordpress.com/wp-content/uploads/2018/11/k-p-progeny-romance.pdf)用星曜和第一宫头的原记度数检验。本版录入九曜与第一宫头共十项，十项的宿主和子主均与原表吻合。原盘注明 KP 岁差 22°33′，没有另注明命名版本。样例只列检验所需数值，未复制该人的身份、家庭经历或预测。另用[编号 150 的公开计算例](https://gokkubbe.org/ogren/kp-horary)核对报数段起点为天蝎 5°26′40″。

核对了两张可公开查阅的完整表，仓库只保留摘要和差异编号。[JyotishPortal 的 249 段对照表](https://jyotishportal.com/KPResource/KP1-249.aspx)有 241 行的编号、两界、宿主和子主完全一致，其余八行对应四处相邻端点。[KP Astrology 的编号表](https://kpastrology.com/Dasha%20Degrees%20table%201-249.pdf)有 248 行的起点、编号及星座主、宿主、子主均一致，差异为编号 116。两份表的差异编号无交集，每一编号的起点和两层主星在至少一份外部表得到支持。没有照抄电子表的差异来改写比例规则。

原载恒星黄经采用 `longitudes_arcsec`，数值为从白羊座零度起的整数角秒。已给恒星黄经不会再扣一次岁差。时地计算必须给出该时刻已有依据的 KP 岁差角秒与平/真交点约定，输出明确保留所用数值。J2000 例把独立 Swiss Ephemeris 的 Krishnamurti 岁差取到整角秒 85523，八个自由星历与独立数值的误差均小于 0.006°。本版不从出生年份估算 KP 岁差，不把 Lahiri 换名，也不声称能按 Placidus 宫表自动得到十二宫头。完整 KP 论断所需的宫主、代表关系和应期须另外实现。

## 分发与复用

模块由项目编写，复用项目已随库提供的 [Astronomy Engine 及 MIT 许可](world_vendor/ASTRONOMY_ENGINE_LICENSE.txt)、`indic_charts` 的 Lahiri 历元和坐标转换。[项目权利说明](../../LICENSE.md)适用于本项目代码。没有分发现代译本、排版及图片、商业星历、第三方完整表或原作者解读。独立比较使用列明的少量数学事实及程序自行计算的数值，网页可访问不等于授权转载。三门原例均未作为断事题，也未产生模型或冠军成绩。

