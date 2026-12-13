# 按原盘年代发卷

四个公开版本采用原有的出卷程序，原题、顺序和证据等级均保留。本目录用固定指纹选取整案，并按原盘所属年代限制访问。只要有完整公开仓库，Python 3.10 或以上即可离线运行。无需模型账户、私有答案或第三方依赖。

## 组织者出卷

在仓库根目录运行。每条命令只允许指定一次 `--era`。

~~~sh
python -X utf8 -B era_sets/deliver.py list --era classical
python -X utf8 -B era_sets/deliver.py paper --era classical --packet EP-fe0a223f0a9adcc5b3ad
python -X utf8 -B era_sets/deliver.py single --era classical --packet EP-fe0a223f0a9adcc5b3ad --out trial-one
python -I -B trial-one/read_one.py paper --pointer /chart
python -X utf8 -B era_sets/deliver.py lookup --era classical --packet EP-fe0a223f0a9adcc5b3ad --pointer /chart
python -X utf8 -B era_sets/deliver.py list --era modern --edition field_round3/japan/daily/paper_A --method yizhan_recorded
python -X utf8 -B era_sets/deliver.py export --era classical --out classical.zip
python -X utf8 -B era_sets/deliver.py export --era modern --variant primary --out modern-primary.zip
python -X utf8 -B era_sets/deliver.py export --era modern --variant all --out modern-all.zip
python -X utf8 -B era_sets/deliver.py references --era undated
python -X utf8 -B era_sets/deliver.py references --era reference
~~~

`list`、`export`、`verify` 可按 `--edition`、`--method`、`--case` 或 `--evidence` 筛选。先用 `list` 获取当前分卷的完整题号、原卷 ID、方法和证据等级。若需把发行文件单独放在仓库之外，先指定完整公开仓库的位置，如 `python -B deliver.py --repository D:/path/to/repo list --era modern`。这里的程序供组织者运行。公开仓库和出卷程序不能交由受试进程读取。

默认选取每个方法条件的主顺序。主顺序保留各卷原版 `main`、日本卷的 `paper_A`、文王卦的原帖读法 `reported`。查原版其他顺序及排法用 `--variant all`。单选 `rotate`、`paper_B`、`edition` 或 `derived` 可做原卷对应的检查。条件数包含同一案件的不同术数、读者、顺序和重排方式。它不等于独立事件数。少数卷只有一个原序；有缺图文字改编、非赛事练习、题主已知结果及事后回顾的组，沿用原证据条件，不能与同届赛事冠军并分。

## 导出包里有什么

| 路径 | 使用人及内容 |
|---|---|
| `papers/EP-*.json` | 每次只向受试进程提供本案一份。保留原程序输出的匿名题面和排盘，字段随术数而异。 |
| `aids/EP-*.json` | 原卷另有固定查表时才生成。文件名与当前题面完全相同，逐值取自该卷的单案 `lookup` 接口。其余辅助资料按原版结构已在题面内。 |
| `manifest.json` | 组织者使用的题号、原案、术数、顺序、选卷范围和 SHA-256。 |
| `administrator/rights.jsonl` | 每一份题面的原始文件和指纹、原卷发布者、查源记录选择条件、逐源权利文档链接及固定版本指纹、题内采用校录的原署名。来源精度沿用原卷，部分来源只能定位到赛季或栏目。 |
| `administrator/evidence/meigetsuki/` | 古籍卷专有的组织者证据。三份不含揭晓的原刻裁片、逐字段依据、来源署名和使用范围等九个文件一并保存。冻结题面不变。 |
| `administrator/notices/` | 原项目权利文件，及所选材料适用的独立许可。若选用 Borealis 应期数据，保留原书面署名、CC BY 4.0 许可和作者引文文件；易林相关文件保留原许可。其他作者及逐页校录署名按各行记录。 |

使用 `single` 可直接建立一个新目录，内含 `paper.json`、按需提供的 `aids.json` 及只读两份固定文件的 `read_one.py`。将该目录交单案沙箱，其他资料留在组织者环境。该工具没有网络接口或改选案例参数。单案目录不含版权附件，研究者再发行时应随附对应的组织者版权记录。

仅有 ZIP 的组织者可复制 `administrator/read_one.py` 这个独立工具，将当前题面改名为 `paper.json`、相同题号的查表改名为 `aids.json`。手工从 ZIP 建立隔离环境时，只把 `papers/<当前题号>.json` 和相同题号的可选 `aids/` 文件放入单例隔离环境。受试者不得读取 ZIP 根清单、`administrator/`、其他试题或仓库。文件中的查表不需要联网。组织者也能用 `lookup --pointer /路径` 提取本案字段；增加 `--table` 时提取本案独立查表中的值，`--pointer ""` 取整表。发行 ZIP 不含评委键、作答原件、整站页面或第三方图片。确无原始图像的俄语文字改编题保留原卷限制，不能计入同图比较。

## 分类、指纹及复现

`inventory.jsonl` 列出四版原生题面及选定独立档案的全部可物理生成的条件。`bind_eras.py` 另按发布版、原案组和案号匹配来源登记；补盘须仍归入同一事件。完整但年代未明确的题面进入 `undated/reference_index.jsonl`。无题面、缺失原题必要条件、规则或工程例的记录保留相应年代的资料索引。仅 `sets/modern/manifest.jsonl` 和 `sets/classical/manifest.jsonl` 可供发卷。早期混合百题属于原实验成绩回执，已有天气材料属于另一已发布模块，两者均未再写入本工具的题面分母。

`scope_id` 由年代名称、斜线及该年代 manifest 原始文件的 SHA-256 组成。`origin_sha256` 记录既有公开原件的原始字节。 `engine_sha256` 按 LF 行末计算 Python 出卷源代码的摘要。`paper_sha256` 记录原生程序出卷后采用 UTF-8、JSON 对象键排序、无额外空白、文件末尾一行换行的结果。数组顺序保持不变。另有固定查表时记录 `lookup_sha256`。实物类别与射覆形制的评分范围沿用各原卷；这里不新编评分键，也没有新模型成绩。查看 `scope_index.json` 和 `VERIFICATION.json` 可核本版分卷范围及实际验证结果。

~~~sh
python -X utf8 -B era_sets/build_inventory.py --check
python -X utf8 -B era_sets/deliver.py verify --era modern
python -X utf8 -B era_sets/test_delivery.py
python -X utf8 -B era_sets/test_delivery.py --save-zips era-assets
~~~

`test_delivery.py` 在临时目录实际生成两种年代的全条件 ZIP，检查字节一致性、单案来源及权利文件、查表、跨年代拒绝和原生程序的实际输出。`--save-zips` 将两个已通过检查的全顺序发行包保留在指定目录，文件名含 SHA-256 的前十二位。ZIP 可在完整仓库外解压使用。将分类证据更新为新版本后，维护者以 `bind_eras.py --events <四版逐案年代记录.jsonl> --archives <档案与参考记录.jsonl>` 生成新分卷；两份输入的字节指纹写入 `scope_index.json`。这样不会覆盖原来已提交的任何模型答卷。
