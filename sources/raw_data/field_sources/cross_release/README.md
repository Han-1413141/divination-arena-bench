# 三个冻结版本的事件、问题与同案重排

[v1.8.0](https://github.com/Han-1413141/divination-arena-bench/releases/tag/v1.8.0)、[field-v0.1.0](https://github.com/Han-1413141/divination-arena-bench/releases/tag/field-v0.1.0) 和 [field-v0.2.0](https://github.com/Han-1413141/divination-arena-bench/releases/tag/field-v0.2.0)合计有 **378 个登记抽样组**。沿用原卷“一道能整体判分的问题计一项”的规则，将明确复用同一问题的盘面只计一次，得到 **425 个登记问题位置**。基础版两道购房题是否问同一户人购买同一套房仍缺原证。因此，只考虑已定位的这处歧义，问题层面的目标数是 **424–425**。这个区间以既有抽样组之间不再发现转载同案为条件。不能由此报出全库互相独立的现实事件数或最小事实总数。

| 冻结卷 | 本批登记的新抽样组 | 保留原计分单位的问题 | 另行发放或可选的盘面 |
|---|---:|---:|---|
| v1.8.0 | 245 | 290 个原卷计分项；问题目标 289–290，条件见下 | 249 个原案题包。另行换术数的可选题面未纳入本行数量 |
| field-v0.1.0 | 43 | 45 | 47 个题包，50 行方法计分项 |
| field-v0.2.0 | 90 | 90 | 313 行中有 90 行原案原法、219 行本批原卦重排、4 行旧事件重排 |

## 基础版共用抽样组的七份题包

按冻结清单，242 份题包各自占一个抽样组，另有三组共七份题包。下表只比较事实问题的对象和限定，不依赖任何答案。雷诺曼部分已从网上各次原发题楼取证，逐一核对了五个正文元素的 SHA-256。[原发题链接、要点与指纹](opening_posts.json)

| 同一抽样组 | 原问题与证据 | 对计分的影响 |
|---|---|---|
| 雷诺曼公寓三案 LNCFE8EB5E2AC | [练习 19](https://spasateli.ucoz.ru/forum/38-642-15#post189813)问指定看房者最终会否购买，以及次日是否来看房。[练习 22](https://spasateli.ucoz.ru/forum/38-642-17#post207698)问一家人会否买这套公寓。[练习 23](https://spasateli.ucoz.ru/forum/38-642-18#post208245)另问次日是否签约。三帖均未明说 19、22 的买方及标的是同一对 | 四个计分项。次日看房、次日签约、最终购买有不同判断条件。两道最终购买题可能共有一个事实目标，保留 3–4 个问题目标。 |
| 雷诺曼汇款两案 LNCE573C5AA0E | [练习 31](https://spasateli.ucoz.ru/forum/38-642-21#post439553)明确问当天是否收到；[练习 34](https://spasateli.ucoz.ru/forum/38-642-23#post443599)指明是跨国汇款，未重复前题的当天限定。没有交易标识把两笔款连起来。 | 按题义保留两项。即使后来证实是同一笔，晚一天到账在两种判定条件下也可能得出不同结论。汇款笔数未知。 |
| 卢恩两案 RN-V18-EV-01 | [公开来源说明](https://github.com/Han-1413141/divination-arena-bench/blob/8ab9a54b5cc1a7b4b509074e20408f5ac40c196c/docs/RUNES_FOLLOWUP.md)及两份冻结题面说明同一人订旅行的决定与求职进展有关。一问期限前是否预订，另一问是否收到聘用通知。 | 两个不同事实目标，一组抽样。不能拆开分入训练集和测试集。 |

这七份题包覆盖八个计分项，其中有七至八个问题目标。其余 282 个计分项按已冻结题意分别计入后，得到基础版的条件范围 289–290。奇门互斥分支在清单中是一个 `Q_BRANCH`。原赛要求同时答中数项的整题仍按一项处理；没有另行将日期、人物和事件拆分为最小事实。

## 两个增补卷的重合

**第一批的五个重复方法计分项有逐题依据。** 意大利升班题和联系题各有两个牌盘，都问同一件事。日本信封藏物的一题各有周易和卢恩原答。俄语杯色、藏物两问各另有一位答手的牌面。因此 50 行归到 45 个一一可指认的问题目标。

**第二批的四个旧案能够确证。** HX4D45C9672D、HX7764E3C111、HX9D4BE60302、HXC1073F6CAD 均来自第一批西洋卜问。比较两版本原案文件指纹、题目、选项和说明，四份印度问盘均保留相同题面，仅换盘，不再增计任何事件或问题。另有 66 个本批日常事件提供 285 份题面，其中 219 份是同一问题换法重排。

**排重的实际范围。** 已比较三版公开案例号和抽样组号。天机两批的 4 个与 5 个原帖题位均不同，原盘指纹之间没有重合，也未命中基础版已公布的 141 个原图或核查图指纹。图像重绘仍可能改变哈希。意大利两批所用的 23 个和 11 个主题编号无交集。第二批日常实占的既有逐版复核，在此前提交的 1,592 个公开资料文件中未找到 66 个原主题编号；日本八场的来源记录分别核过往期已收事件。同一场比赛中题位不同、同一问事人在不同月份发帖，均不单凭身份判同案。早期本地存题与这三次 GitHub 发行分列。平台之间缺少同案标识时，现有证据无法排除转载或同一人另行发问。

## English summary

The three frozen releases contain 378 registered sampling groups. After removing documented repeats of the same question under another chart or reader, the published counting rules yield 425 registered question slots. Two apartment purchases might be the same buyer–property event. Neither original question establishes that identity. Within the existing cluster assignments and assuming no additional cross-posted cases, there are 424–425 distinct question-level targets. Some questions require several jointly correct facts, so this figure is not a count of atomic real-world outcomes. Four Indian horary views in the second supplement reproduce the first supplement’s questions verbatim and contribute no new events or targets.

## 复现

[计数、逐案题面与重合索引](counts.json)来自四个固定提交，第四个提交仅补充基础版题源目录。程序读取 Git 对象和公开题面，不改变工作树，不读评分键、模型作答或账户信息。

~~~powershell
python -B audit.py <含上述提交的仓库目录>
python -B source_posts.py --live
~~~

第二条命令需要 requests 与 Beautiful Soup 4，只比较五个原发题楼正文元素。未复制论坛全文、图像或揭晓。保留已有标识与项目权利说明。
