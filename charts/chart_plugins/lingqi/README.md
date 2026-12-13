# 灵棋经的三位与卦名查表

`lingqi-siku-body-v1` 覆盖 124 个有字卦及十二枚全覆。只接受原来掷出的三组字面计数，或按上、中、下分组的十二个 0/1 值。上、中、下各四枚，不把缺失记录当作零枚，不补投。程序输出卦名、象名、三才各位的数目和阴阳程度、空位、两两阴阳异同、题头所配的卦象和方向。两位中有空位，阴阳比较记空。没有生成断词或引入现代问事结果。

## 调用

使用 Python 3.10 以上，在仓库根目录运行。`modern_input.json` 只收[一宗 2020 年公开问事](https://www.bilibili.com/read/cv8502454)原报的三组数字。该文未交代事件最终结果，用于核对读盘，新增实占计分 0 宗。

```sh
python -X utf8 -B chart.py build lingqi_jing --input chart_plugins/lingqi/modern_input.json
python -X utf8 -B chart.py query lingqi_jing --input chart_plugins/lingqi/modern_input.json --field chart --field reading --field name
python -X utf8 -B -m chart_plugins.verify_lingqi
```

计数用 `counts_upper_middle_lower`。按实投各枚录入时改用 `marked_faces`，其中 `upper`、`middle`、`lower` 各列四个整数，有字记 1。验证枚举全部 4,096 个正反面组合，检查三位计数、125 种结果及组合数量。未假定各卦等概率。旧的 `chart_plugins` 总目录保留部分计算标签，指限定版本下的排盘范围。

## 版本取舍

[数值表](positions.tsv)依据四库本文字。正文取[卷上](https://zh.wikisource.org/wiki/靈棋經_(四庫全書本)/卷上)和[卷下](https://zh.wikisource.org/wiki/靈棋經_(四庫全書本)/卷下)各 62 个有字题头，页尾修订号为 794507、794508。再核对 Kanripo 固定本 [卷上](https://github.com/kanripo/KR3g0028/blob/2382d7d1e2b822a5a8f974b26d6e786b9c8add7d/KR3g0028_001.txt)、[卷下](https://github.com/kanripo/KR3g0028/blob/2382d7d1e2b822a5a8f974b26d6e786b9c8add7d/KR3g0028_002.txt)。`volume` 和 `leaf` 对应该转录的卷号和 WYG 叶面。两份电子转录同属四库本，不据此推定异本一致。

- 依次按三位全有、上中、中下、上下、仅上、仅中、仅下、全覆分组。同组内按上、中、下的字数从少到多列出。四枚同类棋中的 1、2、3、4 记少阳、少阴、盛阳、盛阴，只指三位的数量分类。
- [卷首目录](https://zh.wikisource.org/wiki/靈棋經_(四庫全書本)/卷首)有错位，部分题头有异体字。按正文卦头定三位和名称。昌吉在卷上为 223，卷首列作 221，与戒贪冲突。发阳在卷下位于死象和岁登之间，题头漏百位，按次序记第 117。第 17 项保留兑金，未一概改写成兑泽。第 50 项的候字为两份录文的异体差异。
- `000` 为卷下最后另列的纯阴镘。`slot` 取 125 便于程序查询，`number` 与 `attribute_as_listed` 为空。无形取自卷首。其余项目的卦名、象名和配象只做简体及异体归并。
- 另有 [独立知识卷](../../../knowledge/edition5/)。其受试输入禁用本查表工具。不得在同一会话把真值、题源或解说带入实测。

已有上述 Kanripo 文件时，可在本地执行 `python -X utf8 -B -m chart_plugins.collate_lingqi 目录`，核对 124 处题头的三位、名称、象名、配象、次序和叶面，以及全覆条的存在。程序不联网。

## 署名与复用

古籍公版。卦名、序号、数量、题头配属和叶码为查考数据，未转发整卷录文、现代译注或原帖。转录贡献者见各页修订历史及 GitHub 提交。维基文库标示的转录许可见 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 和上游页面的附加说明。对本项目脚本与自编表的使用见[仓库权利说明](../../../LICENSE.md)。
