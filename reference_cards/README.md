# 离线牌义参考

为已成牌阵提供逐张读法。塔罗收录韦特–史密斯系统 78 张牌，小雷诺曼收录 36 个图符，另有“满月”神谕卡原例出现的 5 个词目。参考表只依牌名、原记朝向和所处位置取释义，模型输入含基本义、延伸读法、组合读法及具体版本提示。程序不需要答案册、案例库或网络。

在仓库根目录运行。Python 3.10 或更新版本即可。

```powershell
python -X utf8 -B -m reference_cards card tarot "Eight of Wands" --orientation reversed
python -X utf8 -B -m reference_cards card petit_lenormand 猫头鹰
python -X utf8 -B -m reference_cards card moon_oracle 圣水
python -X utf8 -B -m reference_cards list tarot
python -X utf8 -B -m reference_cards unit path/to/one-case.json
```

Python 调用 `from reference_cards import explain_unit` 后将已核过的单案字典作为唯一参数。返回值的 `by_question` 以原题号索引本题牌组，不读取题干内容或其他事件。每个牌组记录原有角色、牌阵位置、牌组名称，各牌保留原名及顺序、朝向记录、释义对应的来源号。没有专名牌位的三张牌维持原顺序。查单张可直接调用 `card_entry(method, name, mark=None, deck=None)`。

**塔罗。** 图像参考采用韦特与史密斯的版本。基础义和延伸义沿用现代韦特系的象征性教学读法，全部为本项目自写短释。逆位可体现主题受阻、减弱、转向或失去分寸。程序分别记录正位、逆位、未记正逆、未标逆位及原例不分正逆。朝向未知时并列可参考的读法。原赛使用猫、蒸汽朋克等主题牌组时，仅对读同名牌的象征，各版的色彩、人物及构图仍须依原图。特定牌组的长矛、石币花色只在有版本依据时映射。原记录出现单个俄文字母的宝剑宫廷牌时只提供宝剑花色和宫廷牌类别。[韦特原著](https://en.wikisource.org/wiki/The_Pictorial_Key_to_the_Tarot) · [Joan Bunning 的现代教学](https://www.learntarot.com/cards.htm) · [逆位体系](https://www.learntarot.com/ltr.htm) · [出版社花色对照](https://www.llewellyn.com/encyclopedia/article/25237)

**小雷诺曼。** 36 个图符按通行顺序编号。使用现代线性牌阵的邻牌修饰读法，保留原题另置的结果牌。十二号“鸟”兼收实见的“猫头鹰”牌名。人物牌依题主的事先指代，朝向及云的明暗边须有实际图像记录。锚、塔、太阳等在不同体系分别检索。历史上《希望游戏》的说明及现代邻牌读法另列来源。[现代36牌索引](https://labyrinthos.co/blogs/lenormand-cards) · [邻牌读法](https://labyrinthos.co/blogs/learn-tarot-with-labyrinthos-academy/how-to-read-lenormand-card-combinations) · [早期说明书译本](https://www.tarotassociation.net/lenormand/GameofHope.pdf)

**满月神谕卡。** 该原例三张主牌另有底牌、综合牌。提供俄文牌题及中文本义。现有材料能定位独立神谕卡体系，原占使用的印次、五张牌的原手册解释及综合牌的计算规则缺少直接记录。这组独立使用 `moon_oracle`，也兼容原数据中的 `oracle_cards`。[作者资料](https://www.youtube.com/watch?v=h7nCQFsF4wA)

本目录没有收录第三方牌图、书页或现代解说原文。释义选择不依据真实问事情境、选项或事后结局。[来源索引](sources.json) · [覆盖检查程序](verify.py)
## v1.4 马赛、韦特与有名牌组的公开盘

西语分卷的六个事件共 27 张牌，四场采用韦特、两场采用马赛。朝向记录是论坛发布时的图标方向。每张牌独立保留原图标方向和实体牌朝向的记录状态。本卷的马赛实题恰好全用大牌，工具另支持完整 22 张大牌、40 张点数牌、16 张宫廷牌。马赛 VIII 对应正义，XI 对应力量，Le Mat 通常没有编号；韦特的力量为 VIII、正义为 XI。

马赛大牌提供法文通称、牌号、图像依据及读法。中文图像说明参考 Dodal 与 Conver 系统的存本，不据此推定题主所用作坊或印次。点数牌按杯、杖、剑、钱币和点数观察图案的重复、中心、空隙及对称；宫廷牌观察人物所持花色标志、动作与目光。数字关系部分为项目自撰的可选构图读法。马赛牌义与图像表由单独的文件提供。[法国国家图书馆的 Dodal 存本](https://catalogue.bnf.fr/ark:/12148/cb40918567t) · [法国文化部所录 Conver 存本](https://pop.culture.gouv.fr/notice/joconde/M0277000850) · [Yoav Ben-Dov 的开放读法](https://cbdtarot.com/the-book/whats-book/)

波兰分卷四个事件、五问，共 13 个原始牌位。四帖分别记 RW、Golden Dawn Tarot、Pictorial Key Tarot 或未注明版本，均未报正逆。资料以原牌名标明版型和图像参照。Golden Dawn Tarot 的具体作者与印次未见原帖记载；Pictorial Key Tarot 是有独立绘者的作品。一个双问题先切出三张共同牌，再按原问顺序为两问各取一张，单问查盘会得到共同切牌及本问专用牌。[Pictorial Key 出版资料](https://www.loscarabeo.com/en/products/i-tarocchi-della-chiave-pittorica)

```powershell
python -X utf8 -B -m reference_cards card tarot VIII --deck "Tarot de Marseille"
python -X utf8 -B -m reference_cards card tarot 宝剑九 --deck 马赛
python -X utf8 -B -m unittest discover -s tests -p test_tarot_new_decks.py
```

## 托特塔罗

独立支持 78 张托特牌。宫廷阶级为骑士、王后、王子、公主；大牌 VIII 为调整、XI 为欲望。随原牌给出印刷题名、原记朝向、核心义及延伸义。36 张二至十点数牌另附星座十度段与守护行星，16 张宫廷牌给出阶级元素和花色元素。源版没记录朝向时随题保留其缺失。

~~~powershell
python -X utf8 -B -m reference_cards list tarot --deck 'Thoth Tarot'
python -X utf8 -B -m reference_cards card tarot 'Knight of Disks' --deck 'Thoth Tarot'
python -X utf8 -B -m reference_cards card tarot VIII --deck 'Thoth Tarot'
~~~

中文释义为项目自写。图样与现代手册留在出版社处。 [Crowley 与 Harris 原著](https://www.otohungary.org/documents/publication/english/Book_of_Thoth.html) · [出版社](https://www.usgamesinc.com/crowley-thoth-tarot-deck-large.html)
