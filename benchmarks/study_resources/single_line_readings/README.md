# 一个动爻，两种独立读法

本模块从本卦和一个自下而上编号的动爻计算之卦，给出两种可分开交付的材料。案例取现代问事，只考事后可核对的结果。古籍提供排盘和查询依据，没有用古籍故事充当现代事实。

|视图|直接给模型的信息|纯文字覆盖|
|---|---|---:|
|zhouyi_time_line|本卦、之卦、上下卦、爻位名称、当位、居中、相应关系、本卦动爻辞|384/384|
|jiaoshi_time_pair|本卦、之卦、动爻、文王卦序、篇内栏次、原篇与原栏题、林辞和底本夹注|383/384|

## 资料与改动

- 周易一爻动采用本卦所动爻的爻辞，取法见[《易学启蒙通释》卷下](https://zh.wikisource.org/wiki/易學啟蒙通釋_(四庫全書本)/卷下)及[《易学象数论》占法](https://zh.wikisource.org/zh/易學象數論/占法)。爻位自下而上，阳居奇位、阴居偶位为得位，二、五为中。对应位相隔三位，程序标注两爻的阴阳。中文维基文库各卦贡献者的[修订记录](../../../questions/community/raw/zhouyi_revisions.json)与[项目提取的经文](../../../questions/community/engine/meihua_zhouyi.py)保留初爻至上爻的次序，移除网页标记。
- [易林录文及定位](witness.json)来自[漢籍リポジトリ及 KR3g0029 录入者的文渊阁《四库全书》本](https://github.com/kanripo/KR3g0029/tree/764e995ce74aa249081918ca1b0c23bbca62bec8)，旧题汉焦赣撰。由[底本校录程序](../hexagram_views_by_source/engine/yilin_witness.py)检查四卷哈希及各篇 64 栏。从 4,096 个卦对中按单动爻选择 384 个，保留原行、叶号、异体和夹注，阅读文本合行并将夹注分列。首栏为原卦，其他按文王卦序排列，不能直接把之卦序号当作栏号。
- 蛊之鼎的[原字图 KR0693](https://github.com/kanripo/KR-Gaiji/blob/662fd61d3f564e26c62810329aff3b9bae9fff99/images/KR0693.png)对照[卷五录文](https://www.wuweijc.com/guji/jsyl/jsyl-05.html)和[另一份同栏录文](https://64gua.com/index.php?c=son&id=10841&s=book)，题面转写为“兔”，证据表保留原编码。睽之损的 [KR0008](https://github.com/kanripo/KR-Gaiji/blob/662fd61d3f564e26c62810329aff3b9bae9fff99/images/KR0008.png)没有可辨认的字形，[另一传本](https://libokang.com/en/guji/yijing/jiao-s-forest-of-changes/42/)也留缺，故不出该卦对的纯文字易林题。周易卷照常提供。
- [Kanseki Repository 的授权声明](https://github.com/kanripo)和上述中文维基文库校录部分均按 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)署名并以相同方式共享。再发相关材料请保留本说明、来源、修改和许可。现代题目其余部分沿用原版的[权利说明](../../../LICENSE.md)。

## 104 宗旧案和新卷

[104 宗冻结名单](manifest.json)取自[前版同一时间卦的纳甲和小成图](../timed_hexagrams/)，94 个事件或问事人组，问题与四柱相同。两种读法各有 104 份主卷、38 份换序，66 道开放题不换序。合计 284 份，均有可用文字。按原问题和判据评分，保留原本的证据层级和可能的训练重合。跨批新卷另见[第二十一批](../../../questions/21/)和[九法百题](../clock_matched_v2/)。

```sh
python -X utf8 -B study_resources/single_line_readings/engine.py verify
python -X utf8 -B study_resources/single_line_readings/engine.py chart --base 蛊 --moving 4 --method jiaoshi_time_pair
python -X utf8 -B study_resources/single_line_readings/exam.py verify
python -X utf8 -B study_resources/single_line_readings/exam.py paper --case F08-PTT-01 --method zhouyi_time_line --order alternate
python -X utf8 -B study_resources/single_line_readings/exam.py score-summary --file /judge/status.json
```

使用 Python 3.12。可向 engine.py verify 追加 --volumes 和保存 KR3g0029_001.txt 至 KR3g0029_004.txt 四卷文件的目录，按原始字节复算。卷面只需仓库本身。汇总的裁判状态格式沿用[时间卦的计分说明](../timed_hexagrams/)，方法名改用本表视图，manifest_sha256 取本目录 manifest.json 摘要。选择题按换序后的内容还原，开放题沿用原判据，未完成裁判或缺件时不报告整组准确率。
