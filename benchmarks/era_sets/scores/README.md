# 按时代、原卷和术数查看模型成绩

## 现代实案

现有可公开的历史成绩来自 v1.1.0 原主卷的 94 道现代断事题。gpt-6.2-astra/max 经官方直连接收齐 94 份答卷，其中 91 份有效作答、3 份明确弃答。[固定版本公开报告](https://github.com/Han-1413141/divination-arena-bench/blob/e53a9bc160305f1d66cd50e32d85382d0a5dbec7/raw_data/field_sources/legacy_pilot/README.md)与[机器可读成绩](modern94_public.json)保留分母和来源。

| 术数 | 固定分母准确率 | 有效作答覆盖 | 回收覆盖 | 弃答 |
|---|---:|---:|---:|---:|
| 纳甲六爻 | 33/62（53.2%） | 61/62（98.4%） | 62/62 | 1 |
| 易占 | 8/16（50.0%） | 15/16（93.8%） | 16/16 | 1 |
| 梅花易数 | 11/16（68.8%） | 15/16（93.8%） | 16/16 | 1 |
| 原卷现代子集 | 52/94（55.3%） | 91/94（96.8%） | 94/94 | 3 |

原正式汇总另按证据强度与公开时间分组。有事前发布依据、结局有独立档案的题为 18/27；有事前发布依据、结局由当事人反馈的题为 22/45；现存版本未确证事前发布、结局有独立档案的题为 5/6；事后回顾的题为 7/16。原表只公布术数与证据各自的边际统计，没有两者的交叉表。现有计数无法恢复交叉成绩。本表没有读取受保护的逐题结果。

混合原卷的其余 6 项规则、原文或历史诊断不进入现代实案或古籍实案成绩。本卷含少数公开体育事件，成绩仅归属这份冻结的历史卷。其他未放行的模型结果未列入。

## 古籍实案

| 分卷 | 模型结果 | 准确率 | 覆盖率 |
|---|---|---|---|
| 古籍实案 | 未测 | — | — |

古籍实案按事件档案所属时代归类。现代事件采用古书卦辞作为辅助信息，不会因此转成古籍案例。未定年代和参考资料只供查阅。

## 离线汇总

[score_by_era.py](score_by_era.py) 只汇总一份已经过原卷评分、获准发表的状态表，按同一时代、原卷、卷型、模型和运行分别出报告；报告保留各术数和各“术数 × 证据层”的分母。工具不读题库答案或模型原文，不重新判题，也不发网络请求。旧 94 题结果只有已公开的聚合表，用 [legacy_modern.py](legacy_modern.py) 单独提取，未构造逐题成绩。

**对接文件。** 时代出卷端提供 sets/modern/manifest.jsonl 或 sets/classical/manifest.jsonl 和对应的冻结 SHA-256。scope_id 固定为“时代/该 manifest 文件的 SHA-256”。逐包行读取 release、origin_path、edition_id、case_id、method、variant、packet_id、paper_sha256、evidence_tier 以及 question_ids。题号列表按原序展开为 question_id。不同发布、分卷和选项顺序不可互换。任何运行只使用一卷，不会把原序与换序当作新增问题。

**计分输入。** 评分端 JSON 的 schema 为 era.scored.v1。文件头记录 scope_id、run_id、model_id、reasoning_effort、selector 和 items。selector 包含 release、edition_id、variant。每条 item 包含上一段的九个逐包字段、question_id 和 state；禁止写入 era_class。所选分卷每个计分项须有一行状态，包括未派发、未收到和未开盲。重复行和缺行都会中止汇总。

**发布回执。** 独立发布端给出含 release_decision=approved、score_file_sha256、era_index_sha256、era_class 的回执，另绑定相同的 scope_id、run_id、model_id、reasoning_effort 和 selector。调用者从已核准的登记记录取得回执和时代清单的 SHA-256，再运行程序。哈希用来固定版本；单凭一份自行重算哈希的文件不构成发行方授权。无批准回执不会输出成绩。未开盲只能传 unopened，不能传隐蔽答案或未放行的成绩。

~~~powershell
python score_by_era.py --index $EraManifest --index-sha256 $PublishedManifestSHA --scores $ScoredItems --release-record $ReleaseRecord --release-record-sha256 $PublishedReceiptSHA
python -B test_scores.py
~~~

| 每项状态 | 计入已判 | 计入有效作答 |
|---|---|---|
| correct、incorrect | 是 | 是 |
| abstained、invalid | 是 | 否，分别记录弃答和格式无效 |
| not_dispatched、not_received、technical_failure | 否，分别记录未派、未收和技术失败 | 否 |
| unopened | 否，答卷未开盲 | 否 |

固定分母准确率只在该分组每项均有可公布判定时输出；部分判定保留各状态与覆盖率，固定分母准确率留空。有效作答准确率为正确数除以已判且有效的作答数。全部有效答案答错才得到有效作答准确率 0%；全弃答或全无效时固定分母准确率为 0%，有效作答准确率仍为空。未测、未收或未开盲不会被写成准确率 0%。
