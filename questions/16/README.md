# 现代实占第十六批

本批 26 宗现代断事，每宗一问。每题给原盘、题干、可选回答和本案辅助信息。按原法、起盘方法及证据分组。每组只统计命中事实的准确率，换序另报。未新增赛事冠军题。[原始来源](source_index.json) · [权利与证据](RIGHTS.md) · [主卷清单](manifest.json)

| 原始方法 | 事件 | 获得的观测和程序辅助 | 结果依据 |
|---|---:|---|---|
| 大六壬 | 6 | 四课、三传、天地盘、天将、旬空、地盘反查 | 发帖人后续反馈 |
| 金口诀 | 3 | 四位、月将、地分、用爻、动例、空亡 | 发帖人后续反馈 |
| 小六壬报数 | 1 | 三段数字、顺数起止和末宫 | 作者事后转述，单列 |
| 小雷诺曼 | 9 | 主牌、跳牌及原帖有记载的派生牌，按牌号选取中英文名和中文释义 | 两名问事人的 8 宗日常实占和 1 宗回顾练习 |
| 欧洲地占 | 7 | 四母原始编码、16 位盾盘、12 宫及符名释义 | 同一专栏作者的回顾 |

[东八区假设组](time/)仅取 9 宗中文论坛问事，每宗可换排大六壬、小六壬时课、时间梅花、时家奇门，另有 7 宗太乙，共 43 份。论坛显示时区无法单独证实起课地点。6 份大六壬原课中，4 份天将分布与统一贵人设定下的复盘有差异。2 份金口诀原录月将与按中气排大六壬不同。原盘和假设组分开评分。F16-LR-02、F16-LR-05 的太乙传本字段有异文或缺载，无太乙题。严格同一时区比较的题数未增加。

## 复现与单题调用

使用同一 Git 标签完整检出，仓库根目录、Python 3.11 标准库。下列命令均离线。原始来源索引供组织者核对，题面由 paper 生成。单个受试进程只接收一案一盘，不提供仓库、索引、其他答卷、联网搜索或附加系统消息。lookup 内容已经随题给出。

```sh
python -X utf8 -B field_round16/exam.py verify
python -X utf8 -B field_round16/exam.py paper --case F16-LR-01
python -X utf8 -B field_round16/exam.py lookup --case F16-JK-01
python -X utf8 -B field_round16/exam.py score --case F16-LR-01 --order reordered --opening OPENING.json --answer A
python -X utf8 -B field_round16/geomancy/rebuild_charts.py
python -X utf8 -B field_round16/time/build.py --verify
python -X utf8 -B field_round16/panel.py paper --case F16-LR-01 --view taiyi
python -X utf8 -B field_round16/verify.py
```

原始材料及查盘命令可由仓库复现。对 43 张时间盘重新历算还需要研究方三式录文和规则代码，见[核对记录](time/validation.json)。小六壬报数和地占盾盘可直接从公开原始数字重算。

## 模型比较和收件

[冻结计划](panel.json)对 gpt-6.2-astra/max 与 step-5/high 使用相同问题和选项，主序加换序各模型 138 份。跨术数换盘只换盘面、方法及对应助查，不另造事实。选项按固定散列排列案号后，在原法和选项数相同的组内依次轮换起点。换序沿原顺序再移一位。字母按本次发卷映射为文字，接受内容完全相同的回答。正确字母未强制均分。A 仅演示接口。

```sh
python -X utf8 -B field_round16/panel.py verify
python -X utf8 -B field_round16/panel.py request --case F16-LR-01 --provider astra --out request.json
python -X utf8 -B field_round16/panel.py readback --case F16-LR-01 --provider astra --request request.json --receipt receipt.sse
python -X utf8 -B field_round16/panel.py summary --receipts receipts.json
python -X utf8 -B field_round16/panel.py summary --receipts receipts.json --opening OPENING.json
```

收件索引使用 [原生回执规范](../../benchmarks/study_resources/mixed_fact_trial/README.md)，cohort 为 field16，manifest_sha256 为 panel.json 的字节摘要。原卷按案号定位，换盘在索引案号后加 @ 和方法代码，事件号始终保留原值。每次请求及完整原生回执分别存放，图像、工具事件、错误、中断和未知状态按实际发生保留。只在完成独立盲审后于隔离环境提供外置开启文件。每个模型、原法或假设组、选项顺序的分母取全部计划事件，弃答和格式无效均不命中，状态未知、缺失或待审时不报该组最终准确率。该工具离线核对留存文件，不能独立鉴别服务端身份或替代派题授权。
