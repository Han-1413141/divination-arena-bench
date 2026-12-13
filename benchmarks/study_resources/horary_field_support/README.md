# 西洋卜问与印度编号 KP 的结构化助查

本程序对已有 **63 份西洋盘和 15 份 KP 盘**计算查盘字段。在 63 份西洋盘中，62 份是西洋原案，1 份为已有印度事件的西洋重排盘。所有视图沿用源事件、问题和外置答案。

西洋盘提供每宫的传统宫主，每颗传统行星的星座尊贵、按原宫制的落宫、距下一宫头的黄经距离，以及双方互处对方入庙或擢升星座的组合。原有盘的星体、相位和速度可与派生字段一起使用。全卷按 700 个已有落宫观测逐一比对。星座尊贵依据 Lilly 的星座级对照表。 [William Lilly《Christian Astrology》1647 年馆藏](https://wellcomecollection.org/works/w67xnbfy) · [第 104 页表](https://www.skyscript.co.uk/ca_downloads.html)

KP 提供每宫宫头和行星的星座主、星宿主、分主、次分主、宫位及 A/B/C/D 宫位指示星。`printed_longitude_support` 是原载黄经的查表结果。`program_numbered_chart` 从报数、原时地和原载岁差独立计算。星宿内的九段按 Vimshottari 周期比例划分，共得到 249 个跨星座边界后的入口。 [KP 规则说明及所引原刊](https://gokkubbe.org/ogren/kp-alt-yonetici?lang=en) · [程序规则](../../../charts/method_support/kp_numbered.py)

15 宗 KP 的复算上升与原刊相符。原载与复算比较时，3 宗共 3 个宫头分别位于次分主边界的两侧。两套数值与各自等级并存，首选原载黄经。对原载度分秒在二进制浮点表示中的舍入误差，先还原到原始整角秒再查表。逐案记录可见 [冻结校验清单](manifest.json)。

~~~powershell
python -X utf8 -B study_resources/horary_field_support/exam.py verify
python -X utf8 -B study_resources/horary_field_support/exam.py lookup --case P12A075
python -X utf8 -B study_resources/horary_field_support/exam.py paper --case H11A402
~~~

使用原卷判分命令评分。第六批及后续原案也可用 `exam.py score --case <案号> --key <开启文件> --choice <实际选项文字>`。开启文件的 SHA-256 必须与原版承诺相符。题面由同一来源快照复现，公开索引和几何差异清单由组织者保管。
