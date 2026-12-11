# 多术数离线出卷器

本工具接受 v1.3.0 或 v1.4.0；两份顶层公开目录必须声明同一版本。[双版本使用与发布清单](PUBLICATION.md)列出 v1.4 的使用命令。

在 v1.3 的公开材料上已经抽出一份跨九种术数的百题示例。先排除已发行固定百题的全部 91 案，再从其余 110 个题包、107 个事件组、137 个计分项中选取。示例卷的 **100 个计分项来自 81 个题包、81 个事件组、74 个不可拆的抽样组**。这次只生成研究方清单和校验文件，没有发布新样本、发送模型请求或读取答案。

| 方法 | 计分项 | 方法 | 计分项 |
|---|---:|---|---:|
| 六爻 | 43 | 奇门遁甲 | 18 |
| 塔罗 | 10 | 大六壬原课 | 9 |
| 日本赛事原记易占 | 8 | 小雷诺曼 | 6 |
| 符文 | 3 | 西洋卜问占星 | 2 |
| 神谕卡 | 1 | 合计 | 100 |

这些配额用于演示如何在已发百题之外生成一份确实可出的卷，涵盖九种有原始题面的术数。1 至 3 题的分组不适合据此作稳定排名。每组历史人答的身份、同盘条件和揭晓方式沿用原分卷，不能把普通答者或第二名的结果写成冠军成绩。

[冻结清单](real100.json)逐案保存公开题包路径、文件摘要、呈现顺序、方法、来源层、计分题号和印刷题号。这两个题号列表可能不同。例如原库奇门 LC12 的两个互斥分支问题共同贡献一个计分项。卷面内容承诺 SHA-256 为 `460cce57a71ddaf0ec419d166853575028518577a41e8ccc5f3a4dcff7a7e230`。整个 JSON 文件 SHA-256 为 `97467c4d740afc818945ae69749c4cf1077dbef3ac195eb0f818716acaeb5b56`。前者按排序键的紧凑 UTF-8 JSON 计算，排除摘要字段自身；后者按磁盘字节计算。研究方保留本清单；出题时向受试者显示相应公开单案，来源和抽样文件留于研究端。

## 从哪些公开文件取题

以下容量对应 v1.3。读取 `editions.json` 和 `supplements.json` 引用的 6 份原赛事卷及 15 份附卷，用逐级 SHA-256 核对清单和实际题包。共 201 个题包、237 个计分项。按公开 `forms/supplement_clusters.json` 归并相关房产、汇款等重复案件后为 198 个事件组。再纳入 `forms/v13_source_blocks.json` 中相同题主或同届赛事的约束，得到 191 个可整体抽取的组。这里的事件组来自公开标注，数量不等于经统计检验证明相互独立的样本数。

默认使用原赛盘和附卷原生题包。还识别 `paired/index.json` 所列 718 份迁移盘，以及日本九个既有事件的 36 份迁移盘。同一案例无论有几个盘，最多选一个视图；不能将这 754 份盘加进 237 个计分项。同一个事件组内若有不同时点或不同问法的多个原始题包，要求整组同入同出，并分别报告题包数、计分项数和事件组数。一个案号被排除，会连带排除同事件和同公开关联组的其余题包。例若仅要西洋卜问，2 案来自同届赛事，实际可取数量是 0 或 2，指定 1 项会失败。

## 可复现命令

以下命令从本研究项目根目录运行，使用 Python 3.13.6、NumPy 2.2.6 和 SciPy 1.16.3。离线运行已具备这两项依赖的环境即可。相同代码、输入、依赖和种子生成相同清单。结果使用种子决定的权重和整数规划精确满足分组约束，不假设在全部可行卷中等概率抽取。保留原题包内的题序和选项位置，种子只改变选中的组、方法视图和各案例的呈现顺序。

~~~powershell
$d = 'sources/github_publication/multimethod_sampler_next'
$repo = 'github_release/divination-arena-bench-v1.3'

# 读取真实容量、可达到的整卷项数、可选方法和证据层
python -B "$d/sampler.py" capacity --root $repo
python -B "$d/sampler.py" capacity --root $repo --views both --methods yilin yizhan

