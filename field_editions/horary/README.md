# 三种语言的西洋卜问寻物资料

本批新增 7 个寻物事件，每案只计 1 项断事结果。4 案在论坛发问后由失主回报找到物品，2 案是题主已知结果、向读者暂时保密的练习，另 1 案是西语期刊发表的事后个案。三类分别成卷。六个论坛帖均有揭晓前的读者发言，七案均无主办方公布的冠军成绩。未向模型发题，未改动 v1.8。

| 分卷 | 案例及原始来源 | 原盘和时间关系 |
|---|---|---|
| 事前问事 | [听力设备](https://www.astro-ciel.com/t2085-objet-perdu)、[三张唱片](https://www.astro-ciel.com/t6017-trois-cd) | 失主贴原盘后回来报告发现经过。听力设备的初版盘被答手指出有误，现存首帖图和订正后的星位相符。唱片原图印有当地时间、世界时及经纬度。 |
| 事前问事 | [一串钥匙](https://www.astro-ciel.com/t3831-ou-sont-mes-cles)、[钱包](https://www.astro-ciel.com/t14952-qh-ou-est-mon-porte-feuille) | 两帖使用的是失物问事图。找到钥匙后新作的盘、钱包的推测遗失时刻图均排除。钱包失主只在私信中提供地点，按原图读取，未追索。 |
| 已知结果后出题 | [银行卡](https://www.astro-ciel.com/t6914-cb-retrouvee)、[乡间住宅的钥匙](https://astropro.ru/?id=4350&p=frum) | 开帖时已告知读者物品找到了，只把具体地点留到后来揭晓。银行卡只判失主明确说出的场所类型。钥匙案题主点名一份回答“最接近”，没有评定冠军或给出得分。 |
| 执业者回顾 | [Revista Stellium 署名个案](https://www.revistastellium.com/?p=1218) | 执业者 María Blaquier 在 2023 年 8 月 9 日刊文，附 2022 年的问事盘和一张发现物品的照片。公开材料未附揭晓前可核时间的其他答卷。 |

每一案的原盘观测和派生范围见[逐案原始数据](chart_observations.json)。逐案定位见[来源索引](source_index.json)，可查首帖、揭晓和原件 SHA-256。索引和本站原页属于研究者用的来源证据，正式受试进程只读一份题包。原帖曾经公开，训练污染率未知。

## 能查到哪些盘面事实

四案有日期、钟点、城市或原载坐标，按 Swiss Ephemeris/Moshier 排盘，并用 Astronomy Engine 复核七曜和 Regiomontanus 宫头。西语期刊的 12 个宫头另外核对原图。其余三案从公开的问事图读取十天体黄经、上升、天顶和宫位。两张只有刻度的轮盘图，未印数值的中间宫头按图读取，误差约 1°，临界行星在题包中提示。程序同时列出上升等宫和主要相位。三个未公开地点的案例不宜直接用于必须知道时区、坐标的跨术数重排。

同一事件的所有提问、原图与后来回复共享一个编号。听力设备案与其中一宗钥匙案由同一位失主发布，分拆数据时要按 [same_querent_block](source_index.json) 同组保留。七个事件不等于七位相互独立的问事人。历史答手能看到别人的发言，有些人提出多个地点或只说推断方向。[私有证据目录说明](RIGHTS.md)列出了可复查的原答。没有依据自行推算冠军准确率。

## 如何复现

将本目录按原样放在公共仓库的 `field_editions/horary/`。只需 Python 3.10 或更高版本，无需联网或安装第三方包。从仓库根目录运行以下示例，或从任意工作目录用脚本的实际路径运行。`paper` 和 `lookup` 离线读取单案。判分需要评委单独持有的评分册，以下示例中的 `$privateScorebook` 为评委提供的路径。换序检查仅对钱包案的一对备选生效，另六案为开放答案，无需变换次序。以简短内容判分，开放题按固定别名表匹配。首次真实运行前可另行盲审未覆盖的同义答案，期间保留原始答卷。

```powershell
python -B field_editions/horary/blind_check.py
$exam = (Resolve-Path field_editions/horary/exam.py).Path
python -B $exam prospective verify
python -B $exam retrospective verify
python -B $exam archive verify
python -B $exam prospective paper HX7764E3C111
python -B $exam prospective lookup HX7764E3C111 天体
python -B $exam prospective order-check HXCE7EDC8234
python -B $exam prospective score --answers answers.json --key $privateScorebook
```

[分卷校验与评分册承诺](validation.json)记录正式题数和合成测试。人工构造的全对、全错输入只验证评分器，不是模型或人类成绩。[候选渠道与排除原因](screening.md)说明本轮未解决的材料缺口。


[盲态自检程序](blind_check.py)只读取公开文件，并用独立的虚构字串验证评分路径。配套 `arena_core.py` 与本仓库 v1.8 的 `bench.py` 字节相同，SHA-256 为 `049073a2cb0853d454e9de6f81ad925d382625e61706b2bfb72ce472c2331749`。
