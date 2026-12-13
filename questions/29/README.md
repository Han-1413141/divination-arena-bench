# 第 29 批 · 现代卢恩符文 28 宗

来自俄语论坛的真实问事共 26 宗，另有 2 宗先发生事件、后请读者猜测的练习。两卷以回访为判据，分别报告准确率。原问、原始抽符、程序资料和查询接口都可离线复现。没有让受试者抽符、查典或复述古文。

| 分卷 | 匿名问题和实录 | 对照与判分 |
|---|---|---|
| 26 宗选择题 | [题卡](cases.json) · [来源](source_index.json) | [出卷、核验及按内容评分](exam.py) · [清单](manifest.json) |
| 2 宗开放题 | [题卡](open/cases.json) · [来源](open/source_index.json) | [出卷和匿名判读](open/exam.py) · [清单](open/manifest.json) |

[有明确方向的 17 条可比答复](human_reference.json)答对 12 条，准确率 **70.59%**。同一子集固定猜所问事件不会发生，答对 11 条，准确率 **64.71%**。这是按后来回报复核的普通论坛答帖，没有冠军评选。尚无该卷模型成绩。

## 三种资料条件

- `native` 提供实录符序、位置、方向、现代符名、字形、分组、古英语诗节意象和独立编写的现代联想。
- `draw_only` 保留实际抽符，去掉资料表。
- `question_only` 只留提问和必要背景，选择题保留相同选项。

## 离线复现

Python 3.12 标准库可出卷、核对承诺和选择题判分。从同版仓库根目录或附件里的 `source_and_tools` 执行。

~~~sh
python -X utf8 -B field_round29/verify.py
python -X utf8 -B field_round29/open/verify.py
python -X utf8 -B field_round29/plates29.py Nauthiz --orientation reversed
python -X utf8 -B field_round29/exam.py lookup --case F27RN001
python -X utf8 -B field_round29/exam.py paper --case F27RN001 --order reordered --view draw_only
python -X utf8 -B field_round29/exam.py request --case F27RN001 --provider astra --out choice-request.json
python -X utf8 -B field_round29/open/exam.py paper --case F27RN008
python -X utf8 -B field_round29/open/exam.py request --case F27RN009 --provider step --out open-request.json
~~~

直连请求只含一条用户消息。试题与来源表、历史答复、其他事件、评分文件和网络搜索隔离。每案独立运行，禁用额外指令。原始请求、可见文本、非文本输出、结构化事件、工具调用和返回、错误及中断必须在本地保留。请求状态未知时保持未决。

以下命令仅在持有外置评分文件的本地组织者目录使用。路径按本项目仓库位置给出。评分文件不放入发行包。

~~~sh
python -X utf8 -B field_round29/baselines.py --opening ../../judge/field29/opening.json
python -X utf8 -B field_round29/exam.py score --case F27RN001 --answer A --opening ../../judge/field29/opening.json
python -X utf8 -B field_round29/exam.py summary --receipts choice-index.json --opening ../../judge/field29/opening.json
python -X utf8 -B field_round29/open/exam.py inventory --provider step --receipts open-index.json
python -X utf8 -B field_round29/open/exam.py prepare --provider step --receipts open-index.json --opening ../../judge/field29open/opening.json --out private-review.json
~~~

[数据卡和判分](DATA_CARD.md) · [来源与许可](RIGHTS.md) · [开放题签名校验](open/grade_signed.py) · [24 符扩展表](extensions.json)
