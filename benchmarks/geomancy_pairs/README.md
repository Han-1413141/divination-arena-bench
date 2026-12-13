# 同一组四母的两种地占读盘条件

六个原始事件各有事前公布的四母，合计七个事实问题。此卷保留原案号、题干、选项和问事时已有的背景。每种条件均有六张预排盘，可评七项；两种条件合计十四个作答机会，底层仍为六个事件。原问的论坛读者使用西非地占。本项目没有找到读者按这两种派生盘作答的同期记录，同条件人类成绩为空。[原案、反馈与来源](../../docs/WEST_AFRICAN_GEOMANCY.md)

| 条件 | 根据原四母给模型什么 | 与六张西非原盘逐位比较 |
|---|---|---|
| `western_15` 西方十五图盾盘 | 四母、四女、四侄、左右证人、判官的点形、名称、生成关系 | 每案前十五位的点形全部相同，合计 90/90。读法、图名和盘中角色按西方传承给出 |
| `islamic_16` 伊斯兰地占十六图 | 依刊行图例的行列方向重新排四女和后续各图，给出各位置的名称 | 每案的四母相同。余下 72 个盘位中，46 个点形和西非原盘不同 |

这些结论限于此处指定的版本。母图已经由问事人给出。没有重新摇卦、推测原始划点次数或把西方十五图补写成西非十六宫。阴阳单双的计算、先后次序和馆藏铭文的适用范围分别见[西方规则](../../charts/method_support/world_charts_sources.md)和[伊斯兰图例](../../charts/method_support/world_records_next/README.md)。六案共享原卷的事件与题主关联；同案两种盘须随原案分组，切分时保留[原来源组](../forms/v15_source_blocks.json)。

西方盘在每个位置直接列拉丁名、中文名、简义及传统配属。点形以自上而下的四行记数，两份不同的早期印本逐图核对，16 图 64 行均可对应。中文简义由本项目依据历史版本重新撰写，未复制馆藏图像。[Cattan，1591 年英译本，第 12 页](https://wellcomecollection.org/works/gk8r8xpn/items?canvas=40) · [Turner，1655 年英译本，第 3 页](https://en.wikisource.org/wiki/Page:Fourth_Book_of_Occult_Philosophy,_1655.djvu/27) · [结构化释义](western_figures.json)

伊斯兰盘每个位置附有另一刊本的图名对照。开罗 1952 年《الفصل في أصول علم الرمل》印刷第 8、11、39 页自顶向下读点。十六个名字中，十个可以稳定读出四行图形；从点形反查名称时，只有五形的名称单一且各页相符。程序为其余十一形保留空的唯一名称，并给出能由具名印区核定的各个读法及页码。这份参考与构盘用的刊行图例分别标明，所取为术语、读数和自行撰写的索引。[1952 年刊本](https://archive.org/details/AAlexandrina-091908) · [逐形对照](arabic_zanati_1952_by_marks.json) · [西方旧刊与权利说明](western_sources.json)

同盘还列出 Paul Tannery 文集 1920 年第四卷第 410 页比较表中的阿文图名。这张表的 16 行各配一种不同点形，有些格内列多种拼写。原表逐行未给出单一阿文抄本页码，因此程序直接标示为该比较表的记录。[比较表原页](https://archive.org/details/in.ernet.dli.2015.377302/page/n436/mode/1up) · [16 行结构化校录](tannery_1920.json)

## 出卷、查询和评分

在仓库根目录运行，Python 只需标准库。研究者可用 `verify` 获得各条件的摘要。单案出卷直接给出全盘。查盘只读取同案指定位置，题面保留原来的选项顺序。换序检查另外使用 `--order rotated`，答卷按显示的内容评分。

```sh
python -B geomancy_pairs/run.py verify
python -B geomancy_pairs/run.py paper --profile western_15 --case EV-C87D6A52B4
python -B geomancy_pairs/run.py lookup --profile islamic_16 --case EV-C87D6A52B4 --position 6
python -B geomancy_pairs/run.py decode --profile western_15 --case EV-C87D6A52B4 --order rotated --question Q1 --label A
python -B geomancy_pairs/run.py score --profile western_15 --order primary --key /path/to/holder_key.json --answers /path/to/responses.json
```

答卷顶层填写 `profile`、`profile_sha256`、`order`、`cases`。每个案号下填写本次使用的 `paper_sha256` 和按原问编号索引的 `answers`。案号、分数项以及原序和换序的单案摘要见[冻结清单](manifest.json)。原序、换序和两种术数条件分别出成绩。开放问题沿用原案的双人盲裁程序，可另传 `--decisions`；裁决文件还须绑定所用条件和顺序。模型原始输入输出由运行方另行留存，本包的示例均未调用模型。
