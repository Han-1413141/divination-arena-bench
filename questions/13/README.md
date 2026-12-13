# 现代实占第十三批

44 宗现代事件，每宗判一个可观察事实。各术数分别报告准确率。受试直接获得冻结的结构化盘、原始牌序或符文顺序，以及本题可用的参考数据。

| 术数 | 独立事件 |
| --- | ---: |
| 西洋卜问 | 13 |
| 小雷诺曼 | 12 |
| 梅花易数 | 4 |
| 编号 KP 卜问 | 3 |
| 时家奇门 | 3 |
| 金口诀 | 3 |
| Symbolon | 3 |
| 卢恩符文 | 2 |
| 大六壬 | 1 |

西洋和 KP 盘附行星、宫位和规则助查。小雷诺曼附所抽牌的常用词义。时家奇门、梅花和金口诀并列原载盘与程序可复算字段。大六壬保留原载盘，来源中彼此有出入的标注照实并列。曾同时记录多个术式的案件仍按同一事件登记。

## 出卷

在仓库根目录使用 Python 3.12。冻结清单记录每案的基准顺序、换序和 SHA-256，换序只移动选项。正式运行每题单独开进程，只将分配的单案 JSON 提供给受试。题源研究表、结果网页、裁判开启文件和跨题输出由研究人员保存。

```text
python -X utf8 -B field_round13/verify.py
python -X utf8 -B field_round13/paper.py paper --case W13A71D --form baseline
python -X utf8 -B field_round13/paper.py lookup --case W13A71D --form baseline
python -X utf8 -B field_round13/paper.py paper --case W13A71D --form reordered
```

判分时先在 [冻结清单](forms_manifest.json) 查出实际 A/B 卷，再用原组打开承诺、按选项内容计分。[西洋与 KP](astro/) · [小雷诺曼](europe/) · [奇门、梅花与金口诀](rare/) · [卢恩与 Symbolon](minority/) · [大六壬原组评分程序](contests/verify_score.py)

本批大六壬、卢恩和 Symbolon 有历史公开答复，答复条件因平台和原题形式而异。本批尚无严格同卷的人类冠军准确率。[逐组来源、证据和许可](RIGHTS.md)
