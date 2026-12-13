# 大六壬原课百题

100 宗现代原始大六壬事件，每宗计一次是否答对。保留原课、天地盘、四课三传及各原版可核对的辅助信息。原载年命和时支缺失时不另行推测。题中既有后续事件，也有对读者未知的已发生事实。原站为网络实占和论坛记录，未取得同卷冠军成绩。

## 样本和选项

全库本版登记大六壬原案 103 宗。本卷沿用六组可统一重建原盘、复核评分承诺的批次，共 101 宗。第 11 和 13 批的两道驾考单题沿用原有独立接口，不在此卷中。从 101 宗中按 ASCII 字符串 `native-daliuren-100-v1|` 与原案号直接拼接后的 SHA-256 升序保留前 100 宗。末位 HR90DBA6E1E63 不参与本次计分。抽样与正确选项无关。

|来源|入选|
|---|---:|
|[大六壬原课附卷](../../../questions/contests/supplements/daliuren-recorded/)|8|
|[第 6 批](../../../questions/06/daliuren/)|2|
|[第 16 批](../../../questions/16/)|6|
|[第 20 批](../../../questions/20/)|11|
|[第 21 批](../../../questions/21/)|16|
|[第 22 批](../../../questions/22/)|57|

[冻结清单](manifest.json)按原案号记录来源版本、事件号、62 个已知分组、题面和请求摘要。取样未按每位作者等额分配。跨期使用同一账号的记录可能识别不全。题源详情见[逐案登记](../../../docs/modern100/registry/)。这些都是已登记事件。与各来源卷重合的单元不重复派送，论文及报告单列复用范围。公开资料存在训练重合、反馈自选和改编选项偏差。

二至六选一分别为 27、9、52、7、5 题。均匀猜测期望 31.73%。在相同选项数内平衡正确位置，频次差不超过 1。主卷固定，换序卷将所有选项左移一位。按实际呈现的文字判分，主卷和换序检查分别报告。换序卷不进入主卷分母。

## 离线命令

完整仓库根目录，Python 3.12。一次只把一案的 paper 交给独立进程，关闭检索、其他工具、跨案历史及附加提示。lookup 从本题提取结构化资料。request 生成字节，不联网。

```sh
python -m pip install -r chart_plugins/requirements.txt
python -X utf8 -B study_resources/daliuren_100/verify.py
python -X utf8 -B study_resources/daliuren_100/exam.py paper --case F22D001
python -X utf8 -B study_resources/daliuren_100/exam.py lookup --case F22D001
python -X utf8 -B study_resources/daliuren_100/exam.py paper --case F22D001 --order reordered
python -X utf8 -B study_resources/daliuren_100/exam.py request --case F22D001 --provider step --out one.json
python -X utf8 -B study_resources/daliuren_100/verify.py --opening /judge/daliuren100/opening.json
python -X utf8 -B study_resources/daliuren_100/exam.py score --case F22D001 --answer A --opening /judge/daliuren100/opening.json
python -X utf8 -B study_resources/daliuren_100/exam.py summary --receipts /archive/index.json --opening /judge/daliuren100/opening.json
```

A 是参数示例。公版可重建和核查输入。裁判版同时校验六版原始判分承诺和新卷答案摘要。收件文件的 cohort 为 daliuren100，其他字段及隔离要求与[第 22 批](../../../questions/22/)一致。拒答、弃答及格式无效按错计，未决不发布准确率。合成验收不作为模型成绩。原帖、答卷和解答留在本地，结构化事实及程序沿用[分项许可](../../../LICENSE.md)。
