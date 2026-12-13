# 西方术数的排盘、资料和实测范围

比赛案例 EV-EA6646BBC5 的三问已生成[逐项查符表](../../../../charts/method_support/world_fixtures/runes_EV-EA6646BBC5_lookup.json)。三问分别保留7、5、7个候选选项与对应投符，共19次、13种符名。9次有明确逆位，10次未标方向。查符表不读取评委文件，也没有为材料指定最佳符文。三问同属一个案例。其他方法的题量和成绩按对应的冻结卷另计。

## 占星与卜问占星

western_natal、western_horary、western_electional、western_mundane、western_sport 分别要求出生、占问、候选时刻、已记录事件、开赛时刻，time_role 字段依次取 birth、question、candidate_time、documented_event、kickoff。同一时地的黄经可共用，各术数的原问和用时不能互换。只知比赛开球时刻不能据此生成卜问盘。

**给出时地时**，输入含日期、时刻和UTC偏移的 datetime、东经为正的 longitude、北纬为正的 latitude、time_role 和 house_system。程序离线计算地心热带黄道七曜、黄纬、日行度及顺逆、上升与天顶、十二宫头、按黄经分宫、传统守护星、21对星体角距及最接近的五大相位。采用当日真黄道，日行度以时刻前后各0.01日的黄经作中心差分。可选 Regiomontanus 和 whole_sign。此版接受公历1900至2100年、南北纬65度以内。只知日期、时区不明或出生钟点不详的案例不会自动补时辰。

**有原盘度数时**，输入 time_role、zodiac（本版取 tropical）和 planets。行星字段可给 longitude、原载 latitude 和 speed。给出 cusps 需要同时给 house_system，宫制以原书为准。角点可填 angles.asc 与 angles.mc。十二宫按黄经半开区间，恰在宫头归入新宫。相位返回全部已知两星角距；默认统一容许度6°可用 orb_degrees 修改，属于基准查询约定。相位趋近或离开按该时刻相对速度判定，不推演换座与以后是否成相。

