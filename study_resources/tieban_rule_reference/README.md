# 铁板神数的六门取号与证据

本模块为 `TransformerShenShu` 的 `nineteen_lut_v1` 软件规则排出八刻候选。它新增了由年、月二柱生成八组条号、用四项六亲观测选择一组的功能。旧版田园派只计算第一数，心易派入口要求录入原件里的八个卦，邵子入口使用父母生产年龄。本模块不混用这些版本的条号、刻数或条文。

**本项目可计真人断事题 0 道，模型准确率和冠军准确率均无。** 一份既有档案可排候选。软件规则与公开合成标签的对照另存于[规则结果](rule_check.json)。

## 原站、算法与授权

用户给出的[原项目](https://github.com/hairen-org/TransformerShenShu)仍有检索缓存。这次直接请求 GitHub 项目和原权重发行接口均得到 404。实际可下载的是[同名公开副本](https://github.com/luluxinxin-love/TransformerShenShu/tree/a557e1e1e3a9ec790f9e0893c0608a7ed163be9e)。其文档保留了原账号的下载链接。GitHub 未把该仓库标为原项目的 fork，副本的 Releases 为空。所有实核的文件已固定到同一提交，并将原始字节与 Git blob 对照，见[逐文件依据](sources.json)。

取号采用[该项目 README 第 1.4 节](https://github.com/luluxinxin-love/TransformerShenShu/blob/a557e1e1e3a9ec790f9e0893c0608a7ed163be9e/README.md)。年、月二柱起上下卦，由互卦求基本数；八刻之间相差 1327，超界按该版循环。六门按选中刻及后续五个候选依序取号。该规则的明确出处是这个现代软件项目，未取得古籍原页证明整套系数、选刻权重和六门顺序属于某一古传流派。程序标识含模板名和提交号。日、时两柱提供时校验干支关系，但不改变本版条号。程序只接收已确定的柱，不另作时区或真太阳时推定。

[上游许可](https://github.com/luluxinxin-love/TransformerShenShu/blob/a557e1e1e3a9ec790f9e0893c0608a7ed163be9e/LICENSE)和 README 许可节将代码列为 MIT，明确排除第三方条文库及古籍内容。本模块按公式独立实现，附[上游 MIT 声明](UPSTREAM-MIT.txt)。未分发条文、1,000 行样本中的命书、模型权重或私有数据。原作者称完整条文库、数据生成脚本和训练/验证数组未入库，此次固定提交的文件树与该描述一致。没有校验或调用上游权重。

## 42M 与 99.87% 各自计什么

| 项目 | 可核结果 |
|---|---|
| 训练数据规模 | 作者称用独立采样的四柱、性别和亲属字段生成 4,200 万行训练池，另外生成 50 万行验证池。条号由程序生成，没有真实个案揭晓。参数为 21,096,520 个。 |
| 验证分母 | 评测代码先对每行六个条号分别判相等，最后按样本数加权平均。按作者公布的 50 万行计算，是 **300 万次条号判断**。按年月柱组合划分训练和验证集。模型在评测模式使用自己预测的刻。 |
| 原报准确率 | 训练摘要报告全验证集平均 `0.9987483369598389`，即 99.8748%。固定仓库没有完整验证集、逐行验证回执或权重文件，这个数记录为作者报告。 |
| 训练量的边界 | 日志到 15,000 步。默认配置每批 32 行，代码每次读取一批就把步数加一。若未另行覆盖配置，约处理 48 万行次。完整运行参数未随权重在本副本取得，不能由 4,200 万行的池容量推出逐行均已训练。 |
| 本项目离线复算 | 原样本实际 **1,000 行**。卦、基本数、八个候选、六亲选刻、六门有序输出分别在 1,000/1,000 行一致，逐门数字合计 6,000/6,000。这里没有模型推理。 |

[数据说明](https://github.com/luluxinxin-love/TransformerShenShu/blob/a557e1e1e3a9ec790f9e0893c0608a7ed163be9e/docs/DATA.md) · [作者训练摘要](https://github.com/luluxinxin-love/TransformerShenShu/blob/a557e1e1e3a9ec790f9e0893c0608a7ed163be9e/artifacts/Shenshu-42M-v1/train_summary.json) · [评测分母的代码](https://github.com/luluxinxin-love/TransformerShenShu/blob/a557e1e1e3a9ec790f9e0893c0608a7ed163be9e/src/transformer_shenshu/train/train.py)

按固定规则穷举 60×60 种年月组合及每组八个刻值，只有 **32 个不同基本数、256 组不同六门有序输出、256 个不同条号**。只保留五虎遁允许的 720 种年月组合，三个数字均相同。1,000 行公开样本已出现 251 组不同输出。样本中 208 行符合五虎遁，185 行符合五鼠遁，两个条件都满足的有 42 行。通过这两项只是必要条件，不能据此恢复该人的公历生日。

## 六亲考刻与真实资料迁移

输入只接受有来源编号、可用时点和截止时点的资料。考刻的四项是父亲生肖、母亲生肖、不含本人的兄弟人数（原软件接受 0 至 5）和配偶生肖。子女人数、本人性别、日柱和时柱不参与这个模板的六门取号。生肖从鼠到猪按 0 至 11 计算。四项齐全才选刻；任何一项缺失，保留八组条件结果。六门的父母、婚姻等名称是有序索引，不提供对应事实的独立证明。此模块不能接收答案，也不提供按六亲打分的入口。

已有 `iw2-4c91` 为公开人物历史开发例。[原作者所记的四柱](https://thayungkhiem.vn/en/bai-viet/bruce-lee-through-six-classical-lenses)可以作为程序输入。沿用旧案号，年、月起得基本数 **8211** 和八个候选，四项六亲资料均未登记，不选刻、不生成断语。观察时间用于标明本地资料已可用的时点，属于回顾材料。该例容易识别身份，不进入正式测试。[匿名输入](observed_case.json) · [计算输出](observed_case_chart.json)

另一份[题主三次考刻的第一人称回忆](https://books.plb.com.tw/bookwebd/77)涉及同一个人。出生日期只写到农历十月下旬，部分亲属事实和以往经历都曾用于挑刻。未收作本方法的新题。香港赛事旧档没有可归属这套软件规则的盲答、义项和冠军准确率，本次也没有读取综合八字题。

## 离线复现

Python 3.10 或更新版本即可运行。所有命令只读，依赖为标准库。脚本可从任意目录按实际路径运行。

```powershell
python -I -X utf8 -B calculate.py observed_case.json
python -I -X utf8 -B audit_labels.py
python -I -X utf8 -B verify.py
```

研究者若已保存[固定版本的公开软件样本](https://github.com/luluxinxin-love/TransformerShenShu/blob/a557e1e1e3a9ec790f9e0893c0608a7ed163be9e/data/processed/shenshu_42m_v1_sample/sample.jsonl)，可另行运行 `python -I -X utf8 -B verify.py --sample <本地 sample.jsonl>`。脚本核对原文件字节指纹后，只由输入字段重新计算并比较数字，不搬运或输出命书文字。
