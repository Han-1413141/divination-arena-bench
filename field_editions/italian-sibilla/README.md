# 意大利西比拉牌 · 实际问事 17 案

17 道二选一断事题，均来自意大利 [CuoriFiori 牌占论坛的西比拉牌版面](https://cuorifiori.forumattivo.it/f6-sibille-corti-d-amore-1)。每案有公开在先的抽牌、真实的原问和之后的结果回报。例如，有人问商家会不会接受其报价，有人问挂号信能否在期限内寄到，还有人已考完试，想知道自己是否获得最高档的分数。研究者只按原问题的对象、动作和期限记分。事件由问事人、原发帖者或联系人报告，未取得独立的物流单、分数单或其他证明。这些是普通读者的实占，未设冠军。

## 题源及原始观测

[逐案出处](source_catalog.json)和[原牌记录](observations.jsonl)用同一匿名案号联查。每行给出原牌名、原顺序、切牌或主牌、可核朝向、出题文件摘要。正式受试只能看到一案。原站可能直接显示揭晓，来源目录不得随题交付。原站全文、问事人身份和完整牌图没有开放转载许可，本库提供来源链接、匿名事实转录、自编题面与指纹。

查阅了版面全部 12 页目录，共有 568 个不同主题。按题名与问题类型选取 51 个主题查原帖，收下 17 个事件。[筛查记录](screening.json)也保留未纳入的原因。[目录记录](board_inventory.json)列出各页题号和文件指纹。这是有目的的取样。发货没有签收、截止日未到便停止回访、收官仍未给出结果的帖子均未按猜测补上答案。读者照已知结果再出的六道连续练习另行留档。

6 个入卷主题的首帖在揭晓前后有后期编辑记录。揭晓前的独立回帖分别保留了原牌次序、牌义讨论或对原帖的整段引用。对事前有记录的原盘和现存首帖的人答分别核对。一例中，原判有两个相反日期。另一例的第三张没有单独写正位，但作者引用了正位释义。这些差异保留在盘面和历史参照中。论坛时间按网页显示的分钟记录。

## 读牌者能看到什么

[离线查牌](reference/README.md)按 52 张 Masenghini 参考牌提供原文名称、中文名、花色点数、常见义和有出处的逆位释义。每个题包已带本案用到的资料。原案没写明牌厂时，参考牌的编号不当作原牌实物编号。切牌和主牌分列，未记的朝向保留为未记。原读者额外列出的通用释义与其对事件的答案分开。

## 准确率和使用范围

17 案有 17 个独立事件，12 组已识别或未能打通身份的问事对象，10 个原发帖账号。不同考试可以是同一人的经历，抽样可用 `subject_split_group` 保持同人同组；按发帖者检验时另用 `original_poster_group`。有人替他人问事，不能凭账号断定所有问题都来自同一人。

- 原抽牌者事前有唯一可辨方向的 11 案中，按原问结果答对 **8/11（72.73%）**。只取措辞明确的一层是 **5/8（62.50%）**，另 3 个有单一倾向、用语未作肯定的首答为 **3/3**。其他 6 案有相反备选、方向无法确认或首答证据不足。没有较强人答证据的案例仍可单独比较模型是否答对事实结果。
- 二元标签不均衡。在全部 17 案总选多数类可得 **12/17（70.59%）**。仅取人答可判的同一 11 案，多数类参照为 **9/11（81.82%）**。没有赛事冠军人答。模型尚未作答。
- 主卷各题选项固定，正确内容出现于第一、第二位置分别 8 次和 9 次。评分按选项内容。另行运行换序时保留原盘和原题号，结果不补回主卷。此前公开发表的帖子存在训练暴露可能。

在仓库根目录运行以下命令。前五条命令不读取答案，最后一条由持有评分册的组织者运行。

~~~powershell
python -B field_editions/italian-sibilla/verify.py
python -B bench.py --root field_editions/italian-sibilla list
python -B bench.py --root field_editions/italian-sibilla paper --case <案号>
python -B bench.py --root field_editions/italian-sibilla lookup --case <案号> --section card --value 1
python -B order_check.py --root field_editions/italian-sibilla --case <案号> --question Q1 --order rotate
python -B bench.py --root field_editions/italian-sibilla score --method vera_sibilla --key <隔离评分册> --answers <答卷>
~~~

[题包清单](manifest.json) · [评分册的加盐承诺](commitment.json) · [历史读者计数](human_reference.json) · [参考资料逐项来源和权利](reference/sources.json)
