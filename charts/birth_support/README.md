# 出生盘与铁板原件查阅

此目录提供 12 个离线入口，包括 1 项共用出生四柱、若干指定流派的起盘算法、2 项铁板原件查阅。共有 8 个计算入口、2 个实现了部分公开规则的入口和 2 个原盘录入入口。工具不调用模型，不读取答案或其他案例，不向卷中增加计分题。每次只交给受试者题目允许的资料。

## 从仓库根目录运行

需要 Python 3.10 或更高版本。无需安装任何第三方包；目录须与仓库已有 `shared_pillars.py` 一同保留。以下命令在禁用用户级模块和系统 site-packages 的 Python 下均可执行。

```powershell
python -I -S -X utf8 -B birth_support/__main__.py list
python -I -S -X utf8 -B birth_support/__main__.py chart --case birth_support/examples/synthetic_case.json --method dading_birth --with-pillars
python -I -S -X utf8 -B birth_support/__main__.py lookup --case birth_support/examples/synthetic_case.json --method heluo_lishu --field selected_year_months --field 0
python -I -S -X utf8 -B birth_support/__main__.py article --edition tianyuan-zhuohong-jinzhang-2015 --number 6729
python -I -S -X utf8 -B birth_support/verify.py
```

`--case -` 支持标准输入。表格中的 ID 也是 `--method` 取值。[最小公历输入](examples/synthetic_minimal.json)只含一项出生资料，可供计算四柱、田园派首数、称骨和大定生辰。[完整示例](examples/synthetic_case.json)还演示问事、刻分、月份查询和两套时刻，全部属于软件测试资料。

