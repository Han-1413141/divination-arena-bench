# 中国事件盘的离线查阅

本工具按术数和事件编号返回公开题包已排出的资料，覆盖纳甲六爻、原题奇门和九种同案预排盘。盘内字段的中文说明用于读盘，参与者自行选择用神、解释象意并回答原题。

## 调用

```powershell
python method_support/event_family.py --method liuyao --case X018532E77F --topic shi_ying --value 世
python method_support/event_family.py --method daliuren --case NX13826606EAA3 --topic transmission --value 初
python method_support/event_family.py --method meihua_single --case EX1060EFE87AF5 --topic roles
python method_support/event_family.py --method qimen --case LC10 --topic palace --value 坎
```

程序入口为 `guide(method, case_id, topic="index", value=None)`。常规卷先核对清单摘要，配对盘复用 `paired.Paired` 核验案例文件。主程序已经取得经过核验的题包时，用 `explain_unit(unit, method, case_id, topic, value)` 即可。后者核对方法名和案例编号，只访问传入的盘。

返回字段为 `method`、`case_id`、`topic`、`meaning`、`facts` 与 `field_meanings`。`index` 列出该盘可查的项目、索引规则、字段名和示例。`all` 附本案盘面、盘外独有的已排历表和起卦素材、实际出现字段的原义以及查询目录。按项调用时，`value` 是一至六爻、宫号或宫名、地支、六亲名称或表中已有的键。爻序和宫号从一开始。中宫留空等原盘空值照录。

| 方法标识 | 可按项查阅的资料 | 规则依据 |
|---|---|---|
| `liuyao` | 各爻纳甲干支、宫五行、世应、六亲、六神、动变、伏神和月日关系 | 冻结六爻盘按八宫归属与六亲、六神规则排出。解释只使用原盘实际字段。[原版数据卡](../../docs/DATA_CARD.md) |
| `yizhan` | 卦序、阴阳、动爻、卦爻辞、中位与对应爻 | 经文沿用各盘指定的中文维基文库固定修订。[采用底本及署名](../../benchmarks/paired/RIGHTS_YI.md) |
| `xiaochengtu` | 本、之上下卦和上下互卦所布八宫，以及正推路径 | 采用霍斐然八宫法，中宫留空。[规则实例说明](../../benchmarks/paired/RIGHTS_YI.md) |
| `meihua_single`、`meihua_time` | 体、用、互、变、五行生克与盘内已有的月令或时间 | 成卦盘以唯一动爻定体用，时间盘保留按时起卦的独立结果。[《梅花易数》卷一](https://zh.wikisource.org/zh-hans/梅花易數/卷一) |
| `yilin` | 本卦篇、之卦栏、原栏题、林辞、叶码和外字 | 据文渊阁四库全书本的固定校录。各案记录具体底本行。[底本及署名](../../benchmarks/paired/RIGHTS_YILIN.md) |
| `qimen`、`qimen_time` | 按宫号或宫名查门星神干、旬空、驿马与寄宫，读局式、旬首、值符、值使 | 原题使用公开题包录盘。按时重排的盘沿用其定局法及节气时间基准。[时间分卷](../../benchmarks/paired/RIGHTS_TIME.md) |
| `daliuren` | 十二支天地盘、四课、三传、课式、天将、六亲及旬空 | 盘面沿用本局贵人起法和所用昼夜、月将。具名原课在研究端校核。[《六壬大全》卷五](https://zh.wikisource.org/wiki/六壬大全_(四庫全書本)/卷05) |
| `xiaoliuren` | 六宫顺序及由月、日、时所得各宫 | 大安起正月，依本盘采用的报时法顺数。[《大杂字不求人》原页](https://upload.wikimedia.org/wikipedia/commons/6/6e/NTUL-9900007270_%E5%A4%A7%E9%9B%9C%E5%AD%97%E4%B8%8D%E6%B1%82%E4%BA%BA.pdf#page=21) |
| `taiyi` | 局式、太乙与天目等位置、主客算、大将参将、所对底本逐局核验 | 采用各盘所列计式。底本有差异且封锁正式使用的盘只显示底本核对信息。[《太乙秘书》逐局录文](https://www.mingyisidao.cn/classics/taiyi/太乙秘书/) |

经典录文许可与案例、研究软件的权利范围分别沿用[发行许可说明](../../LICENSE.md)。运行查询无需下载书影或访问来源网站。回归测试使用诸如 `X018532E77F` 的六爻原盘及 `NX13826606EAA3` 的六壬、奇门和梅花时间盘等真实已收案例。
