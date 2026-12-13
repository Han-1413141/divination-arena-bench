# 出卷、盲测和评分

在仓库根目录运行命令。Python 3.12 或 3.13 可直接检索题库。部分排盘程序另有[历法依赖](../charts/chart_plugins/requirements.txt)，按对应分卷说明安装。只需要一份固定试卷时也可直接[下载发布包](https://github.com/Han-1413141/divination-arena-bench/releases)。

## 检索和出卷

```sh
python -X utf8 -B bench.py list
python -X utf8 -B bench.py find 梅花易数 --limit 3
python -X utf8 -B bench.py find P079B2D
python -X utf8 -B bench.py run questions/44/exam.py paper --case P079B2D --view native
python -X utf8 -B bench.py run questions/44/plates.py --case P079B2D --view western --house 2
python -X utf8 -B bench.py run benchmarks/study_resources/tianji_strict_100/exam.py paper --case TW617E4E42FA89 --method liuyao
python -X utf8 -B bench.py run knowledge/edition5/exam.py paper --case KTY023 --order main
python -X utf8 -B bench.py verify
```

`find` 供研究者查题，返回事件号、原案号、来源版本和文件。`paper` 给审题人查看单题。正式答题使用该分卷的 `request` 命令生成请求。每个进程只读一道题，不包含来源网址、校验答案、历史消息或联网搜索。请将回执保存在工作副本之外。

## 旧卷路径

题库按用途分为八个目录，旧卷校验仍使用发布时的相对路径。`run` 接受新版路径和旧路径，首次运行会在 `evaluation/.runtime` 生成约 54 MiB 的独立运行副本。该目录不提交到 Git。`list` 和 `find` 直接查索引，无需生成副本。

```sh
python -X utf8 -B bench.py where field_round44/timing/cases.json
python -X utf8 -B bench.py prepare
cd evaluation/.runtime
python -X utf8 -B field_round44/timing/exam.py verify
```

进入运行副本后可使用分卷原说明中的命令。`run` 的相对输入与输出路径也从副本内计算。收件目录、裁判文件和输出文件建议给出绝对路径。需要放到另一个盘时，在命令前加 `--runtime`，例如 `python bench.py --runtime F:/divination-local prepare`。下载版附带原目录，直接在包内说明指定的位置运行即可。

## 准确率

- 实占按术数、输入条件、事件和答案精度分别统计。二选和多选按内容判定，换序用于检验位置效应。时间题要求匹配指定年月、日期或时分。选择、开放和知识题按各自评分规范执行。
- 正式分母按计划题量。弃答、无效答、缺失和中断分别登记。首次和补答分别保存，已有未知状态请求不重复派送。
- 冻结文件记录试卷与裁判卷摘要。公开验证使用模拟回执。正式评分需要与承诺摘要一致的外置裁判卷，按项目约定完成盲审后开启。
- 同一事件的复排和选项换序保留原案号。模型之间在相同事件、版本和输入条件下比较。公开资料存在记忆风险。

[评分细则](../docs/EVALUATION.md) · [运行隔离](../docs/RUNNING.md) · [题库](../questions/) · [主目录](../)
