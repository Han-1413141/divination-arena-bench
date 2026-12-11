# 按原案时代调用同案换盘

本入口覆盖天机两期及日本两版题目，共 26 场、29 个原问。每个派生盘沿用原案的时代。古籍林辞只是随卦查询的资料，查《焦氏易林》不会让现代问事变成古代卦例。

| 时代 | 名录原案 | 原问 | 可出卷方法与问题组合 |
|---|---:|---:|---:|
| 现代 modern | 25 | 28 | 82 |
| 古代 classical | 0 | 0 | 0 |
| 未定年 undated | 1 | 1 | 0 |
| 参考资料 reference | 0 | 0 | 0 |

现代卷的小成图、焦氏易林各可出 28 问，梅花单动爻 24 问，时间梅花及小六壬各 1 问。未定年的天机第 25 期第 3 问虽有原卦，可生成小成图和易林两种视图，但来源未给原占公历年份，只列名录。日本记录据当时答手亲自发出的赛前卦确认活动时代，没有将回帖时间当起盘时间。各法沿用原问，不增加独立事实，也不继承原方法的冠军成绩。

## 命令

在公开仓库根目录执行。每条命令必须且只能选一个时代。题目与资料按原内容输出，程序无评分册、答案、参考答案或答卷导出指令。

```powershell
python -B era_sets/paired_charts.py --era modern counts
python -B era_sets/paired_charts.py --era modern list --method meihua_single
python -B era_sets/paired_charts.py --era undated list
python -B era_sets/paired_charts.py --era modern paper --case JE-A4827D01 --method yilin --variant A
python -B era_sets/paired_charts.py --era modern lookup --case JE-A4827D01 --method yilin --question Q1 --section passage
python -B era_sets/paired_charts.py --era modern lookup --case JE-A4827D01 --method xiaochengtu --question Q2 --section palace --value 9
python -B era_sets/verify_paired_charts.py
```

`paper` 发一场同一方法的全部原问。日本 field03 的默认 main 使用原卷冻结 A，B 为换序，source 为历史顺序；其他组沿用原卷顺序。只有入选该时代分卷且与原单元 SHA-256、题号相同的卷序可发。`lookup` 只查指定原问已备的盘面，可查项目沿用源引擎。跨时代案号、未定年或参考资料出卷、不存在的查项及答案字段都拒绝返回。研究端可读取名录；为受试提供一场题时，不挂载公开来源索引或原仓库。

时代取自 `era_sets/evidence/native/events.jsonl`，按来源发行、事件组和案号对应。再与 `era_sets/scope_index.json` 所绑定的各时代原卷清单交叉筛选。换盘数据与离线程序均从 `study_resources/hexagram_views_by_source` 读取。移动本入口或单独复制程序文件，需要同时保留这些发行目录。输入检查与出卷均不联网。程序沿用项目权利说明；底本及各项排盘资料的署名见 [原模块许可](../study_resources/hexagram_views_by_source/RIGHTS.md)。
