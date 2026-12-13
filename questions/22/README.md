# 第 22 批现代断事

共 85 宗现代事件。按原始术数分别计分，每宗只问一件能依据反馈或揭晓判断的事实。本批共有 46 个可辨认分组。原始钟时、指定占时、牌阵和题面见[原始数据](cases.json)，原站位置见[题源索引](source_index.json)。[证据与许可](RIGHTS.md)和[人类参考成绩](HUMAN_REFERENCE.md)供研究者使用。

|原始术数|事件数|随题提供的材料|
|---|---:|---|
|大六壬|57|四柱、月将、旬空、天地盘、天将、四课三传、旬遁、六亲与原帖所载年命|
|金口诀|9|地分、人元、贵神、将神、用爻、空亡、原载和程序补算字段|
|梅花易数|16|原录本互变卦、体用、动爻、五行关系、卦爻辅助信息|
|塔罗|2|逐个候选位置的原牌顺序、中文名、外文名、正逆位状态、核心及延伸含义|
|小雷诺曼|1|五处藏物位置、各处两张原牌、牌名、序号及组合释义|

## 一案多盘

原录梅花卦另可换排纳甲、小成图、周易动爻和焦氏易林，每法 16 宗。按原钟时并假定 UTC+8 时，有 66 宗可同题排大六壬、小六壬、奇门、时间梅花、纳甲、小成图、周易动爻和焦氏易林，其中 36 宗另有太乙时盘。原卦与按时间重起的卦各自成组。15 宗原课所用时支与钟时不符，另有一宗涉及时区不明的境外代问。这 16 宗均不参加按钟时换盘的比较。三宗藏物只用原牌。

[冻结清单](manifest.json)列有 85 份原盘、64 份原卦换盘和 564 份时间换盘。每个案号、术数与顺序组合只向独立进程交一份题面。受试端无联网搜索、跨案历史、额外系统提示或工具目录。辅助信息在题面中已给齐。lookup 从同一份题面提取盘和参考资料。

## 离线运行

从完整仓库根目录执行，使用 Python 3.12。主卷用 baseline，换序卷用 reordered。request 只生成请求字节，不能自动发题。

```sh
python -m pip install -r chart_plugins/requirements.txt
python -X utf8 -B field_round22/verify.py
python -X utf8 -B field_round22/exam.py paper --case F22L001
python -X utf8 -B field_round22/exam.py lookup --case F22C001
python -X utf8 -B field_round22/exam.py paper --case F22M006 --view jiaoshi_recorded_pair --order reordered
python -X utf8 -B field_round22/exam.py request --case F22L003 --view taiyi --provider astra --out sample.json
python -X utf8 -B field_round22/exam.py score --case F22L001 --answer A --opening /judge/field22/opening.json
python -X utf8 -B field_round22/exam.py summary --receipts /archive/index.json --opening /judge/field22/opening.json
```

## 评分和限制

二、三、四、五选一分别 40、15、24、6 题。按术数和选项数分组，主卷内各正确位置频次最多相差 1。换序卷循环左移一位。固有的牌位编号随选项内容保留。按所见字母还原文字再判分。均匀猜测期望 37.88%，固定选最长选项、并列均分时为 39.14%。不同方法及两种顺序分开报告。同一事件重排不增加样本量。对同一账户的连续提问应按 cluster 分组。

命令中的 A 是参数示例。隔离答案按[摘要](commitment.json)验收。收件索引包含 manifest_sha256、cohort（field22）和 rows。每行含 provider、case_id、order、request、receipt，路径相对索引目录。换盘用完整编号，如 F22L003@taiyi。弃答、拒答与无效答案计错。缺件、待审或身份未核实的组不发布最终准确率。两种请求模板为 gpt-6.2-astra/max 和 step-5/high。受理未知时不重发，首次与补答的输入输出、可见非文本、工具轨迹与中断原件分开保存在本地。验证器使用模拟回执。本版未取得新模型成绩。
