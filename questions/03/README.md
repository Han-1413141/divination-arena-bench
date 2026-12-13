# 原生实占与赛事题第三批

本包有 **33 个事件、36 个不同事实问题**。其中 1 道升学题保留西洋卜问、印度问盘两种事前均有人实际使用的答题条件，合计 34 份单方法案例、37 个单方法计分项。日本卷的原序、主卷和换序是同一批题，不增加场次和问题。

| 组别 | 事件 | 不同事实 | 单方法计分项 | 来源及对照 |
|---|---:|---:|---:|---|
| [天机六爻联赛](tianji/README.md) | 2 | 2 | 2 | 主办方发题和反馈，当届冠军原答 |
| [欧洲牌法](european-cards/README.md) | 10 | 10 | 10 | 波兰、俄语论坛的抽牌、其他读者判断和当事人回访 |
| [西洋卜问与印度问盘](horary/README.md) | 5 | 5 | 6 | 法语社区的事前问事、已知结果后出的题及同一升学题的两种方法 |
| [日本易占猜题](japan/README.md) | 16 | 19 | 19 | 主持人出题时登记的标记、读者实卦和主持人揭晓 |

[逐组人答与限制](GROUP_REPORT.md) · [逐题索引与匿名原始观测](catalog/README.md) · [公开文件摘要](PUBLIC_SHA256.json)。本次四组均未向模型发题。没有通过公开分发许可核查的第三方原图、整帖、完整历史答卷与隔离评分键均未随包发行。研究者材料可能直接链接含揭晓的网页，只将单案出卷与该案的查询输出交给受试模型。

## 离线使用

Python 3.10 或更新版本即可，不需要联网、安装依赖或访问账号。若从仓库根目录运行，先进入 `field_round3`；也可直接从仓库根执行 `python -B field_round3/verify.py`。解压包同样保留这层目录。

~~~powershell
python -B verify.py
python -B catalog/build.py --check
python -B tianji/engine/bench.py --root tianji/edition paper --case TC0E7BBA1F89D3
python -B tianji/engine/bench.py --root tianji/edition lookup --case TC0E7BBA1F89D3 --section line --value 3
python -B european-cards/case_cli.py paper --case EU-173
python -B european-cards/case_cli.py lookup --case EU-173 --field cards
python -B horary/exam.py paper prospective HF18525A385
python -B horary/exam.py lookup indian_native HF18525A385 grahas/Jupiter
python -B runtime/bench.py --root japan/daily/paper_A paper --case JE-C61B2C99
python -B runtime/bench.py --root japan/random_draw/paper_A list
~~~

日本主卷用 `paper_A`，同题换序用 `paper_B`；`edition` 供核对历史选项次序。欧洲牌法另加 `--rotate`，西洋与印度卷用 `order-check`。本包保留日本原卦及中文经文的来源、版本与许可信息。实际出卷默认只输出 `case_id`、`method`、`form` 和 `chart`。批量测评应一案一进程，禁用联网、跨案历史和无关工具。

[天机权利说明](tianji/RIGHTS.md)、[欧洲牌法来源与权利](european-cards/README.md)、[占星来源与权利](horary/RIGHTS.md)、[日本题源与许可](japan/RIGHTS.md)分别说明可复用的内容。随包提供的[天文引擎许可](runtime/method_support/world_vendor/ASTRONOMY_ENGINE_LICENSE.txt)和[既有程序权利说明](runtime/LICENSE.md)适用于相应文件。[西洋及印度复算脚本](horary/check_charts.py)以 `--repository runtime` 运行；它只读取本包公开的问事时间、地点和程序。

## 重建压缩包

在包含本目录的 Git 仓库中，用 `python -B field_round3/export.py --ref <发布标签或提交> --out ../field_round3.zip` 从指定版本读取原始字节。解压后可用 `python -B field_round3/export.py --directory --out ./recreated.zip` 从已核验文件重建。把输出写在 `field_round3` 之外。导出器只收录公开清单内文件，固定路径、排序和 ZIP 时间戳。
