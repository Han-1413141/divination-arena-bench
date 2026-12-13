# 日本现代射覆匿名题

本卷含九道箱中物品或产地竞猜题，来自四场线下射覆。每题保留六个候选的原有语义和顺序。模型每次只接收该题的 `paper` 导出内容。活动身份、第三方原件位置及揭晓由主持端掌管。匿名聚类见 `clusters.json`，其中一个事件对应一道计分题，四个场次和一位答者各自为一层聚类。

可使用本仓库现有 `bench.py` 离线核验及查盘。以下命令在公开仓库根目录执行。

```powershell
$bench = 'bench.py'
$edition = 'field_round8/japan/edition'
python -B $bench --root $edition verify
python -B $bench --root $edition paper --case JY-3A81
python -B $bench --root $edition lookup --case JY-3A81 --section base
python -B $bench --root $edition lookup --case JY-3A81 --section changed
python -B $bench --root $edition lookup --case JY-3A81 --section lines
```

原载卦是参与者公开复盘所记本卦及动爻。离线程序依据同一资料给出变卦、互卦、错卦、综卦和各爻阴阳。各项程序化结果归属同一题。候选和题面用自写中文译述，未附原帖全文、答文或照片。
