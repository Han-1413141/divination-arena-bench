# Kipper 离线参考

`kipper32.assist(chart)` 只使用牌阵。牌表按 36 张德文编号排列。释义是对公开解牌传统的中文整理，位置和邻接关系由牌阵计算。调用时无需联网，不接收问题、选项或反馈作为释义依据。

## 牌表与版别

`cards.tsv` 的德文名保留公开题面拼写。Susanne Peymann 的[德语样章](https://medien.ubitweb.de/pdfzentrale/978/377/877/Leseprobe_l_9783778773239_1.pdf#page=12)第 12 至 16 页列出 6 张人物牌和 30 张情境牌，举例说明 10、11、19 和 13 号的引申义。书中 10、36 号分别多一个冠词 Eine、Die。第 18 页记述了镜印的说法。中文条目还参考 [Soultarot 全牌表](https://www.soultarot.de/kipperkarten/bedeutung/) 和 [Herzwandler 单牌释义](https://www.herzwandler.net/kipperkarten/bedeutung/)，按日常语境重新编写。8、18、22、30 号也可能指人，但不归入六张成对人物牌。

下表以读者看到的正放图案为准。`deck` 只写 Kipper、Original Kipper 或留空时，人物方向未定。早期版、镜印版用括号区分，括号中的识别名是本程序的选项。历史年代用来区别图样，未据此判断某次发牌的印刷年份。

| `deck` | 1 | 2 | 5 | 6 | 12 | 13 |
| --- | --- | --- | --- | --- | --- | --- |
| Original Kipper (19th century) 或 Original Kipper (pre-1920) | 右 | 左 | 右 | 左 | 左 | 右 |
| Original Kipper (mirrored) 或 Original Kipper (1920) | 左 | 右 | 左 | 右 | 右 | 左 |
| Mystisches Kipper 或 Mystical Kipper | 右 | 左 | 左 | 左 | 左 | 右 |

[The Card Geek 基础课第一课](https://www.udemy.com/course/kipper-cards-foundations/)记载两种历史图样和 5、6、12、13 号与主角的对应方向。[Tarot Forum 的逐版比较](https://tarotforum.net/threads/direction-of-the-kipper-people-cards-moved-from-lenormand.272453/)第 1、2、4、7 楼讨论 Mystical 版，2 号向右行走、回望左方。程序取视线。5 号是例外，按 [James Himm 的五张牌例](https://lifeofhimm.wordpress.com/2017/06/26/oracle-outlook-kipper-card-reading-for-june-26-july-2-2017/)核对，5 号看向左侧的来信，13 号看向右侧的阴郁念头。[Fin de Siècle Kipper](https://www.usgamesinc.com/tarot-and-inspiration/Lenormand-cards/fin-de-siecle-kipper.html) 有 39 张。本程序拒绝该版及超出 36 的牌号，另版同号异名也不做模糊匹配。

实际记录的 `facing` 可用 `left`、`right` 或中文左右，优先于版别。`orientation_reported` 接受全局值或按行列排列的数组。正位照图，逆位把画面旋转半周，未记正逆时明确标为正放假设。隐藏与合计行不套用印刷方向。各牌的前后按同一行、由近到远列出，不自动换算成过去和未来。关系按位置而非牌号计算，重复号仍占独立位置。

## 位置与组合

1. `rows`、`positions`、`row_roles` 确定行序、列序和角色。删除指向楼层的注记。单行的多张 QS 全部归该行，多行的 QS 按原记录对应。纵向合计、隐藏牌、切牌和掉牌保留原值。程序不改写算式或重算牌号。同列、指定中心周围的八个位置、奇数行内的中间位与对称位按几何关系给出。中间位只标示位置。五张牌的中间、两侧及对称位参考 Himm 的例子。
2. `相邻` 只连同一行的连续两张，保留左右顺序。两个独立问题各抽一张时分读。`常见举例` 对应 Soultarot 的五类示例，主角加来信分别展开为 1、2 号，另有 3 与 15、8 与 23、10 与 20、11 与 27。`两义合参` 是编者依两张牌的独立词义拟出的可选读法，按无序组检索。48 组中包含前述 6 组，倒序时只标合参。未列组合按左牌定话题、右牌补充。
3. `按上述面向举例` 另据 [U.S. Games 的入门说明](https://www.usgamesinc.com/introducing-kipper-fortune-telling-cards.html)处理 1 号与 17 号的赠受关系。Himm 的 7、5、13、33、25 牌列提供 7→5、5→13、13→33 三组顺序示例，仅在该版面向相符时使用。人物之间列明隔牌，1 与 2、5 与 6、12 与 13 是传统对应组，不自动判定现实亲属关系。

## 离线调用和验证

将 `kipper32.py` 和 `cards.tsv` 放在同一目录，使用 Python 3 标准库即可。返回值只列当前牌阵出现的牌。`SOURCE.md` 和 `selftest.py` 不参与运行。

```python
from kipper32 import assist

reference = assist({'deck': 'Mystisches Kipper', 'rows': [[7, 5, 13, 33, 25]]})
```

`python -B selftest.py` 检查编号、组合、镜印、方向覆盖、缺失值和错误输入。若相邻目录有 `field30_kipper/cases.json`，还核对 31 宗公开牌阵。可用 `--cases` 指定该文件。加 `--public-root` 指向公开的 `divination-arena-bench-source-data` 时，另读第 17 批 13 宗、第 3 批 6 宗和第 6 批 1 宗公开牌阵。第 3 批沿用逐张标准号，第 6 批按波兰语牌名对照。俄文异版 39 号和同号异名的查表需求继续使用第 23 批专表。

资料核对日期为 2026 年 12 月 12 日。自测只检查字段、位置、牌号、方向与组合逻辑。
