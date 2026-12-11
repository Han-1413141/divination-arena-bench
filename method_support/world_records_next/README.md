# 海外占卜方法的器物、事前记录与算例

本包为11个术数目录条目提供离线查询。1项能由原始输入完整推演本包指定的盘，7项只支持已有材料可验证的部分操作，3项提供指定原书或铭文的查表。共收28组带原件位置的验证材料，涉及20条来源。正式断事题、可复算的冠军成绩和模型调用均为0。28组只检验录入和计算，均不进入准确率分母。

|目录键|本版能力|原例数|材料|
|---|---|---:|---|
|af.hakata|部分|5|四种绍纳占板排列，加上作者亲历的 Francistown 首投。相同开闭排列须指定地域版本才能查名称。|
|af.basket|部分|2|馆藏两篮分别有61件和154件。实际单轮有位置时可摘出上缘或表面直立者。|
|kuba.itombwa|部分|2|Kuba 两件摩擦器的馆藏号、材料及已记载的形状。可录同轮口述候选和实测摩擦。|
|mixe.maize|部分|1|研究者自己求问的图1b重绘，仅录外围种粒与群体的相对位置。|
|is.raml|计算|2|地占器铭文的末四宫；刊行图例的四母与十六图逐列对读。|
|rom.lots|查表|6|Barbarano 六根已佚铜签的铭文编号和语义。|
|rom.bird|部分|1|西塞罗记述鸡喙落食至地对应的技术术语。|
|mes.extispicy|部分|1|大英博物馆 ME 92668 肝模型的脏面、分区数及四个部位的文献对照。|
|mes.stars|部分|2|两件泥版引用相近星兆，其中一件还保存了作者对当次月晕缺口的判断。|
|mes.dream|查表|4|两河梦书逐行校勘的四种手工活动，其中一处在两种译本中作床和桌。|
|eg.dream|查表|2|切斯特·贝蒂三号纸草正面，窗与床两个梦象及写本判词。|

## 离线使用

将本目录中的八个列名文件整体复制到仓库的 `method_support/world_records_next/`。下列命令从该目录执行，需要 Python 3.9 或以上版本及标准库。

```powershell
python -B verify.py
python -B world_records.py list
python -B world_records.py describe is.raml
'{"houses":[13,14,15,16]}' | python -B world_records.py build is.raml --field inscribed_house_labels
```

`build 方法 --input 文件` 读取一份 UTF-8 JSON 记录。也可从 Python 调用 `build(method, inputs)`、`describe(method)`。发布仓库的相对路径、稳定键、输入字段、输出字段、范围和验证文件见 [integration.json](integration.json)。[methods.json](methods.json) 记录每法的具体限制，[sources.json](sources.json) 逐条给出资料位置与权利说明，[vectors.json](vectors.json) 记录原件事实及编辑整理的参照值。

## 读图与原案边界

伊斯兰地占算例严格沿用刊行图1的摆放方式。四母按图上 I、II、III、IV 顺序输入，各列由头至足（图中从上到下）读点，单点为1，双点为2。第五列由 IV 至 I 的底行读取，第六列取其上方一行，依次往上。同一位置一单一双合为单，两单或两双合为双。第十六列由第一列和第十五列相合。实测对照使用第9页图1的十六列。铭文宫名另据13世纪地占器。其他版本可采用不同编号和摆放方向。[刊行算式与图1](https://www.labirintoermetico.com/07Geomanzia/Binsbergen_van_W_The_astrological_origin_of_Islamic_Geomancy.pdf#page=9) [地占器铭文](https://islamicworld.britishmuseum.org/collection/RRM10451)

Francistown 田野原例只保留首投的四面及当地名称，未搬入参与者姓名和工作背景。Ayöök 原图是研究者对本人求问的重绘，种面、精确坐标、总数和问者种粒无独立核对的部分留空。对于古书，接口字段 `edition_consequence` 表示该条原文写下的推断。`report_application` 表示报告者如何将星兆用到当次观测。P237883 正面第1–4行先引国王受困的兆辞，随后根据月晕未闭合写下本次不示凶；两句可各自查询。[田野首投，第3页脚注6](https://www.labirintoermetico.com/07Geomanzia/Binsbergen_van_W_The_astrological_origin_of_Islamic_Geomancy.pdf#page=3) [Ayöök 图1b](https://files.eric.ed.gov/fulltext/EJ1462836.pdf#page=12) [ORACC 泥版 P237883](https://oracc.museum.upenn.edu/saao/saa08//P237883/html)

## 使用与权利

本包提供自行编写的程序、事实性编目和字段说明。来源页面中的照片、图版、完整转录或现代译本没有随包分发。ORACC 条目的数字注释版署名 Hermann Hunger（1992）和 Mikko Luukko（2016–17），采用 CC BY-SA 3.0，本包基于其整理的两条中文释义以相同许可提供。后续若加入新的真实赛事题，独立核对该题赛前材料、记录使用权、确证结局与冠军作答分母。资料未包含可独立复算的人类冠军正确率。[来源逐条说明](sources.json) [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/)
