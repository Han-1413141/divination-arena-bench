# KP 百题的题源、版本和许可

每案的原始事实、参数及网址分别列在[二选题索引](source_index.json)和[时间题索引](timing/source_index.json)。[选样表](selection.json)的 `carried_over` 项记录原卷路径、原案号与文件摘要。路径沿用发布时的目录结构，在仓库根目录运行 `python -X utf8 -B bench.py where field_round36/cases.json` 可查到现位置。来源索引供核查使用，原文权利归原作者。

跨版本去重时，用原案号 `case_id` 匹配[全库登记表](../../docs/modern100/registry/events.jsonl)的 `case_ids`，再按登记表中的 `event_id` 合并。第 36 批沿用的 21 宗问事含 7 宗二选和 14 宗时间题，卷内编号与全库事件号不同。例如 `F36K001` 在全库对应 `kp-2014-10-30T18:49:22-129`，可用 `python -X utf8 -B bench.py find F36K001` 核对。按此方法，本卷 100 宗均能对应到不同的全库事件。

| 材料 | 取用范围 |
|---|---|
| [KP Ezine 2018 年 12 月刊](https://www.scribd.com/document/426685308/KP-EZine-December-2018) | 第 8 至 9 页及第 10 至 12 页，对应 F50P001、F50P003。 |
| [KP Ezine 2020 年 6 月刊](https://fr.scribd.com/document/468438037/KP-EZine-161-June-2020) | 第 74 至 76 页，对应 F50P002。 |
| [2013 年 8 月刊](https://www.scribd.com/doc/177482333/KP-EZine)和[2017 年 3 月刊](https://www.scribd.com/document/369575732/KP-EZine-122-March-2017)等 | 早期 17 宗完整表格按正文与目录复核定位。P10B4D6 的作者姓名有 OCR 缺字，按可见目录保留。P11A196 的目录与正文署名不同，分组采用正文。页码采用刊内页，早期记录位置留在 `details.original_locator`。 |
| [第 23 批](../23/)、[第 36 批](../36/RIGHTS.md)、[第 42 批](../42/RIGHTS.md) | 论坛原帖、个人网站、期刊与公开讲义。回访可核的是作者记述或论坛答复。托管平台只提供检索位置。 |

仅分发匿名改写问题、来源定位、事实数值、自编程序和派生索引。原刊、截图、帖子、私人身份信息、投稿者联系方式、裁判卷及模型收件均不随包分发。题源网站未授予本项目全文转载权。公开版保留研究者复核所需的文章出处，不代表主办方背书。

## 参数与程序

- [报数盘规则](../../charts/method_support/indic_next_sources.md)采用 249 段起点，Placidus 宫制和平均交点。对表列岁差按角秒取整。部分盘按原作者约定转宫。正式请求给出转宫起点、星座和宫位索引。报数盘与转盘共用当时的行星位置，以不同黄道时按各自岁差处理。
- 继承第 42 批的[城市坐标表](../42/city_points.json)时按 [GeoNames](https://www.geonames.org/about.html) 的 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 署名，取 WGS84 城市代表点并转成十进制度。另有第 23 批 P23C51A 使用其既定金奈代表点。缺载坐标和岁差逐案列在 `estimated`。第 42 批的岁差估计采用 [KP 参考表](https://www.astronode.dev/data/ayanamsa-1900-2100)的分段线性插值。第 23 批沿用该批记录的 Krishnamurti original 值。
- 同时地复排所用的[西洋尊贵、映点和转宫表](../../benchmarks/study_resources/horary_comparison/README.md)及[宫位核算](../../benchmarks/study_resources/horary_field_support/README.md)各自注明文献和异文取舍。分期按 365.25 日年，月宿查表见[分期规则](../36/RIGHTS.md)。
- [Astronomy Engine 源码](../../charts/method_support/world_vendor/astronomy_engine.py)及其[许可](../../charts/method_support/world_vendor/ASTRONOMY_ENGINE_LICENSE.txt)随包提供。独立星历检查使用本地安装的 Swiss Ephemeris 2.10.03，Moshier 计算，地心视位置、UT 时刻，宫制分别取 P、R。仅发布差异统计，不附该库、星历文件或其生成的星位表。
