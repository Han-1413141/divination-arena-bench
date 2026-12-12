# 天机联赛同题试验 · 把变占取辞交给程序

在[原赛冠军逐题可核的 100 宗](../tianji_strict_100/)中，只改变模型能否直接看到按变爻数选出的经文和主次。standard 和旧卷易占题面逐字节一致。guided 增加一个“变占取辞”字段。两组都只判原问题，均用原评分册，每宗至多得一分。无字母选项，不设换序卷。

原赛为纳甲六爻。各期冠军在这组事件上共命中 71/100，详见[原答和评分范围](../../docs/modern100/HUMAN_REFERENCE.md)。两种易占题面都没有同法冠军对照。沿用原百题与历史档案的重叠标记，既有有效回执仅在请求字节和提供方完全吻合时引用，已受理但状态未知的单元不得重发。本卷不新增事件。

## 规则和覆盖

[《易学启蒙》卷四](https://www.shidianguji.com/book/NA00534/chapter/1m2s6izxhwzdn)的变占法提供分支规则。三爻变按[《易经蒙引》](https://www.shidianguji.com/zh/book/SK0091/chapter/1m10mmsw2tu7a)和[蔡氏有关初爻的说明](https://www.shidianguji.com/mid-page/7463591476767014949)处理。统一从下往上编号。这是一种固定取法，其他流派可独立实现并登记。

| 动爻数 | 取用 | 宗数 |
|---:|---|---:|
| 0 | 本卦卦辞，内卦为贞、外卦为悔 | 16 |
| 1 | 本卦动爻辞 | 49 |
| 2 | 本卦两动爻辞，以上为主 | 26 |
| 3 | 两卦卦辞，初爻动主本卦，否则主之卦 | 7 |
| 4 | 之卦两不变爻辞，以下为主 | 2 |
| 5 | 之卦唯一不变爻辞 | 0 |
| 6 | 乾坤分别取用九、用六，余取之卦卦辞 | 0 |

程序测试覆盖 64 × 64 种卦对，含百题未出现的分支。缺动位且无之卦时拒绝作静卦处理。经文取自[周易校录及版本记录](../../community_cases/raw/zhouyi_revisions.json)，遵守原署名与 CC BY-SA 许可，原赛资料见[许可说明](../modern100_paired/RIGHTS.md)。古籍只用于生成辅助材料。

## 复现

```sh
python -X utf8 -B study_resources/qimeng_100/verify.py
python -X utf8 -B study_resources/qimeng_100/exam.py list
python -X utf8 -B study_resources/qimeng_100/exam.py lookup --base 乾 --moving 1 3 5
python -X utf8 -B study_resources/qimeng_100/exam.py paper --case XD340809581EB --arm guided
python -X utf8 -B study_resources/qimeng_100/exam.py request --case XD340809581EB --arm standard --provider astra --out standard.json
python -X utf8 -B study_resources/qimeng_100/exam.py summary --receipts archive/index.json --judge /judge --decisions archive/decisions.json
```

从仓库根目录执行，环境沿用原百题。索引含 manifest_sha256 和 rows，各行写 provider、arm、case_id、request 和 receipt。每案每种条件独立进程、单轮、无外部工具。保留全部原始请求和回执。开放判断和结构化作答按原裁定规则处理，盲判记录与该批提交摘要绑定。按模型和条件分别公布准确率与覆盖率。
