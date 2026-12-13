# 全种类 AI 占卜基准集

**Divination Arena Bench** 是面向大语言模型的 AI 占卜基准集与占卜题库，收录六爻、奇门遁甲、大六壬、塔罗、卢恩符文、卜问占星等术数。实占卷用有揭晓的比赛题和有后续反馈的真实问事，测 AI 看盘断事的准确率。每道题给出提问时已知的情况、排好的盘或抽到的牌，以及对应的查表资料。模型只交最终判断，评分时与实际结果核对。

[按术数找题](questions/) · [下载试卷](https://github.com/Han-1413141/divination-arena-bench/releases) · [查看准确率](results/) · [运行评测](evaluation/) · [核对题源](sources/)

<!-- inventory -->
| 现代实占案例 | 原始术数标签 | 达到百例 | 独立知识题 |
| ---: | ---: | ---: | ---: |
| **2,214** 宗 | **37** 个 | **16** 个 | **556** 道，14 个科目 |

最近发布的[实占卷 field-v0.44.0](questions/44/)和[知识卷 knowledge-v0.6.0](knowledge/edition6/)分别计分。
<!-- /inventory -->

## 一道题怎样测

> 一位问事人遗失了手机，向占者询问能否找回。截至二月中旬的回访，失主报告找回该手机了吗？

这道题来自[印度 KP 报数问事百题](questions/44/)，案号 `P079B2D`。原盘条件给出报数、宫位、星体和分期表。同一道题还可按相同制盘时地重排印度卜问和西洋卜问，或只给问题与时刻。各条件分别看准确率，始终只算一宗问事。

## 选一套试卷

| 想测什么 | 试卷与资料 |
| --- | --- |
| AI 能否答对当年比赛的原题 | [天机六爻联赛百题](benchmarks/study_resources/tianji_strict_100/) · [逐组冠军成绩](docs/modern100/HUMAN_REFERENCE.md) |
| 同一次起卦换种方法，判断会不会变 | [六爻、易占、小成图、焦氏易林](benchmarks/study_resources/modern100_paired/) |
| 提供牌义和查表是否有帮助 | [塔罗](benchmarks/study_resources/native_tarot_100/) · [小雷诺曼](benchmarks/study_resources/native_lenormand/) · [西班牙纸牌](questions/38/) |
| 只选现代案例，或单独研究古籍记录 | [现代实占](questions/) · [古籍与现代分卷](benchmarks/era_sets/) |
| 单独考查术数知识 | [知识题库与版本依据](knowledge/) |

## 已有准确率

- **模型初测**采用 OpenAI 官方直连 `gpt-6.2-astra/max`。在[早期混合卷](sources/raw_data/field_sources/legacy_pilot/)的 94 道现代断事题中答对 **52 道，准确率 55.32%**。分术数为纳甲六爻 33/62、易占 8/16、梅花易数 11/16。
- **人类参照**来自[天机六爻固定百题](benchmarks/study_resources/tianji_strict_100/)，各期冠军在对应原题中合计答对 **71/100**。模型初测与这份联赛卷选题不同，两项成绩不能直接比较。

## 从本地查看题目

使用 Python 3.12 或 3.13，在仓库根目录运行。下面的命令只查题和出卷，不调用模型。

```sh
python -X utf8 -B bench.py find 六爻 --limit 3
python -X utf8 -B bench.py run questions/44/exam.py paper --case P079B2D --view native
```

[排盘与查表工具](charts/) · [分卷与对照设计](benchmarks/) · [隔离答案和评分](evaluation/) · [数据卡](docs/DATA_CARD.md) · [与现有基准的区别](docs/RELATED_WORK.md)

题源包括赛事原档、公开练习、当事人回访与作者记述，按证据分层。公开材料可能已进入训练语料。试卷保留匿名题面、可公开的原始数值和出处。答案、原始模型回执及未获转载许可的原文另行保管。

[来源与使用许可](LICENSE.md) · [引用方式](CITATION.cff) · [版本记录](docs/RELEASE_HISTORY.md) · [研究文档](docs/)
