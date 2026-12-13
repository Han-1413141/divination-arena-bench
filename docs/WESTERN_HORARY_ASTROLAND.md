# 从起问到揭晓的两种西洋卜问记录

Astroland 论坛的 7 宗实际问事各判一项。起问、答手发言和结果出现在同一主题。网站将旧帖迁入只读区，研究按帖子保存的原日期区分两组。三名有可核答复的普通读者跨案出现，能看到其他人的发言。同一人在同一问中只计一次；给建议但没有判断、拒答和含糊表态都留在全部回答分母。两卷没有赛事名次。[来源与署名](ASTROLAND_RIGHTS.md) · [匿名账号和问题关系](../benchmarks/forms/v17_horary_source_roles.json)

| 开题时的情况 | 实际问事 | 全部历史回答 | 其中明确判断 |
|---|---:|---:|---:|
| 问事与回答早于反馈所载的现实结果 | 2 | 2/5 | 2/3 |
| 发帖人已知结果，请读者先断再揭晓 | 5 | 5/6 | 5/5 |

第一卷涉及电脑维修和购房首款。电脑维修案 HW123CBEFEE 的问事人后来得知读者建议，是否送修可能受到影响。第二卷涉及零件交易、二手车、伴侣付款、异地求职和主管职位。主管题 HWB1AFEA58E 的历史读者还知道发帖人曾经猜错；公开问题删除了这句事后暗示。其余题面保留与判断有关的原问条件，例如车况和议价情况、迁居办证的背景、买房首付款数额与第三方代问关系。[两案题面](../questions/contests/supplements/western-horary-astroland-prospective/manifest.json) · [五案题面](../questions/contests/supplements/western-horary-astroland-retrospective/manifest.json)

星盘由问事地当时的民用时间、偏移和地点重建。卷内给出七曜及外行星、四轴、主要相位、福点和分宫，分别列 Regiomontanus、Placidus 和上升等宫 EqualAsc。部分原帖只给城市，盘面注明取市中心的情形。其中 HWCFDB78751 的太阳与上升相距约 0.021°，在一宫和十二宫之间的位置判断对坐标和记录时间敏感。三种宫制在该案的 27 个试算点中均出现太阳落一宫或十二宫。19 案中有 8 案至少一处落宫对坐标或时间变化敏感，每案的查盘字段均给出试算步长和宫位。历史读者使用哪一种宫制没有逐人记录。研究源的术数编号为 `astrology`，两份公开卷统一采用 `western_horary`，来源清单摘要和逐题散列分别保留。[事前卷来源对照](../questions/contests/supplements/western-horary-astroland-prospective/provenance.json) · [事后卷来源对照](../questions/contests/supplements/western-horary-astroland-retrospective/provenance.json)

### 助手和评分

```text
python -B assist.py paper --case HW197D49688 --method western_horary
python -B bench.py --root supplements/western-horary-astroland-prospective lookup --case HW197D49688 --section house_cusps --value EqualAsc:1
python -B bench.py --root supplements/western-horary-astroland-retrospective verify
python -B bench.py --root supplements/western-horary-astroland-retrospective score --key holder_key.json --answers submissions.json
```

复验抽卷时可分别指定证据等级 `ordinary_horary_prospective_migrated_forum` 和 `ordinary_horary_retrospective_withheld_outcome`。两个独立事件即使由同一账号发表也各计一案。若训练集或前次试卷已经使用某个发帖人的案例，跨层排除应使用匿名发帖人关联。与旧版 AstroPro 的两题没有可证实的跨站账号关系。
