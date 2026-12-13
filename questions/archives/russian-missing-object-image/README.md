# 手工作品原图缺失诊断

题主用照片让人辨认亲手制作的物件。原俄文指出涂盖处是其中一个部件，还说明照片上方的涂画与蜗牛触角无关。帖文没有描述部件的轮廓。研究方核查时，原图和缩略图已转至图床首页，未取得可用的存档副本。文字材料与历史答手看见的场景有实质差异。该案从正式实物练习卷移出，保留在此处供诊断。[匿名题面与 SHA](manifest.json) · [上游更正版本](provenance.json)

本档只收这一个真实制作物件，与另九道辨认图片的练习分别统计。原场塔罗供盘者命中 0/1，全体参与者为 5/25，明确作答为 5/24。三者均是历史见图条件的结果。当轮没有可核的全场第一名。该题不进入统一出卷器、现场实物准确率或正式赛事题量。[原场分母](historical_reference.json) · [正式实物题及原图权利范围](../../../docs/V16_EVENT_SOURCES.md)

```text
python -B bench.py --root archives/russian-missing-object-image verify
python -B archives/russian-missing-object-image/read_case.py --case RV-B9DD6CC8D9B6
python -B bench.py --root archives/russian-missing-object-image score --key /path/to/holder_key.json --answers /path/to/submissions.json
```
