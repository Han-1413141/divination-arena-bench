# 日本射覆九案的三种离线辅助

小成图、焦氏易林和单动爻梅花各有原序、换序两份题清单。六份试卷都对应原易占的九个事件，题目与六候选的语义一致，继续由原裁判按选项内容计分。原易占版本保留在相邻 `edition`。四场活动与同一现场答者的分组沿用原卷 `clusters.json`。现场人答使用原易占，三种辅助是回顾性换盘，没有现场人答采用这些辅助的记录。

在项目根目录可依下例出卷和查盘，把小成图目录名替换为 `yilin` 或 `meihua_single` 可读取另两种辅助。

```powershell
$bench = 'bench.py'
$views = 'field_round8/japan/views'
python -B $bench --root "$views/xiaochengtu/original" verify
python -B $bench --root "$views/xiaochengtu/original" paper --case JY-72E0
python -B $bench --root "$views/xiaochengtu/reordered" paper --case JY-72E0
python -B $bench --root "$views/yilin/original" lookup --case JY-72E0 --section view
```

出卷只向受试模型提供单案 `paper`。焦氏易林 JY-72E0 随林辞保留外字编码 KR0693，使用相邻 `yilin_assets/KR0693.png` 展示字形。该图是古籍字形，和现代射覆活动原图无关。所有梅花体用盘均可由单动爻推出，九案都缺月建，月气字段为空。

按选项内容记分。若答卷用 A 到 F，旧评分程序会先用该份题的顺序还原候选全文；两版目录分别绑定自己的清单和外置加盐承诺。外置键和随机盐由裁判单独保存。每种程序改变的是辅助信息，汇总仍计九件独立事件。

《焦氏易林》采用文渊阁《四库全书》本，数字录文来自 Kanseki Repository 及 KR3g0029 录入者，剪取相应卦对，合并折行并去夹注，保留异体及外字编码。录文及其摘编、随附外字来自研究仓明列的 CC BY-SA 4.0 原件，相同许可适用于所使用的录文及摘编。卷叶、原行和逐卷摘要见 `yilin_sources.json`。现代原图、第三方答卷及原帖正文不在本包。[固定四卷](https://github.com/kanripo/KR3g0029/tree/764e995ce74aa249081918ca1b0c23bbca62bec8) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
