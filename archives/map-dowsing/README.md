# 英国地图寻物赛

2011 年 Megalithic Portal 公布了两处实物目标、两张航拍格图和两张实物照片。每张格图有 12 格。参加者先选择探测或猜测组，再为两处目标各报一个格号。两组看的是同一套图片。历史答题者自选工具，包括灵摆、探杆或直接观察地图。[赛前赛规和图页](https://www.megalithic.co.uk/The-Megalithic-Portal-Mysteries-Forum-Grand-Map-Dowsing-Competition-2146414041)

| 组别 | 人数 | 岩面刻纹命中 | 条纹巨石命中 | 两题皆中 |
|---|---:|---:|---:|---:|
| 探测 | 42 | 7/42 | 2/42 | 1/42 |
| 猜测 | 16 | 1/16 | 1/16 | 0/16 |

合计 116 次选格，可按主办方逐项公布的原始回答重算。每组每个目标分别给奖，有多人答中时抽签。原赛没有评选总冠军。[主办方公布的选择、成绩和奖项](https://www.megalithic.co.uk/The-results-of-the-Megalithic-Portal-Map-Dowsing-Experiment-and-Competition-2146414048)

[匿名题面](manifest.json)给出题意，各目标的两个图像输入分别登记。[网格](grid.json)保留可从材料核实的坐标。两张图的行列与物理方向要逐图确认。当前能以原图条件公开派给模型的题量为 **0**。四图均可核到当年的发布记录，一张航拍图另核到字节指纹。原照片和 Google Earth 底图的再分发及模型使用授权尚缺。此档案在正式准确率分母之外。[主办站使用条款](https://www.megalithic.co.uk/sections.php?artid=10&op=viewarticle) · [地图底图使用指南](https://about.google/brand-resource-center/products-and-services/geo-guidelines/)

已合法取得原图的研究者可用本地 Python 和 Pillow 比对自己的图片，程序不会上传文件。没有来源指纹的图片会保留“未核实”，即使尺寸相同也不能确认是赛前图。赛后绘有投票点的地图会泄露结果。

```powershell
python -B archives/map-dowsing/check_local_assets.py MD-01 --map original_map.jpg --photo target_photo.jpg
```

从仓库根目录运行 `python -B archives/map-dowsing/verify_archive.py`，可复核两宗目标的格号、四种所需图像，以及检查程序对图片缺失或内容不符的处理。离线执行前需安装本目录 `requirements.txt` 中的 Pillow。
