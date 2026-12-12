# 数据卡与判分

## 来源与筛选

从 2010–2020 年的公开讨论选取有原始抽符、明确问题和后续披露的事件。[主题 802](https://tarot.my1.ru/forum/18-802-1)有 19 宗，[主题 631](https://tarot.my1.ru/forum/18-631-1)有 9 宗。按回访账号合为 25 组，答手 16 组。单个账号可以代他人发帖，账号数并非人数。多次解读同一件事只取一组原始符序。旧档标题、次序和编辑痕迹分开标注。所有题号保留采集编号。

| 分层 | 事件数 | 依据 |
|---|---:|---|
| `dated_followup` | 16 | 问题、抽符解读和回报有可核顺序 |
| `question_from_quotation` | 5 | 原问依据解读帖中的引用复原。007 的首帖后来编辑，按早先引文 |
| `question_edited_after_answer` | 1 | 021 在作答后、公开回报前改过提问 |
| `same_day_unknown_order` | 2 | 016、017 的实际见面和作答在同一天，无法确定先后 |
| `reordered_archive` | 2 | 025、026 的旧消息重排，按原文和楼层判定 |
| `retrospective_exercise` | 2 | 008、009 的真实事件已发生，答手在揭晓前按原问抽符，保留开放题 |

实录总计 86 个符位，21 个明确逆位、65 个未注明方向。二选一卷 79 个符位，开放题 7 个。022 由问事人自行抽符，另一人作答。004 的非标准拼写按 Berkano 归一。不能把没有方向标记的符自动当正位。一处明确逆位的 Nauthiz 在本次采用的现代对照表里没有独立逆位含义，程序保留原方向并说明差异。

## 选择题

同一事件按可选内容判对错。每种资料条件都有主卷和轮换卷，每卷 26 题。各位置命中 13 题，逐题随机选择期望为 50%。固定选择“事件发生”答对 10/26（38.46%），选择“未发生”答对 16/26（61.54%）。定义逐项列于 [baselines.py](baselines.py)。无效、弃答计错，缺收和状态未知单列。换序不替补首答。

按原始答复与题主回报重新整理人类对照。在前两层中，排除读者与回访者相同或无法对应单一方向的记录，留下 17 宗。答对 12/17（70.59%），固定猜“未发生”答对 11/17（64.71%）。差距仅一题。匿名回访记录属于自述，原读者可能知道更多背景。历史判断沿用逐案整理的单选方向，没有独立竞赛总分。比较时只取相同题号，按提问组聚类。

选择题的 `index.json` 包含 `manifest_sha256`、`cohort`（field29）和 `rows`。每项含 `provider,case_id,order,request,receipt`，两文件为索引目录下相对路径。对照条件的登记编号是在案号后增加 `@draw_only` 或 `@question_only`，命令行则用 `--view`。不同单元不能复用同一原生响应编号。

## 开放题

按完整事件判分，不给选项。两题均须收件终结才能生成正式判读包，判读时去掉模型、来源和历史答案。只统计完整命中，部分符合、未中、空答与弃答均为 0。两份独立签名不一致时追加第三份。试题与标准由外置裁判持有，正式验证仅用事先登记的公钥。[协议](../field_round27/OPEN_GRADING.md)与[锁定依赖](../field_round27/requirements-review.txt)沿用此前的开放题方案。

开放题回执索引以 `manifest_sha256` 绑定 `open/manifest.json`。每个单元包含 `provider,view,case_id,request,receipt`，按模型和资料条件分别提交索引。签名校验命令如下。

~~~sh
python -X utf8 -B field_round29/open/grade_signed.py --receipts open-index.json --provider step --opening ../../judge/field29open/opening.json --review private-review.json --votes votes.json --trust trust.json --trust-sha256 REGISTERED_DIGEST
~~~

本批是普通论坛的真实问事与回顾练习，来源长期公开，有训练暴露可能。不得把古代文字含义、现代占读规则或历史作答当作结果证据。主卷与三种资料条件分开报准确率。
