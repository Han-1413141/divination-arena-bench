# 第 25 批现代问事

本批以 125 宗现代事件为判分单位。题目询问录取、失物去向、工作安排、关系变化等具体结果。每宗使用原帖记下的字、签、牌阵或地占图。答案依据当事人、受托人或占者报告。原始页面可公开检索，存在语料记忆和选择性回报的风险。

| 术数 | 事件数 | 先问后报且未标为改问或后编辑 | 材料 |
|---|---:|---:|---|
| 中文庙签 | 61 | 36 | PTT 38 宗、台湾命理网 23 宗，有一宗分两个岗位分别求签 |
| 测字 | 25 | 22 | 台湾命理网，保留 24 个不同原字、部件、部首、常用义 |
| 意大利 Vera Sibilla | 25 | 13 | CuoriFiori 的原顺序、切牌、朝向和参考牌义 |
| 欧洲地占 | 5 | 0 | 两名作者回顾，四母可复算原录 76 个位置 |
| 诸葛神数 | 4 | 1 | 按原帖号码与四句核对 |
| 日本御神签 | 3 | 0 | 寻物回顾，两次当时抽签，一次查年初签 |
| 吕祖太极生生神数 | 2 | 1 | 原帖一宗列号，一宗按全文比对补号 |

73 宗进入表中第三列。其余 52 宗分为 25 宗事后限定期限或细化问法、20 宗回顾、7 宗首帖有编辑记录。分类时先识别改问，因此首帖有编辑标记的 8 宗中有 1 宗归入改问。先问后报仅指在现存页面上能核对先后关系。最早的网页快照、事件准确发生时刻以及第三方凭据并非每案都有。

同一事件的多次求签、同一牌位复用及同一原问的多条回复不增加分母。依现有匿名标记，共 107 组提问人、委托人或作者。跨站身份无法完全核清。分层比较可按 `cluster` 整组抽样。以相同现实事件判断两种术数时，分别计算各法准确率，同案只保留一个事件号。两宗另附易卦的签诗帖未另计为新事件。

## 复现和判分

从仓库根目录用 Python 3.12 或 3.13 标准库运行。以下命令分别校验、查看题面和参考、生成正式单题请求文件。生成请求不联网，输出文件须尚不存在。

```powershell
python -X utf8 -B field_round25/verify.py
python -X utf8 -B field_round25/check_numbers.py
python -X utf8 -B field_round25/exam.py paper --case F25L039
python -X utf8 -B field_round25/exam.py lookup --case F25Z001
python -X utf8 -B field_round25/exam.py request --case F25R001 --provider astra --out astra-request.json
python -X utf8 -B field_round25/exam.py request --case F25R001 --provider step --order reordered --out step-request.json
```

评分方在本地使用已承诺的外置答案文件。示例只演示接口，字母任取。

```powershell
python -X utf8 -B field_round25/exam.py score --case F25Z001 --answer A --opening ../../judge/field25/opening.json
python -X utf8 -B field_round25/exam.py summary --receipts index.json --opening ../../judge/field25/opening.json
```

[冻结清单](manifest.json)记录逐题请求及两种顺序。90 道二选、23 道三选、12 道四选。按术数与选项数分别打乱，使各位置正确项频数最大相差 1。换序将全部选项轮转一位，保持选项文字不变。主指标是每种术数每个模型在原序答对的题数除以该组全部题数，弃答和格式无效得零分。回执缺失或仍待裁决时，汇总程序暂缺准确率。另报换序的内容一致性。两种顺序不得累计成 250 宗。

出题方发放 `paper` 或 `request` 的单案输出。每个案号、模型和顺序独立运行，只送一条用户消息，预排资料已内联。禁止联网、搜索、跨题历史、额外系统提示或无关工具。来源索引、参考答帖清单和评分目录均与受试进程隔离。保留每次输入、原生输出、可见结构化事件、错误及中断。未知受理状态不重发。

[原始定位](source_index.json) · [权利及原始数据范围](RIGHTS.md) · [历史人答对照](HUMAN_REFERENCE.md) · [取数程序及版本](NUMBERS.md) · [签占百题](../../benchmarks/study_resources/native_lots_100/)
