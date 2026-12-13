# 彝族骨卜、伊班鸟兆与斯高克伦骨卜

本包有三个地区术法入口，分别落实五份有原始依据的地方版本。三项的能力级别均为 `partial`。可从原始观察算出有据可查的传统分类，未收任何新比赛题、同卷冠军成绩或模型答卷。

| 目录 ID | 实际版本及其范围 |
|---|---|
| `yi.bone` | 云南宁蒗诺苏双股骨暗点的相对距离，或分两次朝向观察的舌骨；四川凉山甘洛村另一实录中的三根下颌软骨。两版本单独选用。 |
| `sea.bird` | 砂拉越伊班的稻作候兆及往田途中鸟鸣；另有巴勒河田野记录的横飞方向、飞行同逆、鸣声方位。 |
| `sea.bone` | 缅甸 Tharrawaddy 地区斯高克伦长者给 Marshall 的六个鸡股骨孔位示例。 |

## 原始依据与关键区别

**彝族骨卜。** [Swancutt 的宁蒗田野研究](https://kclpure.kcl.ac.uk/portal/files/159874783/The_Chicken_andThe_egg_SWANCUTT_Publishedonline21Sepetember2021_GOLD_VoR_CC_BY_ND_.pdf#page=12)在印刷页29–31、图3和图4区分股骨与舌骨。股骨按占者左、右分内、外方，观察两枚股骨各自两处暗点的间距。输入可保留原占者的定性比较，也可给同一尺度的毫米数与读数误差。如果误差范围重叠，程序返回未定。这个误差规则是本项目的测量处理方法。舌骨则应在转动原物前后分看长骨、短骨；没有观察的部位不出解释。

[萧亮中的甘洛田野纪实](https://www.yizuren.com/yistudy/tygzykc/20404.html)记下一场毕摩仪式。鸡下颌两旁软骨实际呈左短右长，现场解释为主方弱于客方；文章没有记下该次中骨的具体形状。本包只存这项不含姓名的实物观察，不把文章随后叙述的家庭情况当成独立答案。两地材料虽均有左右主客的说法，宁蒗双股骨的点距不能代替甘洛下颌的长度。[大英图书馆的彝文鸡股骨占笔记目录](https://searcharchives.bl.uk/catalog/040-001617072)另证这一文献门类，此次没有用这份抄本填补任何读法。

**伊班鸟兆。** [Gomes 所记稻作习俗](https://www.gutenberg.org/files/57201/57201-h/57201-h.htm#Page_153)把开季外出候兆与平日去稻田工作分开。开季首先要在左侧听见 nendak；日常往田时听见它，左右均可。往田途中在右侧听见 embuas，原书所记习惯是停工五日。本包将五日保存在“所记停工天数”字段，绝不把它当成已经发生的收成结果。Gomes 对 katupong 的叙述在同章两个段落并不一致，软件保留这一冲突。没有写明的七鸟完整次序、综合相抵条件不作补充。

[Freeman 的巴勒河调查](https://brill.com/view/journals/bki/117/1/article-p141_8.pdf#page=14)把横过观察者视线的方向记为 mimpin（右至左）与 raup（左至右），另分鸟与行者同向或逆向。程序把这两个问题分开，也保留两个传本各自的鸟名拼写。鸣声方位为 kiba（左）与 kanan（右），不能据此补出飞行路径。

**斯高克伦股骨占。** [Marshall 原著](https://gutenberg.net.au/ebooks08/0800061h.html)第27章及[配套图版](https://gutenberg.net.au/ebooks08/0800061h-images/0800061h-102.jpg)写明倒持后骨的上端称“足”，另一端称“头”。解剖左股代表林地，解剖右股代表家，占者看到的位置相反。程序接受两种标记框架并统一换算。例如按动物方位，左骨一头孔、右骨一头一足孔，符合访谈的示例3。输入若改用观察者方位，交换两侧后应得到相同结果。第6例仅写左骨中段一孔，没有声称右骨空白。本包区分未记录和实际观察到无孔。出现两个示例在文字层面都适用而读法冲突时并列，不自行规定优先次序。这一取孔法没有借用邻近 Bwe 或 Padaung 人的竹签倾角读法。

## 本地运行

Python 3.10 及以上，仅用标准库。在本目录运行下列命令。

```powershell
python regional_records.py list
python regional_records.py describe yi.bone
python regional_records.py build sea.bird --input example.json
python verify.py
```

包的父目录下也可运行 `python -m regional_final_observations list`。Python 接口为 `from regional_final_observations import METHODS, describe, build`。同一个 ID 如有两个版本，调用时必须填写 `edition`。只有一个版本时允许省略。程序按观察和推导分栏，正文提示与数据无法替代原物图；需要视觉证据的新增个案须另附获准使用的图片。

`methods.json` 给出每个地方版本的字段、可处理范围、缺口及证据。公开白名单和各测试位置在 `integration.json`，逐例性质在 `fixtures.json`。其中只有甘洛一条称为亲历的实物观察。访谈中的六个孔型、原文举例以及依规则组成的验证输入分别登记。没有可独立判定的后来事件和可比冠军分母，不计算准确率。
