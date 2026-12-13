# 测字原字表

[综合字表](glyphs.json) 按原字查询，使用 UTF-8 编码。第 26 批初选 55 宗共 55 个不同原字，最终保留 53 宗，其中“會”沿用第 25 批的完整条目。编表只取 `cases.json` 的 `chart.原字`，保留原字写法。常用义为自撰短释，列举日常用法，不针对个案选义。

## 字形和部首

- **结构和部件**按楷书字形描述。左右结构从左到右，上下和上中下结构从上到下，包围结构先外后内。“上三包围”指上、左、右三面围合。
- “千、由、八、主、平、了、承、自、面”按独体字处理，保留整字。形体分析以当代字形为准，不推断字源。
- 部件按第一层分组，每个数组元素表示一个部件。复合部件可用表意文字描述序列表示。“歸”左边的“⿱𠂤止”表示上为“𠂤”、下为“止”，“索”上部的“⿱十冖”表示上为“十”、下为“冖”。“壺”下部用文字描述，最下面比“亞”少首横，与“壼”有别。
- **部首**使用康熙部首的正体字。字形中的偏旁可能另有写法，如“神”左边是“礻”，归“示”部。“珍”左边用“𤣩”表示玉旁，归“玉”部。“會”归“曰”部，与“日”分列。
- “房”按繁体楷书写作“戶”与“方”。“復”的右边本来就是“复”。显示“𥫗”“𤣩”“𭥴”等部件需使用支持汉字扩展区的字体。程序读取时应保留数组元素原值。

## 来源与权利

单字来源可在 [Unihan](https://www.unicode.org/charts/unihan.html) 按码位查询。核对部首时使用 [Unihan 17.0.0](https://www.unicode.org/Public/17.0.0/ucd/Unihan.zip) 中的 `kRSUnicode` 和 [CJKRadicals.txt](https://www.unicode.org/Public/17.0.0/ucd/CJKRadicals.txt)，字义参考同版 `kDefinition`。字段说明见 [Unicode 标准附录第 38 号](https://www.unicode.org/reports/tr38/)。

部件位置参照 Andrew West（魏安）的 [BabelStone IDS Database](https://www.babelstone.co.uk/CJK/IDS.HTML)（2025-06-27 版），并与 [CJKVI Database 的拆字资料](https://github.com/cjkvi/cjkvi-ids/blob/master/ids.txt) 交叉核对。两者拆分深度不同，如 BabelStone 把“由”描述为“日”与“丨”交叠，CJKVI 保留整字。这里按上述规则整理字形事实，未收录原数据库、字形图、字典释文或字体文件。各参考资料的权利和许可归原提供方，使用原资料请查阅相应来源。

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
