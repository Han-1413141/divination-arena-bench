# 印度 KP 编号盘的现代断事卷

六宗题均保留当事人原报的 1–249 编号。程序按报数段起点算出恒星黄道上升，再用原载问时时地和岁差排十二个 Placidus 宫头。真实问时的星位和通常东升点另算。每案题干、选项文字、事实题号和历史结局仍由原版绑定。原序与换序各有六份。六宗都已在原生卷登记，增加的是同案的程序盘条件。

每个盘直接给出七曜和两交点的落宫与星主、各宫头的座主、宿主、子主和子子主。逐宫按 KP 的 A、B、C、D 层次给出入宫与宿主关系。交点列出占宫、座主、宿主与对交点，判断时可按选定传统进一步解释。问时的月亮与真实上升点所辖主星，以及民用日与日出分界所对应的星期星，均可按字段查阅。排盘程序只提供可复算字段，实际断事仍由受试者选择事实选项。

## 原例和校准

| 原案 | 现场原报编号 | 由数字独立求得的恒星黄道上升 | 最大宫头差 |
|---|---:|---|---:|
| P07A9E2 | 12 | 白羊 16°13′20″ | 约 6.872″ |
| P079B2D | 65 | 巨蟹 1°20′00″ | 约 1.261″ |
| P08BD64 | 3 | 白羊 3°00′00″ | 约 3.276″ |
| P09ACB1 | 101 | 狮子 25°53′20″ | 约 2.989″ |
| P09DB7F | 24 | 金牛 1°13′20″ | 约 3.282″ |
| P09E9C2 | 9 | 白羊 11°26′40″ | 约 3.759″ |

计算过程中没有把原刊上升或其它宫头当作待求宫头的输入。六个上升与原刊逐角秒相同。P09E9C2 的印刷金星数值与 Swiss Ephemeris 差约 0.00003221°，与 Astronomy Engine 差约 0.002479°。两个数值对应的落宫、座主、宿主、子主与子子主一致。各案逐项误差见清单。原刊交点读数与均值交点复算吻合，此比较保留均值口径。另用 Swiss Ephemeris 2.10.03 对来自七个纬度的 168 个几何输入实算，合计 2,016 个宫头，最大差约 0.00000050°。发布的[独立数值夹具](independent_placidus.json)保留其中 21 组。正式运行使用随库的 Astronomy Engine 与项目的球面算法，无需安装 Swiss Ephemeris。

原报数由[《Horary Astrology》](https://storage.yandexcloud.net/j108/library/3sf9ydin/K.S._Krishnamurti_-_Horary_Astrology_Krishnamurti_Padhdhati_Advanced_Stellar_System.pdf#page=53)的区间计算规则和[外部编号表](https://jyotishportal.com/KPResource/KP1-249.aspx)校核。Placidus 的几何条件采用各点本身的昼夜半弧三等分。[Astrodienst 说明](https://www.astro.com/swisseph/swisseph3.htm?lang=e)

逐宫分类使用 Chandrakant Bhatt 所列入宫星与宫主、入宫星的星宿与宫主的星宿。子子主沿用同一 Vimshottari 比例作下一层划分。[Bhatt 的图例和分类](https://www.ebharatisampat.in/pdfs/ebharati-pdf-1620985353Naksatra-Chintamani-Chandrakant-Bhatt-R.pdf#page=25)

## 离线用法

从仓库根目录运行。

~~~powershell
python -X utf8 -B study_resources/kp_numbered/exam.py verify
python -X utf8 -B study_resources/kp_numbered/exam.py paper --case P08BD64 --order original
python -X utf8 -B study_resources/kp_numbered/exam.py lookup --case P08BD64 --path '["significators_by_house","4"]'
python -X utf8 -B study_resources/kp_numbered/exam.py score --case P08BD64 --order alternate --opening <裁判文件.json> --choice A
python -X utf8 -B -m method_support.kp_numbered chart <单案原始输入.json>
~~~

独立排盘输入需包含 horary_number、带 UTC 偏移的 datetime、地理纬度 latitude、东经为正的 longitude、明确的 KP ayanamsa 名称与整数角秒 ayanamsa_arcsec、node_type。可用 mean 或 true，并可提供原始时区 site_timezone。日期适用 1901–2099 年，纬度范围南北 65°。版本保留普通原盘，不把原始数盘改成整宫或 Lahiri。

评分按当卷所选文字对回原卷事实，选项位置可单独换序。答案开启文件必须与原生卷承诺一致，只由裁判持有。全部六案均为现代档案回顾证据，无同卷冠军原答，也无本条件的正式模型成绩。

[第七批 KP 原盘](../../../questions/07/astro/) · [第八批 KP 原盘](../../../questions/08/astro/) · [第九批 KP 原盘](../../../questions/09/astro/) · [代码及星历许可](../../../charts/method_support/indic_next_sources.md)
