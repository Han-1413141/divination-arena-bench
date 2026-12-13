# 西洋寻物原案的印度问盘

本模块为 `field-v0.1.0` 的 7 个西洋卜问事件中的 4 个排出了印度问盘，覆盖 **4/7 案**。四案保留同一个事件编号、问事人分组、完整中文题面和 `Q1` 事实项。每案可在两种术数下分别测准确率，独立事件和事实项都只计一次。其余 3 案缺少公开起问地点，其中 1 案也缺钟点，未作迁移。

| 原案 | 原问采用的当地时间和地点 | 资料层 | 时地变化下的盘差异 |
|---|---|---|---|
| [听力设备 HX7764E3C111](https://www.astro-ciel.com/t2085-objet-perdu#31811) | 2012-05-29 18:24，马斯库什，UTC−4，城市代表点。原帖初版盘曾订正 | 事前问事 | D1 天秤，D9 白羊，27 个格点的离散配置相同 |
| [三张唱片 HXC1073F6CAD](https://www.astro-ciel.com/t6017-trois-cd#102517) | 2013-12-25 19:19，桑斯，UTC+1。原图印有 48°12′N、3°17′E 及世界时 18:19 | 事前问事 | D1 巨蟹，D9 处女，27 个格点的离散配置相同 |
| [乡间住宅的钥匙 HX4D45C9672D](https://astropro.ru/?id=4350&p=frum) | 2010-09-14 20:48，彼尔姆，原帖注明 UTC+6，城市代表点 | 题主已知结果、读者在揭晓前作答 | D1 双鱼。D9 上升在天秤与天蝎之间变化，题包按格点给出两套落宫 |
| [现金信封 HX9D4BE60302](https://www.revistastellium.com/?p=1218) | 2022-01-01 20:20，美国康涅狄格州格林尼治，UTC−5，城市代表点 | 期刊事后回顾 | D1 狮子，D9 白羊，27 个格点的离散配置相同 |

原卷的另三案请见[未迁移清单](manifest.json)。法语钥匙案 `HX1C68A1B9A6` 只标发帖日期，钱包案 `HXCE7EDC8234` 的地点仅私信提供，银行卡案 `HX3CE5A44643` 公布钟点与原轮盘而未公开地点和时区。听力设备案与未迁移的法语钥匙案共用问事人组 `Q-A`。

## 排盘与验证

取时依照[已发表的方法说明](https://github.com/Han-1413141/divination-arena-bench/blob/3d50a33cf068cafd9d5b9fa2323ec790fd342799/method_support/indic_charts_sources.md)和[既有同案实现](https://github.com/Han-1413141/divination-arena-bench/tree/3d50a33cf068cafd9d5b9fa2323ec790fd342799/horary_prashna_v17)，使用资料记录的原问时刻和地点。没有为后来读题的占者另造受理时间，也没有补写朝向、姿势或现场征兆。

题包按 Lahiri 恒星黄道、平均交点、D1 和 D9 整宫制列出九曜、上升、宫主、月宿四足和历法五支。三个只有地名的事件按 v1.7 的约定，以代表点为中心，纬度取 ±0.18°，经度取 ±0.32°。采用原图经纬度的桑斯案取 ±0.5 角分。四个问事钟点都只记到分，各取 ±30 秒。每个维度均取负偏移、中心和正偏移，共 27 个格点。这里给出的是在选定范围内的盘面变化，不估计问事人的实际位置概率。

[独立验证](validation.json)使用 Astronomy Engine 2.1.19 和 Swiss Ephemeris/Moshier 对照。4 张中心盘共 36 个九曜黄经，最大差 0.002519°，上升黄经最大差 0.0000845°。108 个格点的 5,832 项九曜分类、432 项上升分类、540 项历法五支核对一致。中心及格点均未调用模型。

## 离线出卷与查盘

可将整个目录放在公开仓库的 `field_editions/horary-prashna/`。离线出题、查盘、验证只需 Python 3.10 或更高版本，从其他工作目录也可用脚本的实际路径运行。以下命令从公开仓库根目录执行。

```powershell
$exam = (Resolve-Path field_editions/horary-prashna/exam.py).Path
python -I -B $exam check
python -I -B $exam list
python -I -B $exam paper HX4D45C9672D
python -I -B $exam lookup HX4D45C9672D 九曜/Moon
python -I -B $exam lookup HX4D45C9672D 时地敏感性/d9_lagna_signs
python -I -B $exam lookup HX4D45C9672D 时地敏感性/configurations/0/configuration/graha_placements
```

`lookup <案号> index` 列出该案可查分区。受试者只接收 `paper` 和同案的 `lookup` 结果。来源、网址、原盘旁证、摘要和排除理由供研究者复核，不加入模型输入。

在含[公开西洋原卷](https://github.com/Han-1413141/divination-arena-bench/tree/3d50a33cf068cafd9d5b9fa2323ec790fd342799/field_editions/horary)及同版基础排盘程序的完整仓库，加做原卷比对与重排。两条命令均离线，默认只读。

```powershell
python -I -B $exam check --source-root .
python -I -B field_editions/horary-prashna/rebuild.py --repository .
```

评分沿用对应西洋原卷的 `manifest_sha256 + case_id + Q1`，逐案映射见[清单](manifest.json)。印度方法身份单列为 `jyotish_prashna`，目录分类为 `in.prasna`。正式报告分别统计事前 2 案、揭晓前练习 1 案和回顾 1 案；西洋读者原答不计为印度方法的人类成绩。本次未读取答案、未发模型，也没有印度冠军准确率。题面、数据与公开权利说明沿用[上游条款](https://github.com/Han-1413141/divination-arena-bench/blob/3d50a33cf068cafd9d5b9fa2323ec790fd342799/field_editions/horary/RIGHTS.md)，本包未分发论坛原帖、图片或揭晓原文。
