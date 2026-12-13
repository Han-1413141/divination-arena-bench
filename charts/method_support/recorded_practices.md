# 亚洲非出生占、历注与民俗实物记录

`recorded_practices.py` 提供 19 个离线入口。其中 11 个执行传统规则，2 个查指定签本，1 个计算现场几何关系，5 个保留并整理事前观察。本页没有新增比赛赛题、冠军答卷或模型成绩。表中的数量用于说明程序覆盖范围，不计入准确率分母。

## 给受试提供什么

`build(method, inputs)` 返回已选版别、事前输入、程序展开的 `chart` 和简短术语说明。题目可以直接附这些内容。程序不接受事后结局、冠军作答或选项答案字段。`describe(method)` 给出字段、版别、方法说明和原始链接。`lookup(method, edition, key)` 供离线查资料。存在未知项就保留为空。受试无需访问这些链接。

输入里可另存 `record={"capture_stage":"before_reveal","witness_id":"…","object_sha256":"…","edition_note":"…","folio":"…"}`。除 capture_stage 外均为可选项，编码器不把这些出处编号和定位文字带入题面。图像类盘所需的 `image_sha256` 标识事前裁切的图。如果原案需要看图，出卷方应将获准使用的图与结构化坐标一起提供。摘要不含像素，不能代替图片。预先录入的签文、梦者叙述、笔迹和图像须由出卷方与原始记录核对，过滤事后添写的字句；字段检查不会判断一句原话是否创作于揭晓之前。

### 逐门能力

| 方法标识 | 取用的事前资料 | 提供给受试的内容及版本限制 |
|---|---|---|
| `jiaobei` | 每投两枚朝上的平面或凸面 | 逐投的圣筊、阴筊、笑筊。无需用含糊的“阴面”“阳面”作输入。 |
| `temple_lots` | 寺院签本、所抽号码，可附签纸号码及经许可的原签行文 | **北港朝天宫版**列齐 60 个签号与干支，逐一保留官网目录字形；**艋舺龙山寺观音版**保留百签编号范围、第一签实物典故和该寺单支签的连续确认筊。尚未为两寺复制全套签诗。 |
| `omikuji_sensoji` | 浅草寺签棒号，可附纸签号码及等级 | 解析日本汉字签号，核对对应抽屉及签纸。仅第九号内置有据可查的等级，其他号只录实物。 |
| `character_divination` | 汉字原形、排印或手写；可附逐画轨迹、部首原注、图像摘要 | 保存异体字选择符及码位，按真实输入计画。仅有排印字时不猜原笔迹。教育部词条用于说明测字所据对象。 |
| `oneiromancy` | 事前梦述的原文分段 | 依先后次序返回本人叙述。可把实际所据梦书版本存于原件登记。馆藏梦书是文献证据，未将其条目当作事后结局。 |
| `palm_record` | 手别、图像摘要、人工标注的掌线与坐标 | 保留每条线的原类别和逐点轨迹。项目未用掌纹做身份识别。 |
| `face_record` | 视角、图像摘要、原有部位坐标，可指定五官名目版本 | 按 `shenxiang_tushu_jicheng_632` 可给耳、眉、眼、鼻、口附相书所用五官名称。只给实际标注部位加名，未开发外貌预测或由照片辨认个人属性。 |
| `pyro_osteomancy` | 龟甲或肩胛骨等材料、正反面、裁图与每道兆纹坐标 | 保留标注和裂纹轨迹，不从验辞恢复出卜时没有的资料。 |
| `mountain24` | 原测北向基准、坐或向方位角 | 给出坐向的地盘正针山名、卦宫、中心度数和偏角。落在山界时提示复核；未经转换的格网角不能代表罗盘读数。 |
| `landform_survey` | 阴宅或阳宅、北向基准、地物相对立极点的东、北、垂直实测距离 | 平距、方位角、仰俯角及原地物类型。未观测的龙、穴、砂、水不补录。 |
| `jianchu_day` | 有时区的时间，或原案已载的节月月支与日支 | 十二建除当日值和整月各地支的对照。录入公历时间可直接排盘。 |
| `huanghei_day` | 同上 | 青龙等十二值神、黄黑道归类及整月对照。黄黑道是历注原有分类。 |
| `mo_mipham` | 两次按先后次序的骰点或面音 | 只用麦彭／Goldberg／Snow Lion 版的点音对应，展开方位、要素与 36 项表的行列及序号。 |
| `kerala_ashtamangala` | 左、前、右三堆 108 枚贝的原数，或当场记下的三个余数 | 八吉数、三堆所指时段与星主。仅覆盖完整 Deva Praśna 仪式中的分贝环节。 |
| `japan_rokuyo` | 日本旧历已定月、日；可附闰月标识与当月日数 | 现代六曜及月初六曜。2033 年两种历稿对月序有异，给定不同原历可分别排出仏滅和大安。 |
| `korean_yutjeom` | 连投三次的四桿各面或投名 | 上、中、下三投、传统取数、三位编号和 64 种中文意象。三项另有原文短语可对读。 |
| `mongol_shagai` | 四枚距骨各自的朝上面 | 四畜名称、出现次数及四面各异的组合名。其他组合的解释需另按具体地区补典，不跨地区套用。 |
| `java_weton` | 已定的当地历日，或七日名称与五日名称 | Weton 组合、两项 Neptu 及相加数值。公历日期入口从该历起点 1633-07-08 开始。 |
| `bali_pawukon` | 已定的当地历日 | 210 日序、Wuku、七日和五日序，同时识别已核的三个节名。暂未展开其余周期。 |

