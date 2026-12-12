# 卢恩符文占读与回访 · field-v0.33.0

新增 52 宗现代问事，收录日期从 2010 年 4 月至 2026 年 9 月。每宗一题，每道题选择一组原始符列。抽符楼和反馈楼各有 52 个不同位置。合计 35 个匿名问事组、17 个读符组，同一人可兼任两个角色。累计原生卢恩资料 109 宗。

| 证据层 | 宗数 | 适用范围 |
|---|---:|---|
| 分帖问事和回报 | 7 | 公开问事和抽符分帖，回报在后 |
| 同帖或引文中的问题 | 21 | 问题与抽符定位在同一楼，回报在后 |
| 限定时点 | 6 | 按题内截止和实际回报判断，单列时间或编辑信息不全的记录 |
| 事后揭晓练习 | 15 | 当事人已知结果，论坛参与者抽符后揭晓 |
| 其他 | 3 | 同日先后不明、既有情况、编辑补报各 1 |

记录区分提问、读符、回报的发帖及编辑时间。题目要求以自述或出题人揭晓的事实为准。35 个问事组不等于随机抽取的 35 位独立参与者。资料集中在少数愿意回访的人和答主，正文可能已被训练收录。

## 两卷分别计分

| 题型 | 题目 | 冻结题面 | 正式评分 |
|---|---:|---:|---|
| [二选一](cases.json) | 27 | 162 | 每题三种资料条件、原序和换序，按选项内容评分。均匀猜测的期望准确率为 50%。 |
| [开放题](open/cases.json) | 25 | 75 | 每题三种资料条件。按[逐题标准](open/rubrics.json)和隔离事实双人盲审，分歧交第三人。 |

主测条件 `native` 根据原始位置提供逐符含义、延伸、朝向、重复、组内位置和符序。对照条件 `draw_only` 仅给原始抽符，`question_only` 仅给问题和必要的应答字段。可能影响推断的原始符阵位置与方向由程序整理，辅助信息不读取题目答案。137 个符位中 104 个未标方向、32 个标逆、1 个标正。两题含现代附加空白符。24 符的[现代释义表](../field_round29/extensions.json)只列示可能的解释，空白符在表外注明。

按模型、题型、条件、证据层分列准确率，另报来源站点、编辑状态和按问事组等权的准确率。选择卷单列换序一致率和成对准确率差。弃答和无效答复计错。未决请求不重发，未收齐的相应组不报最终准确率。开放题不与选择卷混为一个分数。下一批工作坊若检到与本批重合的题号，使用既有事件编号。

## 出卷

在仓库根目录用 Python 3.11 或更新版本运行。每个请求只包含单一用户消息。每题和每个条件隔离运行，禁止联网搜索、题间记忆、无关工具和额外系统消息。不得把索引或含答案的原始档案随题交给模型。

```sh
python -X utf8 -B field_round33/exam.py verify
python -X utf8 -B field_round33/exam.py paper --case F32RR007 --order baseline
python -X utf8 -B field_round33/exam.py request --case F32RR007 --order reordered --provider step --out step-example.json
python -X utf8 -B field_round33/open/exam.py verify
python -X utf8 -B field_round33/open/exam.py paper --case F32RE006 --view native
python -X utf8 -B field_round33/open/exam.py request --case F32RE006 --view draw_only --provider astra --out astra-example.json
python -X utf8 -B field_round33/plates33.py Ansuz --orientation reversed
python -X utf8 -B field_round33/plates33.py Wyrd
python -X utf8 -B field_round33/verify.py
python -X utf8 -B field_round33/open/verify.py
```

## 独立评分

[选择卷计划](manifest.json)和[开放卷计划](open/manifest.json)各有请求摘要和外部答案承诺。原始答卷、可见流式片段、非文本输出、工具记录、错误和中断均本地保留。首答与补答分存。不得把未完成请求写成回答错误。选择卷的回执索引采用 `field33` 分组。开放卷索引每次只对应一家接口和一种条件。正式开放题按[签审规则](../field_round27/OPEN_GRADING.md)注册公钥和独立评审计划。

```sh
python -X utf8 -B field_round33/exam.py summary --receipts /archive/choice.json --opening /judge/field33/opening.json
python -X utf8 -B field_round33/open/exam.py inventory --receipts /archive/open.json --provider astra --view native
python -X utf8 -B field_round33/open/exam.py prepare --receipts /archive/open.json --provider astra --view native --opening /judge/field33open/opening.json --out review.json
python -X utf8 -B field_round33/open/grade_signed.py --receipts /archive/open.json --provider astra --view native --opening /judge/field33open/opening.json --review review.json --votes /review/votes.json --trust /review/trust.json --trust-sha256 TRUST_SHA256
```

公开验证只用模拟回执。未产生新模型成绩。题目取舍见[来源与权利](RIGHTS.md)和[排除表](exclusions.json)。
