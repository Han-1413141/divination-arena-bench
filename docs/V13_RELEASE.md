# v1.3.0 新收的大六壬原课与西洋卜问赛事

本次增加两份附卷，共 11 个事件、11 个计分项。全部有公开揭晓以前的人答和此后主办者或题主公布的结果。原赛事卷的 139 案及固定首测百题保持不变。新增附卷未试跑模型。

| 分卷 | 方法 ID | 计分项 | 历史人答 |
|---|---|---:|---|
| [元亨利贞九次大六壬射覆](../questions/contests/supplements/daliuren-recorded/manifest.json) | `daliuren_recorded` | 9 | 每帖按最早明确选择的一份回答计，共 3/9。六个账号中有人回答过多个问题 |
| [AstroPro 西洋卜问两题](../questions/contests/supplements/western-horary/manifest.json) | `western_horary` | 2 | 同届第二名、第三名均回答两题，各为 1/2。赛方未授第一名 |

## 从匿名题号读原盘

下面的命令可在仓库根目录离线运行。完整盘随题给出，查盘工具只读取当前案例。

~~~sh
python -B bench.py --root supplements/daliuren-recorded list
python -B assist.py paper --case HR2105EFE9968 --method daliuren_recorded
python -B bench.py --root supplements/daliuren-recorded lookup --case HR2105EFE9968 --section transmission --value 初
python -B assist.py paper --case AH8A50D28C --method western_horary
python -B bench.py --root supplements/western-horary lookup --case AH8A50D28C --section house_cusps --value 7
python -B bench.py --root supplements/western-horary lookup --case AH8A50D28C --section aspect_pairs --value Sun,Moon
python -B verify_native_annexes.py
~~~

大六壬的十二宫、四课、三传、月将、旬空、四柱及起课时刻取自赛前帖。八案的常用规则复算与原课一致，另一案的初传与复算有差异，题包保留原课。九帖均有需登录查看的附件，本卷提供公开文字，不含附件。公开答者可自由选用方法或猜测。另有 [51 个大六壬同案迁移盘](CHART_TRANSFERS.md)，盘由其他赛事的时刻推得，不能把迁移盘计为原赛大六壬题或沿用本组人答。

西洋卜问盘按主办方所刊莫斯科当地问事时刻和当时法定时区 UTC+4 换算，坐标取市中心近似值。原赛未指明街址与宫制，题包分别提供 Regiomontanus 和 Placidus 两套宫头、行星位置与速度、四轴、相位和福点。猫病题的结局与应期必须一并命中才计一项。到账题按完整公历日期判定。两位选手在比赛中的名次包含原赛事的解释环节，本表仅重评对应事实。

## 固定输入和评分

[输入清单](../benchmarks/forms/v13_assisted_inputs.json)记录 11 案的公开原始题包与附带释义的输入摘要。[案源组](../benchmarks/forms/v13_source_blocks.json)另将九次射覆按题主分为 7、1、1 案，将卜问两案归入同届赛事。比较时同时给出事件数和案源组，避免把同一题主反复出题视为独立来源。

大六壬的正式题面保留每案固定的选项顺序。评分器按选项内容判分。若模型只填字母，先转换成该份题面对应的选项内容。开发时将每案选项循环换位并逐个尝试所有位置，共检查 280 种位置与内容对应关系。换序检查单独进行，未生成或合并任何受试答卷。

持有隔离评分册的评测者可分别运行下列命令。答卷以对应清单摘要和盲号绑定，逐问写入答案或缺答状态。真实评分册、逐题答案和参赛者答卷由维护者另行保管。[公开评分册承诺](../benchmarks/forms/extended_scorebook_commitments.json)仅供核验。

~~~sh
python -B bench.py --root supplements/daliuren-recorded score --answers answers.json --key holder_key.json
python -B bench.py --root supplements/western-horary score --answers answers.json --key holder_key.json
~~~

[数据卡](DATA_CARD.md) · [题源、权利和反馈的证据范围](V13_EVENT_SOURCES.md) · [人类事实命中及分母](../results/international_human_reference.json) · [整体覆盖](../results/coverage.json)