## 可复核的版本差异与原例

- [北港朝天宫的六十签目录](https://www.matsu.org.tw/?act=jieqianyuandi&cmd=list)每个天干连续排六号。第 6、18、30、42、54 号的末字在该网页写作「戍」，干支规范字写作「戌」。程序用两个字段保留这项差异。同样的第一号在[艋舺龙山寺的原签纸](https://old.lungshan.org.tw/lungshan/eBooks/023.pdf#page=9)标有「宋太祖黃袍加身」；[该寺仪轨](https://old.lungshan.org.tw/Tour_Guide/how_to_prays)中的三次圣筊只确认本次所抽签号。后面再抽一支签时，不能累计上一支的筊数。
- [日本国际交流基金的浅草签纸图](https://www.kyozai.jpf.go.jp/kyozai/material/KCG00001/4omikuji.pdf)可核「第九 大吉」。[日本水路协会《水路》191号](https://www.jha.or.jp/jp/shop/products/suiro/pdf/suiro191.pdf)记有六曜在 2033 年出现的历书差异；旧历八月初三和九月初三应分别计算。
- [香港天文台 2025 年历二月表](https://www.hko.gov.hk/tc/gts/astron2025/files/HKO_almanac_2025.pdf#page=7)记载立春在 2 月 3 日 22 时 10 分，该日为癸卯。建除与黄黑道按北京时间子夜换日。传入 `term_boundary="local_date"` 在交节当天换月，传入 `"instant"` 在交节时刻换月。本模块默认前者。2 月 3 日正午的两种口径分别得寅、丑月。逐日建除与黄黑道规则另见 `describe` 所列《协纪辨方书》卷四、卷七。
- [韩国学中央研究院的柶占条](https://encykorea.aks.ac.kr/Article/E0042795)给出投名、序号和象义。中文意象整理自该条；出处按原机构要求标为「윷점, 『한국민족문화대백과사전』」。[使用说明](https://encykorea.aks.ac.kr/Guide/ContentUse)区分条目正文和媒体授权。本包不含该站媒体或现代韩文译文。
- [喀拉拉仪式的现场记录](https://veda.harekrsna.cz/library/Astamangala_deva_prasna.pdf)有八吉数 831。此为真实仪式中记录的数。测试中另造的三堆数用于校验取余公式，两者分开记录。[文殊骰卜所据出版版](https://www.shambhala.com/products/mo-tibetan-divination-system)的 RA、DHI 位于第二行第六列。不分配到使用不同点音表的骰子。
- [法国国家图书馆的敦煌写本 P.3908](https://iiif.biblissima.fr/collections/manifest/b632efbbf966df025dadbf6e0487c55083e4e296)、[剑桥所藏甲骨](https://www.cam.ac.uk/research/news/world-first-as-3000-year-old-chinese-oracle-bones-go-3d)及 [Wellcome Collection 印度掌纹图 582034i](https://wellcomecollection.org/works/nj4c7esb)可核三类方法的对象。[《古今图书集成》艺术典卷六三二](https://zh.wikisource.org/wiki/欽定古今圖書集成/博物彙編/藝術典/第632卷)载中国相术的五官名称；比较资料中的十九世纪法国相术图不会替代这个版本。上述资料不含与本实验同卷的人类成绩。

本目录保留原创实现、公开规则、可核事实、简短术语和来源索引。其余第三方网页、图像、现代译注没有随包转授。专项赛题必须另存真实的参赛题面、实际结果、冠军在该分母上的原始成绩和题面使用依据。程序能排一张盘，不会自动增加一个比赛案例。

## 从仓库根目录运行

仅需 Python 标准库。以下输入用于演示查资料，无需网络，也不调用受试 API。

```powershell
python -c "from method_support.recorded_practices import build; print(build('jianchu_day', {'timestamp':'2025-02-03T12:00:00+08:00'})['chart'])"
python -c "from method_support.recorded_practices import lookup; print(lookup('temple_lots', 'beigang_mazu_60', 6))"
python -c "from method_support.recorded_practices import lookup; print(lookup('korean_yutjeom', 'aks_yutjeom', '141'))"
python -m unittest discover -s tests -p test_recorded_practices.py -v
```

择日模块自带 1900 至 2100 年的十二节计算值，其中首尾年只为邻近交界提供数据，正式输入时间为 1901–2099 年。维护者要重建或核对某年，可在独立环境安装 `lunar-python==1.4.8`，调用下列代码。测试另用香港天文台年历核对立春所在分钟与日干支。历算值的秒位来自该版本，不将官方核对范围写成逐秒实测。

```python
from lunar_python import Solar
from datetime import datetime

year = 2025
solar_terms = Solar.fromYmd(year, 7, 1).getLunar().getJieQiTable()
months = "小寒 立春 惊蛰 清明 立夏 芒种 小暑 立秋 白露 寒露 立冬 大雪".split()
print(" ".join(datetime.fromisoformat(solar_terms[name].toYmdHms()).strftime("%d%H%M%S") for name in months))
```
