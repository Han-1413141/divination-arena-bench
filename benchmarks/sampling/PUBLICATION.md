# 公开使用与各版本复现

本包和公开题库可放在不同目录。出卷器使用指定的题库路径，不需要账户、密钥、网络、受试模型、仓库的 Git 历史或维护者的评分册。入口支持 v1.3.0、v1.4.0、v1.5.0、v1.6.0、v1.7.0 和 v1.8.0，同时核对 editions.json 与 supplements.json 的版本。分卷、盘和组的文件摘要绑定在新生成的清单中。

## 可以随研究代码发布的文件

| 文件 | 用途 |
|---|---|
| sampler.py、public_bank.py | 研究方出卷、容量查询、冻结与复现 |
| requirements.txt | 运行依赖锁定，NumPy 2.2.6、SciPy 1.16.3，实测 CPython 3.13.6 |
| frozen_v13/sampler.py、frozen_v13/public_bank.py | v1.3 示例卷冻结时使用的两份原始程序。保持字节不动，供当前核验器自动复现该卷 |
| real100.json、verification.json | 已冻结的 v1.3 百题示例和当时的检验；后续兼容修改未更改它们 |
| verify_sampler.py、verification_current.json | 真实题面内容评分检查、整组排除和合成千题的当前检验 |
| verify_versions.py、version_validation.json | 两版真实目录兼容性、错误版本拒绝及旧卷复现检查 |
| v14_loading_example.json | 仅含 v1.4 公开盘题和分组的示例清单；未作答，无成绩 |
| README.md、PUBLICATION.md | 统计口径、限制、依赖与命令 |

运行时所需的输入来自指定发行版本的公开包。包括两份顶层目录、各卷 manifest 和公开单案数据，forms/supplement_clusters.json、forms/v13_source_blocks.json，以及 paired/index.json、各术数迁移清单、jp_views/manifest.json 及其引用的盘面。v1.4 若附带 forms/v14_source_blocks.json，会另外读入、合并所有关联并登记 SHA-256。要复现已绑定这份表的清单，缺少此表就会核验失败。保存了该表的分卷包不得另行移除后沿用原卷承诺。换序验证另读取公开 bench.py 的内容评分函数。研究端清单含公开分卷位置，实际答题仍应逐案隔离，不能把整库、来源文档或两位评审人的资料交给受试。

运行前在有计算环境的机器上具备 requirements.txt 的两个固定版本。若要在已备齐 wheel 的离线机器上安装，可以运行如下命令。Black 25.11.0 仅用于维护排版，不是运行依赖。

~~~powershell
python -m pip install --no-index --find-links ./wheels -r ./sampler/requirements.txt
~~~

## CLI

这里假设研究方将本目录放在 sampler，v1.3.0 与 v1.4.0 两份公开题库分别在 v1.3、v1.4。路径可写为绝对路径。

~~~powershell
# 用新程序读 v1.4 的真实容量
python -B ./sampler/sampler.py capacity --root ./v1.4

# 读取新增的两类塔罗来源，精确选择这 11 个计分项
python -B ./sampler/sampler.py sample --root ./v1.4 --methods tarot --evidence ordinary_first_reader_shared_text_cards ordinary_first_reader_shared_icons_transcribed --total 11 --seed staging-v14-tarot-11 --out ./my-v14-tarot.json
python -B ./sampler/sampler.py verify --root ./v1.4 --paper ./my-v14-tarot.json

# 验证旧版历史百题。当前入口依据卷面承诺选用归档的原生成器
python -B ./sampler/sampler.py verify --root ./v1.3 --paper ./sampler/real100.json
python -B ./sampler/verify_versions.py --v13 ./v1.3 --v14 ./v1.4
python -B ./sampler/verify_sampler.py --v13 ./v1.3
~~~

核验历史示例或固定双版本例子时，需要与清单摘要相同的公开包。更新过的题库可另取新卷，不能沿用旧卷 SHA。试卷源码的许可与上游各来源的权利分开处理；本目录不附历史帖子原图、赛方私有资料或标准答案。

## v1.6 俄语实物与跨版来源组

新增案例的事件组和题主、供盘者及冠军账号关联见 `forms/v16_source_blocks.json`。六宗现场实物练习用 `recorded_physical_target_image_rewritten`。缺失关键作品图片的另一宗实物问事、九宗辨认照片的文字问卷均单独归档，统一出卷器不会抽到。示例卷含六个新实物案例及四个来源相关的旧案例，共十案十二项、三个来源组。复验示例使用 `python -B sampling/sampler.py verify --root . --paper sampling/v16_loading_example.json`。有明确跨版关联时，同组旧题和新题会一起被排除；证据条件筛选后的可行题量见 `capacity`。