| 入口 | 可提供的盘面 | 版本及缺项 |
|---|---|---|
| `birth_pillars` | 生辰年月日时四柱、日干十神、各支藏干十神、纳音、旬及旬空 | 复用仓库已有 `shared_pillars.build`。只有来源明确为出生时间的观测可进入。 |
| `yizhangjing` | 顺逆，年、月、日、时四宫，每宫的地支、十二星和六道 | [《神机妙算达摩一掌经》十二星总论](https://zh.wikisource.org/wiki/神機妙算達摩一掌經)的非闰月例。此版遇闰月停算。 |
| `chenggu` | 年月日时四项重量、有效月、总钱和两钱 | [具名现代四表](https://github.com/jangviktor-web/nihaixia-app/blob/6e9ab763c7685566bff2145097012c9c34f58767/assets/data/chenggu_bone_weight.json)，未收歌诀。闰月后半按下月，闰十二月下半无该版本跨年凭据。 |
| `name_wuge` | 姓名笔画及天、地、人、外、总五格 | [熊崎健翁1939年本](https://ndlsearch.ndl.go.jp/books/R100000002-I000000651672)的五格。原书例字、按原件计画和 Unicode 现代计画分别处理，任意现代字不能自动当作熊崎原字典计画。 |
| `huangji_yunshi` | 元、会、运、世及年位置 | [《皇极经世》](https://zh.wikisource.org/zh-hans/皇極經世/卷六上)，纪元点为建武十年甲午、公元34年、第2236世首年。只给纪年。 |
| `dading_birth` | 分宫、柱策、元数及目标流年、流月、流日数 | [杨向春《大定新编》卷一](https://www.shidianguji.com/book/CADAL02094342/chapter/1lb317l13h2y6)。不含中天、后天和全套神煞。 |
| `dading_wenshi` | 两象与占时四柱加策、本卦、动爻及之卦 | [《皇极经世心易发微四》](https://zh.wikisource.org/wiki/欽定古今圖書集成/理學彙編/學行典/第023卷)，必须提供已记录的取象和问事时间。 |
| `tieban_tianyuan` | 四柱取卦，年卦六爻分项、第一条数与已收条文索引 | [卓宏《铁版神数第一数》](https://fengshui-magazine.com.hk/No.221-Nov15/A97.htm)的田园派。只实现作者公开的第一条起法。内置索引7号，其中1号有可回读的短句。 |
| `heluo_lishu` | 先后天卦、元堂、大限、逐虚岁流年卦、指定虚岁的12个月卦及按交节起算的五组日位 | [史应选重订《河洛理数》](https://www.shidianguji.com/book/NA09030/chapter/1m8od60nhc1me)。只给原四柱时，少数纯卦、五数寄宫还需要交至前后或三元。 |
| `shaozi_chentuan` | 天地人三项条号、先后天卦及有据的动爻 | 《陈抟神数秘旨》讲义三个版本位置见[逐项来源](sources/iron.json)。需原口径的父母生产年龄，不用于预测这些年龄。五位条号的两种规则会产生不同动爻，程序并列候选。无全本条辞。 |
| `tieban_kefen_record` | 已知八刻各自的卦及公开算法确定的纳干候选；有原记选刻时绑定对应一行 | [心易派公开八刻例](https://www.meipian.cn/43q9ge9e)。八个卦必须来自原盘，`mapping_version` 固定为 `xinyi-eight-ke-public-example`。缺少原记选刻时输出空值，不让软件猜刻。 |
| `tieban_original_record` | 有出处的原刻、原分、每刻所分份数、起算方式，以及同版条号、原文或缺项 | 不把现代钟表的分钟换成古籍刻分。条号的版次与该案原盘必须相符。 |

## 如何接入同案资料

每一案含稳定 `case_id`、带时区的 `information_cutoff` 和 `observations` 列表。每条观测要有本案编号、稳定来源编号 `source_id`、该资料何时可用 `available_at`、字段名 `field`、对应角色 `role`、获准使用的术数 `allowed_methods` 及原始值 `value`。实测前由收数者保存来源编号对应的原件和许可，并在盲卷冻结前确定资料可用时间。CLI 验证字段、编号、版本、时点与作用范围，不能从一个编号认证材料真伪。模型可见的盘不会自动显示姓名或精确民用时间。

同一案例可以登记独立的出生时间和起卦时间。给出公历及四柱两种记录时，相应历法换算必须吻合。只记录起卦时间的题无法自动转生辰盘。晚于截止的观测和未授予该术数的观测不会入盘。确实缺输入时返回 `missing_input`，来源相互冲突或规则版本不合时返回 `invalid_input`。五格接受无名笔画数组。同一人、同一次问事生成的不同术数视图应继续沿用相同案例簇。

公历换算依随包锁定的 lunar-python 1.4.8。统一四柱和铁板/河洛的公历范围为1901至2099年，要求输入已换成 UTC+08:00，没有自动推测历史时区、夏令时或真太阳时。四柱按立春和交节换年月，23时换日。一掌经按农历正月换年、民用零时换日；称骨在子初换日。因此同一个时间可在两门中落到不同日。这是版本差异，排盘时分别计算。

## 增补铁板原件

`original_ke` 需有版本、原件位置和1至8的刻号。若原件又记分，须同时给 `fen`、每刻份数 `divisions_per_ke`、从0或1编号的 `fen_index_base`。只有已知刻没有分时可以省略三项。条目以版本和条号共同标识；同号异版分别保存。

外加目录可经 `--catalog` 传入，格式见[软件测试目录](examples/synthetic_catalog.json)。原书位置 `source_reference`、许可位置 `rights_reference` 及每条原文的 SHA-256 都须保留。只能选用有权用于本次用途的目录，许可类别不能代替实际证明。目录只有条号及页码时将原文置空，工具返回 `index_only`。完全未定位的条号返回 `not_in_catalog`。软件不会联网补句或补写条文。外加目录在正式测评前须同题一起冻结；常规答题只暴露当前案需要的条目，不把整套其他案例或答案交给受试者。

## 文件与许可

[输入和能力清单](methods.json)、[古籍与软件来源](sources/birth_minor.json)、[铁板、河洛和邵子校本](sources/iron.json)、[称骨四表出处](sources/chenggu.json)、[本地复核结果](validation.json)。归宫和盘面代码沿用本项目已核的实现，构建时所用模块的摘要见[来源记录](sources/build_provenance.json)。

随包 zip 只含 [lunar-python 1.4.8](https://pypi.org/project/lunar-python/1.4.8/) 原始发行包中的 Python 模块及 [MIT 许可](sources/LICENSE-lunar-python.txt)，上游包摘要见[锁定记录](sources/lunar-python-manifest.json)。[Unicode 17](https://www.unicode.org/Public/17.0.0/ucd/Unihan.zip) 的 102,998 字现代总画表保留 [Unicode 许可](sources/LICENSE-Unicode.txt)及[抽取记录](sources/unihan-manifest.json)。古籍方法只带程序所需的规则、数值和上述短条，未收现代出版物全文或扫描。其他部分适用仓库[权利说明](../../LICENSE.md)。

这是排盘和材料查询组件。目录中的合成输入、古籍规则例、条文命中数均不计为现实断事准确率，也没有新增冠军同卷成绩。
