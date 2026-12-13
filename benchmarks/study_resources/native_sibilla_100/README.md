# 西比拉牌百题 · native-sibilla-100-v1

本卷只判断事准确率。每题对应一宗已经回访的现实事件，使用当时记录的牌和同一问题。每宗有完整辅助、只看牌和只看问题三种出卷方式，三张卷的选项及排列逐项相同。

| 条件 | 受试者收到的资料 |
|---|---|
| `native` | 实录牌名、朝向和位置，附中文对照、常用义、延伸义、分组、花色与点数分布、重复牌与歧义位置 |
| `cards_only` | 保留同样的原牌、顺序与位置，移除释义及统计 |
| `question_only` | 保留背景、提问与选项，移除原牌与参考信息 |

## 从 108 宗选出 100 宗

[前六批](LEGACY.md)有 72 宗，[第 28 批](../../../questions/28/)新收 36 宗。先按原问题和来源状态排序，同层按固定版本名与案号的 SHA-256 排序。选卷不使用反馈结果。优先保留未标改编和编辑等问题的事件，随后是编辑或特定主观体验，再选缩窄范围的题，最后才是阶段回报。入卷 58、24、18、0 宗。6 宗只到阶段回访，另 2 宗为缩窄范围的题，均保留在各原卷。

| 采集版本 | 1 | 10 | 12 | 15 | 24 | 25 | 28 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 入选 | 17 | 1 | 1 | 5 | 23 | 24 | 29 |

全卷共 52 个匿名组，最大组 11 宗。早期只有主题号的按主题单列。分组只表示能识别的关联。比较不同资料条件时按同一事件配对，并把同一问事组放在一起。第 28 批与本卷有 29 宗重叠，其中 42 对题面及请求摘要完全相同。[重复请求清单](overlap.json)列出可直接复用的正文，同一模型和配置下已成功收件或状态不明的请求不得重发。

## 牌位与查表

481 个牌位中 44 个明示正位、38 个明示逆位、399 个未标朝向。标准名查到 448 次，别名 27 次，另 6 个位置有不同对应，保留全部候选，排除在花色与点数合计之外。明确识别 50 种牌，牌表有完整 52 种。以原页记录为准，切牌、主牌、分组、补抽按位置列出。程序保留题源里的原始拼法，未标明方向时只给通常解释。

## 历史准确率和比较

在第 24、25、28 批中，满足同题且两次判读指向同一个选项的 [25 条历史答帖](historical.json)答对 13 条，准确率 **52%**。这是原论坛读者在这个子集的表现，未见统一比赛名次。读者可能知道更多背景。首批另有以抽牌人自身为对象的统计，保留在原卷。回访来自当事人或代述人，公开帖子存在训练暴露可能。

本卷共 82 道二选一、11 道三选一、7 道四选一。逐题等概率选择期望准确率为 46.42%。原序固定选 A、B、C、D 分别答对 47、46、5、2 题，换序为 46、46、6、2 题。各选项数内单独平衡位置，换序与原序分开计分。只有所选内容相同才视为同一选择。无效与弃答计错，缺收和未决单列。按模型、资料条件和顺序分别报告全卷及可比子集的准确率。

## 离线复现

在对应版本仓库根目录使用 Python 3.12。程序仅构造请求、解析本地回执和判分。受试者只取得单案内容，无来源和答案，禁用浏览、跨题历史与额外系统提示。

~~~sh
python -X utf8 -B study_resources/native_sibilla_100/verify.py
python -X utf8 -B study_resources/native_sibilla_100/baselines.py
python -X utf8 -B study_resources/native_sibilla_100/exam.py paper --case F26S001
python -X utf8 -B study_resources/native_sibilla_100/exam.py paper --case F26S001 --view cards_only --order reordered
python -X utf8 -B study_resources/native_sibilla_100/exam.py lookup --case F26S001 --view question_only
python -X utf8 -B study_resources/native_sibilla_100/exam.py request --case F26S001 --provider step --out request.json
~~~

外置答案和收件只在本地裁判端使用。单题按本卷字母还原选项内容。汇总按条件、模型和顺序分开。以下命令需有相应文件。

~~~sh
python -X utf8 -B study_resources/native_sibilla_100/baselines.py --opening ../../judge/sibilla100/opening.json
python -X utf8 -B study_resources/native_sibilla_100/exam.py score --case F26S001 --answer A --opening ../../judge/sibilla100/opening.json
python -X utf8 -B study_resources/native_sibilla_100/exam.py readback --case F26S001 --provider step --request request.json --receipt output.sse
python -X utf8 -B study_resources/native_sibilla_100/exam.py summary --receipts index.json --opening ../../judge/sibilla100/opening.json
~~~

[牌表许可](../../../questions/28/RIGHTS.md)和[旧卷依据](LEGACY.md)与[仓库声明](../../../LICENSE.md)一同使用。下载包里的来源和工具限研究使用，受试进程不可访问。发布时未测本卷模型准确率。
