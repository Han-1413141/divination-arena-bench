# 日本易占练习与射覆 · field-v0.43.0

2006 至 2015 年，日本易占论坛 9 个主题中有 18 宗可以复原答者盘、作答顺序和揭晓的原问。17 宗开放作答，1 宗保留原来八个选项。每宗只按原问计一次。题主署名相符的 9 宗为主组，另 5 宗的回帖关联较弱。职业、收藏、想买的物件和想吃的食材共 4 宗作补充。

[开放题](open/cases.json) · [题源与时刻](open/source_index.json) · [八选一](cases.json) · [对应题源](source_index.json) · [附盘](reader_boards.json) · [资料与许可](RIGHTS.md) · [历史人答](HUMAN.md)

## 同一问事给哪些盘

| 试卷 | 独立原问 | 输入数 | 处理 |
|---|---:|---:|---|
| [易占原卦](open/) | 17 | 51 | 原盘与经文、只给原盘、不提供卦盘各一份 |
| [小成图](small/) | 17 | 17 | 同一原卦与之卦，八宫地盘、天盘、各宫取卦与逐宫正推路径 |
| [焦氏易林](forest/) | 17 | 17 | 同一卦对，各取四库本所载的林辞 |
| [单动爻梅花](plum/) | 11 | 11 | 体、用、互、变与各卦五行生克，不推定未载的月令 |
| [附盘一](peer1/)至[附盘四](peer4/) | 12 | 30 | 依次取同题的下一位可判读者盘，各 12、8、6、4 题 |
| [原八选一](source_index.json) | 1 | 14 | 原答者盘、原记录、无盘、另一位答者盘、小成图、焦氏易林、梅花共七种，各主序及换序一次 |

合计 **140 份题面、18 宗原问**。方法和条件分别计分。跨方法计算差值时，只在相同题号的交集里比较。第 19 号属意向题，原选项为日语食材，附中文释名。原来只有一个问题，换序用来检查位置影响，不据此估计总体准确率。源清单第 18 号因题主关联及可接受店铺类别有争议，保留空号。

易占条件给出从初爻至上爻的阴阳、动静与爻数，列出互、错、综，按固定版本给本卦和之卦的卦辞、六爻经文、爻位关系及《易学启蒙》取辞参考。三卦并列的两题按原帖的本卦、中卦、之卦分别记录。小成图和林辞用本卦、之卦。题主另给一卦的题目，在更换答者时保持该提示盘。八面骰的记号从初爻往上核对，乾、坤是老阳、老阴，震坎艮为少阳，兑离巽为少阴。只在原盘和骰面可以互证的条目使用。详见[盘例说明](RIGHTS.md)。

## 准确率

论坛回答的首份可判结果为主组 0/9、次组 0/5、补充开放题 0/3、补充选择题 1/1。答者有可能看到前面讨论，成绩只代表这些历史回答。没有正式冠军排名。尚未提交受试模型。本版试卷以事前材料为限，匿名改写为中文。提示与合格答案的粒度按题主原意处理，查看[开放题判定范围](open/rubrics.json)。

正式测评每道题单独起进程，一个进程只给一个条件和一个用户消息。无搜索、会话历史、额外系统消息或在线工具。排好的数据随题发给模型。查阅命令供研究者核对，答题环境不挂载题源、其他试卷及裁判材料。回执保留实际请求、首答、补答、非文本输出、可见工具记录、失败与中断，按原生响应 ID 核重。

选择题先将回答映射成所选内容，再和密封答案比较。首答、换序、无效和弃答均单独登记。开放题使用[独立双人盲评和分歧裁决](../field_round27/OPEN_GRADING.md)，仅完全命中得 1 分。部分命中、弃答和终态无效作答得 0 分。缺失或中断待核时暂不公布分数。开放卷和选择卷分别冻结。附盘不进入新案分母。

## 离线出卷、核对与评分

用 Python 3.11 或以上，在仓库根目录或下载包的 `source_and_tools` 根目录运行。出卷、离线检查和查询只用标准库。签名核对另按[依赖清单](../field_round27/requirements-review.txt)安装。`check_all.py` 在本地试验模拟收件，命令中的 `request` 只输出请求文件。

```sh
python -X utf8 -B field_round43/check_all.py
python -X utf8 -B field_round43/open/exam.py paper --case F52AC016
python -X utf8 -B field_round43/lookup.py F52AC016 --field reference --field 答者盘 --field 原列中卦
python -X utf8 -B field_round43/lookup.py F52AC017 --series forest --field reference --field 答者盘 --field 林辞
python -X utf8 -B field_round43/peer1/exam.py paper --case F52AC010
python -X utf8 -B field_round43/exam.py request --case F52AC019 --order reordered --provider astra --out request-a.json
python -X utf8 -B field_round43/open/exam.py request --case F52AC002 --provider step --out request-b.json
```

选择卷的索引标识为 `field43`，每一行含 provider、case_id、order、request、receipt。开放卷按目录、提供商及输入条件分开收件，行内用 view 代替 order。两类索引都含 manifest_sha256 与 rows，路径相对索引目录。开放卷运行判分时，试卷目录和答案目录使用相同名称。只有持有对应密封答案及独立签审材料的评分方可运行以下步骤。

```sh
python -X utf8 -B field_round43/exam.py summary --receipts /archive/choice.json --opening /judge/field43/opening.json
python -X utf8 -B field_round43/open/exam.py inventory --receipts /archive/open.json --provider step --view native
python -X utf8 -B field_round43/open/exam.py prepare --receipts /archive/open.json --provider step --view native --opening /judge/field43/open/opening.json --out review.json
python -X utf8 -B field_round43/open/grade_signed.py --receipts /archive/open.json --provider step --view native --opening /judge/field43/open/opening.json --review review.json --votes /review/votes.json --trust /review/trust.json --trust-sha256 TRUST_SHA256
```
