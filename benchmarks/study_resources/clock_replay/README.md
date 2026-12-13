# 以原始时刻复排现代问事

这一入口可以用时区明确的标准时刻生成结构化大六壬、小六壬时课、梅花、时家奇门和有校勘依据的太乙时计。金口诀另需月将和实际地分。所有输入均由调用者提供，程序只查公开规则、校勘状态和爻辞表，不读答案。案例原时区未明示时，东八区结果作为假设组。

## 命令

在完整仓库根目录使用 Python 3.11。安装依赖后可离线复现。

```sh
python -m pip install -r chart_plugins/requirements.txt
python -X utf8 -B study_resources/clock_replay/plates.py --time 2023-05-12T18:51:00+08:00 --method taiyi
python -X utf8 -B study_resources/clock_replay/plates.py --time 2023-07-08T20:09:00+08:00 --earth 子 --month-general 午 --method jinkoujue
python -X utf8 -B study_resources/clock_replay/check.py
```

省略 --method 可返回该输入覆盖的全部盘。正式答题应通过各批次的单案出卷命令，只给指定盘。支持 1901 至 2099 年东八区标准时，拒绝没有时区或其他时区的输入。未作出生地、真太阳时换算。奇门的 23 时换日和大六壬的午夜换日产生分歧时，联合出盘停止。闰月按同名月序处理。

## 核验资料及限制

- [第十六批 9 宗](../../../questions/16/time/validation.json)的 43 张冻结盘，按时刻重排并逐字段比对。3 宗金口诀核人元、贵神、将神、地分、用爻和空亡。依据是实占原录的地分及月将。动例等其他字段沿用原课。[金口诀古本](https://libokang.com/zh-hans/classics/jinkoujue/the-ancient-edition-of-the-golden-mouth-formulas-of-the-liuren-divine-lessons/)在不同设置下存在差异，这里只发布四位推算和实际核对范围。
- [第十七批 14 宗](../../../questions/17/qimen.json)的 64 张换盘从原时刻和日期重建。奇门重排采用拆补转盘；不同流派的原始九宫照录。大六壬采用中气换将和《六壬大全》贵人表，卯至申为昼。历算调用 [lunar-python 1.4.8](https://github.com/6tail/lunar-python) 和[仓内排盘程序](../../../charts/chart_plugins/)。
- 时间梅花按农历年支、月日和时支取数，乾坤用变卦取互。所用[六十四卦爻辞](../../../questions/community/engine/meihua_zhouyi.py)及[原始修订号](../../../questions/community/raw/zhouyi_revisions.json)来自中文维基文库各卦贡献者，取原经文前六爻，去除网页标记，校录沿用 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。
- 太乙时计由日序和时序定 72 局，冬夏至换遁。对照[《太乙秘书》](https://www.mingyisidao.cn/classics/taiyi/太乙秘书/)的太乙宫、天目、始击、计神、主客算和主客大小将十项。[校勘状态](taiyi_status.json)列出 144 种遁局的差异及缺项字段名，76 种一致，另 68 种只返回未通过状态。该表来自研究方校录的逐局比对，不包含第三方录文。公开重排可重算局号、宫位、神位和主客算将，重做原文校勘仍需回到原书。古籍校验不计入现代断事成绩。

本目录提供盘面内容相同的独立复算入口。第十六批原始 build.py 仍保留初版的研究方文件依赖。原版工具清单的 51 项计数保持不变。
