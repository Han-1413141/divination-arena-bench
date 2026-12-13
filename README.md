# 占卜实案与同案对照 AI 基准集

**截至二月中旬回访，失主报告找回手机了吗？** 案号 `P079B2D` 的同一道问题可以配上六种输入。模型可以只读问题和时刻，也可以看原盘、删去查表资料的盘面或其他方法重排的盘。每种输入都能交换选项顺序，判分依据是同一次回访。

![印度 KP 报数问事百题。60 道二选题各有两种顺序，40 道时间题直接作答。六种输入共 960 份，独立事件仍是 100 宗](assets/overview.svg)

[查 37 个术数标签](questions/) · [知识题库](knowledge/) · [下载试卷](https://github.com/Han-1413141/divination-arena-bench/releases) · [模型与程序成绩](results/) · [评测方法](evaluation/) · [追溯题源](sources/)

Divination Arena Bench 收录六爻、奇门遁甲、大六壬、梅花易数、塔罗、卢恩符文和卜问占星等实占记录。实占卷按赛事揭晓、当事人回访或作者记述判分，知识卷按指定版本的文献判分。

<!-- inventory -->
| 现代实占案例 | 原始术数标签 | 达到百例 | 独立知识题 |
| ---: | ---: | ---: | ---: |
| **2,214** 宗 | **37** 个 | **16** 个 | **556** 道，14 个科目 |

最近发布的[实占卷 field-v0.44.0](questions/44/)和[知识卷 knowledge-v0.6.0](knowledge/edition6/)分别计分。
<!-- /inventory -->

## 从遗失手机案开始

使用 Python 3.12 或 3.13，在仓库根目录运行。前两条命令分别检索实案和文献题。后两条导出同一宗问事的两种题面，均在本地执行。

```sh
python -X utf8 -B bench.py find P079B2D
python -X utf8 -B bench.py find KJL001
python -X utf8 -B bench.py run questions/44/exam.py paper --case P079B2D --view question_time
python -X utf8 -B bench.py run questions/44/exam.py paper --case P079B2D --view native
```

`question_time` 只给问题和制盘时刻。`native` 增加原报数、宫位、星体及分期表。首次运行 `run` 会建立独立的兼容目录。本卷尚未发布模型成绩。正式测试用 [`request` 命令](questions/44/README.md)生成单题请求，检索结果和来源索引留在研究端。

<details>
<summary>这份百题卷为什么要比较两种猜法？</summary>

[KP 报数问事百题](questions/44/)含 60 道二选和 40 道时间题。二选题全部选 A 答对 30/60。只看其中的 56 道是非题，无论问什么都答「是」，可以答对 36/56。选项位置均衡，实际结果仍有偏向。报告模型准确率时，应在同一组题上同时列出相应的[程序对照](questions/44/baselines.json)。

时间题不提供备选项，分为 38 道年月题、1 道日期题和 1 道时分题，按题目指定的精度分别核对。

</details>

## 按研究问题选卷

| 想比较什么 | 推荐试卷 | 保持相同的内容 |
| --- | --- | --- |
| 模型和赛事冠军 | [天机六爻联赛百题](benchmarks/study_resources/tianji_strict_100/) | 原案与所判事实相同。模型使用整理后的六爻题面，各期冠军在对应原题合计答对 [71/100](benchmarks/study_resources/tianji_strict_100/reference.json) |
| 同一次起卦换一种方法 | [六爻、易占、小成图与焦氏易林](benchmarks/study_resources/modern100_paired/) | 同一次问事和起卦，四种方法各自计分 |
| 加入牌义和查表资料的影响 | [塔罗](benchmarks/study_resources/native_tarot_100/) · [小雷诺曼](benchmarks/study_resources/native_lenormand/) · [西班牙纸牌](questions/38/) | 原问题和牌阵，分别记录辅助资料、选项顺序和回答形式 |
| 现代回访与古籍记载 | [分时代试卷](benchmarks/era_sets/) | 同一时代内比较各方法，分别注明结果来源 |
| 文献中的规则和用法 | [14 科知识题](knowledge/) | 文献版本和题意，单列原序与换序成绩 |

## 已有成绩与复现范围

OpenAI 官方直连的 `gpt-6.2-astra/max` 在[早期混合卷](sources/raw_data/field_sources/legacy_pilot/)的现代断事题上答对 **52/94**，其中纳甲六爻 33/62、易占 8/16、梅花易数 11/16。天机冠军的 71/100 来自另一套固定赛题，不能用两组分数计算人机差距。

公开仓库可检索题目、生成匿名输入、核查来源和运行模拟回执。正式评分需要对应版本的外置裁判卷。模型每次只读一道题，首答、技术补答和未完成请求分档保留。跨版本按[事件登记表](docs/modern100/registry/events.jsonl)去重。公开赛题可能已收录在训练材料中。

[排盘与查表](charts/) · [评分细则](docs/EVALUATION.md) · [数据卡](docs/DATA_CARD.md) · [相关工作](docs/RELATED_WORK.md) · [许可](LICENSE.md) · [引用](CITATION.cff) · [版本记录](docs/RELEASE_HISTORY.md) · [五术 AI 基准集](https://github.com/Han-1413141/five-arts-bench)
