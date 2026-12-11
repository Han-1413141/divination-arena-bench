# 意大利论坛同案原牌和两种地方牌

本附卷有 **4 个现实事件、6 份独立抽出的原盘**。每盘一问。其中两案由同一位作者就同一件事，实际使用两种牌各抽了一次。另两案各有一份可还原的原盘。每问只判断事件结果。原帖是公开读牌讨论，没有统一比赛、冠军或独立封存的人类答卷。

| 事件组 | 原问 | 原牌与条件 |
|---|---|---|
| CF-E01 | 当事人是否通过考试 | Corti d’amore 三张。作者先用过 Piacentine，公开帖未重印第一次的牌，未补排。 |
| CF-E02 | 未来一周是否收到所等的电话 | Facile Sibilla Regionale 三张；意大利地区牌的原名、点数和花色单列。 |
| CF-E03 | 学年评定是否准许升班，包括仍有科目需补考的情况 | 同一位读者先用小雷诺曼，再用 Kapherus 法式纸牌，两份原帖相隔六分钟。雷诺曼另有切牌，法式纸牌保留切牌、主列、红黑数量及原法的颜色规则。 |
| CF-E04 | 约一周内对方是否恢复联系或作出实质回复 | 同日先有法式纸牌，后有塔罗，所问期限相同。起盘后读者主动向当事人提供了会影响通信的建议。此案单列为受干预档案，两份原盘均保留，不进入自然发生事件的比较。 |

记录来自发题人和读牌者公开的事前牌序，以及后来发布的当事人或转述者反馈。考试分数单、学校通知、手机通话与消息原件没有取得。第一位作者发帖时可以读到自己用前一种牌得出的解释，两次人类判断存在关联。匿名模型可以分别获得两个原盘，以原事件为同一组。三项技术条件——原答人知道当事人的哪些信息、何时读到了其他答复、后续是否干预——不随匿名拆分而消失。全部题包均为既有公开档案，模型的训练暴露情况未知。

**这批用于补充术数覆盖和研究同案盘面的差异。** 已核的四个事件在标准回答的方向上缺少变化，不宜仅凭这一小组给模型排名。原卷与换序卷都保留内容评分；同一事件两次判断的命中不能当作两个独立事件。

## 原始数据、出处与权利

[逐盘题源](sources.json)列出原帖、发表牌序的楼层、反馈楼层和 HTML 指纹。时间是网站页面显示的当地日期和时刻，未擅自指定时区。[逐案匿名数据](units/)保留牌序、牌位、花色、点数和能够核查的释义。部分完整牌义来自起盘者当时写出的文字，按含义用中文概述；部分只有牌面标题。程序没有按结果补写牌义。两张纸牌图案一致并不表示使用相同的占法。

- Corti d’amore 的三张点数及牌义据[发题人原帖](https://cuorifiori.forumattivo.it/t2312-riscontrata-superero-l-esame)。该牌组与 Vera Sibilla 的同名牌存在点数差异。Piacentine 参见[原站专题入口](https://cuorifiori.forumattivo.it/f29-carte-piacentine-e-romagnole-2)及[论坛公布的访问等级](https://cuorifiori.forumattivo.it/t6-poche-regole-per-una-convivenza-felice)。
- Facile Sibilla Regionale 的三个原名和代号据[起盘者原帖](https://cuorifiori.forumattivo.it/t6679-stesa-con-facile-sibilla-regionale-su-una-chiamata-riscontrata)。CS、AD、5B 的花色点数另对照 [Rossella 的具名参考表，CC BY-NC 4.0](https://www.subtil.net/it/view/adf23af8-fc47-4d23-a4aa-20cb6cc79ee7)。本包只整理三个点数名称与事实对应。未转载整张图表或量表。牌名旁的拉丁字据原问转录。
- 升班案例有[雷诺曼原问](https://cuorifiori.forumattivo.it/t6485-daniele-verra-promosso-lettura-comparata)及[法式牌原问](https://cuorifiori.forumattivo.it/t6486-daniele-verra-promosso-lettura-comparata)。小雷诺曼的通行牌号是辅助字段；作者实际记录的是牌名。法式牌按本人写明的五张牌法计算主列的颜色，切牌不混入统计。
- 联系案例有[法式牌原问](https://cuorifiori.forumattivo.it/t6655-clarabella-riuscira-a-sentire-pippo-riscontrata)及[塔罗原问](https://cuorifiori.forumattivo.it/t6656-clarabella-riuscira-a-sentire-pippo-nodntap-riscontrata)。法式图标按原网页从左至右读出，三张图标的原件及 SHA-256 在本地核查记录中。第二次读牌参考 Nodntap 和 Masino，塔罗牌位依次为前提、发展和结果。未注明的具体印刷版本留空。
- 未发现论坛作者授予整帖及牌图公开再分发的许可。这里提供匿名事实、独立编写的中文题面和代码。原网页、检测图和个人原答保留在本地评审目录。个人账号、答案与模型材料不随本包公开。研究者查看来源链接会接触揭晓，受试进程只取得本案发卷输出。

## 出卷与评分

在此目录用 Python 3.10 或更新版本运行，无需外部依赖或网络。一个受试进程只宜得到 `paper` 命令的一份输出，以及绑定到同一个案号的查牌资料。

~~~text
python -B case_cli.py verify
python -B case_cli.py list
python -B case_cli.py paper --case CF-RG-167
python -B case_cli.py lookup --case CF-RG-167 --field cards
python -B case_cli.py paper --case CF-RG-167 --rotate
python -B case_cli.py score --key <本地隔离键> --answers <冻结答卷>
~~~

`--rotate` 只改变选项顺序，用于独立运行的换序检查。按“是”或“否”作答。成绩按术数和资料条件分开计算，缺答、格式错误和受理未知分别保留。结构为 `{"manifest_sha256":"<清单摘要>","cases":{"<案号>":{"status":"completed","answers":{"Q1":"<选项文字>"}}}}`。未填写或未判定的组不会被当作已完成准确率。封存评分册使用[带随机值的摘要](holder_commitment.json)，可由持有人独立核对。本附卷未运行模型。
