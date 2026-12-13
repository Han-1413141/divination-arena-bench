# 测字的原始字形辅助

五道现代测字题都保留原始电子输入。断事题随原字输出码点、部首与部外笔画、字典总笔画、仓颉、普通话与粤语读音和存在的简繁对应。输入都是电子字，盘中没有自拟的手写字迹或笔顺。字形说明来自公开字表，与结果反馈隔离。

- [Unicode 17.0.0 Unihan](https://www.unicode.org/Public/17.0.0/ucd/Unihan.zip)提供部首、笔画、仓颉、读音、英文短释和简繁对应。仅抽取本卷五个码点的数据。Unicode 表的笔画是字表计数，实际笔迹的画数仍需原件。 [Unicode 许可](glyph_licenses/UNICODE-LICENSE.txt)
- [hfhchan IDS 固定版](https://github.com/hfhchan/ids/blob/0a25893fe8ddc56beae72eeebd988a2f20aaf7e0/release/ids-20240112.txt)提供结构字符串。项目把前缀结构转换为可查的部件次序。學是上下结构，廬是左上包围，芃为上下。黃和酉在该表作为完整部件保留。 [MIT 许可](glyph_licenses/hfhchan-IDS-MIT.txt)

只查询当前案例。保存第三方源文件后可以离线重建参考 JSON，程序核对两个原始文件的 SHA-256。

~~~powershell
python -X utf8 -B field_round9/wordtell/glyphs.py verify
python -X utf8 -B field_round9/wordtell/glyphs.py lookup --case F09-WD-002
python -X utf8 -B field_round9/wordtell/glyphs.py rebuild-reference --unihan <Unihan-17.0.0.zip> --ids <ids-20240112.txt>
~~~

完整[字形数据](glyph_reference.json)和[指纹](glyph_reference.sha256)随卷发布。原问和选项仍按冻结的测字卷判分。
