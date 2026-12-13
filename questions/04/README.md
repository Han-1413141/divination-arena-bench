# 现代实占第四批

共 12 场，塔罗 7 场、小雷诺曼 1 场、易占 1 场、六爻 3 场。四组原盘和来源保存在 aeclectic、russian、japan、taiwan 子目录。本批 12 个事件均为现代，本次无正式模型作答。

~~~powershell
python -B -X utf8 cases.py list
python -B -X utf8 cases.py list --group russian
python -B -X utf8 cases.py paper --case RUC04-01
python -B -X utf8 cases.py paper --case RUC04-01 --order reordered
python -B -X utf8 cases.py verify
python -B -X utf8 cases.py human
~~~

paper 每次输出一份盲测题包，提供原卷已有的盘面及辅助材料。Aeclectic 的 A/B 变更选项顺序。俄语包的 source/permuted 改变牌序，补牌所处位置保持，默认显示辅助关键词。日本包的 original/reordered 交换选项。台湾原帖为自由问答，original 是本版首次冻结的选项顺序，swapped 为逆序。验证覆盖 12 场的 24 份单题、白名单文件指纹及三个原包的公开校验程序。日本包验证两卷冻结文件字节及出卷识别码。各组裁判端负责开启答案承诺及判分。

[离线裁判与计分命令](SCORING.md) · [原始观测与许可范围](RIGHTS.md)

[研究用索引](case_index.json)保留原始盘指针及证据层。[公开验证记录](verification.json)列出实际验证范围。施测只传单题输出，原题链接和人答参照留在研究侧。台湾来源见 [原问、原盘及反馈定位](taiwan/provenance.json)，日本见 [事前取证和揭晓](japan/RESEARCH.md)，俄语见 [来源和原答规则](russian/SOURCES.md)，Aeclectic 见 [原牌与比赛条件](aeclectic/public/research/release_reference.json)。

| 组 | 已判历史人答 | 严格冠军覆盖 |
| --- | --- | ---: |
| Aeclectic | 三轮各有一位同抽牌答手；历史图片、人物线索、语言及答题形式有差异，完全同条件的覆盖为 0，命中率空缺。 | 0 |
| 俄语论坛 | 同副牌首位可辨答帖完整命中 1/5（20%），另有 1 题部分命中。数字据原组裁判汇总。 | 0 |
| 日本射覆 | 同盘事前答手 0/1；事前冻结全组 0/3，含该同盘答手；另有回查的揭晓前发帖 0/2。 | 0 |
| 台湾 PTT | 首答明确承诺后命中 2/3，另 1 项计弃答；纳入带保留的方向判断时为 3/3。 | 0 |

[机器可读汇总](human_reference.json)保留各组分母。四组使用各自的原评判口径。

[当前各术数的百题进度和新渠道](../../docs/modern100/CHANNELS.md)。详细独立案数以发行版为单位。
