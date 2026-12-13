# 俄语图片辨认练习的文字改编

九场练习各一问，题主事前选定图片并在原帖揭晓。历史参赛者面对原场图像和题文；这份中文档案给出改写的题文、可核图意及一位参赛者的原牌。原图未获开放转载权。这个条件可用于研究缺少图像时的判断，不能用于评估看原图的视觉识别能力，也不进入现场实物或正式赛事的计分分母。[九案清单](manifest.json) · [逐案题源条件](../../../docs/V16_EVENT_SOURCES.md) · [另一宗实物图片缺失的独立诊断](../russian-missing-object-image/README.md)

在原场条件下，供盘者按相应事实项命中 2/9，分术数为塔罗 1/6、小雷诺曼 1/2、满月神谕卡 0/1。所有答手逐问总计 21/121，明确回答为 21/119。按供盘方法划分，塔罗题为 18/80（明确 18/78），小雷诺曼题为 1/33，满月神谕卡题为 2/8，后两组全为明确作答，未见正式冠军可比较。历史命中和开题、判分条件与模型文字卷分别列示。[历史分母](historical_reference.json) · [匿名来源分组](source_blocks.json)

```text
python -B bench.py --root archives/russian-image-identification verify
python -B archives/russian-image-identification/read_case.py --case RV-14E540C8D727
python -B bench.py --root archives/russian-image-identification lookup --case RV-14E540C8D727 --section question_draw --value Q1
python -B order_check.py --root archives/russian-image-identification --case RV-14E540C8D727 --question Q1 --order rotate
python -B bench.py --root archives/russian-image-identification score --key /path/to/holder_key.json --answers /path/to/submissions.json
```

`read_case.py` 的 `--path` 接受当前案的 JSON 路径，如 `["reference","by_question","Q1"]`。选项换序只改变排印，原牌对应的候选内容保持。底本为公开可检索论坛，正式受试应限制联网。[原站比赛版](https://spasateli.ucoz.ru/forum/53) · [权利说明](../../../LICENSE.md)
