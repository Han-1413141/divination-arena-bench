# 现代梅花易数百题 · 同一原卦的五种读法

本卷冻结 100 宗真实问事，每宗只判断一件事。发帖人给出起卦记录，后来反馈进展。按可核对的结果计分，排盘步骤、释义和推断过程都不计分。[固定清单](manifest.json) · [答帖对照案号](human_reference.json) · [现代事件登记](../../../docs/modern100/registry/)

## 取样

按第 20 至 23 批原始术数为梅花易数、可还原单一动爻、一个问题能对应一项反馈的范围全取。第 13 批的 4 宗早期材料不在本卷。每宗保留原案号，登记顺序由版本名和案号的 SHA-256 排定。76 宗来自已有公开原卷，24 宗是第 23 批[长帖增补](../../../questions/23/plum/)。其中 97 宗有公开原盘、答帖及后续反馈，3 宗根据事后可核的具体事项缩小题目范围。100 宗归入 66 个已识别的组，同账号最多 9 宗。组号用于聚类统计，不进入题面。

| 原始资料 | 宗数 | 可对应到唯一选项的历史答帖 | 答对 |
|---|---:|---:|---:|
| [第 20 批](../../../questions/20/) | 12 | 8 | 3 |
| [第 21 批](../../../questions/21/) | 25 | 17 | 6 |
| [第 22 批](../../../questions/22/) | 16 | 8 | 3 |
| [第 23 批主卷](../../../questions/23/) | 23 | 8 | 2 |
| [第 23 批增补](../../../questions/23/plum/) | 24 | 9 | 5 |
| 合计 | 100 | 50 | 19 |

**同题论坛答帖准确率为 19/50（38%）。** 50 宗来自 38 个已知组，二至五选题分别有 40、4、4、2 道。范围依据历史答帖是否能按题目约定的时点、对象、选项归类，判读时不向两位标注者展示反馈。用户提问、开放答帖和本卷单选的表达形式不同。没有赛事冠军排名。模型应另报这 50 题的梅花易数准确率，禁止与全部 100 题或转盘成绩直接相减。

## 五种题面

| --view | 交给模型的主要信息 |
|---|---|
| native | 梅花原盘、本互变、错综、体用、旺衰关系、六爻辞 |
| najia_recorded_hexagram | 本卦与之卦的纳甲六爻盘、六亲、世应与动位 |
| xiaochengtu_recorded_hexagram | 小成图天地盘及对应关系 |
| zhouyi_recorded_line | 动位、爻名、对应关系与动爻辞 |
| jiaoshi_recorded_pair | 本卦、之卦固定对应的焦氏易林篇目与林辞 |

各法共用原录本卦和动爻，未按时间另起一卦。每个视图的题干、选项顺序和判定事实相同。盘面由程序提供，解释原盘和跨法换盘分栏计分。100 宗含二选 68、三选 16、四选 13、五选 3 题。按选项数分组，主卷各正确位置数差至多 1。换序卷循环左移一位，用选择内容的一致率考察位置效应。版本间保留案号并重排选项，历史已派题需按案号、方法、提供方和原始请求登记核对，未知回执不补发。

## 使用

在仓库根目录用 Python 3.12 运行。实际出卷用 paper，查盘用 lookup。request 只写出固定请求，summary 从已存档的原始请求和回执评分。

```sh
python -m pip install -r chart_plugins/requirements.txt
python -X utf8 -B study_resources/native_meihua_100/verify.py
python -X utf8 -B study_resources/native_meihua_100/exam.py paper --case F23P003
python -X utf8 -B study_resources/native_meihua_100/exam.py lookup --case F23P003 --view najia_recorded_hexagram
python -X utf8 -B study_resources/native_meihua_100/exam.py paper --case F23P003 --view jiaoshi_recorded_pair --order reordered
python -X utf8 -B study_resources/native_meihua_100/exam.py request --case F23P003 --provider step --out sample.json
python -X utf8 -B study_resources/native_meihua_100/exam.py score --case F23P003 --answer A --opening /judge/meihua100/opening.json
python -X utf8 -B study_resources/native_meihua_100/exam.py summary --receipts archive/index.json --opening /judge/meihua100/opening.json
```

索引含 manifest_sha256、cohort（meihua100）和 rows。每行记录 provider、case_id（换盘时用案号@视图名）、order、request 与 receipt 相对路径。原始请求与回执须完整保存。每次只给一份题面，清空上下文，禁用网络、工具与附加提示。判分前按独立答题单元封存记录。无外置答案时只汇总回收情况。主卷按方法分别以 100 为分母，matched_meihua 给出 50 宗单独比较，换序结果不计入主卷。

题源、许可与文本出处按各批 RIGHTS.md 和[单动爻资料说明](../single_line_readings/)执行。公开可访问的问答可能进入训练语料。原帖时间先后可核，实际结果以发帖人回报为准，未据此推断对未见事件的预测能力。
