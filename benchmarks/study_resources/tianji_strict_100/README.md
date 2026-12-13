# 天机六爻联赛 · 逐题有冠军原答的固定百题

**各期冠军在固定百题中合计命中 [71/100](reference.json)，在全部符合条件的原案中命中 [73/102](../../../docs/modern100/HUMAN_REFERENCE.md)。** 每题都能对应到原赛提问、六爻盘、冠军作答和赛后揭晓。复合题要求各项必要事实全部命中，同一选手可能跨期出现。

比较模型与冠军时，请选固定百题的纳甲六爻条件。模型使用整理后的中文题面和辅助资料，与当年的比赛环境有差异。其他三种方法沿用同一问事，没有对应的冠军成绩。

## 抽样和四法同题

[八组原卷的来源与逐组统计](../../../docs/modern100/HUMAN_REFERENCE.md) · [逐题登记](../../../docs/modern100/question_registry.csv) · [固定卷及源文件摘要](manifest.json) · [冠军汇总](reference.json)

从现代、原生六爻、严格对应冠军判断对象的 102 宗出发，按 SHA-256 的十六进制值升序选前 100 宗。输入为 ASCII 文本 `tianji-modern-100-v1|` 后直接拼接原案号。先固定试卷，后读取外置历史评分册。完整池的汇总成绩此前已公开。余下两宗留在登记表中，测试时不补位。65 题要求二元判断、25 题开放判断、10 题结构化短答。没有字母备选项，无需换序重复发送。

同一次起卦生成四份题面，分别给出六爻原盘、易占卦爻、小成图天地盘和正推路线、焦氏易林对应篇栏和林辞。四种方法各有 100 份题面，按方法分别报告准确率。成对的卦按原问整体判一次，跨方法统计仍为 100 宗事件。

与[早期四法百案](../modern100_paired/)重合 92 宗，这些案例的题面摘要沿用旧版。旧清单标注其中 12 宗曾有本地请求或流记录，80 宗当时未检出。另 8 宗没有同口径的旧标记。该字段用于防止重复派题，不能据此认定未见。已公开的网络赛题有训练污染风险。

## 从仓库根目录运行

公开校验会重建四种方法的题面，核对冻结清单与冠军汇总。以下命令先校验和列出案号，再对照同一案的六爻题面与小成图盘面。

```sh
python -X utf8 -B bench.py run benchmarks/study_resources/tianji_strict_100/exam.py verify
python -X utf8 -B bench.py run benchmarks/study_resources/tianji_strict_100/exam.py list
python -X utf8 -B bench.py run benchmarks/study_resources/tianji_strict_100/exam.py paper --case TW617E4E42FA89 --method liuyao
python -X utf8 -B bench.py run benchmarks/study_resources/tianji_strict_100/exam.py paper --case TW617E4E42FA89 --method xiaochengtu --section chart
```

`--method` 可选 `liuyao`、`yizhan`、`xiaochengtu`、`yilin`。每次只向模型展示一个案号的一种题面。隔离研究索引、同案其他盘、历史答卷和判分材料。

## 复核与判分

逐题复核冠军成绩须有外置的八份评分册和各自的承诺盐。正式评分在收件和盲签完成后进行。下列命令中的路径请替换为实际的绝对路径。

```sh
python -X utf8 -B bench.py run benchmarks/study_resources/tianji_strict_100/exam.py verify --judge /judge
python -X utf8 -B bench.py run benchmarks/study_resources/tianji_strict_100/exam.py score --judge /judge --submission /archive/responses.json --decisions /archive/decisions.json
```

提交的 JSON 对象包含 `manifest_sha256`、`method` 和 `cases`。前两项分别填写[清单](manifest.json)文件的 SHA-256 和所测方法。`cases` 以原案号为键，已交卷的记录填写以下字段。

| 字段 | 内容 |
| --- | --- |
| `status` | 交卷填 `completed`。弃答、拒答和无效答分别填 `abstained`、`refused`、`invalid` |
| `paper_sha256` | 清单中该案、该方法对应的题面摘要 |
| `answers` | 以清单中 `question_id` 的值为键填写答案，结构化短答按原题的 `answer_fields` 命名 |

每宗整题计 0 或 1 分。弃答、拒答和无效答计 0 分。缺卷、传输中断、状态不明或仍待审阅时，准确率留空。开放回答无法直接判定时，由两位看不到受试身份的审阅者独立裁决。裁决文件的 `submission_sha256` 绑定规范化答卷，`cases` 沿用[主评分器](../../../evaluation/bench.py)的结构。

## 原文范围

每题在 `manifest.json` 中保留原卷目录、题号、原题摘要、四份题面摘要和原判分承诺。新增 8 宗的[焦氏易林校录](additional_passages.json)来自 [Kanseki Repository KR3g0029](https://github.com/kanripo/KR3g0029)，按篇栏选取，保留原文、异体栏名、页码、底本文件摘要和版本，遵循 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。既有资料沿用[原仓库的分项许可](../../../LICENSE.md)。公开的是匿名事实与排盘数据，不含参赛者全文、原图或私有评分键。
