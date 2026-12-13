# 按术数准备题面

受试者作答时，每次先收到该案的问题、完整预排盘和本法使用的辅助资料。参考资料与题面一起冻结。需要定位某张牌、某一爻、某一宫或某一柱时，工具只从这份题包按键或数组下标取值。评测仍按事件结局计准确率。正式答卷的模型输入由相应版本的试卷决定。

两套地占同案方法、印度卜问与三宫制西洋卜问的命令见 [v1.7 单案查盘](V17_DERIVED_VIEWS.md)。

## 单案示例

在仓库根目录使用 Python 3.10 或更新版本。

~~~sh
python -B assist.py paper --case LNE5CA038C26 --method petit_lenormand
python -B assist.py paper --case IX18F1312D47CC --method tarot
python -B assist.py paper --case XB3F536A6C8 --method liuyao
python -B assist.py paper --case XB3F536A6C8 --method meihua_single
python -B assist.py paper --case SF-0468F3B28119 --method yilin
python -B assist.py digest --case LC12 --method qimen
python -B assist.py paper --case HR2105EFE9968 --method daliuren_recorded
python -B assist.py paper --case AH8A50D28C --method western_horary
python -B method_intake.py describe 铁板神数
~~~

大六壬原课支持按地支、课序和初中末传查询。西洋卜问支持查询具体天体、所选宫制的宫头、行星相位等。字段示例与两类输入的限制见[原生实录分卷](V13_RELEASE.md)。

卡牌题按实际抽牌次序、题号和原记位置提供参考义，同时保留加抽牌及底牌的角色。原答未记正逆时，会给出牌义和记录状态。不同牌系保留各自名称和图像差异。六爻和奇门提供已排好的逐爻或逐宫数据、可查询的字段及各字段含义。具备可信四柱的事件还会给出藏干、十神和四柱所代表的时刻。

研究运行器可以先建立一个固定案号和方法的对象，只把该对象的查询函数注册给模型。资料包按规范 JSON（UTF-8、键排序、无多余空白）取 SHA-256。CLI 的格式化显示便于阅读。

~~~python
from assist import CaseSession

session = CaseSession("XB3F536A6C8", "liuyao")
paper = session.paper()
first_pillar = session.lookup(["ten_gods", "pillars", 0])
~~~

[原始固定百题](../benchmarks/forms/pilot100.json)与[附带释义的同题条件](../benchmarks/forms/assisted100.json)使用相同的案号、题号、事实目标与顺序。两份卷面的输入不同，须分别报告模型成绩。辅助版冻结清单可以用下列命令逐案重算。冻结清单本身不说明相应条件已经有模型交卷。

~~~sh
python -B verify_assisted.py
python -B verify_assisted.py --all
~~~

## 新术数及共用资料

[按方法登记的目录](../charts/method_support/catalog.json)可按术名、异体字、体系、流派或目录 ID 检索。每条记录给出所需输入、应预排的字段、适合给模型的资料、可检验的事实、已实现程序和实际题卷。目录也单列书目、仪式、资料类型等记录。公共程序及其输入和版本限制由对应模块载明。

同一个事实可在不同术数间共用。适用条件由具体方法决定。例如原来记录的四柱及十神可按其真实时间角色复用，单凭这组四柱不能得到当事人当时实际抽到的牌。原始卦值和动爻齐全时，可按已有程序产生几个同卦视图。统计同案对照时，各方法用各自的准确率分母，同一件事保持同一分组。

组织者使用 method_intake.py prepare 方法名 资料文件 检查输入。每个观测应有本案编号、事前可用时间、许可用于哪个方法的哪个字段、资料定位和可向受试者展示的值。多个方法可引用同一观测编号。未提供的具体字段列在 missing_fields；资料齐备后，再调用相应流派的计算或原盘整理程序。可识别的个人资料由整理者在进入题库之前处理，人工核过的原始证据另存。

[逐门分组目录](../charts/method_support/术数分组目录.md) · [中国事件盘](../charts/method_support/event_family_sources.md) · [日本同卦排盘](../benchmarks/jp_views/README.md) · [出生资料与铁板版本](../charts/birth_support/README.md) · [西洋占星、符文和地占](../charts/method_support/world_charts_sources.md) · [亚洲民俗及历法](../charts/method_support/recorded_practices.md) · [非洲、美洲及大洋洲传统](../sources/other_traditions_sources.md)
