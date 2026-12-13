# 上游原始问题、取数和排盘资料

这里保留经过逐文件核对的原始字节。[完整清单](files.json)逐件列出原地址、文件长度、SHA-256 和许可。来自 Git 仓库的完整文件另列 Git 对象指纹，摘录列出原文件中的字节范围，发行包成员列出原包地址和 SHA-256。这是组织者使用的资料。正式模型测评仍从公开的单案出题命令取题，不向模型开放本目录和来源链接。

| 来源与本项目的关系 | 在仓库可以直接取得 | 涵盖范围 |
|---|---|---|
| Alexey Borealis 的应期研究，用于[西洋卜问应期档案](../../../questions/archives/horary-timing/README.md) | [第4例原问](borealis/excerpts/case-4/question.txt)、[第4例起盘字段](borealis/excerpts/case-4/chart-query.html.txt)、[第8例原问](borealis/excerpts/case-8/question.txt)、[第8例起盘字段](borealis/excerpts/case-8/chart-query.html.txt)，以及原版许可和引用信息 | 两例、不含结果的四段原字节。原问为首次付款的第4例在本项目按接单另列改编组。 |
| Arsene Lee 的梅花取象研究，用于本项目早期断事卷 | [完整60项事件登记](muyen/experiments/qualitative-match/events/event_registry_batch4.json)及[含60组三数的作者原始脚本](muyen/experiments/qualitative-match/hexagrams/cast_batch4.py)，两个文件均保持原字节 | 本项目早期 v1.1.0 用16项，v1.2.0 再用22项。本次逐一比对旧题面的 SHA-256、各原盘的上卦数、下卦数、动爻数，38项相符。赛事题库本版未因此增加或重计题目。 |
| IANA 2025c 历史时区，供查证已登记问事时间 | [既有研究实际使用的六个 TZif 文件](tzdata-2025.3/tzdata/zoneinfo)，另附 IANA 和 Python 发行包的原许可 | 19宗已有卜问，分别核对记录中的当地日期、钟点和 UTC 偏移。时区表单列为计算输入，不增加断事题量。 |

## 逐源使用范围

**Borealis**　© 2026 Alexey Borealis。[原研究的固定提交](https://github.com/aborealis/horary-astrology-study/tree/3398b857b8886c627ae2d3f1cc89a95d7b01ec0b)、[作者指定的引用格式](borealis/CITATION.cff)、[作者原许可](borealis/LICENSE)、[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。此提交只有 README、CITATION.cff、LICENSE 三份文件，九行可重建案例的原问与预测、结局、解释、起盘地址在同一张表。本包取两行中关于款项的通用原问和排盘查询字符串，保留原字节及原来的 `&amp;` 转义，无翻译、无补字。没有附原表、原答、任何对照组作答，或将医疗、亲密关系及具体任职机构等细节与起盘时间地点重新拼合。没有复制商用排盘软件、书籍、截图或外站输出。仅原题共用研究资料，不构成作者对本项目的背书。

**梅花第四批**　© 2026 Arsene Lee。[原始提交](https://github.com/muyen/meihua-yishu/tree/53d23e8a99bc7ba05702b599a06bc2afa384c88a/experiments/qualitative-match)、[原许可](muyen/LICENSE)、[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。此次按原样再分发上述两个完整文件以供非商业研究，署名、非商业及相同方式共享条件按原许可执行。事件登记含赛事、金融等公众事件的背景和二元命题。`binary_outcome` 是将来用来判定的条件，不是实际结果。60项为作者完整登记，保留原文中的设定和不确定性。已知事件、争议题等不会因存入原件而自动获准计分。取数脚本的 `QUXIANG` 表载有三数和取象依据。验证器只解析这张表，不运行上游脚本。未收入逐案混有方向预测和判读的 `casting_records_batch4.json`、`predictions_batch4.json`、盲配表、种子或现实结算结果。早期断事卷和 GitHub 同版本号的赛事卷各有目录，不能合并计数。

**时区**　IANA tz 数据库的[2025c 权利声明](tzdata-2025.3/IANA-LICENSE)将其时区数据置于公有领域。实际使用的 TZif 字节来自 Python tzdata 2025.3 发布包，保留 [Paul Ganssle 的发行包声明](tzdata-2025.3/tzdata-2025.3.dist-info/licenses/LICENSE)和[Apache 2.0 原文](tzdata-2025.3/tzdata-2025.3.dist-info/licenses/licenses/LICENSE_APACHE)。[PyPI 固定版本](https://pypi.org/project/tzdata/2025.3/)提供相应 wheel 及发布信息。这六个文件分别对应芝加哥、基辅、基洛夫、莫斯科、新西伯利亚和索菲亚。

## 核验命令

在仓库根目录运行。第一条命令默认离线，分别检查18份原件或摘录的字节、60组梅花三数与事件登记、两例原问的起盘字段，以及已有19宗西洋卜问的历史时区。第二条只连接清单中的固定上游地址，核对不含揭晓的原件和 wheel，不下载案例与结局混排的表。

```sh
python -B raw_data/upstream/verify.py
python -B raw_data/upstream/verify.py verify --safe-upstream
```

持有评测答案访问权限的组织者另可用以下命令，向固定提交只读获取 Borealis 原文，将完整文件的 SHA-256 和四个字节区间与清单核对。此命令会收到公开原文中的揭晓，仅在内存检查，不打印其文字、不保存全文、无需凭据。如需本地留档，可用 `--save-private-to` 指定现有私有目录中的新文件，程序拒绝在 Git 工作树内写入，且拒绝覆盖已有文件。

```sh
python -B raw_data/upstream/verify.py organizer-verify-mixed
```
