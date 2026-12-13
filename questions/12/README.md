# 现代实占第十二批

本批新增 **37 宗现代原案**，累计 666 宗、28 个原始术数标签。另收 1 宗事件年代未知的小六壬案例，独立保留。37 宗现代原案各有冻结基准卷和一份换序卷。

| 原始术数 | 新增现代事件 | 原盘与反馈 |
| --- | ---: | --- |
| 江氏小六壬 | 11 | 原作者回顾，按数字或日时给原输入和可复算的六宫。11 宗归同一作者组。 |
| 小雷诺曼 | 10 | 公开原牌序、牌位与后续回报，保留人答的错例。 |
| 西洋卜问 | 9 | 2 宗有公开事前判断和事后回访，1 宗在结果发生后征集盲答，另 6 宗来自回顾。 |
| 卢恩符文 | 3 | 2 宗有分帖原盘和后来回报，1 宗为同帖回顾。保留实际符文及当时使用的顺序和方向。 |
| Vera Sibilla | 1 | 公开原牌和后来回访。 |
| 印度 KP 编号卜问 | 1 | 专业刊物原报数为 75，原盘、回报和独立复算可核。 |
| Symbolon | 1 | 有原牌、事前原答和主持揭晓。 |
| 日本御神签 | 1 | 原签照可核签号与吉凶，结果来自本人回顾。 |

新增两个原始术数标签为江氏小六壬与 Symbolon。未获得符合本批条件的同场冠军原答。正式冠军的已核题目见[历史赛事参照](../../docs/modern100/HUMAN_REFERENCE.md)。原盘、回顾、结果发生后盲答三类人答按原证据记录。

## 出卷和查盘

完整仓库中使用 Python 3.10 或更新版本。每案仅发指定问题、候选和排好的盘。选项位置用冻结种子分配，换序检查使用同案的相反版本。

~~~powershell
python -X utf8 -B field_round12/paper.py verify
python -X utf8 -B field_round12/paper.py paper --case F12-XLR-01
python -X utf8 -B field_round12/paper.py lookup --case P12A075
python -X utf8 -B field_round12/paper.py paper --case M12-S01 --form reordered
~~~

卜问材料随案提供天体和宫头，以及传统宫主、尊贵、互容、KP 星宿主与分主等计算字段。助查涵盖各版 **63 份西洋盘和 15 份 KP 盘**，包括一宗原始印度卜问的既有西洋换盘。 [完整卜问助查](../../benchmarks/study_resources/horary_field_support/) · [原生易占固定百题](../../benchmarks/study_resources/native_yi_100/)

## 评分

裁判用 [冻结清单](forms_manifest.json) 找到模型实际收到的顺序，把字母还原为选项内容。开启文件按原卷内容承诺保存在裁判目录。计分按各组事实答案独立计算。

- [西洋及 KP 主卷](astro/)与[补卷](astro/supplement/)分别调用 `exam.py score --case <案号> --variant base --answer A --key <开启文件>`。换序传 `rotate`。
- [小雷诺曼及 Vera Sibilla](europe/)调用 `case_cli.py score <案号> --key <开启文件> --answer <所选文字>`。
- [小六壬](rare/)调用 `bench.py score original <开启文件> <答卷>`。换序传 `swapped`。`bench.py lookup <案号>` 可取得原输入和复算盘。
- [卢恩、Symbolon、御神签](minority/)调用 `bench.py score --key <开启文件> <答卷>`。提交按该卷选项文字计分。

[逐案题源与许可](RIGHTS.md) · [跨版原案登记](../../docs/modern100/registry/)
