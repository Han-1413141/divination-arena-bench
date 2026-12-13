# Славянские Резы Рода 俄中牌义索引

[lexicon.json](lexicon.json) 收录 40 张牌。资料取自 [Магия Севера 的公开索引](https://magiasevera.ru/rezy/)及各牌的通用占测栏（Для общих предсказаний），查阅日期为 2026 年 12 月 12 日。每张牌的编号和简答均与[出版社的愿望占测表](https://northernfable.ru/article/gadanie_da_ili_net/)核对一致。

公开索引链接到[Северная Сказка 出版社的双卷本](https://northernfable.ru/shop/dvukhtomnik-rezy-roda/)，作者为 Ольга Боянова，商品页标注 2023 年。这里的年份指书目，网页没有独立版号。中文释义依据网页撰写，未逐页对照纸本。

## 字段与用法

按 `cards[].number`（1 至 40）或 `name_ru` 查找。按名称匹配时可同时检索 `aliases`，其中包括网页标题、俄语变格和便于检索的拉丁转写。转写由本索引提供。每条记录的 `source_url` 指向相应单牌页。

| 字段 | 取值依据 |
| --- | --- |
| `core_zh` | 以 Значение Резы 为主，必要时结合 Завет 说明牌义。 |
| `associations_zh` | 从象征、称号、职责和箴言摘取的联想。第 21、37 张还包括 Вызов 栏所列的个人课题。 |
| `symbol_ru` | Символ 所列的象征名称，保留俄文。 |
| `mode_zh` | Покой/Действо 一栏，取静、动、静或动、无。 |
| `short_answer_zh` | Краткий ответ 的是、否或未知。“未知”是牌组定义的答复。 |
| `likelihood_zh` | Вероятность 的定性等级。它与简答分别列出，不换算为实测概率。 |

```python
import json
from pathlib import Path

cards = json.loads(Path("lexicon.json").read_text(encoding="utf-8"))["cards"]
by_name = {
    name.casefold(): card
    for card in cards
    for name in [card["name_ru"], *card["aliases"]]
}
print(by_name["Морена".casefold()]["core_zh"])
print(by_name["devana"]["core_zh"])
```

## 名称与牌义

[21 Морена](https://magiasevera.ru/rezy/morena/) 以寒意降临提示人接受不可避免的变化，个人课题是面对死亡恐惧。[37 Девана](https://magiasevera.ru/rezy/devana/) 劝人冷静避险，注意自己为了达成目标采用了什么手段。两张的简答均为“否”。冬季与狩猎是神祇的职掌，单牌的提示另见各自的通用占测栏。

[40 Скипер](https://magiasevera.ru/rezy/skiper/) 在愿望占测表中写作 Скипер-зверь，在[出版社的牌组介绍](https://northernfable.ru/article/znachenie_slavyanskie_rezy_roda_rodnye_bogi/)中写作 Скипер Змей，在[旧版书目节选](https://northernfable.ru/upload/oznakomitelnyy-fragment/chto-znayut-bogi.pdf#page=7)中写作 Скипер-Змей。查表时均归入第 40 张。
