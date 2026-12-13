# 九种地区占法的事前材料与排盘接口

九项接口均接收出题方留存的事前观测。伊法、十六贝占、玛雅种子占和雅浦叶结占可按版本查表或计数。其余五项将原器物、几何形态或所见动作提供给受试者。九项目前各有 **0道已核赛事题、0份可比冠军答卷、0次模型作答**。文献算例和几何测试数据只用于验证程序。

从仓库根目录导入 `method_support.other_traditions`。调用 `describe(method)` 可查必需输入、可读字段与链接，调用 `build(method, inputs)` 返回一个可序列化为 JSON 的盘面。案例编号、题目和授权证明由本项目既有封卷入口绑定，给模型的盘面只含本案观测和计算结果。

| 方法目录 | 函数键 | 出题方应交给程序的事前材料 | 程序提供的字段 |
|---|---|---|---|
| yo.ifa | ifa | 术者视角的右、左列，各四个原始记号、链片朝向或分列后的有效棕榈核余数，逐列自上而下 | 对齐的四行、左右列名称、右列在前的两个名称、重列标志、唯一记号串 |
| yo.merindinlogun | merindinlogun | 当地开闭定义、十六贝各自状态或原记录直接给出的数量 | 逐贝状态（若有）、计哪一面、该面及其对面个数、该版本能核实的格名 |
| af.bones_cast | southern_african_bone_cast | 地区或实践群体、每件器物的唯一编号、本地名称和中心位置，原图可见时附朝向、朝上的面和事前解释的用途 | 原器物清单、坐标定义和各器物中心最近的邻件，允许并列 |
| az.iwa | zande_iwa | 每次实际提出的问题和木板黏住、滑动或难辨的记录，保留原顺序 | 逐次题文、物理状态、序号及各状态次数 |
| maya.tzite | maya_tzite | 当次实际抓取的种子总数、一遍计数的起始日数和日名 | 逐组种子数、对应的日数与日名，以及末组 |
| innu.scapula | innu_scapulimancy | 肩胛骨的物种、左右侧，灼斑与裂纹的图上位置或轨迹 | 保留原形、每项外接矩形、裂纹长度及两类标记数 |
| ande.coca | andean_coca_qhaway | 原图布面上各叶的位置、朝上的面、色泽、完整度，可选叶尖及实际重叠 | 叶面原观察、叶尖朝向、最近邻及已见上下叠放次序 |
| maori.niu | maori_niu | Mathews 所述两根落地枝的端点及第三根固定枝的位置 | 各枝无向轴角、离参照枝的距离、离参照最近的枝 |
| caroline.knots | yap_palm_knots | 雅浦 Furness 版本中四条叶的有序原始结数 | 按四求余、16个有序二数组合查名、原书异文 |

## 约鲁巴 Ifá