## v1.5 西非地占

西非地占以整次求问为单位抽取。题主题源组可在 `forms/v15_source_blocks.json` 查看。新样例按术数 `is.raml` 从新增附卷抽取，附卷历史人答覆盖另见数据卡。核对旧卷时，将 `--root` 指向该卷绑定的旧版公开题库；历史程序副本保存在本目录。

```text
python -B sampling/sampler.py verify --root . --paper sampling/v15_loading_example.json
```

## v1.4 新题主组核验

已核对两站的 10 个事件、11 个计分项以及 7 个题主组。三组各有两案，分别为 PL-T03、ES-T01、ES-T02。程序在每组只指定排除其中一案，三个组的另一案也全部被排除。[双版本验收](version_validation.json)保存实际结果。本例对应的 v14_source_blocks.json 摘要为 `02ab72a24e18c43e5c944370768cad6c0e3e26f71c72291abaf3a45e9c1d4683`，公开示例卷的内容摘要为 `48851512e4f56f9815e0bfe6521668f5374ef5a2577fb0c211b8b360afb8159a`。早期未绑定题主表的本地暂存件不在公开文件清单内。

## 可选印度卜问盘

要运行本扩展，除原使用说明内列出的文件，还需公开发行目录 `prashna_pairs/`，并放置 `prashna_sampler.py`、`verify_prashna.py`、`prashna_example.json` 及 `prashna_validation.json` 至 sampling。新增盘不改变历史原题样本。复现两套历史原卷以及新增印度盘的核验命令如下；如果仅有 v1.4 发行包，可以省略 v1.3 参数。

~~~powershell
python -B ./v1.4/sampling/verify_prashna.py --root ./v1.4 --v13-root ./v1.3
~~~

`public_files.json` 记录本目录的当前文件字节摘要。公开示例中的“原题 SHA”与“变体题包 SHA”各指实际输入文件，不把新闻、赛方揭晓或模型输出作为受试输入。

## v1.7 公开抽卷文件

`public_files.json` 中登记 `derived_methods.py`、`build_geomancy_views.py`、`verify_v17_views.py` 和 `geomancy_views/` 下十二个可直接发送的公开地占题包。各题包由 `geomancy_pairs/run.py` 按原四母重算，内容摘要与 `geomancy_pairs/manifest.json` 的标准顺序记录核对。读取前还核对原案文件摘要、问题内容、题号、事件标识与来源组。印度盘读取原有的 `prashna_pairs/` 和本版新增的 `horary_prashna_v17/`。派生方法只描述模型将看到的盘，不作原赛人答参照。全量收录在抽卷母库中仅增加方法视图，没有增加独立原案或计分项。

`frozen_v16/` 保存上一版抽卷代码供核验旧卷，旧试卷和旧契约文件维持原字节。CI 检查重放 v1.3 至 v1.6 的五份既有示例（含独立印度卜问例）及 v1.7 的跨方法示例。库仍使用 `requirements.txt` 中的 NumPy 及 SciPy 版本；生成两种地占预排盘不另需网络服务。

v1.7 默认题库额外读取 `forms/v17_source_blocks.json` 及 `forms/v17_horary_source_roles.json`。前者记录抽卷的整组约束，后者的 `cross_stratum_exclusion_blocks` 用于排除既发案及其同一发帖者的案例。两个文件的字节摘要都写入新卷契约。已经冻结的 v1.3 至 v1.6 试卷按旧程序和旧发行目录复现。

## v1.8 卢恩回访与历版复现

`forms/v18_source_blocks.json` 记录同事件、同题主和同供盘者的案号。`forms/v18_rune_roles.json` 记录与旧卷能够核对的跨角色关系。已使用某案时，`--exclude` 会排除同一连通组内的其他案例。此批八项能按原卷完整抽取，查看排除后的容量请用 `capacity`。程序对全部新卷绑定这两份文件的摘要。

`frozen_v17/` 保留 v1.7 读卷与同案视图所用的四份原始程序。核验 v1.7 跨术数九项例时给 v1.7 的发布目录，核验十二宗独立档案例时使用 `horary_archive.py`。v1.8 的 `verify_v18.py` 可从同一入口重放 v1.3 至 v1.7 五个版本的六份常规样卷和一份独立档案卷。复现历史题库无需组织者的评分册。
