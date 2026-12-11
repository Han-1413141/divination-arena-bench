# 赛事与实占增补卷 field-v0.2.0

本次公开 90 个原案、90 个不同的事实问题，其中 5 道有同届冠军答卷，8 道是日本论坛事先选定谜底的竞猜，11 道是意大利传统牌法实占，66 道是有后续反馈的日常问事。这里统计相对既有 GitHub 发行新增的问事。66 个日常案例此前已在本项目本地存档，另有 3 道牌局旧档只留有简题，此次恢复赛事整题。此前冻结的百题、已提交的模型答卷和原版分数均不改变。

[313 行逐题与换盘清单](questions.csv)按事件、方法与题号关联。90 件原案中，66 件可供多种术数读同一原卦。另给上一版的 4 件寻物案配了印度问盘。清单计 313 份方法题面，其中 4 份来自那 4 个旧事件。不能将 313 当作新增独立题数。

| 题组 | 事实题 | 同题历史人答与限制 |
|---|---:|---|
| [天机六爻主联赛](tianji/) | 5 | 2020 年四个赛期，三名同届冠军。五份原答俱全，按整题全对为 **1/5（20%）**。一题原问要求具体分差；若接受包含真值的两点区间，总数为 2/5。三道牌局属于同一类问题。 |
| [日本六选一易占](japan/) | 8 | 八场均将发题时标记与揭晓短语核实相合。25 份方向唯一的首次选择中 3 份正确，另有 2 份多义。限每场与题包原卦相同的一位读者，合计 0/8。无正式冠军，四场的预留文字使用了典故或谐义。 |
| [西班牙牌](regional-cards/) | 7 | 实际列出纸牌与后来结果。五份可判人答中 **2/5** 正确。 |
| [那不勒斯牌](regional-cards/) | 4 | 四份可判人答中 **4/4** 正确。两种牌法的原帖编辑时间、完整牌序和配对法各自分层。[分法计数](regional-cards/human_summary.json) |
| [日常六爻和易占](../community_cases/) | 66 | 原案为纳甲六爻 52、易占 14。元亨 21/31、台湾两站 7/13、英语论坛 3/4。可比较的读者仅覆盖各自问答范围，三组不混算百分比。 |

[印度问盘四案](horary-prashna/)沿用西洋卜问原案的事发问题、原问时地和事实项，分别给出 D1、D9、宫主、月宿等字段。四案在 108 个时地格点复核，彼尔姆一案有两种 D9 上升。另三案没有公开所需地点，未作迁移。[文王卦与易占同一考题](wenwang-reader/)保留源读者记载的父母爻和不同的程序重排，缺失的时地保留空值。这个读者对照不增加事件或正式方法计分项。

## 重新出卷

解压后在根目录运行。完整核验和离线出卷只需 Python 3.10 或更新版本。印度星历的独立重算说明及版本要求在该分卷说明中。

~~~powershell
python -X utf8 -B field_followups/verify.py
python -X utf8 -B field_followups/index.py
python -X utf8 -B field_followups/tianji/engine/bench.py --root field_followups/tianji/edition paper --case TF6A9B44579C7B
python -X utf8 -B community_cases/exam.py paper --case X17511F4041 --method xiaochengtu
python -X utf8 -B community_cases/exam.py lookup --case X17511F4041 --method xiaochengtu --path '["cells","9"]'
~~~

每个分卷附匿名原始观测、研究用出处及许可说明。无再分发许可的整帖、个人资料和图片不随卷发行。比赛反馈、个人反馈和第三方认证的结果属于不同证据层。公开题仍可能被训练语料收录；此批没有加入著名比赛赛果，也没有新派模型。另一场 12 月 11 日的日本射覆已单独[登记事前题面及证据摘要](../prospective/YP-390D6AFF/commitment.json)，不进入上述 90 个历史原案。

[下载本版](https://github.com/Han-1413141/divination-arena-bench/releases/tag/field-v0.2.0) · [此前的 43 案](https://github.com/Han-1413141/divination-arena-bench/releases/tag/field-v0.1.0) · [赛事主版本题源](https://github.com/Han-1413141/divination-arena-bench/releases/tag/sources-v1.8.0-r1)

