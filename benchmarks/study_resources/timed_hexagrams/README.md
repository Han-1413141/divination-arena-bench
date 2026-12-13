# 104 宗时间卦的纳甲和小成图对照

沿用[现代同案时刻换盘第二版](../modern_time_comparison_v2/)的 four-derived 组。104 宗现代事件，94 个事件或当事人组。每宗保留一个原问、相同背景、历表和判据。每种方法各有 104 份主序卷，其中 38 道选择题另有换序，66 道原问没有选项。两种方法合计 284 份。事件不重复登记。

[结构化起盘输入](inputs.json)逐宗保存四柱、本卦、动爻和变卦。[冻结清单](manifest.json)绑定原版、来源版本、问题编号、事件分组和单份题面摘要。原帖索引由案号在[跨批登记表](../../../docs/modern100/registry/)查询。证据强度和资料权利沿用各原版。只在研究环境访问题源。

1. 从原版时间梅花取得本卦和单一动爻，从同一时刻的奇门盘取得四柱。重建时核对两份原始题面的哈希、问题、背景、历表及变卦。
2. [纳甲](../../../charts/chart_plugins/)依据本卦与变卦、月日等信息装卦。小成图用[同卦排盘程序](../hexagram_views_by_source/)将本卦、变卦及其互卦排入八宫，逐步校验正推至重复宫的路径。两种方法使用相同的卦和动爻。这里的卦来自时间起卦，没有补造独立掷钱记录。
3. 以事件结果准确率为成绩，主序和换序分开。同一事件的各张盘不能视作多次独立经历。与其他时间术数比较时按事件交集取样，按 event_group 聚类。

## 复现

在仓库根目录用 Python 3.12。verify 核对本版出卷和汇总。rederive 从上游逐案还原 208 份旧卷，核对全部输入。

```sh
python -m pip install -r chart_plugins/requirements.txt
python -X utf8 -B study_resources/timed_hexagrams/exam.py verify
python -X utf8 -B study_resources/timed_hexagrams/exam.py rederive
python -X utf8 -B study_resources/timed_hexagrams/exam.py paper --case F08-PTT-01 --method najia_time_hexagram
python -X utf8 -B study_resources/timed_hexagrams/exam.py paper --case F08-PTT-01 --method xiaochengtu_time_hexagram --order alternate
python -X utf8 -B study_resources/timed_hexagrams/exam.py score-summary --file /judge/status.json
```

受试进程只收一案、一盘和一个顺序。选择题按该份试卷的实际选项文字还原至原卷，由外置裁判依据原判据核对。开放题保留原卷的可接受范围。按模型、方法、顺序各建一个 JSON，以下是尚无回执的空表示例。

```json
{"method":"najia_time_hexagram","order":"original","manifest_sha256":"a520860d56515505b2f03ac9480419028832211ace1d905e6ae5edb32eb83ef3","judgments":{}}
```

judgments 的第一层是案号，第二层是 question_ids 中的原问题编号，值为 correct、incorrect、partial、abstained、invalid、pending_review 或 not_received。只有 correct 得分，按整组计划数作分母。缺件、待审时准确率为空。汇总程序接受裁判已核验的结果，无模型直连或自动放行功能。
