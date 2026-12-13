# AstroWings 西洋卜问事后档案

档案收录 12 个不同的原问和已公布的实际结果。按编辑记载的来源，其中 6 案出自编者本人的执业记录，1 案出自另一位具名从业者，4 案来自有署名的研讨会，1 案来自 ARGO 培训课。没有能独立定位到结果揭晓前的个人原答，人类可评分覆盖为 0/12。编者叙述的结果只用作本档的事实依据。十二案单独计数，不进入赛事库或论坛附卷的历史准确率。[匿名清单](manifest.json) · [原资料署名与权利范围](../../../docs/ASTROLAND_RIGHTS.md)

各案有重写的中文问句和预排星盘，可按 Regiomontanus、Placidus 和上升等宫 EqualAsc 分别查询。原资料提供的时间精度和地点精度见各案“取盘”字段。HWBC017723D 的太阳距上升等宫的宫头仅约 0.059°，细微时间或地点差异可改变落宫。判分使用外置评分册。本卷只公布加盐承诺、原版与公开版的清单及题包摘要。[评分册承诺](commitment.json) · [逐案版本对照](provenance.json)

```text
python -B bench.py --root archives/western-horary-retrospective verify
python -B bench.py --root archives/western-horary-retrospective paper --case HW016EFAD6D
python -B bench.py --root archives/western-horary-retrospective lookup --case HW016EFAD6D --section houses --value Placidus:4
python -B bench.py --root archives/western-horary-retrospective score --key holder_key.json --answers submissions.json
```
