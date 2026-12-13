# 第二十一批现代断事 · field-v0.21.0

[公开原始盘面、改写题目和选项](cases.json) · [逐案题源](source_index.json) · [原始材料和许可](RIGHTS.md) · [冻结清单](manifest.json) · [外置答案承诺](commitment.json) · [历史答帖准确率](HUMAN_REFERENCE.md)

129 宗现代问事，来自 117 个可辨认的发帖人或事件分组。每宗只问一个有反馈的结果，按内容判对错。没有将排盘、背诵或古籍阅读作为计分题。与其他版本的同案换盘和换序不增加原案数。

|原始术数|新增事件|随题给出的资料|
|---|---:|---|
|奇门遁甲|66|原始九宫、星门神干索引、四柱、旬空、宫位地支和星门五行关系|
|梅花易数|25|原始本互变卦、体用、动爻、错综、爻辞及相关五行|
|大六壬|16|天地盘、天将、月将、四课三传、旬遁、空亡和六亲|
|金口诀|4|原录地分、月将、人元、贵神、将神、用爻和空亡|
|庙签|18|22 支六十甲子签，按原问顺序列签号、干支、四句签诗和已知渠道|

有原始钟时的案件还列出钟时四柱、四柱旬空和次日起十二日的干支。签诗另按原录顺序核对。原帖中的签诗异文照录，不提供事后解签结论。

## 同题换盘

- **原录卦**。25 宗梅花保留本卦和动爻，另排纳甲、小成图、周易单动爻、焦氏易林各 25 份。14 宗与按时刻重新起卦的本卦和变卦相合，两组存在重合。
- **原载钟时**。110 宗在东八区标准时假设下另排大六壬、小六壬、时间梅花、时家奇门和时间卦的纳甲、小成图、周易单动爻、焦氏易林。太乙时计另有 70 宗通过传本十项核对。F21L011 按原帖指定的酉时占，原载钟时为午时，原课单列。
- **流派差异**。原奇门和统一拆补转盘的局数在 F21Q018、F21B003、F21B010、F21B022、F21B023、F21B024 不同。保留原盘与重排盘。局数相同也不意味着九宫每一项相同。金口诀使用原课地分，没有从其他时刻推造地分。

共 129 张原盘、100 张原卦换盘、950 张按时刻复排的盘。每张有主序和换序，共 2,358 份。比较太乙和其他术数只取都已排出的事件。另有[奇门原盘百题和跨批九法百题](../../benchmarks/study_resources/clock_matched_v2/)，沿用相同的请求字节。

## 离线使用

完整仓库、Python 3.12。先安装固定依赖。出卷在隔离的研究环境中进行，受试进程只接收一案一盘。lookup 显示题面已有的辅助材料。网络搜索、历史会话、额外提示和外部工具均关闭。研究索引、其他题、裁判材料、收件目录不得挂载给受试进程。

```sh
python -m pip install -r chart_plugins/requirements.txt
python -X utf8 -B field_round21/exam.py verify
python -X utf8 -B field_round21/verify.py
python -X utf8 -B field_round21/exam.py paper --case F21O001
python -X utf8 -B field_round21/exam.py lookup --case F21L011
python -X utf8 -B field_round21/exam.py paper --case F21M006 --view jiaoshi_recorded_pair --order reordered
python -X utf8 -B field_round21/exam.py request --case F21Q032 --view taiyi --provider astra --out sample.json
```

原盘省略 --view。原卦换盘有 najia_recorded_hexagram、xiaochengtu_recorded_hexagram、zhouyi_recorded_line、jiaoshi_recorded_pair。时间换盘有 daliuren、xiaoliuren、meihua_time、qimen_time、najia_time_hexagram、xiaochengtu_time_hexagram、zhouyi_time_line、jiaoshi_time_pair、taiyi。可选范围见清单。

## 隔离评分

单选题二至五选项分别为 49、36、40、4 道。主卷在相同术数及选项数的组内平衡正确位置，最多相差一次。换序卷只把选项循环左移一位。均匀猜测整批期望准确率 36.67%，只选最长选项、并列时等概率选择为 38.89%。保留长度偏差检查。两种顺序和各术数分别报告。多课或连续提问按已知发帖人分组，尤其 F21L002 至 F21L004 是同一人的三次月问。

request 生成文件，不向服务商发送。请求模板为 gpt-6.2-astra/max 和 step-5/high。每份原生请求、全部可见文字、非文本输出、工具参数与返回、错误和中断均需本地独立留存，首答与补答分开。密钥不入档。受理状态未知不重发。由研究方在盲审签署后提供独立答案文件，程序核对其 SHA-256。合成测试只检查程序行为。

```sh
python -X utf8 -B field_round21/exam.py score --case F21Q001 --answer A --opening /judge/field21/opening.json
python -X utf8 -B field_round21/exam.py summary --receipts /archive/index.json --opening /judge/field21/opening.json
```

A 只是参数示例。回执索引由 manifest_sha256、cohort（field21）、rows 组成。每行有 provider、case_id、order、request、receipt。后两项为相对索引的路径。换盘编号形如 F21Q032@taiyi。字母按实际呈现顺序还原为选项内容再评分。分母为该方法的完整计划数，弃答、拒答及无效格式均计错。缺件、身份不符或待审则该组准确率留空。省略 --opening 只统计收件。
