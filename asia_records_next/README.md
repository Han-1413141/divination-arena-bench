# 亚洲地方术数的独立增补

本包有 11 个离线入口。越南金钱卜可从六投排出本卦和变卦；7 个入口只完成相应传统的一部分；对马龟卜、武藏御岳鹿骨太占与藏地六绳法中的原物记录适配见逐门说明。精确分级以 `integration.json` 为准。这里没有发布比赛题或冠军基线，也没有发送模型请求。

从本目录运行，Python 3.10 及以上，无额外安装。

```powershell
python asia_records.py list
python asia_records.py describe vn.lots
'{"target_lunar_year":2026,"birth_lunar_year":2002,"birth_lunar_month":1,"birth_lunar_day":1}' | python asia_records.py build kr.tojeong
'{"month":13,"day":2}' | python asia_records.py build id.batak
python verify.py
```

调用 `build(method, inputs)` 取得原始观察、版本、计算或转录结果，以及离线中文说明。调用 `describe(method)` 可查输入、输出、来源及缺口。出卷方应将逐案原文、图像及其授权另行封存。整个包只接受事前输入，没有掷签、随机生成命例、搜索网络或读取判分档案的功能。

## 适用范围

| 方法 | 已完成部分 | 可回查的证据 |
|---|---|---|
| 对马龟卜 `jp.kiboku` | 按每处町保存三个方向的实际施灼次序、次数和甲面裂纹。没有裂纹时不补造。 | [千叶大学公开研究，正文「対馬」](https://opac.ll.chiba-u.jp/da/curator/100266/BA31027730_290_p099_KOK.pdf#page=7)记ト往ホ、カミ、エミ各三次，交代了所据旧书。 |
| 武藏御岳太占 `jp.futomani` | 把鹿肩胛骨原图和当年的太占札按作物转为仪式预测刻度。昭和四十九年可核小麦六、荞麦九等。 | [文化厅刊物原图二和正文](https://www.bunka.go.jp/tokei_hakusho_shuppan/hakusho_nenjihokokusho/archive/pdf/93985501_08.pdf#page=59)；[神社另一篇具体说明](https://musashimitakejinja.jp/wp-content/uploads/2025/12/48.pdf#page=8)所说的肩侧与历史考察有异，保留原案侧别。 |
| 土亭秘诀 `kr.tojeong` | 内置六十甲子三数表，以 8、6、3 三个除数取余得到 144 条的书内索引。2026 年可直接给出生农历年、月、日；其余年份接受原案历书已经确定的岁数、月长及三项干支。 | [韩国国立民俗博物馆](https://folkency.nfm.go.kr/topic/detail/5167)、[当代数表及2026年逐日对照](https://sajusulsa.com/free/tojeong/table)、[韩国天文研究院年历](https://astro.kasi.re.kr/kor/life/post/calendarData?search_year=2026)。[仁川地方资料](https://www.isi.or.kr/data/b_data/%ED%95%AD%ED%86%A0%EC%82%AC%ED%95%98%ED%8E%B8.pdf#page=282)中丙子日辰数十七，与选表中的十六有别。本包没有把两本的数拼在一起。 |
| 韩国五行占 `kr.five` | 五枚书五行字的木片或钱，直接取显字组合；核到「五字皆显」及「仅金显」两种具体释例。 | [韩国学中央研究院「오행점」](https://encykorea.aks.ac.kr/Article/E0038604)。其出处署名为「오행점, 『한국민족문화대백과사전』」。 |
| 越南金钱卜 `vn.yi` | 按越南原记录的 sấp/ngửa 区分四类爻，逐爻给出动静、本变卦和上下卦。已遍历全部六十四个静卦。 | [潘继炳《越南风俗》第三部第二十一章](https://vi.wikisource.org/wiki/Vi%E1%BB%87t_Nam_phong_t%E1%BB%A5c/III.21)。这里沿用从初爻至上爻的输入顺序，未把别地硬币的正反面名称套给本版。 |
| 翘传书占 `vn.kieu` | 已开页的实际分行与媒体保存的具名行号分别处理；作者亲历的一次取到第1506行，原文未说页码。 | [原始风俗记载](https://vi.wikisource.org/wiki/Vi%E1%BB%87t_Nam_phong_t%E1%BB%A5c/III.21)及[作者回忆记录](https://tuoitre.vn/giaoduc/boi-kieu-net-dep-van-hoa-cua-tet-viet-xua-108890760.htm)。 |
| 会安南宗寺关圣签 `vn.lots` | 校验签棒和签纸；除号码范围外，只返回核到的该寺第一签的天干、等第和典故。 | [会安文化遗产管理保护中心刊物](https://hoianheritage.net/uploads/download/files/ban-tin-2-2018.pdf#page=42)载当地这套百签的整理者自述。 |
| 藏地六绳绳卜 `ti.knot` | 六根实物绳的十二端、每投四结及双手各两端可逐端核验；不同投可记扭向和落向。 | [南喀诺布对 shar bu rkya drug 的描述](https://pahar.in/pahar/Books%20and%20Articles/Tibet%20and%20China/1995%20Drung%2C%20Deu%20and%20Bon--Narrations%2C%20symbolic%20languages%20and%20the%20Bon%20tradition%20in%20ancient%20Tibet%20by%20Norbu%20s.pdf#page=213)。未取得某场仪式的十二端记录及结型图谱，程序不判结名。 |
| 巴塔克历占 `id.batak` | 本版原图13个月行、30个日列。已人工对图确认8格，输出时严格区分未知和确为空白。 | [Gislén 与 Eade 论文图9，转引自 Maass 1924 图1](https://files.sciengine.com/pdfs/1440-2807/549053B3B7374930992BA5B7DBB6E27D.pdf#page=4)。图中底行确为 XIII，第2格标叉，已核原图。另有[汉堡大学的竹制实物目录](https://www.csmc.uni-hamburg.de/publications/mc/files/articles/mc14-2-written-artefacts.pdf#page=29)说明常见十二月图式。 |
| 傈僳族竹签卦 `lisu.lots` | 按「酒申」三份的当地名称和顺序，自27签到三轮计数，保留每轮余签和可再分数量。 | [竹藤文化研究](https://journals.caf.ac.cn/data/article/sjzttx/preview/pdf/sjzttx_287.pdf#page=3)、[云南省民族宗教事务委员会](https://mzzj.yn.gov.cn/html/2015/minjianxinyang_0626/9650.html)。缺真实一场三轮分堆数及客观揭晓，未列传统断辞。 |
| 水书历表 `sui.shuishu` | 逐月给出十二个常月在水历中的月名、季节、表载月建和节名；闰月另需当地依据。 | [《中国贵州省水书文献》2022年申报档案所附表](https://www.saac.gov.cn/mowcn/cn/c100513/202312/bd7f23c06c8040babd1f4e379613dd6e/files/c583dc2b63444218851bab6f8d00d1cb.pdf#page=31)及[2014年三都廷牌的调查记录](https://www.yuncunzhai.com/book/221359.jhtml)。同一县内过端分批，程序不自动推某村的节日。 |

## 验证与出题边界

`fixtures.json` 的每条记录注明类别。原图格纹、仪式发表的预测、实际抽到的诗句及当地过节记录可以核验预处理程序。公开例解、数表交叉项及自造的边界输入单独标明。特别是傈僳竹签的三轮分堆、藏绳的四对连接和组合出的六投铜钱只有代码检验用途。

鹿骨材料另有某地“八成以上”的转述，未附逐年分母和逐作物实收，更无比赛冠军身份，不作为人类对照。翘传报道也没有可核的预测结果。11个入口合计本次新增正式断事题、冠军样本、模型尝试均为0。若将来有获准的原赛题，须同时匹配地区、版本、当时原物和可判定结局，由出卷方选择与原案一致的入口。

公开白名单、每个方法的输入输出、对应现有目录的稳定 ID、分级与离线验证命令保存在 `integration.json`。程序先在本目录验证，未改动发行分支。
