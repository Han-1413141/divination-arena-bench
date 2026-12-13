# 金口诀与大六壬同案比较 · 100 宗

只问同一件事的实际结果。冻结版本为 `native-jinkou-100-v1`。本卷取[新增 73 宗](../../../questions/31/)中的 68 宗和[旧卷 34 宗](LEGACY.md)中的 32 宗。54 宗核实当时或既往事实，43 宗核实后续，另有 3 宗射覆。35 宗二选一、14 宗三选一、51 宗四选一。均匀随机选项的期望准确率为 34.92%。

| 条件 | 宗数 | 交给受试者的资料 |
|---|---:|---|
| native | 100 | 金口诀原课和结构化辅助 |
| chart_only | 100 | 仅原课，不给程序扩展 |
| question_only | 100 | 仅问题和选项，保留方法标签 |
| daliuren | 65 | 按原载月将、日干支、时支和月支排大六壬 |
| daliuren_inferred | 35 | 原载缺月将，按将神支、时支、地分反推后另排大六壬 |

每宗只会采用一种月将来源。大六壬盘给出天地盘、四课三传等内容，不附金口诀四位和原作者。每个条件的题目、选项和同一顺序下的正确位置不变。原卷与换序卷分别统计，400 份条件题面共 800 个排列。两种接口共 1,600 个请求摘要，均为离线准备。

## 可比范围

- 原生金口诀累计 107 宗。旧版 2 宗因缺完整四柱或仅有版面摘要未选入。新题 5 宗因日空异文、额外提示、先用其他术数或只见转述等原因留出。题号和原因见 [RESERVE](exam.py)。
- [来源旧表](sources_legacy.json)、[来源新表](../../../questions/31/source_index.json)只给核验人员。未给原始时间的记录不补分钟。F16-JK-02 的发帖时间与起课记录差六分钟，同在亥时。F16-JK-01、F16-JK-03 采用原载月将，在旧版按中气计算会采用不同月将。F24J013 采用原记子初换日，金口诀辅助另列零点口径。
- 主结果按 100 宗计。经过相同问事人或同场对话归组得到 78 组。进一步合并原作者、合集或有交集的来源后为 37 组，最大组 16 宗。8 个站点另列。来源组会合并同一作者记录的不同问事人，不能推断精确人数。
- [冻结计划](manifest.json)的 `one_per_linked_group` 取每组按公开版本和题号计算的 SHA-256 最小者。报告包括每组先算准确率再等权平均、每组一题和按站点分列的准确率。与控制条件只进行同案配对比较，配对分母分别为 100、100、65、35。分层未收齐时只显示覆盖与状态。
- [重复题面清单](overlap.json)标出 68 宗与第 31 批共用的事件，其中 51 份排列的两家请求摘要也相同。正式实验应选定一套基准卷。若两卷均使用，应先按事件及已提交的请求去重。禁止把第二次顺序、控制条件、换排或旧答卷加入独立事件总数。

## 离线使用

从仓库根目录运行。单次作答在独立进程发一份冻结请求，禁止检索、其他题、工具和附加提示。仅原始盘面和提示信息可以随当前题交给受试模型，来源链接留给核验者。请按 [原题来源与权利](../../../questions/31/RIGHTS.md)使用。

```sh
python -X utf8 -B study_resources/native_jinkou_100/exam.py verify
python -X utf8 -B study_resources/native_jinkou_100/exam.py paper --case F31K001
python -X utf8 -B study_resources/native_jinkou_100/exam.py lookup --case F31K001 --view daliuren
python -X utf8 -B study_resources/native_jinkou_100/exam.py request --case F31K001 --order reordered --provider step --out step-sample.json
python -X utf8 -B study_resources/native_jinkou_100/test_legacy.py
python -X utf8 -B study_resources/native_jinkou_100/verify.py
```

本地答卷索引 `index.json` 必须含 `manifest_sha256`、`cohort` 和 `rows`。本卷 `cohort` 固定为 `jinkou100`。每条记录含 `provider,case_id,order,request,receipt`，后两项是索引目录内的相对路径。条件题号依冻结计划，如 `F31K001@daliuren`。原始请求和原生回执均须保存，另存每段可见流、错误、工具资料和中断。受试环境不可访问裁判文件。

```sh
python -X utf8 -B study_resources/native_jinkou_100/exam.py summary --receipts /archive/index.json
python -X utf8 -B study_resources/native_jinkou_100/exam.py score --case F31K001 --answer A --opening /judge/jinkou100/opening.json
python -X utf8 -B study_resources/native_jinkou_100/exam.py summary --receipts /archive/index.json --opening /judge/jinkou100/opening.json
```

开封后按选项内容评分，准确率分母含无效、拒答和弃答。判分前不公布准确率。公开验证只用模拟回执。原始反馈多为自述和作者记录，无统一赛事冠军。
