# 原始材料与可用范围

[是非题](source_index.json)及[时间题](timing/source_index.json)逐项给出原刊名称、期页或段落、署名组、阅读时间和网址。这里列出几类可复核的例子。

|材料|定位与核对|
|---|---|
|期刊文章|[MA eZine 2025 年 8 月](https://www.scribd.com/document/1020689124/MA-eZine-Aug-2025)、[KP Ezine 2025 年 12 月](https://www.scribd.com/document/1030298252/KP-EZine-226-December-2025)、[Astrovision 2008 年 6 月](https://www.scribd.com/document/776176505/1) 第 20 至 22 页。Scribd 仅为托管页。|
|跨版同案|[KP Ezine 2016 年 1 月](https://www.scribd.com/doc/296158340/KP-EZine-108-January-2016)第 18 至 20 页，2014 年 2 月 28 日当地 13 时 30 分，Chandigarh，第 9 号。旧案号 P09E9C2。|
|作者自述及论坛|[Suhas Gokhale 的工作问事](https://suhasgokhale.com/?p=334)、[汇票递送讨论](https://www.indiadivine.org/content/topic/1483297-missing-bank-draft-kp-horary-case-study/)、[一篇婚期回访](https://suhasastrology.wordpress.com/2014/08/23/case-study/)。|
|同批会考|[Horary Good Lesson](https://pdfcoffee.com/horary-good-lesson-pdf-free.html)列五位考生，按同源、同场分组。|

公开部分只含自编的匿名中文题面、制盘所需事实数值、自行计算的派生数据、作者公开署名和出处。未取得原刊全文、投稿、图片及论坛文字转载许可，不随包分发。原页可访问程度会变化。对外展示请沿用各案出处和下列依赖的许可。原断、反馈、裁判答案和私有收件留在本地。

## 制盘和误差

1. [249 段规则](../../charts/method_support/indic_next_sources.md)及[计算程序](../../charts/method_support/kp_numbered.py)采用区间起点、Placidus 宫制和平均交点。有原载岁差时取最接近的角秒。F43P060 用原第五宫作首宫，F46P001 用第十一宫，F46P005 用第七宫。25 宗有原载首宫可查，其中 F43P016 直接录表，只做报数与表值的一致性检查。余 24 宗对比复排首宫，最大绝对差 40 角秒，见 F43P009 的角分级数据。核对只及所列字段。
2. 有 16 宗缺经度，其中 15 宗同时缺纬度。F43P036 保留可读的北纬 17 度 27 分。[十个城市代表点](city_points.json)取自 [GeoNames](https://www.geonames.org/about.html)，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 署名，转录为 WGS84 十进制度并注明异名。代表点和实际制盘地点有距离。
3. 23 宗缺岁差。按 [AstroNode 所列 KP 参考数](https://www.astronode.dev/data/ayanamsa-1900-2100)，取 2000、2025、2026 年 1 月 1 日 UTC 的 85536.80、86794.17、86844.43 角秒，分段线性插值。该值只用于统一估算条件。两种 KP 岁差定义见 [Swiss Ephemeris 文档 第 2.8.6 节](https://www.astro.com/swisseph-download/doc/swisseph.pdf#page=38)。[扰动试验](sensitivity.py)采用加 73 角秒的固定偏移，不调用 Swiss Ephemeris 库。
4. [天文引擎](../../charts/method_support/world_vendor/astronomy_engine.py)随附[上游许可](../../charts/method_support/world_vendor/ASTRONOMY_ENGINE_LICENSE.txt)。[分期规则及参考](../36/RIGHTS.md)沿用第 36 批，年长约定为 365.25 日，按制盘时月亮所在宿的剩余比例起算，未用出生资料。
