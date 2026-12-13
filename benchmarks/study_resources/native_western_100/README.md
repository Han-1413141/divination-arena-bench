# 西洋卜问固定百题

截至第十五批，收录登记表中全部 100 宗以西洋卜问为原法的现代事件。排除仅由印度问盘转排的西洋盘和独立的 KP 组。每宗保留一个问题，按事后事实计分。各案证据层次和已知的同人关联见[冻结清单](manifest.json)。同一当事人的多道题在抽样或估算区间时按组处理。

| 答题方式 | 宗数 | 换序 | 评分入口 |
|---|---:|---:|---|
| 二选一 | 79 | 79 | 本目录 score，按该来源批次评分册摘要核对 |
| 第三批二选一 | 5 | 5 | 本目录 score 加原组 nonce，校验承诺后调用原评分器 |
| 明示填是或否 | 7 | 0 | bench.py 的原卷 |
| 日期、结局与周数、寻物等短答 | 9 | 0 | bench.py 两宗，arena_core.py 七宗 |

共 100 份主卷和 84 份换序题。按固定种子与案号散列排序，选择题主卷交替采用来源顺序和逆序，各 42 份。正确答案字母的分布未作配平。换序时只对调两个选项，按内容判分。清单的 reverse 相对于来源顺序。题面含原始背景、问题、盘面和程序计算的星座、行星、尊贵、宫位及互容参考。缺少的原始时地不倒推。来源质量及人答条件参见[现代登记](../../../docs/modern100/registry/)与[第十五批](../../../questions/15/)。

## 出题和查盘

在同一标签的完整仓库根目录运行，使用 Python 3.11 标准库。只向受试进程提供一次 paper 输出，禁止联网、历史对话及读取来源索引。lookup 返回同案题面内的辅助字段。不能将整个压缩包或仓库交给受试者。

```sh
python -X utf8 -B study_resources/native_western_100/routes.py verify
python -X utf8 -B study_resources/native_western_100/routes.py paper --case F15WH01 --order baseline
python -X utf8 -B study_resources/native_western_100/routes.py lookup --case F15WH01
python -X utf8 -B study_resources/native_western_100/routes.py choice-content --case F15WH01 --order reordered --answer A
```

## 隔离评分

用受试者实际看到的顺序解释字母。以下文件名均为持有人的本地参数，A 是调用示例。legacy-index 给出旧题的原卷目录、程序、摘要及第三批所属分组。第三批按该分组提供评分册及加盐承诺对应的随机字节文件。

```sh
python -X utf8 -B study_resources/native_western_100/routes.py legacy-index
python -X utf8 -B study_resources/native_western_100/routes.py score --case F15WH01 --order baseline --key KEY.json --answer A
python -X utf8 -B study_resources/native_western_100/routes.py score --case HF18525A385 --order reordered --key KEY.json --nonce NONCE.bin --answer A
python -X utf8 -B bench.py --root supplements/western-horary score --key KEY.json --answers ANSWERS.json
python -X utf8 -B field_editions/horary/arena_core.py --root field_editions/horary/prospective score --key KEY.json --answers ANSWERS.json
```

16 道无字母题按 legacy-index 的 edition_id 替换 --root，按原卷格式汇集答卷。只取本清单案号的逐案判定，不能把原卷总分相加。需语义裁决的短答留存盲评判定。全卷主指标为主序命中数除以 100，无法判定的收件状态和待审题另列，未完成前不报全卷最终成绩。换序命中率单列，分母为 84。下载包与第十五批有 11 宗重叠。
