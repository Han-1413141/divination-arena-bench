# 法语论坛读者卜问竞猜

本批来自法语社区 Astro-Ciel 的 5 场真实问事。三场在结果公布前发问，另两场由已知结果的题主请读者断事，然后公开揭晓。五案均提供西洋卜问盘。其中，升学案还有读者在揭晓前按印度占法提交的判断，因此另排一份印度问盘。合计 **5 个独立事件、5 个不同事实、6 个单方法答题条件**。没有正式冠军或官方积分，不进入赛事冠军主卷。本批未调用模型。

| 分卷 | 案例与原问 | 计分项 | 揭晓前首个可明确判分的人答 |
|---|---|---:|---:|
| 西洋卜问，事前 | [升学](https://www.astro-ciel.com/t9441-horaire-examen)、[中断的通信](https://www.astro-ciel.com/t10861-horaire-coupure-de-tel)、[出售车辆](https://www.astro-ciel.com/t11641-horaire-vente-de-voiture) | 3 | 3/3 |
| 西洋卜问，题主已知结果后出题 | [诗歌是否获奖](https://www.astro-ciel.com/t1966-exercice-recu-prix-poesie)、[能否受聘于新项目](https://www.astro-ciel.com/t9669-exo-ai-je-eu-le-poste) | 2 | 0/2 |
| 印度问盘，事前 | 与西洋卷相同的[升学题](https://www.astro-ciel.com/t9441-horaire-examen#187008) | 1 | 0/1 |

五场西洋读者样本合计 3/5。三场事前问事由同一位发帖人发布，恰好也有相同的是非结果。五题分布可用于逐案核验，不能用来估计一般人群水平。人答选取、含糊与修订答复的处理见[读者参照说明](HUMAN_REFERENCE.md)。个人诗歌竞赛是问事内容，该奖项与卜问答手的排名无关。

## 盘面和可核依据

[逐案题源和观测](sources.json)列有开帖与揭晓楼层、当地时刻、UTC、时区、坐标精度、图片或网页摘要。三个阿雷斯问事使用原图印出的角分经纬度。项目聘用案和诗歌案使用原帖给出的城市与钟点，以城市代表点重排。诗歌案旧图地址目前只返回占位图。首帖仍有精确至秒的问事时间，讨论明确说上升位于巨蟹末度，计算为黄经 119.622096°。

每张西洋盘都提供天体与四轴、Regiomontanus、Placidus 和上升等宫、福点与主要相位。五盘在 Astronomy Engine 与 Swiss Ephemeris/Moshier 上复核七曜及 Regiomontanus 宫头，最大差分别为 0.002288°、0.000026°。三份完整阿雷斯原图和项目案的图可供原载角度校验。诗歌案只用上升度数区间作原载校验。[验证明细](validation.json)

印度问盘按同一升学原问的时地，沿用 Lahiri 恒星黄道、平均交点、D1 和 D9 整宫制、月宿四足及历法五支。历史答手明确说明使用印度占法。原答中的木星星座，以及以女儿为起点的火星与月亮宫位，均与本案重排相合。原答没有公布完整算法参数，所以这里只比较其对同一个结果的判断。模型可查到 27 个时地格点。两套计算在该案中心点的九曜最大黄经差为 0.0008022°。印度卷保留同一个案号、题面、选项与 Q1，不增加新事件。

[与既有资料的去重结果](deduplication.json)比对了 field-v0.2.0 的整个公开提交和此前 26 份西洋卜问原案。五个新主题编号、原问当地与 UTC 时刻均无重复。同一发帖人设为同一问事人分组，跨卷的升学题共用事实编号。各分卷独立计准确率。

## 离线出卷、查盘和判分

可将整个目录放到公共仓库的 `field_editions/horary-field03/`。Python 3.10 或更新版本即可运行，不需网络。分卷内所有模型共享同一题面；换序只交换两个选项的排版，答案始终按内容“是”或“否”计分，字母答案按格式无效处理。

```powershell
$exam = (Resolve-Path field_editions/horary-field03/exam.py).Path
python -I -B $exam check
python -I -B $exam list retrospective
python -I -B $exam paper prospective HF18525A385
python -I -B $exam lookup prospective HF18525A385 分宫/Regiomontanus/宫头/5
python -I -B $exam lookup indian_native HF18525A385 grahas/Jupiter
python -I -B $exam order-check prospective HF18525A385
python -I -B $exam score prospective --submissions submissions.json --key $privateScorebook
```

答卷使用公开分卷的 `manifest_sha256`，每案交一条 `{"status":"completed","answers":{"Q1":"是"}}` 或相应的否定回答。将每案记录收在 `cases` 字典中，键为案号。此处的“是”只演示格式。判分报告分列未交、状态未知、格式无效和弃答。总准确率的分母为该分卷全部事实数，覆盖率只数有效选择。评委使用私有评分册，受试进程只接收本案的 `paper` 和 `lookup`，不接收研究者的来源与揭晓导航。

[原始材料及许可](RIGHTS.md) · [未进入分卷的竞赛与其他来源](SCREENING.md) · [三份分卷摘要及私有评分册承诺](editions.json)


有完整[公开计算器 field-v0.2.0](https://github.com/Han-1413141/divination-arena-bench/tree/f3015c27e4df31bb24b8f6e7d48d818ac8d07deb)的研究者，可按原问时地离线重排五张西洋盘的七曜、上升、天顶和十二个 Regiomontanus 宫头，并完整重排印度卷。本命令只读公开资料，不读取评分册。印度题包中的原载时区见 `basis.source_timezone`，当地时间另带 UTC 偏移。

```powershell
python -I -B field_editions/horary-field03/check_charts.py --repository .
```
