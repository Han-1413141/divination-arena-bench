# 出卷、盲测和评分

从查到一宗问事，到生成可交给模型的单题输入，以下命令都在本地完成。使用 Python 3.12 或 3.13，在仓库根目录运行。部分排盘程序另需安装[历法依赖](../charts/chart_plugins/requirements.txt)。也可直接[下载固定试卷](https://github.com/Han-1413141/divination-arena-bench/releases)。

## 检索题目

```sh
python -X utf8 -B bench.py list
python -X utf8 -B bench.py find 梅花易数 --track field --limit 3
python -X utf8 -B bench.py find 梅花易数 --track knowledge --limit 3
python -X utf8 -B bench.py find P079B2D
python -X utf8 -B bench.py find KJL001
```

`list` 列出现代实占各术数的案例数。`find` 默认先查实占，未命中时再查知识题。两个题库共用的术数可用 `--track all` 同时检索。实占记录可按案号追到全库事件号与首次收录文件，知识题可按题号查到版本、题面文件与来源组。检索结果仅供研究者查阅。

## 查看题面与生成请求

以[遗失手机案](../questions/44/)为例，前两条命令在原问题和制盘时刻不变的条件下，分别展示无盘和原盘题面。第三条查看西洋重排盘的第二宫。最后一条按指定接口生成单题请求文件，不发送请求。

```sh
python -X utf8 -B bench.py run questions/44/exam.py paper --case P079B2D --view question_time
python -X utf8 -B bench.py run questions/44/exam.py paper --case P079B2D --view native
python -X utf8 -B bench.py run questions/44/plates.py --case P079B2D --view western --house 2
python -X utf8 -B bench.py run questions/44/exam.py request --case P079B2D --view native --order baseline --provider astra --out P079B2D-native.json
```

首次执行 `run` 时，程序会在 `evaluation/.runtime` 建立独立运行副本。上例文件写入副本，已有文件不会被覆盖。正式测评时，建议将请求、回执和评分文件放在副本之外，命令中使用绝对路径。模型每次只接收一题，不接触研究索引、答案、历史消息或联网搜索。

[天机六爻联赛](../benchmarks/study_resources/tianji_strict_100/)按原案号和方法查看题面。[知识卷](../knowledge/)可对同一题切换选项顺序。

```sh
python -X utf8 -B bench.py run benchmarks/study_resources/tianji_strict_100/exam.py paper --case TW617E4E42FA89 --method liuyao
python -X utf8 -B bench.py run knowledge/edition6/exam.py paper --case KJL001 --order main
python -X utf8 -B bench.py run knowledge/edition6/exam.py paper --case KJL001 --order reordered
```

## 离线核验与旧版路径

`bench.py verify` 核对两套题库的索引、目录统计和站内文档链接。分卷的程序另行核对冻结题面、请求和模拟回执。以下示例检查 KP 百题的二选卷、时间卷及第六份知识卷。

```sh
python -X utf8 -B bench.py verify
python -X utf8 -B bench.py run questions/44/verify.py
python -X utf8 -B bench.py run questions/44/timing/verify.py
python -X utf8 -B bench.py run knowledge/edition6/verify.py
```

旧版说明中的 `field_round44/`、`study_resources/` 等路径以发布时的目录为准。`run` 同时接受新旧路径。可用 `where` 查看文件现址，或执行以下命令，进入兼容目录使用旧版示例。

```sh
python -X utf8 -B bench.py where field_round44/timing/cases.json
python -X utf8 -B bench.py prepare
cd evaluation/.runtime
python -X utf8 -B field_round44/timing/exam.py verify
```

本地修改过分卷文件时，回到仓库根目录执行 `python -X utf8 -B bench.py prepare --refresh` 更新副本。另选空目录可在 `prepare` 和 `run` 之前指定相同的 `--runtime` 路径，例如 `python bench.py --runtime F:/divination-local prepare`。下载的发行包按包内说明使用原目录。

## 如何读成绩

- 按版本、术数、输入条件和答案精度分别报告命中数与计划题数。对比两种方法时，只比较双方共有的事件。跨版本先用原案号查[全库登记表](../docs/modern100/registry/events.jsonl)，按其 `event_id` 去重。
- 首答与补答分别建档，已受理但结果未明的请求不重复派送。换序只检查同题是否仍选相同内容，另报有效配对数。
- 公开程序可验证出卷和收件过程。真实判分需要外置裁判卷，开放题按对应版本完成盲审。不同分卷对接口拒答的处理见[评分细则](../docs/EVALUATION.md)。

[运行隔离](../docs/RUNNING.md) · [实占题库](../questions/) · [知识题库](../knowledge/) · [返回首页](../)