Wande Abímbọ́lá 的第一手着作附图2记载一条 òpèlè 有两侧，每侧四枚半核，各有两种落面。Ruth Finnegan 第189页给出十六个单列的记号与名称，第190页列出了两个双列和一个不对称原例。表内名称按该版拼写，地区读音与两个列名组成的完整称呼须查对应版本。接口分别给出列名，保存右列先读的顺序。UNESCO 的说明把256个 odù 与各自涉及的口传 ẹsẹ 区分开来。[Abímbọ́lá，图版2](https://thinkyorubafirst.org/wp-content/uploads/2023/10/Ifa-An-exposition-of-Ifa-literary-corpus.pdf#page=14) · [Finnegan，第189–190页](https://books.openedition.org/obp/pdf/1194#page=26) · [UNESCO 项目档案](https://ich.unesco.org/en/RL/ifa-divination-system-00146)

`mode="marks"` 时1为单线、2为双线。`opele_faces` 取 `concave` 或 `convex`，分别换算为一线和二线。`ikin_remainders` 在**盘位已经确定**时取有效余数1或2，分别换算为二线和一线。只有松散的生成次序或未标观察方向的镜像照片时，编题方须回原始记录确定左右及上下。例：右列 `[2,1,1,2]`、左列 `[1,2,2,2]` 得到 `["iwori","obara"]`，出处称这一组合为 *iwori gbara*。程序可查全部256种组合。本接口未收入各家口传长诗。

## 十六贝占

F. Niyi Akinnaso 对约鲁巴学习和实践的田野报告表1列出逐贝“eyes up”的0至16个结果与名称。用 `convention="akinnaso_1992_table1"`，传 `eye_up_count` 或十六个 `eye_up/eye_down`。8枚眼朝上、8枚朝下对应论文直接列举的 *eji ogbe*。另一个有明确物件背景的版本来自 Horniman 博物馆2017.34.6号藏品，属于从巴西传至意大利的 Candomblé 道具。馆录按天然开口面与切开的面分别标开和闭，明载6开10闭称 *obará*。用 `horniman_2017.34.6` 及 `open_count` 或十六个 `open/closed` 时，仅这一格直接给馆录名称。其他赛题本身只写开闭时，可用 `as_labelled_in_record` 计数，格名留空。仅给数量时，逐贝记录留空。不同地区和术者术语保留各自的计数口径。[Akinnaso 研究及 DOI](https://doi.org/10.1017/S0010417500017448) · [表1公开文字](https://www.academia.edu/100691616/Schooling_Language_and_Knowledge_in_Literate_and_Nonliterate_Societies) · [Horniman 藏品](https://www.horniman.ac.uk/object/2017.34.6/) · [Emory 博物馆背景](https://carlos.emory.edu/cash-cowries)

## 南部非洲掷骨与杂物占

Phansi Museum 的馆藏专题介绍不同地区的器物、群组、相对位置和朝向。一套器物可含骰、硬币、贝、石等，每名术者自备，馆藏整套静物照片不能充当一次真实投掷。原盘中的每件器物须给 `id,label,x,y`。坐标用同一尺度等比例缩放到0至1，图上为北向只有在出题方原记录指明时才有该含义。可选 `visible_face`、`source_role` 和自图上方顺时针计的 `heading_degrees`。坐标算出的中心最近关系便于查询，保留所有并列，不推定当地传统按中心距离解释吉凶。[Phansi Museum 专题](https://artsandculture.google.com/story/jwXR4TVSwdHqeA?hl=en) · [Science Museum Group 1880–1920年器物组](https://collection.sciencemuseumgroup.org.uk/objects/co105146/divination-bones-south-africa-1880-1920)

## 阿赞德 iwa 摩板占

Oxford Pitt Rivers Museum 的1931.66.36藏品说明及原始登录簿，记录 Evans-Pritchard 于1927至1930年间实地收集的上下两部摩板。问话后，观察上部在下部表面黏住还是滑动。另有同一项目收录的现场照片。每步保留匿名的原问题与 `motion`，可取 `stick`、`slide`、`indeterminate`。问题可以按不同条件措辞，程序记录每一步，单凭器物运动无法核实所问事件结局。[馆藏号与原登录簿](https://web.prm.ox.ac.uk/southernsudan/details.php-a=1931.66.36%20.1%20.2&show=1931.66.36.1_b.jpg.html) · [现场照片目录](https://web.prm.ox.ac.uk/southernsudan/details/1998.341.555/index.html)

## 危地马拉高地 K’iche’ 的 tz’ite’ 种子占

Barbara Tedlock 在访谈第24至26页说明，一次实际抓取的种子以四粒成组排列，末组为1至4；从术者当次选定的日数和日名起，每组推进一个历日，13个日数和20个日名同时循环。起点有时取当天，有时取与求问人有关的日子。例证中8 Monkey（B’atz’）下一组为9 E。接口按一次抓取、一次计数接收材料。原案若有重数、停顿或第二次抓取，应按原顺序保存各次输入。程序不猜想个人所感或自选下一遍的起点。内置日序据危地马拉政府列举的20项，另接受 Kawoq、Iq’、Keme 和 Ee 等标记；原拼写保存在题源。单次输入上限4096粒为程序资源上限。该版本的规则适用于文献所述实践。[Tedlock 本人访谈](https://www.nightfirefilms.org/breakingthemayacode/interviews/TedlocksTRANSCRIPT.pdf#page=24) · [危地马拉政府日名表](https://www.prensa.gob.gt/comunicado/lideresas-de-jalapa-fortalecen-conocimientos-sobre-los-nahuales-y-la-cosmovision-maya) · [美洲印第安人国家博物馆](https://maya.nmai.si.edu/corn-and-maya-time)

## 加拿大拉布拉多半岛 Innu 肩胛骨占

Peter Armitage 所记当地名称是 *matinikashauew*，书中照片与注释说明观测豪猪或驯鹿肩胛骨上的灼痕、裂纹及其位置。Smithsonian 美洲印第安人国家博物馆另收 Michikamau Innu 的占卜骨。对应本版本的 `species` 为 `porcupine`、`caribou` 或 `not_recorded`，`side` 为左、右或未记。逐项录入 `marks=[{id,kind,points}]`，裂纹按折线记录，灼斑可定位为一点或给出外缘点。程序逐条保留坐标、外接矩形和可测的裂纹轨迹长度。图像坐标为等比例平面，0至1；没有地点或方位校准时，只在图上定位。博物馆藏品和 Armitage 的照片能证明材料类型，缺少同案的赛前盘、原问和后续猎获凭证，未加入准确率样本。[Innu 教育机构所存资料，第82–83页](https://innueducation.ca/wp-content/uploads/2022/11/The-Innu_Armitage-1.pdf#page=41) · [Smithsonian 馆藏条目](https://americanindian.si.edu/collections-search/object/NMAI_153652)

## 秘鲁 Marcapata 古柯叶占

Jorge Legoas 的 Marcapata 田野研究记载 *coca qhaway* 观测布面上叶片的相对位置、色泽、缺损、朝上的面以及叶尖方向。另一篇南美田野研究记述了不同社群读叶的方式。接口 `andean_coca_qhaway` 按前一版本收一盘 `leaves`，每叶提供 `id,center,face,colour,condition`，`face` 可用 `upper/lower/not_recorded`；颜色和完整度录原观察。给出可见的 `tip` 后，程序由叶中心指向尖端计算图上方为0度、顺时针增加的角度；叶尖缺失即不计算。可选 `overlaps` 按上叶、下叶的编号对录入。相近与相叠分别登记，颜色、损伤和几何位置本身不自动对应失物方向或其他结局。[Legoas 田野报告](https://doi.org/10.1093/jaarel/lfad030) · [南美科研机构收录的另一项田野研究](https://ri.conicet.gov.ar/handle/11336/46102)

## 新西兰 Māori 的 niu

新西兰国家图书馆的 Māori 主题词 *niu* 涵盖使用短枝或蕨茎的占法。Frank Mathews 在1893年报道中记有一个明确版本：一根固定的 tapu 参照枝，另两枝落在地面，观察其位置。接口只实现这个版本的盘面。传 `reference=[x,y]` 与两个含 `id,ends` 的 `sticks`；原案知道哪根原先在左/右手时可给 `source_hand`。两端没有箭头含义，程序以180度为周期给出枝轴方向，并计算落枝线段离参照枝最近处的距离。两枝等距时都保留。早期资料没有给出各个几何关系的完整判断表，馆藏主题词也不足以补出该表。[国家图书馆主题词](https://natlib.govt.nz/librarians/nga-upoko-tukutuku/niu) · [Mathews 1893原文](https://paperspast.natlib.govt.nz/periodicals/NZGRAP18930909.2.10)

## 雅浦岛的椰子叶条结占

William Henry Furness III 在 *The Island of Stone Money* 记述亲见雅浦（当时书写 Uap）占者 Fatumak 示范的 *mach-mach* 与书中所谓 *Bei*。Lessa 在1959年又从加罗林群岛层面研究此法。当前接口按 Furness 的雅浦版本读取四条已打结叶条，依次对应从拇指一侧到小指一侧的四个指缝。每条从宽端按四个一数，正好整除时留下四结。先二条与后二条各形成一个有序二数，从表中查询十六种组合的名称。输入 `knot_counts=[12,6,9,7]` 是检验余数计算的技术例，可复现书中给出的 **4、2；1、3** 这一组合。实际活动中的结数必须来自同案原件。[Furness 第一手记述，第132–135页](https://www.gutenberg.org/cache/epub/72830/pg72830-images.html) · [Lessa 1959及奥克兰大学馆藏目录](https://digitalpasifik.org/items/674598)

原书示例把 (4,2) 称作 *Vengek*，表列名称和紧随的对话把它称作 *Nafau*；表中 *Vengek* 对应 (4,3)。另有 (1,1) 在表中写为 *Thilibil*，后文有 *Thilibik*。程序分别保留 `table_name`、可用的 `example_name` 或 `prose_spelling`，并标明(4,2)的冲突。当地占者明确没有向作者完整解释依时刻、天气、题意等因素判断结局的方式，接口到两个可核的有序组合为止。

## 类型目录的可验证边界

中国早期典籍已有不同的分法。《汉书·艺文志》数术略按天文、历谱、五行、蓍龟、杂占与形法组织文献；《四库全书》子部术数类另列出数学、占候、相宅相墓、占卜、命书相书、阴阳五行等。核查覆盖率时应注明用哪一份目录、核过哪些地区、版别和输入限定。相似器物和中文译名不能单独证明不同地区共用规则。[山东大学简帛研究所的分类考证](https://www.jianbo.sdu.edu.cn/info/1012/2137.htm) · [四库全书子部目录](https://zh.wikisource.org/zh-hans/四庫全書/子部)

三种覆盖率可分别核对：目录覆盖按有可靠出处的独立方法计，程序覆盖按公众可调用且通过本版原例或边界测试的方法计，准确率覆盖按实际给出事前输入、有效问题、独立可判后续结局及可比人类答卷的事件计。同一原案跨方法共用事件编号，各方法的盘面、适用规则和人类基线需要各自的依据。程序与文档仅用自写说明、事实表和来源链接，没有收入馆藏图、田野长篇译文或仪式经辞。

从仓库根运行 `python -m unittest discover -s tests -p test_other_traditions.py` 可复现检查，含原例、三种伊法输入与256个组合、两种有明确版本的贝面记法、几何并列、历日越界和无额外字段的输入。
