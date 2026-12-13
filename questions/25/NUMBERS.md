# 三字取数与原签核对

六宗现代神数问事可核到编号和签句，均未记录起数所用三字。受试卷直接给出所录条目、字句和解释。下列程序供复核已知输入的规则及扩充后续题库用，不从签号倒推当事人原话。

| 案号 | 编号 | 版本依据 |
|---|---:|---|
| F25F025、026、027 | 190、145、154 | [《秘本诸葛神数》](https://libokang.com/zh-hant/classics/zhanbu/the-secret-manual-of-zhuge-s-divine-numbers/)，按原帖号码核句 |
| F25F028 | 275 | [新紫微网转录](https://www.newsiway.com/autopage_detail/1/631)，保留“庵”字 |
| F25F029、030 | 117、328 | [《呂純陽祖師太極生生神數》](https://manchan412.blogspot.com/2014/08/blog-post_16.html)。117 号保留五句，328 号按原帖所列四句逐字匹配补入 |

[《秘本诸葛神数》的三字例](https://article.denniswave.com/976/)和上表吕祖转录本都按三个字的笔画尾数依次取百位、十位、个位。超过 384 才逐次减 384，余数等于 384 时保留。三个尾数全零时程序拒绝代选。程序只对该版本已说明的 1 至 29 画提供默认计算，显式输入或 [Unicode 17 笔画表](../../charts/birth_support/sources/unihan-manifest.json)均可。按原字形读数，不自动转繁简。

```powershell
python -X utf8 -B field_round25/shenshu.py zhuge_shenshu --text 佑咱統
python -X utf8 -B field_round25/shenshu.py luzu_taiji_shengsheng --strokes 4 6 2
python -X utf8 -B field_round25/shenshu.py luzu_taiji_shengsheng --number 328
python -X utf8 -B field_round25/check_numbers.py
```

“佑咱統”按 7、9、12 画得到 792，依次为 408 和 24。“天地人”按 4、6、2 画得到 462，减 384 得 78。[《吕祖太极生生数》旧本起例](https://www.shidianguji.com/zh/book/SDZJ0499/chapter/1lcrrcn12arlg)另载逐字加 384 查表、重起等规则。程序只用这个旧例校对 78 的算术，不将通行本条文移入旧本字表。两种方法均支持算出编号，仅收录本批有原问依据的六条签句。未收录时 `recorded` 返回空表。

庙签程序按签系核号。六十甲子签每组六签共十组，依干的阴阳取子寅辰午申戌或丑卯巳未酉亥。关帝雷雨师百签用十干配十干。其他签系按原录，不能用相同编号强制替换签句。古籍仅为规则参照，现代断事准确率不含这些算术校例。
