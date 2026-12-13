# 第十七批现代断事 · field-v0.17.0

52 宗现代事件，52 道原盘题。每题只问一项有后续记录的事实。14 宗另附 64 张同案换盘，116 份题面各有一道换序检查，共 232 份。换盘与换序复用同一事件、问题、选项内容和结果。按术数、原盘或换盘、初始顺序或换序分别报告准确率。

|原盘|案数|随题提供|结果依据|
|---|---:|---|---|
|[奇门](qimen.json)|14|原局、四柱、九宫、方位和标记所在宫位|先有原帖和答帖，后有本人或代问者反馈|
|[基珀牌 Kipper](kipper.json)|13|牌阵、原列合计牌、德中牌名和释义|四位发帖人回报的日占或周占经历|
|[庙签](oracle.json)|13|签系、签号、四句签诗、该题判定范围|3 宗有事前记录，10 宗事后回顾|
|[皙墨星标射覆](dice.json)|12|固定盘、变盘、体用记号及读法|同一作者事后记录的揭晓物品|

[来源与权利](RIGHTS.md) · [逐案研究索引](source_index.json) · [冻结清单](manifest.json) · [答案承诺](commitment.json)

## 用同一时间换盘

14 宗奇门采用原始时刻，在东八区标准时假设下另排大六壬、小六壬时课、时间梅花、拆补转盘奇门各 14 张，太乙时计 8 张。原帖未明示时区。四柱与原盘全部相符，F17Q003 和 F17Q004 重排局数有异，按流派保留两版。F17Q002 取原定开标时间。太乙只出十项校勘一致的遁局，缺盘不计作答错。跨术数比较取同一事件交集。具体规则和复现边界见[时刻复排](../../benchmarks/study_resources/clock_replay/)。

## 使用方法

在完整仓库根目录安装依赖。出题程序与受试环境分离，每次只交付一份 paper 结果，lookup 用于核对随题附带的辅助资料。禁用搜索、工具、历史会话和附加指令。每个被试、案例、盘面和顺序单独启进程。受试方不得访问仓库、来源或其他题。

```sh
python -m pip install -r chart_plugins/requirements.txt
python -X utf8 -B study_resources/clock_replay/check.py
python -X utf8 -B field_round17/exam.py verify
python -X utf8 -B field_round17/verify.py
python -X utf8 -B field_round17/exam.py paper --case F17Q001
python -X utf8 -B field_round17/exam.py lookup --case F17K001
python -X utf8 -B field_round17/exam.py paper --case F17Q002 --view taiyi --order reordered
python -X utf8 -B field_round17/exam.py request --case F17Q001 --provider astra --out q1.json
```

原盘省略 --view，同案换盘可选 daliuren、xiaoliuren、meihua_time、qimen_time、taiyi。初始卷在术数和选项数相同的组内平衡正确位置，各位置次数最多相差一次。换序卷循环左移一位。request 仅生成请求文件。两种请求格式为 gpt-6.2-astra/max 和 step-5/high。verify.py 使用模拟回执检查协议，无实测分数。

## 隔离评分

以下命令供持有独立答案文件的裁判使用。原始回执先封存、盲审，签署通过再开启。程序校验答案文件摘要，盲审签署另由研究方执行。A 是命令示例，按相应卷的选项内容评分。

```sh
python -X utf8 -B field_round17/exam.py score --case F17K001 --order reordered --answer A --opening /judge/field17/opening.json
python -X utf8 -B field_round17/exam.py summary --receipts /archive/index.json --opening /judge/field17/opening.json
```

回执索引字段为 manifest_sha256、cohort（field17）、rows。每行含 provider、case_id、order、request、receipt。文件路径相对索引，换盘 ID 写作 F17Q002@taiyi。省略 --opening 可统计收件状态。按组以答对数除以计划题数，弃答、拒答和格式无效均计错，缺件或身份未核实的组不出完整准确率。两种顺序独立报告。不得把回执错误作为可自动重发的依据。
