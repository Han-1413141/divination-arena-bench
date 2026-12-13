# 第三批赛事和实占题源

本批收录 **33 个新进入发行题库的事件，共 36 道不同的事实题**。同一法国升学案保留了两位读者使用的西洋和印度问盘，按方法分别出卷后共有 34 个题包、37 个计分项。[逐案题源、原始观测与权利](../questions/03/catalog/)按题号相互关联。[离线下载](https://github.com/Han-1413141/divination-arena-bench/releases/tag/field-v0.3.0)提供各组的题面、查盘程序、来源索引和可公开的原盘。

| 题源 | 事件 / 事实题 | 原案和历史人答的性质 |
|---|---:|---|
| 天机六爻联赛第 19、25 期 | 2 / 2 | 两道失物整题，各有一份当届冠军的原答，整题全对为 1/2。第 19 期有本届奖赏证据，第 25 期还用跨届账号核定榜首身份。这两个原题位此前已经出现在赛帖目录，此次首次还原成可计分题。 |
| 波兰 Kipper 与俄语论坛牌法 | 10 / 10 | Kipper 共 6 题，明确人答为 2/5，另 1 题多猜。俄语读者署名的 Цыганский оракул 有 4 题，人答 2/4；所用牌的出版版本未载。两类均为普通读者，无冠军。 |
| 法语 Astro-Ciel 西洋卜问、印度问盘 | 5 / 5 | 三道事前问事和两道题主已知答案的读者练习分别统计。原西洋答手为 3/3、0/2，同一升学案的印度问盘读者为 0/1。 |
| 日本 5ch 易占 | 16 / 19 | 14 场发生在日常生活中的猜题有 16 问，另两场随机抽词有 3 问。均保存原卦、发题标记、揭晓和普通读者答帖。原盘相同的代表读者在两组分别答对 3/16、3/3。 |

截至本批，四个公开版本登记 **411 个事件抽样组**。剔除确认的同案换盘后，共有 **461 个按原评分规则登记的问题位置**。基础版仍有两道公寓购房题可能指向同一买方和房产。按现有分组、在没有其他跨站重案的条件下，对应 460–461 个问题目标。库中也有已知结局后的竞猜、原图缺失的诊断和受干预的事件；这些都有标注，不能把 411 组统一当作事前盲测样本。[前三版计数依据](../sources/raw_data/field_sources/cross_release/) · [本批逐组人答](../questions/03/GROUP_REPORT.md) · [逐案题主是否已知答案](field03-evidence/README.md)

## 按案号、术数或站点找原始数据

以下命令在完整仓库根目录运行，均离线。结果包括公开到哪一级的原站位置、原始观测文件和权利说明。第三批的原问、原盘和楼层也可直接从[逐案来源 JSONL](../questions/03/catalog/sources.jsonl)查到。同一案号的多问或多盘保留多行。

~~~sh
python -X utf8 -B source_lookup.py --list
python -X utf8 -B source_lookup.py --case EU-173 --raw
python -X utf8 -B source_lookup.py --release field-v0.3.0 --method kipper
python -X utf8 -B source_lookup.py --source cuorifiori
~~~

第三批用 `python -X utf8 -B field_round3/verify.py` 核对。研究者索引可能通向揭晓，正式受试只接收各分卷的单案出卷及查盘输出。[赛事百题的原题](../sources/raw_data/field_sources/contest100.csv)与[早期 Astra 百题的成绩及资料](../sources/raw_data/field_sources/legacy_pilot/)沿用既有版本。本批没有派发模型。
