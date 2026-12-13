# 第 9 至 11 轮测字原字表

[综合字表](glyphs.json) 按原字查询，使用 UTF-8 编码。第 9、10、11 轮分别收录 5、12、8 宗测字题，共 25 个不同原字。各轮只取 `exam.json` 中 `method` 为“测字”的 `plate.原字`，按卷内顺序编排。与第 25、26 批对照后，“學”“歸”沿用第 26 批的完整条目，其余 23 字为本表新增。常用义为自撰短释，列举日常用法，不针对个案选义。

## 字形和部首

- **结构和部件**按楷书字形描述。左右结构先左后右，上下结构先上后下，包围结构先外后内。“酉、金、車、力、來”保留整字，不再拆分交叠笔画。形体分析不推断字源。
- 部件按第一层分组，每个数组元素表示一个部件。复合部件使用表意文字描述序列。“歸”左部“⿱𠂤止”表示上为“𠂤”、下为“止”。“黃”下部“⿳一由八”表示从上到下为“一、由、八”。“電”下部“⿻日乚”表示“日”与“乚”交叠。程序应保留数组元素原值，显示“𦥯”“𠂑”等部件需使用支持汉字扩展区的字体。
- **部首**使用康熙部首的正体字。如“熊”下部写作“灬”，归“火”部。“迴”外部写作“辶”，归“辵”部。

## 来源与权利

单字来源可在 [Unihan](https://www.unicode.org/charts/unihan.html) 按码位查询。核对部首时使用 [Unihan 17.0.0](https://www.unicode.org/Public/17.0.0/ucd/Unihan.zip) 中的 `kRSUnicode` 和 [CJKRadicals.txt](https://www.unicode.org/Public/17.0.0/ucd/CJKRadicals.txt)，字义参考同版 `kDefinition`。字段说明见 [Unicode 标准附录第 38 号](https://www.unicode.org/reports/tr38/)。

部件位置参照 Andrew West（魏安）的 [BabelStone IDS Database](https://www.babelstone.co.uk/CJK/IDS.HTML)（2025-06-27 版），并与 [CJKVI Database 的拆字资料](https://github.com/cjkvi/cjkvi-ids/blob/master/ids.txt) 交叉核对。两者收录的地区字形有差异。如“麂”有左上包围和上下两种写法，本表选两份资料均收录的左上包围写法。“黃”保留原字，采用两份资料均收录的“廿”下接“⿳一由八”的写法。这里按上述规则整理字形事实，未收录原数据库、字形图、字典释文或字体文件。各参考资料的权利和许可归原提供方，使用原资料请查阅相应来源。

以下保留 [Unicode 数据许可声明](https://www.unicode.org/license.txt)。

```text
UNICODE LICENSE V3

COPYRIGHT AND PERMISSION NOTICE

Copyright © 1991-2026 Unicode, Inc.

NOTICE TO USER: Carefully read the following legal agreement. BY
DOWNLOADING, INSTALLING, COPYING OR OTHERWISE USING DATA FILES, AND/OR
SOFTWARE, YOU UNEQUIVOCALLY ACCEPT, AND AGREE TO BE BOUND BY, ALL OF THE
TERMS AND CONDITIONS OF THIS AGREEMENT. IF YOU DO NOT AGREE, DO NOT
DOWNLOAD, INSTALL, COPY, DISTRIBUTE OR USE THE DATA FILES OR SOFTWARE.

Permission is hereby granted, free of charge, to any person obtaining a
copy of data files and any associated documentation (the "Data Files") or
software and any associated documentation (the "Software") to deal in the
Data Files or Software without restriction, including without limitation
the rights to use, copy, modify, merge, publish, distribute, and/or sell
copies of the Data Files or Software, and to permit persons to whom the
Data Files or Software are furnished to do so, provided that either (a)
this copyright and permission notice appear with all copies of the Data
Files or Software, or (b) this copyright and permission notice appear in
associated Documentation.

THE DATA FILES AND SOFTWARE ARE PROVIDED "AS IS", WITHOUT WARRANTY OF ANY
KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT OF
THIRD PARTY RIGHTS.

IN NO EVENT SHALL THE COPYRIGHT HOLDER OR HOLDERS INCLUDED IN THIS NOTICE
BE LIABLE FOR ANY CLAIM, OR ANY SPECIAL INDIRECT OR CONSEQUENTIAL DAMAGES,
OR ANY DAMAGES WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS,
WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION,
ARISING OUT OF OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THE DATA
FILES OR SOFTWARE.

Except as contained in this notice, the name of a copyright holder shall
not be used in advertising or otherwise to promote the sale, use or other
dealings in these Data Files or Software without prior written
authorization of the copyright holder.
```
