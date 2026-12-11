# 器物、签占与观察记录

本包为术数目录中的 11 项提供离线程序。两份有数字原例的米卦规则已复算，一套 25 面药签印版已建立双向号码索引。其余入口根据器物目录、刊本和具名记录整理实际所见。当前可计入赛事断事准确率的事件为 0，冠军成绩和模型成绩均为空。

| 术法 | 输入及可查结果 | 可核资料 |
|---|---|---|
| 灵摆 | 逐次记录动作；有闭合二维轨迹时算图像坐标系的带符号面积与净方向。可录事先约定的动作编码。 | Mucem 馆号 1977.81.14.1-2，记重 20 克。此器物条目没有实测动作。 |
| 茶叶、咖啡渣占 | 记录杯、碟、痕迹、位置与杯柄朝向。英国茶占版本另给杯底、杯侧、杯沿的原书相对时间，杯柄定南时可换算方位。 | 高地占者书中第 2、4、6 图。土耳其咖啡渣依单独的来源、容器及流程登记。 |
| 水晶凝视 | 依序保存观察者当时的原始标注、所述位置、经过时间和材质。 | Science Museum Group 的 A127915；Sloane MS 3188 中 1582 年 11 月 21 日的自述另有定位。后者说看到窗边的物件。两件记录各自保存。 |
| 器物相 | 保存器物编号、材质、纹样位置与尺寸。英寸、厘米可换算为毫米。 | 西雅图艺术博物馆 48.157 号镜的直径、厚度换算为 157.1625 和 6.35 毫米。 |
| 体相、骨相、痣相 | 体相登记姿态、图帧及视角；骨相登记图号、部位、轮廓点；痣相登记图上点号、图注左右与坐标，可查各部位点数。 | 《神相全编》和《古今图书集成》目录、图题。现有范例的材料是古籍篇目，可见图题与实际人物的位置标注分别记录。 |
| 声相 | 保存人工已标的发声、停顿、升降时段，换算总时长和停顿时长。 | 以公开朗读音档 0.615328798 秒核对毫秒时长。该例仅核整段时间。 |
| 药签 | 只读取馆藏版号与签号，可由号查版，由版查号。 | 广济宫印版 25 面，目录列 149 个组合、89 个不同签号。0023 版载 1 至 5 与 13 号。 |
| 鸟取签 | 金灵子 24 牌版；登记鸟取牌的顺序、牌号、是否放回。 | 出版说明载牌组规格与鸟取牌法。示例号码仅用于演示输入，实际抽取须有原记录。 |
| 米卦 | 依原案注明的版本，用三把实取米数排六爻、上下卦、动爻与之卦。 | 坤德例 7、13、9 得小过三爻变豫。《生活易经》例 15、13、9 得渐卦三爻动，程序续算之卦为观。吴宇堂本采取先上后下；台湾文物辞典第 892 条仅据 1080 粒三盘法登记盘次及米数。 |

本包中，轨迹净方向使用图像坐标，向右为 x 正，向下为 y 正。轨迹自交时，结果是代数面积的净方向；字典中预先约定的答复仍只查观察者记录的动作。茶杯角度以上方为零、顺时针递增。杯柄为南是高地占者在读旅程线时的原书记法，返回值标为传本坐标。人体图的左右取原图或当事人明确标记。

## 运行

Python 3.10 或更新版本，工作目录为 `sources/github_publication`，随包的构建、查询和验证使用标准库。

```powershell
python -X utf8 -B -m object_records_next list
python -X utf8 -B -m object_records_next build --method cn.rice --input object_records_next/examples/rice_kunde.json
python -X utf8 -B -m object_records_next lookup --method cn.medicine_lot --section number --value 13
python -X utf8 -B -m object_records_next query --method eu.tea --input object_records_next/examples/tea_figure2.json --field marks --where zone --equals rim
python -X utf8 -B -m object_records_next lookup --method eu.scry --section references
python -X utf8 -B -m object_records_next verify
```

`provenance.kind` 区分馆藏信息、原书例图或文字、合成测试和获准记录的事前观察。真实事前材料填写原始出处、权利状态、带时区的记录时间和原件 SHA-256。命令加 `--material` 可核对所给文件与摘要。时间及材料授权由采集方登记，赛事收件时还需结合单独的时间戳和签名见证。待测个案的观察内容可由 `query` 单独提供。

各方法的来源与许可分别列于 [sources.json](sources.json)，馆藏或刊本的定位列于 [reference_records.json](reference_records.json)。[validation.json](validation.json) 记录实际校验项目与结果，[integration.json](integration.json) 给出目录条目、公开文件白名单与 SHA-256。全部例子只用于验证程序的输入、读数及规则。
