# 那不勒斯牌与皮亚琴察牌 · field-v0.40.0

2011 至 2017 年，八个起牌账号留下 8 宗有回访的问事。那不勒斯牌 7 宗、皮亚琴察牌 1 宗，均为同一意大利语论坛的公开回访。按实际牌种分别出卷，共 42 份输入。没有新增受试模型成绩。

| 术式与题型 | 事件数 | 题面 | 判分 |
|---|---:|---:|---|
| 那不勒斯牌[选择题](cases.json) | 6 | 36 | 实际是否发生，保留题目规定的时间窗 |
| 那不勒斯牌[开放题](open/cases.json) | 1 | 3 | 过节成员及相处情况均要符合回访 |
| 皮亚琴察牌[开放题](piacentine/cases.json) | 1 | 3 | 后续联络方式及关系进展均要符合回访 |

**这是单站的探索组，不能单靠选择题总准确率排名。** 选择题两类数量为 5 与 1，总是猜多数类有 5/6（83.33%），两类分别算命中率再取平均只有 50%。总是选 A 或总是选 B 均为 3/6。五宗有明确结果叙述，一宗靠当事人认可此前判断还原，后者只在全六题观察中使用。剔除后只剩一个类别，平衡准确率留空。两张开放卷均只有一宗事件，只报告个案是否命中，不排名。

## 人类记录与留出

六题分别由两位同系列模型编码员读取起牌和揭晓锚点之前的原答，两种角色各六个取舍一致。原帖间可能夹有早期反馈，不能视作双盲实验。只取能指向题设同一结果与时间段的明确单选。间接反馈题依赖原答还原结果，从人答比较里剔除。[可比较题号及原答位置](participants.json)中，起牌者自断为 1/4，其他参与者明确首答为 1/2。两组覆盖不同且有重合，不合并。没有可查的冠军榜或正式赛事成绩。开放题的前期回复不足以覆盖统一的两个事实，未报人答准确率。

起牌者、提问者和回访者重合时同组留出。F39IT004 与旧卷 RG-149、RG-417 同组。F39IT008 与原内部号 F35BE002（公开 F38IT19095）及第 38 批 BE38-019 整组关联。编号保留采集批次，公开发行版本为第 40 批。不把同一人不同事件当作独立受试者。详见[签注来源和限制](RIGHTS.md)。

## 向受试提供的资料

两套牌各有 40 项中文对照。[排盘程序](plates.py)保留 88 张有明确花色的记录、两对只记点数的牌。全卷 13 对同点组合，2 个五行五列方阵及各自的阵外牌，1 组金字塔。13 对包含两对缺花色的记录，不在 88 张之外再加 13 对。图标朝向、逆位和牌名按记录区分。未标方向的牌不补正位。

`native` 含逐张读法、同点组、花色统计与适用的组合资料。方阵另外给出按列、对角、相对位置、邻接和中心对照。金字塔按实际相邻牌生成索引。`recorded_only` 只保留原牌。`question_only` 只给题意、方法名和作答所需选项。无任何同一事件在不同地方牌间的强制转换。

```sh
python -X utf8 -B field_round40/plates.py --deck piacentine --card 钱币侍从
python -X utf8 -B field_round40/exam.py lookup --case F39IT005
python -X utf8 -B field_round40/piacentine/exam.py lookup --case F39IT008
python -X utf8 -B field_round40/piacentine/verify.py
python -X utf8 -B field_round40/baselines.py
python -X utf8 -B field_round40/baselines.py --opening /judge/field40/opening.json --receipts /archive/choice.json --provider astra
```

[皮亚琴察牌判据](piacentine/rubrics.json)与[皮亚琴察牌冻结文件](piacentine/manifest.json)独立。下列开放命令用于那不勒斯牌。运行皮亚琴察牌时将路径中的 `field_round40/open/` 换为 `field_round40/piacentine/`，改用 `field40piacentine` 的隔离答案和该卷自己的回执。

## 收件与评分

发给受试的只有单案 `request` 正文，受试无权读取整个目录。每案使用新进程和一条用户消息，不给网页搜索、插件、历史、额外系统指令或外部工具。两种接口采用相同题面文字。主卷及换序各用冻结文件，不重新抽题。对错、无效、弃答都留存完整请求和原生回执，保留逐段流、可见结构和非文本输出、工具调用记录、错误与中断。首答与补答分开。状态未知时停止该单元，不能重发补日志。

[选择计划](manifest.json)和[开放计划](open/manifest.json)固定题面、请求、程序依赖和加盐答案摘要。主成绩使用 `native`，选择题取 `baseline`。换序将每一选项移动一格，分数按实际内容比对，另报换序前后选择同一内容的比例。弃答、提交无效计错，未知、不完整和未提交不视作已结案。各方法、各题型、各输入条件独立给出准确率。原生回应 ID 不得复用。只给出本案的结构化资料，不给答案位置、作者、帖号、来源、同案另一盘、真实人答、回报日期或评审记录。

[开放题判据](open/rubrics.json)与外部事实逐项核对。按[独立签审办法](../field_round27/OPEN_GRADING.md)由两名评审在隐藏受试身份后给出判断，分歧交第三人。外部信任清单事先固定，使用[指定依赖](../field_round27/requirements-review.txt)验证签名。未闭合的结果不出准确率。公开检验只使用模拟回执。

以下操作在仓库或解压后的 `source_and_tools` 根目录运行。出卷、收件读取和公开验证使用 Python 3.11 以上版本标准库，不发送服务请求。

```sh
python -X utf8 -B field_round40/exam.py verify
python -X utf8 -B field_round40/exam.py paper --case F39IT003
python -X utf8 -B field_round40/exam.py lookup --case F39IT003
python -X utf8 -B field_round40/exam.py request --case F39IT003 --order reordered --provider astra --out request-a.json
python -X utf8 -B field_round40/open/exam.py paper --case F39IT002
python -X utf8 -B field_round40/open/exam.py request --case F39IT002 --provider step --out request-b.json
python -X utf8 -B field_round40/verify.py
python -X utf8 -B field_round40/open/verify.py
```

下列命令需持有对应版本的隔离答案和回执。选择卷回执索引使用 `field40`，每个单元记录 provider、case_id、order、request、receipt。开放卷按提供商及视图分开建索引，改用 view 代替 order。两者均含 manifest_sha256 及 rows，文件路径相对各索引目录。

```sh
python -X utf8 -B field_round40/exam.py summary --receipts /archive/choice.json --opening /judge/field40/opening.json
python -X utf8 -B field_round40/open/exam.py inventory --receipts /archive/open.json --provider step --view native
python -X utf8 -B field_round40/open/exam.py prepare --receipts /archive/open.json --provider step --view native --opening /judge/field40open/opening.json --out review.json
python -X utf8 -B field_round40/open/grade_signed.py --receipts /archive/open.json --provider step --view native --opening /judge/field40open/opening.json --review review.json --votes /review/votes.json --trust /review/trust.json --trust-sha256 TRUST_SHA256
```
