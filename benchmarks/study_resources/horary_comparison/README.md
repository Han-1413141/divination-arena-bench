# 同一问事盘上的三种作答条件

沿用[西洋卜问原生百题](../native_western_100/)的 100 宗现代事件及原始评分册，观察预先查表是否影响答对率，以及同一问事时刻按另一体系排盘后的差异。没有增加源事件。方法不同的结果分别报告，主分母按计划题数。没有可套用到全部三组的冠军成绩。

| 条件 | 主卷 | 换序 | 题内信息 |
|---|---:|---:|---|
| standard | 100 | 84 | 原盘、原宫制、主要相位、星座尊贵、落宫、互容和题干 |
| lilly | 100 | 84 | 另外给出昼夜三分主、界主、面主、映点、对映点、定位星链、宫主落宫和转宫表 |
| prashna | 84 | 71 | 原制盘时刻和地点重排，Lahiri 恒星黄道、平均交点、整宫制、九曜、宫主、月宿、D1 和 D9 |

三组共 523 份题面。只比较三法时使用 matched 的同一 84 宗，其中 71 宗二选、13 宗短答。full 用于比较 100 宗西方题的两种条件。标准和查表两卷唯一的内容变化是“传统卜问查表”字段。按时地是否齐全分层配平二选题，主卷 42 题正确位置在 A、42 题在 B，各层差至多一题。换序只交换选项，按实际内容判分。原版题面可能因本次位置配平而改变，已收过的答卷按原案号、方法和请求核对，不能把仅换序的旧案当作新事件再次送测。

## 可复算的依据

[William Lilly 1647 年版第 104 页表，见 Houlding 文中图 1](https://library.keplercollege.org/wp-content/uploads/2022/01/Houlding_ptolemy_terms1.pdf#page=6)给出三分、界、面等表值。金牛座的土星界上限印成 20°，小于前一段的 22°。按[校勘说明](https://umbrielastrology.com/library/lilly-table-of-dignities.html)取 26°，其余按原表。界、面以所在星座内的左闭右开区间表示，昼夜三分主两列分别标明。定位星按星座庙主逐次查找，首次重复时停止。采用[映点及对映点](https://www.skyscript.co.uk/glossary/antiscia/)的黄经反射关系和[转宫](https://www.skyscript.co.uk/glossary/turning-the-chart/)的循环计数。程序没有根据题意指定必胜星体或选择答案。

印度问占使用[现有历算程序及其误差说明](../../../charts/method_support/indic_charts_sources.md)，以原案提供的制盘瞬间和地点为统一条件，按[问事时地](https://jatakaveda.com/library/study/prashna/)排盘。原西方问事盘上的时刻并不一定是问事人本人说出问题的瞬间。没有增设报数、问事者朝向或其他流派的仪式输入。18 宗保留当地时刻与偏移，另 66 宗按公开盘面的 UTC 和坐标重排，不将 UTC 日期当成本地日期，日出和星期留空。另有 16 宗只有原录星位等资料，未反推地点和时刻。城市代表点与钟时误差可能影响临界宫位。

将恒星黄经加回同一盘的岁差角，与西方原盘交叉核对。每盘七曜黄经及上升点的最大偏差写入[清单](manifest.json)，上限设为 0.01°。84 宗七曜最大约 0.00302°，上升点最大约 0.00020°。这是对转排一致性的检查，部分底层历算同源。

## 出卷和评分

从发行版仓库根目录使用 Python 3.12。标准版和增强版以同一新排列出卷。输入为一个用户消息，不添加工具、系统消息或历史。每个独立进程仅接收一题一种条件。request 只写请求文件。模型返回一个含 answer 的 JSON 对象，二选题可填字母或选项全文，短答按题意填写。

```sh
python -m pip install -r chart_plugins/requirements.txt
python -X utf8 -B study_resources/horary_comparison/verify.py
python -X utf8 -B study_resources/horary_comparison/exam.py lookup --case F15WH01 --arm lilly
python -X utf8 -B study_resources/horary_comparison/exam.py paper --case H065C7A0 --arm prashna
python -X utf8 -B study_resources/horary_comparison/exam.py request --case H065C7A0 --arm standard --provider astra --out sample.json
python -X utf8 -B study_resources/horary_comparison/exam.py score --case H065C7A0 --arm standard --value '"A"' --judge /judge
python -X utf8 -B study_resources/horary_comparison/exam.py summary --receipts archive/index.json --judge /judge --decisions archive/decisions.json
```

索引包含 manifest_sha256 和 rows，逐行含 provider、case_id、arm、order、request 和 receipt。request、receipt 相对于索引所在目录，保存完整原始请求和原生流式回执。先盲态封存，再用外置原评分册核对应答。二选题按原评分器找到的选项全文计分。16 宗无选项题有 14 项原答案或别名、1 项日期、1 项结局与周数组合。遇到原规则要求盲裁的表达，用提交摘要对应原版双人裁决记录。缺失、中断、待裁决时不发布该组准确率。每次换序单独列一致性，不把同一题两次计入主卷。

原问题、结构化盘面、原作者署名与权利范围按[现代原始事件登记](../../../docs/modern100/registry/)及各来源卷执行。占星规则来源只用于生成查表信息。仅公布出卷和离线验证材料，正确答案、访问凭据和未授权原文不进题包。
