# 现代实占第六批

第六批有 16 个独立事件。按西洋卜问、牌占和大六壬三个目录发布，牌占含塔罗和 Kipper。

| 分组参数 | 事件 | 可比较的历史人答 |
|---|---:|---|
| western_horary | 8 | 仅一案有揭晓前明确人答，命中 0/1。另六案是档案回顾，一案使用原 KP 起盘时地重排西洋盘。 |
| cards | 6 | 五道塔罗、一件 Kipper。现存答复缺少同盘、同问题和同选项条件。 |
| daliuren | 2 | 普通论坛答复命中 1/2。原答手可见本卷隐去的资料，作为参考。 |

两种选项顺序只改变选项排列。西洋卷和大六壬由本入口换序，牌占沿用冻结的 A、B 卷。用 list 查看案号、盘所在文件、分卷原始摘要和已有来源分层；受试只读取单案输出。公开试卷里的研究改写题与事实依据由各原卷说明。没有同题冠军。

## 安装及使用

[安装清单](INSTALL_FILES.json)绑定三组盘面、原问和文字说明的文件指纹。[题源与许可](RIGHTS.md)说明可使用的原始观测。发布仓库已装好，在 `field_round6` 中运行下列命令。Python 3.10 以上，无需联网。

~~~powershell
python -X utf8 -B exam.py verify
python -X utf8 -B exam.py groups
python -X utf8 -B exam.py list --group cards
python -X utf8 -B exam.py paper --group western_horary --case H06ED903 --order rotate
python -X utf8 -B exam.py lookup --group daliuren --case F06-LR-001 --pointer /chart/四柱/0
~~~

lookup 默认返回指定案的整张盘，可用 RFC 6901 从该案 JSON 查询字段。斜线和波浪号分别写成 `~1` 和 `~0`。安装前可在相邻三个来源目录仍在时运行 `python -X utf8 -B exam.py --source-mode verify`。各组的评分命令和外置答案承诺见 [西洋卜问](western_horary/)、[大六壬](daliuren/)及[塔罗和 Kipper](cards/)。牌占的原帖索引依原组白名单安排在收卷后公开。

