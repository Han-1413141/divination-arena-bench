# 塔罗单牌离线参考

适用于仅记载牌名、未说明具体印本的记录。表内有 22 张大阿尔卡那和 56 张小阿尔卡那，后者分权杖、圣杯、宝剑、星币四组，各含王牌至十及侍从、骑士、王后、国王。释义只涉及通用主题和可能的延伸情形。牌义由本项目撰写，原记录的作者未必采用相同读法。

## 查询

把 `tarot.py`、`tarot_zh.tsv` 和 `tarot_extended.tsv` 放在同一目录，在该目录运行 Python 3.12 即可。程序只读取两张本地表，无第三方依赖。

```python
from tarot import lookup

both = lookup("权杖一", "unmarked")
assert both["name_zh"] == "权杖王牌"
assert both["name_en"] == "Ace of Wands"
assert both["orientation"] == "unmarked"
assert set(both["meanings"]) == {"upright", "reversed"}

one = lookup("隐士", "reversed")
print(one["meanings"]["reversed"]["extended"])
```

`orientation` 仅接受 `upright`、`reversed`、`unmarked`。省略时按 `unmarked` 处理。已知方向只列对应释义，未记方向保留未知并分列两种释义。每组的 `basic` 为基本义，`extended` 为一种延伸理解。牌名与朝向分开输入，未知牌名或无效朝向会触发 `ValueError`。

`category` 区分大小阿尔卡那。大牌的 `number` 采用韦特系参考顺序，愚人为 0，力量为 8，正义为 11。小牌的 `suit` 为花色，`rank` 为中文点数或宫廷称谓，王牌至十另列 `number` 1–10。宫廷牌不指定数字。查询结果不含出处、网址或牌面图像。

中文别名包括隐士、女皇、教宗、金币、钱币、侍者、各花色的“一”“首牌”“A”等，也可输入表中英文名。两个带有异文的牌名“正义（原答标IX）”“皇后（原答标II）”按中文字面检索，返回的 11 和 3 是参考表序号。使用原盘时保留原记录中的 IX 和 II。单独的数字不用于识别牌名。

## 依据与权利范围

- A. E. Waite 著、Pamela Colman Smith 绘图的 [The Pictorial Key to the Tarot](https://en.wikisource.org/wiki/The_Pictorial_Key_to_the_Tarot)（1910 年初版，所链接为 1922 年重印本）提供 78 张牌的传统名称与分类依据。
- Joan Bunning 的 [Individual Tarot Cards](https://www.learntarot.com/cards.htm) 用于对照现代英文名、顺序和花色。[Learning Tarot Reversals](https://www.learntarot.com/ltr.htm) 介绍了从主题强弱和发展阶段理解逆位的方法。本表还考虑主题受阻、过度和逐渐转变等情况。
- `tarot_zh.tsv` 沿用本项目公开仓库 `reference_cards/tarot_zh.tsv` 的自撰中文表。文件按竖线分栏。查询仅取键、中文名、正向主题、逆向延伸四栏，跳过原表中可能涉及特定图像的第五栏。`tarot_extended.tsv` 以同一键对应本次自撰的正、逆位延伸义。所列短释不作为上述作者原话或原占者的解释。
- 代码与中文表沿用本项目仓库顶层 `LICENSE.md` 的权利说明，未另授 MIT 或 CC 许可。引用书目与网页供核对，未收录其正文、扫描件、牌图或现代牌册译文，第三方作品的权利由各自权利人保有。
