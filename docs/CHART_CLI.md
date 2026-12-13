# 组织者离线排盘

`chart.py` 按稳定程序 ID 调用已发行的排盘程序。组织者可以对同一份事前观测选择适用的版式、检查盘面，再按实验方案冻结单案输入。正式受试通过绑定本案的 `assist.py` 查盘。统一排盘命令不收集模型答卷，不计断事成绩。

## 查看方法与版本

在仓库根目录运行以下命令。完整目录按程序 ID、实现名称两层组织，列出每个实现的输入要求、已支持的范围和核查文件。只想看一种方法时，在 `list` 后给程序 ID。

```shell
python -X utf8 -B chart.py list
python -X utf8 -B chart.py list jiaobei
python -X utf8 -B chart.py list name_wuge
```

方法只有一个实现时可以省略 `--provider`。有多个实现时，指定清单列出的完整 `entry_point`。例如 `jiaobei` 的 `chart_plugins` 给出每一投的筊形，`method_support.recorded_practices` 还提供该版的核定资料。不同实现可以要求不同输入，程序按选定实现处理一次；一种版式拒收数据时，命令直接返回该异常。[程序目录](../charts/method_support/catalog.json)

## 出盘与查字段

`--input` 接受含一个案例的 UTF-8 JSON 文件。省略该参数或传入 `-` 时从标准输入读取。方法 ID 可写成位置参数，也可写成 `--method ID`。

例如，单案文件 `blocks.json` 记录一平一凸、一平一平的两投。

```json
{"upward_faces":[["flat","convex"],["flat","flat"]]}
```

```shell
python -X utf8 -B chart.py build jiaobei --provider chart_plugins --input blocks.json
python -X utf8 -B chart.py query jiaobei --provider chart_plugins --input blocks.json --field chart --field throws --field 0 --field form
```

第二条命令返回的 `value` 为“圣筊”。整盘结果包含 `method`、`provider` 和 `result`。前两项标识实际采用的程序与实现，`result` 完整保留原程序输出，包含其版本、缺项及证据字段。查询路径从 `result` 开始，字典按键名访问，列表下标从 0 起。不同程序的盘面结构各有含义，首次使用时可先运行 `build` 查看字段。

## 使用原程序的单案资料

- `birth_support` 接受原生单案登记，含 `case_id`、`information_cutoff` 与带时间、来源、用途许可的 `observations`。例如 `python -X utf8 -B chart.py build name_wuge --provider birth_support --input birth_support/examples/synthetic_case.json`。缺少可使用的观测时，原生 `missing_input` 状态保存在 `result`。部分程序的公历历算需要原目录指明的依赖。[生辰资料说明](../charts/birth_support/README.md)
- `reference_cards` 接受原发行的单案牌阵；单张可给 `{"name":"The Fool","orientation":"reversed"}`，可选 `deck`。例如 `python -X utf8 -B chart.py build petit_lenormand --provider reference_cards --input editions/lenormand-ranked/data/petit_lenormand/LNE5CA038C26.json`。原案提供牌系时须与所选方法一致，牌义保存在 `result.by_question`，单张释义则直接保存在 `result`。[牌义与版式说明](../charts/reference_cards/README.md)
- `kremna_five_astragals` 接受 `{"witness":"IK Central Pisidia 5","faces":[6,1,1,4,1]}`。本例实际投序保存在 `result.observed_faces`，查 `edition_entry / section` 得碑文条次 `XI`。查不到已核条目时仍给点数、组合及当前的收录状态。[克雷姆纳版本说明](../charts/method_support/astragal_sources.md)

Python 直接调用如下。多版本的方法仍须给 `provider`。

```python
import chart

observation = {"upward_faces": [["flat", "convex"]]}
packet = chart.build("jiaobei", observation, provider="chart_plugins")
value = chart.query(packet, ["chart", "throws", 0, "form"])["value"]
```

## 登记新的公开实现

清单的 `published_interfaces[ID]` 登记首项实现，同 ID 的其他实现放入 `additional_routes`。每项实现以 `entry_point` 作为用户传入的 provider，必须在该 ID 内唯一。常规接口为 `build(method, inputs)`。若对外名称和模块位置不同，在该条清单注明 `builder_module`，需要更换函数名时增设 `builder_function`。模块和函数须来自本仓库已发行的文件。输入为单个 JSON 对象，输出须可写成 JSON。原生调用签名不同的新地区包，可用本地薄包装保留其字段与版本。

在仓库根目录运行 `python -X utf8 -B -m unittest discover -s tests -p test_unified_chart.py -v` 验证路由。测试包括 51 个旧插件的公开向量、12 个生辰入口、同键多版本、实际赛事牌阵、碑刻组合、未登记路线、无网络出盘与字段查询。