- [William Lilly 1647年本，Wellcome Collection](https://wellcomecollection.org/works/s7z7c46y)。[卷一第一章](https://theemeraldtablet.com/books/lilly-christian-astrology-1647/book-1-chapter-1/)给出每个星座30度及传统相位算例，双子10度至狮子10度为六合。[1644年商船卜问，原书第162页](https://benebellwen.com/wp-content/uploads/2014/06/william-lilly-christian-astrology-all-three-books.pdf#page=96)载上升巨蟹11°23′。本库只取此项已核角点作[录盘示例](../../../../charts/method_support/world_fixtures/lilly_1644_partial.json)，没有补齐其他度数，也没有把作者断语计为比赛答案。
- [剑桥大学 Casebooks 项目的 Regiomontanus 分宫示意](https://casebooks.lib.cam.ac.uk/data/astrology-in-the-casebooks.pdf#page=2)说明天赤道等分点和地平南北点的几何关系。程序自行求各分宫大圆与黄道的交点。整宫制从上升所在星座0度起，每个星座顺排一宫。
- [Astronomy Engine 2.1.19](https://pypi.org/project/astronomy-engine/2.1.19/)采用 MIT 许可。[未修改的 Python 源码](world_vendor/astronomy_engine.py)和[原许可](world_vendor/ASTRONOMY_ENGINE_LICENSE.txt)随库提供，无需联网安装。原始 PyPI wheel 的 SHA-256 为 232ba7dd2bbf42225c48be6721b676e8c6c079dbd4588d2781dfa68adcb6f67f，校验后提取 astronomy/astronomy.py，内容哈希为 5f3a17c0b14290d084eeb0d29b00b3139cd1703a8d30fa5eb141398a24719261。太阳和行星依引擎处理光行时和光行差，月亮沿用引擎专用月理论。
- [NASA 达拉斯日全食时刻](https://science.nasa.gov/eclipses/future-eclipses/eclipse-2024/where-when/)和[现场观测](https://science.nasa.gov/solar-system/skywatching/april-8-total-solar-eclipse-through-the-eyes-of-nasa/)用于选定真实天象和时间，位置用城市代表点32.78°N、96.80°W。[输入](../../../../charts/method_support/world_fixtures/dallas_2024_inputs.json)和[离线计算全盘](../../../../charts/method_support/world_fixtures/dallas_2024_chart.json)可复核。独立以 Swiss Ephemeris 2.10.03、Moshier 星历、pysweph 2.10.3.6 在 UT 儒略日2460409.279166667求对照，七曜最大黄经差0.00226°以内，十二宫头最大差0.000018°以内。数值适用于本次实测，不能外推为整段年代的最大误差。地心日月黄经精确相等时刻与当地食甚时刻也不完全相同。对照星历未打包进本模块。

## 地占盾盘

geomantic_shield 接受原载四母（如 1222、2122、2212、2221），或按原次序记下的16行点数 line_counts。[示例输入](../../../../charts/method_support/world_fixtures/geomancy_rules_example.json)只作验算。程序将奇数转1点、偶数转2点。四母依一至四顺序输入，每图从头至足读取。对应行转置得到四子图，两两按行相加取奇偶，得到四侄图、右证人、左证人和第十五位判官。返回全部点形、来源位置及拉丁名。程序不自行生成母图。第十六图和入十二宫的其他传承不在本版。

[1918年《Geomancy》](https://aleistercrowleytimeline.com/Publications/Crowley/Periodicals/1918/International-January/Geomancy.html)列16个图名、点形和15图推导次序。[Wim van Binsbergen 1996年研究第6至8页](https://m.quest-journal.net/shikanda/ancient_models/BINGHAMTON%201996.pdf#page=6)给出逐行奇偶合成和图号关系。本库独立实现规则，没有转载图片或网页程序。

## 符文

runes 接受长老弗萨克24符的现代识别名；runes_old_english 接受古英语符文诗29节的字名。用 draws 逐项给出 name、orientation，另可给 option。朝向可取 upright（原题明确正位）、reversed（明确逆位）、unmarked（未注明）和 not_used（原题明示不分）。分别给出题源名称、对应字形、古英语诗节索引、本项目编写的中文主题及重建名分歧。未新增抽取、空白符或现代逆位释义。

[丹麦国家博物馆的符文介绍](https://en.natmus.dk/historical-knowledge/historical-themes/runes/)说明历史文字背景。[Bruce Dickins 1915年校本及古英语、古挪威语与冰岛语诗文](https://en.wikisource.org/wiki/Rune_poems)供逐节定位。[古英语书写系统资料](https://s3-eu-west-1.amazonaws.com/s3-euw1-ap-pe-ws4-cws-documents.ri-prod/9781138501096/learning-resources/Texts-and-Exercises.pdf#page=10)用于核对字形。长老弗萨克的字名多由后世材料重建。例如 Kenaz 对照古英语 Cen 的火把，北欧 Kaun 涉疮疡；Perthro 的词义未定，古英语对应节描写酒厅游戏。三种历史符文诗均未规定珠宝材料或现代正逆占义。测试者得到原案的投符及统一资料，字名字义不计入断事总分。

## 雷诺曼三十六张大牌阵

lenormand_grand_tableau 接受完整的36张实发牌序 order（牌号1至36，不重复）和 bottom_row_start（末行起列1至5）。输出4行8张和末行4张的位置、中文牌名及相邻牌号。历史说明只规定各行张数，故末行位置从原题取得，缺载时不猜居中。四行九列、三张线阵、现代其他主题牌不能代入。

[大英博物馆藏《Das Spiel der Hofnung》说明书的英译，第4页](https://www.tarotassociation.net/lenormand/GameofHope.pdf#page=4)载36张牌按8、8、8、8、4布置的占卜玩法，藏品登记号1896,0501.495。中文牌名采用小雷诺曼常用36牌的本项目短名。未转载现代译文或牌图。

## 离线使用

在仓库根目录运行下列命令。输入和输出均为 UTF-8 JSON。query 只读给定盘的数据。

~~~powershell
python -B -X utf8 method_support/world_charts.py list
python -B -X utf8 method_support/world_charts.py western_mundane method_support/world_fixtures/dallas_2024_inputs.json
python -B -X utf8 method_support/world_charts.py query method_support/world_fixtures/dallas_2024_chart.json --section aspect_pairs --selector 'Sun,Moon'
python -B -X utf8 method_support/world_charts.py geomantic_shield method_support/world_fixtures/geomancy_rules_example.json
python -B -X utf8 tests/test_world_charts.py -v
~~~

从 Python 调用 build(method, inputs)、lookup(packet, section, selector)、explain_unit(public_unit)。实际投符题按题号生成资料，其他题型返回空字典。赛事附卷路径由发布目录决定；单独核验源题包时可将环境变量 DIVBENCH_WORLD_TEST_RUNE_MANIFEST 设为匿名候选卷的公开 manifest.json 路径。发行卷已登记符文案例时始终以登记项为准。11项离线测试含真实比赛题包、历史记录、独立星历和输入边界。此模块不产生模型或人类准确率。
