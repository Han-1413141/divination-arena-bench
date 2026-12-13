# 天机六爻联赛 · 逐题有冠军原答的固定百题

**各期冠军在本卷命中 71/100，准确率 71%。** 完整可比池为 73/102。两者分母不同。每期按当期冠军原答判断，一名选手可能跨期出现。复合项须同时命中所有必要事实。原赛题、原盘和判断对象可逐题对应，中文整理、辅助信息及作答接口与原赛有差异。冠军成绩仅归属纳甲六爻。

## 抽样和四法同题

[八组原卷的来源与逐组统计](../../../docs/modern100/HUMAN_REFERENCE.md) · [逐题登记](../../../docs/modern100/question_registry.csv) · [固定卷及源文件摘要](manifest.json) · [冠军汇总](reference.json)

从现代、原生六爻、严格对应冠军判断对象的 102 宗出发，按 SHA-256 的十六进制值升序选前 100 宗。输入为 ASCII 文本 `tianji-modern-100-v1|` 后直接拼接原案号。先固定试卷，后读取外置历史评分册。完整池的汇总成绩此前已公开。余下两宗留在登记表中，测试时不补位。65 题要求二元判断、25 题开放判断、10 题结构化短答。没有字母备选项，无需换序重复发送。

同一组事件分别给出完整六爻原盘、易占卦爻、小成图天地盘和正推路线、焦氏易林对应篇栏和林辞。四法各 100 份，按方法分别报告准确率。相同事实和同一次起卦贯穿四法，不能合并为 400 个独立案例。题中可能包含成对的卦，按原问整体判一次。

与[早期四法百案](../modern100_paired/)重合 92 宗，这些案的题面逐字节摘要沿用旧版。旧清单标注其中 12 宗曾有本地请求或流记录，80 宗当时未检出。另 8 宗没有同口径的旧标记。该字段用于防止重复派题，不能据此认定未见。已公开的网络赛题有训练污染风险。

## 从仓库根目录运行

```sh
python -X utf8 -B study_resources/tianji_strict_100/exam.py verify
python -X utf8 -B study_resources/tianji_strict_100/exam.py list
python -X utf8 -B study_resources/tianji_strict_100/exam.py paper --case TW617E4E42FA89 --method liuyao
python -X utf8 -B study_resources/tianji_strict_100/exam.py paper --case TW617E4E42FA89 --method xiaochengtu --section chart
python -X utf8 -B study_resources/tianji_strict_100/exam.py verify --judge /judge
python -X utf8 -B study_resources/tianji_strict_100/exam.py score --judge /judge --submission /archive/responses.json --decisions /archive/decisions.json
```

method 可选 liuyao、yizhan、xiaochengtu、yilin。只给受试进程一个案号的一种方法。研究索引、同案其他盘、答案和答卷对受试进程隔离。公开校验重建全部题面。持有外置八份原始评分册及承诺盐的裁判可复核冠军统计并执行评分测试。仓库不含这些材料。

答卷为 JSON 对象，包含 manifest_sha256（清单文件摘要）、method、cases。cases 以案号为键，每项含 status、paper_sha256（该案该法摘要）、answers（原题号映射至答案）。completed 表示交卷。结构化答案按原题的 answer_fields 命名。单案整题给 0 或 1。明确弃答、拒答和无效格式记错。对无法直接判断的开放回答，使用两份互相独立、看不到受试身份的审阅记录，通过答案、规则和回执摘要核验。decisions 绑定规范化答卷的 submission_sha256，并沿用[主评分器](../../../evaluation/bench.py)的 cases 结构。缺卷、传输中断、状态不明或待裁定时准确率留空。需要在完成收件和盲签后再开启评分。

## 原文范围

每题在 manifest 中保留原卷目录、题号、原题摘要、四份题面摘要和原判分承诺。新增 8 宗的[焦氏易林校录](additional_passages.json)来自 [Kanseki Repository KR3g0029](https://github.com/kanripo/KR3g0029)，按篇栏选取，保留原文、异体栏名、页码、底本文件摘要和版本，遵循 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。既有资料沿用[原仓库的分项许可](../../../LICENSE.md)。公开的是匿名事实与排盘数据，不含参赛者全文、原图或私有评分键。
