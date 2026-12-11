# 意大利西比拉牌离线查牌

本目录收录 **52 张牌、4 个花色**，以 Collezioni Virgilio 收藏编号 0027 的 Masenghini《La vera Sibilla》为参考版本。每张给出意大利印刷名、花色点数、中文名和日常解读中使用的关键词。可按案中记载的顺序查整手牌，包括切牌、牌底和补牌。所有牌都由制卷者从原案录入，工具不会替人抽牌。这里的 52 张属于参考资料，不计作 52 道测试题。

[实物图录](https://www.collezionivirgilio.it/public/monografie/Sibilla.pdf#page=1)将这一副牌记为 1970 年代。牌盒和说明书印有 Masenghini、Bergamo。今天 [Dal Negro 商品目录](https://shop.dalnegro.com/prodotto/la-vera-sibilla/)的编号为 551020，标明 52 张加一张空牌及意大利文说明册。本程序只列四种花色中有点数、题名的 52 张。

## 按原案查询

使用 Python 3.10 或更新版本，只需标准库。以下命令在本目录执行，均离线。

~~~powershell
python -X utf8 -B sibilla.py list
python -X utf8 -B sibilla.py lookup "Tre di cuori"
python -X utf8 -B sibilla.py lookup "Sospiri" --orientation reversed
'[{"card":"Casa","position":"第一张"},{"card":"Sospiri","position":"第二张","orientation":"reversed"}]' | python -X utf8 -B sibilla.py spread
python -X utf8 -B -m unittest -v test_sibilla
~~~

直接集成时使用 `spread(observations)`。它回传原称、顺序及原帖已注明的位置和朝向；出题器仅将当前个案的记录交给模型。源帖没有公开牌位义时，`position` 留空，不凭三张牌推定过去、现在和未来。不同次抽取分别输入；有据可查的放回重抽可以显式使用 `allow_repetition=True`。

`lookup` 只查**参考版本**。输入 `spread` 时，默认 `source_edition="unspecified"`。这种情况下，单写 L’Amante 的记录保留红心 11、12 两种可能，单写方块 3 或 8 也保留两种可能；函数不会选一个补录。原案写明参考版时，可用 `--source-edition Masenghini-0027`。输出中的点数是参考牌的编号，源案只记牌名时，不能把这个编号声称为当时观察到的牌面点数。

## 牌义和版本

- C、D、H、S 分别表示梅花、方块、红心、黑桃。编号 01 至 10 是数字牌，11、12、13 是侍从、王后、国王。原名、中文译名和现代异名分列，当前 PDF 有两个长页。藏品 0027 位于第 1 页，图版各行、列的位置在 `cards.json`。
- 参考版方块 3 为 *Donna di servizio*，方块 8 为 *Omaggio di preziosi*。图录前部的 Armanino 版两张位置相反。其红心侍从和王后都题 *L’Amante*，而参考版分别题 *L’Amante* 和 *L’Amatrice*。
- 中文通用义参考实物题名、[Sibille di Olivia 的逐牌索引](https://sibillediolivia.it/carte)与[意大利读牌资料](https://www.tarocchi-cartomanzia.it/cartomanzia/significato-sibille/)。原始词义与引申义分列。部分牌另附与现代常见义不同的原牌题注，供辨认流派。例如红心 3 的标题指眺望台，引申义是期待的人或消息将至。梅花 2 的自负、外表和另一支读法所取的胜利都保留，不设统一吉凶分数。
- 正位、逆位、未记朝向分别保存。Blue Center 明说其方法只读正位；[Il Crogiuolo](https://ilcrogiuolo.it/it/blog/le-sibille/)逐张说明正逆位，某些牌逆位仍有利。程序只在明确记录逆位时返回该读法的一项逆位简义，不机械反转。没有定向记录时只提供通用释义。两位作者的解读都不能证明原案答手的实际流派。
- 列出的不同读法用于帮助模型读盘。牌义不能决定案件真实结局。评分应只对照另行保管的现实反馈。本目录不读取案例及评分键，不包含个案结局，不参加评分。

[来源与权利](sources.json) · [52 张结构化牌表](cards.json) · [程序](sibilla.py) · [离线测试](test_sibilla.py)。本包整理可公开的牌名和事实数据，以及本项目新写的程序和中文释义。未复刻牌面图像、商品页、图录或说明书，项目权利说明沿用公开仓库的 `LICENSE.md`。

如已持有相同 PDF，可用 `python -B verify_reference.py <PDF文件路径>` 检查全件与 13 行原卡图像数据。此项可选，仅需另装 PyMuPDF；查牌无须安装它。