# 重建这份真实百题；同名文件若字节不同，程序拒绝覆盖
python -B "$d/frozen_v13/sampler.py" sample --root $repo --seed v13-multimethod-20261211 --exclude "$repo/forms/pilot100.json" --quota liuyao=43 --quota qimen=18 --quota tarot=10 --quota petit_lenormand=6 --quota yizhan_recorded=8 --quota daliuren_recorded=9 --quota runes=3 --quota oracle_cards=1 --quota western_horary=2 --out "$d/real100.json"

# 只给定总项数，限定方法与来源层，在当前公开范围中另取一卷
python -B "$d/sampler.py" sample --total 12 --seed example-12 --methods liuyao qimen --evidence ranked_original --out "$d/example-12.json"

# 验证冻结卷；重跑位置检查、相关组和合成千题检验
python -B "$d/sampler.py" verify --paper "$d/real100.json"
python -B "$d/verify_sampler.py" --v13 $repo
~~~

`--methods` 给出可选方法，确保某法必选时加 `--quota 方法=项数`。只给配额时，其和为整卷总数。也可指定 `--total` 及部分方法的精确配额，剩余额度由其他允许方法补足。研究者可使用 `--views original|derived|both`，并用 `--evidence` 选择多个来源层。原赛事合集记作 `ranked_original`；附卷沿用上游各卷的 `level`；迁移盘单列 `derived_same_event`，不继承原方法的冠军身份。此字段描述每组的人答与盘面来历，不代表每件事都有独立外证。

`--exclude` 可重复使用，接受有 `cases` 的公开卷、此工具生成的同卷清单、案号组成的 JSON 数组或事件组号。未识别的编号直接报错。各法可选上限在有共享视图时不能相加；联合不可行时程序解释原因，列出容量与实际能取的整卷项数，退出码为 2，不缩减配额或生成替代卷。

## 验证结果

[验证记录](verification.json)包括以下离线结果。

* 真实百题中，35 问明列选项，另有 20 问是非题仅在换序检验时赋予两种选项位置。使用发布版的内容评分函数轮换 177 份选项次序，完成 3,645 次字母和文本是否等价的检查。所有选项轮流充当构造的测试答案；没有读取真实标准键，也没有改正式题面。
* 同案转盘试卷从两个迁移方法各取 4 项，合计 8 个事件；关联房产事件的 3 个题包在排除其中一个案号时同时排除。
* 合成测试临时创建 1,200 个题包和 200 份替代视图，含单项、多项和四案一组的输入。要求精确取 1,000 项（450、450、100），实际取到 902 案、827 个抽样组、1,000 个计分项。同一冻结种子复现同一卷，第二个种子更换了入卷案例。合成材料只用于软件规模验证，未计入真实库。

## 印度卜问同案变体

v1.4 的可选入口是 [prashna_sampler.py](prashna_sampler.py)。命令行显式加 `--include-prashna` 后，才读取 `prashna_pairs/manifest.json` 和两张印度卜问盘。两案沿用西洋卜问附卷的事件、原题、题序和判定条件，方法标识为 `jyotish_prashna`。变体与原盘共享 WH-01 赛事来源组，合计仍是 2 案 2 个计分项。不能把原赛西洋卜问的选手成绩记作印度卜问成绩。

在 v1.4 仓库根运行以下命令可重现本包示例。省略扩展参数时使用原有资料；核验时从已冻结试卷识别要加载的资料。两种盘需分别评价时，用 `western_horary` 原盘另生成同事件卷，不能在一份卷里把同案抽两次。

~~~powershell
python -B sampling/prashna_sampler.py capacity --root . --methods western_horary jyotish_prashna --include-prashna
python -B sampling/prashna_sampler.py sample --root . --include-prashna --views derived --methods jyotish_prashna --total 2 --seed v14-prashna-two --out sampling/prashna_example.json
python -B sampling/prashna_sampler.py verify --root . --paper sampling/prashna_example.json
python -B sampling/prashna_sampler.py verify --root . --paper sampling/v14_loading_example.json
python -B sampling/verify_prashna.py --root .
~~~

新增变体的公开清单和出卷扩展代码 SHA 只写入启用变体的试卷承诺。每张印度盘还核对具体原西洋盘的数据路径、原文件 SHA、匿名事件编号和完整原题摘要。用于选取印度盘的来源层为 `derived_same_event`，不继承原赛人类参考身份。旧原题示例继续按冻结时使用的文件复现。
