# 公开的排盘与原始观测工具

本目录对照旧工具的 68 个方法标识，提供其中 51 个可单独调用的入口。其中 24 个计算所列版本的盘，15 个计算特定部件，12 个核对并整理赛前实物、牌阵或其他原始记录。每个方法的输入、版本范围和可查来源见[公开清单](public_registry.json)。清单另列 17 个没有在本目录发行的方法及原因。这里统计工具入口，赛事试题数、实测覆盖率和断事正确率按相应分卷计算。

## 运行

在仓库根目录使用 Python 3.10 或更新版本运行。公历、节气及九星的部分入口使用固定版本的历算依赖。要复现完整的 51 项验证，先安装依赖。

```shell
python -m pip install -r chart_plugins/requirements.txt
python -B -m chart_plugins list
python -B -m chart_plugins build --method jiaobei --input observation.json
python -B -m chart_plugins verify
```

例如，`observation.json` 可以保存两次筊杯的实见朝向。

```json
{"upward_faces":[["flat","convex"],["flat","flat"]]}
```

第一投是一平一凸，输出圣筊。第二投两面皆平，输出笑筊。原始问题使用同一术数时，可用 `from chart_plugins import build` 后调用 `build("jiaobei", observation)`。返回的 `chart` 是盘面或整理后的记录，`level` 说明支持范围。工具本身离线工作，不生成抽签、投掷、看图或测向记录。[筊杯馆藏记录](https://collections.nmth.gov.tw/CollectionContent.aspx?RNO=2004.025.0955&a=132)

| 清单分级 | 数量 | 适用范围 |
| --- | ---: | --- |
| `computed` | 24 | 从给定观测按注明版本计算，例如纳甲、大六壬四课三传、奇门局盘、权重表和区域历日。 |
| `partial` | 15 | 计算可靠的特定部分，例如伊法双列签形、五兆原支的五乡生克、太玄首序、易林篇栏和现场地形的相对方位。 |
| `recorded` | 12 | 核对并整理已经观察到的原牌、签文、灼兆、梦境或图像标注，保留原顺序和缺项。 |

[测试向量](vectors.json)为每个入口提供具体的合法和非法输入。合法向量逐字段比较预期结果，非法向量包含无效的方位界线、历法、投掷次数、牌组或其他错项。图像向量用合成坐标和示意摘要，用户需要依靠图像作答时，应另行提供获准使用的原图。机构公开的历日、古籍取数例、合成结构例的性质均在向量中注明。排盘验证所测的是程序能否复现这些规则。

## 来源与发布条件

本目录沿用项目所写的程序，保留规则所需的名称、数字和运算。各方法链接只作出处，公开仓库的其他代码与数据按[整库权利说明](../LICENSE.md)使用。六爻卦画、小成图、梅花和易林篇栏复用同仓库的[已发行规则](../rules/README.md)。本目录不包含任何分卷答案、参赛者作答、原帖剪贴、赛事图像或私人观测。

称骨只随附明确许可的数字部分，来源、改动和 Apache-2.0 许可见[第三方材料说明](third_party/README.md)。历算库 `lunar_python==1.4.8` 采用 MIT 许可，由使用者安装。[lunar-python 项目许可](https://github.com/6tail/lunar-python/blob/master/LICENSE)

多种方法可以共用日期，实物占法还需要各自的原始观察。六爻采用等效爻值或事前所载卦盘，塔罗采用原来实际出现的牌，堪舆测量采用原案所用北向基准。跨术数成绩应在具备各自资料的同题样本上分别计算。
