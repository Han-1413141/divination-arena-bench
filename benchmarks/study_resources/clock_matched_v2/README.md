# 原盘奇门百题与同案换盘百题

本版汇集[第十六批](../../../questions/16/)、[第十七批](../../../questions/17/)、[第二十批](../../../questions/20/)和[第二十一批](../../../questions/21/)可核对时刻及四柱的 174 宗现代事件。用同一件事、同一句问题和同一组选项比较不同盘面的答题准确率。各方法只得到对应盘面及配套资料。沿用原版位置和裁判判据，没有把换盘包装成新事件。

|名单|宗数|原录或复排|当事人或事件组|均匀猜测期望|只猜最长项期望|
|---|---:|---|---:|---:|---:|
|native_qimen100|100|原始奇门九宫|96|38.72%|42.08%|
|qimen_replay100|100|同卷原始奇门与拆补转盘|96|38.72%|42.08%|
|fixed100|100|八法|100|35.12%|37.20%|
|eight_all_clusters|154|八法完整分组|154|36.84%|38.39%|
|nine_with_taiyi|100|九法，限太乙核验通过|100|36.50%|38.58%|

**九法百题**来自奇门原案 60 宗、梅花 23 宗、大六壬 13 宗、金口诀 4 宗。各法共用 100 个事件，主卷每法 100 题，换序每法另 100 题。八法百题与九法百题重合 64 宗。两套名单来自不同筛选条件，跨术数比较须在同一名单内进行。原盘奇门和九法百题重合 60 宗。

## 取样和排盘

原盘奇门百题使用第十七批 14 宗、第二十批 20 宗和第二十一批 66 宗。其余早期奇门案件未纳入此固定卷。此组保留原流派及原明示的开标时刻，包含 4 个重复分组内的额外事件。算置信区间或做抽样时按 cluster 聚类。原始盘与统一重排盘可能相同或部分相同。

八法和九法均采用东八区标准时假设。去掉按预定开标时刻起盘的 F17Q002，再对每一可用方法组合分别筛选。用固定种子 modern-clock-v2-primary-2026-12-12、分隔符 | 与事件号拼接后取 SHA-256，按十六进制值升序，每个已知分组只留第一宗。八法按此前顺序取前 100 宗，另列全组。九法从有太乙核验记录的 109 宗筛选，去重后刚好 100 宗。时间与盘面条件先于评分确定。匿名发帖人跨站身份可能无法匹配。

- 大六壬、小六壬、时间梅花、拆补转盘奇门按[时刻规则](../clock_replay/)复排。
- 时间卦的本卦、动爻和变卦分别送入[纳甲和小成图](../timed_hexagrams/)以及[周易单动爻和焦氏易林](../single_line_readings/)。这些读法共享同一卦，分析时应考虑相关性。
- 太乙时计按遁局的十个核心字段校勘，资料不完整或有异文的局不出题。金口诀缺少真实地分时不推造，故没有用普通时钟替代它的原录输入。

[清单](manifest.json)保留 1,601 个事件与盘面的组合，各有主序和换序，合计 3,202 份。1,427 个组合复用了既有试卷和请求的完整字节，174 个组合为补排。清单保留分组筛选前的候选项。五个名单合起来实际引用 2,936 份不同顺序的题面。按事件、视图、顺序和受试型号对照请求摘要，已提交或受理状态未知的请求不重发。

## 命令

在完整仓库根目录运行。试卷包也可按 cohorts 目录中的名单直接取单份 JSON。受试进程不可访问清单或其他试卷。

```sh
python -m pip install -r chart_plugins/requirements.txt
python -X utf8 -B study_resources/clock_matched_v2/verify.py
python -X utf8 -B study_resources/clock_matched_v2/compare.py list --cohort nine_with_taiyi
python -X utf8 -B study_resources/clock_matched_v2/compare.py paper --cohort native_qimen100 --case F17Q001 --method qimen
python -X utf8 -B study_resources/clock_matched_v2/compare.py lookup --cohort nine_with_taiyi --case F21Q032 --method jiaoshi_time_pair
python -X utf8 -B study_resources/clock_matched_v2/compare.py request --cohort nine_with_taiyi --case F21Q032 --method taiyi --order reordered --provider step --out sample.json
python -X utf8 -B study_resources/clock_matched_v2/compare.py summary --receipts /archive/index.json --judge /judge
```

默认名单为 fixed100，原盘奇门使用 qimen，复排奇门使用 qimen_time。其余方法见 list。request 只落盘。模拟回执测试检查字段、顺序、跨批回执去重和缺件处理。

使用[第二十一批的索引格式](../../../questions/21/)，cohort 为 clock-matched-v2，manifest_sha256 取本目录清单的原始字节摘要。原盘使用案号，换盘使用案号@视图名。request 与 receipt 指向相对索引所在目录的原件。程序校验原始请求、型号和响应号。授权裁判在盲签后从独立目录传入四份 field16、field17、field20、field21 的 opening.json。省略 --judge 时只看收件。每一方法、每个受试型号、每个顺序独立算准确率。未完整回收则该组无完整分数。原始盘、辅助古籍、发帖记录和证据层级沿用各原版的使用范围。
