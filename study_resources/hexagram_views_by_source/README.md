# 同一原题的五种术数盘

这套附加题面沿用 **26 场原案、29 个原问**，提供 **84 个方法与问题的组合**。方法之间共用相同的问事结果。原卷中的计分项、冠军人数及冠军成绩均未增加；本包没有模型实测成绩。

| 题组 | 原案 / 原问 | 小成图 | 焦氏易林 | 梅花单动爻 | 梅花年月日时 | 小六壬 |
|---|---:|---:|---:|---:|---:|---:|
| 日本 field03 日常事实 | 14 / 16 | 16 | 16 | 14 | 0 | 0 |
| 日本 field03 随机抽选 | 2 / 3 | 3 | 3 | 3 | 0 | 0 |
| 日本 field-v0.2.0 | 8 / 8 | 8 | 8 | 7 | 0 | 0 |
| 天机 field03 失物 | 2 / 2 | 2 | 2 | 0 | 1 | 1 |
| 合计 | **26 / 29** | **29** | **29** | **24** | **1** | **1** |

表中五法均按问题数计数。按场计数依次为 26、26、21、1、1。不同术数分别报告准确率；同一原问在两法都具备输入时，可作为配对比较。原案内多问一并出卷，同一主持人、同一讨论串及同题复用关系见[研究员索引](researcher/source_index.json)。这个索引保留可核的来源组，跨版本未确定的主持人身份不合并。

## 模型实际获得什么

- **小成图**给出本、变上下卦及互卦所入的八宫、每宫天地盘和正推路径。中宫留空。
- **焦氏易林**给出本卦、之卦、文王卦序、本篇原栏、原印栏题、林辞及底本夹注。31 栏录文含 29 个计分问题和另 2 个旧卷随附的非计分卦。旧社区卷 65 栏中只包含本次 29 个计分栏中的 1 栏；余下 28 栏都从四卷固定底本校出。原文没有因问事结果而选改。
- **单动爻梅花**只用于原卦恰有一爻发动的整场，给出体用、互卦、变用和五行关系。日本题未记录可核月建，月气留空。
- **时间梅花和小六壬**仅用于天机第 19 期第三问。原图同时保留起卦公历、农历月日和时支。梅花盘给出月日时取数和体用，小六壬给出月、日、时三宫。天机第 25 期图上日期遮盖；所有日本读者回帖时间均未用于起时间盘。

[原始观测](researcher/observations.json)分开列出赛前记录和程序推得的之卦或动爻。日本 field-v0.2.0 一宗原卷另带两个字典附问及其卦，仍随原场显示，不另计分。该版少数历史题面还提到赛前其他读者的猜测，按原卷保留。在天机视图中，六爻分析表由目标方法盘替换，题干、应答字段和可用历日保持原条件。经文、旧帖和比赛原图的使用范围见[权利及来源](RIGHTS.md)。

## 离线出卷、查盘和计分

复制整个目录，使用 Python 3.10 或更新版本，无须安装第三方库或联网。日本 field03 有历史顺序 source、冻结主卷 A 及单独的换序卷 B，默认 main 对日本 field03 取 A。其他两组沿用已冻结的原顺序 source。一个独立被试进程只收一个案的单一术数，通过指定的当案查盘命令获取资料。

```powershell
python -B exam.py counts
python -B exam.py paper --case JE-A4827D01 --method yilin --variant A
python -B exam.py lookup --case JE-A4827D01 --method yilin --question Q1 --section passage
python -B exam.py lookup --case JE-A4827D01 --method xiaochengtu --question Q2 --section palace --value 9
python -B exam.py lookup --case JE-A4827D01 --method meihua_single --question Q1 --section roles
python -B exam.py paper --case TC0E7BBA1F89D3 --method meihua_time
python -B exam.py lookup --case TC0E7BBA1F89D3 --method xiaoliuren --question TC0E7BBA1F89D3Q --section time
python -B exam.py export-native submission.json
python -B verify.py
```

答卷保存字段 `case_id`、`variant`、`method`、`paper_sha256`、`answers`；`answers` 以原问 ID 为键，并按原题要求提交选项文字或分字段答案。[`paper_hashes.json`](paper_hashes.json)列出每份固定题面的内容摘要。若提交字母，转换程序先按所答卷序换回原选项内容。输出可送入相应来源卷的隔离评分器，继续使用原问题的事实答案；按同一来源清单与同一方法合并各案后，再报告整组得分。此处不发答案键，也不将原比赛成绩记为换盘成绩。

[验证记录](validation.json)覆盖全部 84 个方法与问题组合、167 份带正式或换序条件的案例题面和对应答卷格式转换。验证使用测试占位答案，未调用模型。计分时一个测试条件只使用其指定卷序，不能把 167 份当成 167 次独立试题。

## 从公开 Git 版本重建

公开仓库的 [0f5383a7 提交](https://github.com/Han-1413141/divination-arena-bench/tree/0f5383a7e7e78fa9d25cdfb8ab3056ee3bef5a78) 含全部重建输入。从本附卷目录执行以下命令，`--repo` 指向该提交或保留相同源文件的后续检出。也可以把本模块下载到公开仓库之外单独运行。

```powershell
python -B rebuild.py --repo <公开仓库根目录> --check
python -B rebuild.py --repo <公开仓库根目录> --output <新建或空目录>
python -B verify.py --repo <公开仓库根目录>
```

第一条命令在临时空目录重建 33 个数据文件，并逐字节核对本附卷冻结的文件。第二条只向空目录写入新结果，不修改原卷；第三条复核源题、公开卦盘、四卷原文、查盘结果、冻结顺序及答卷转换。三个命令都不联网，无须密钥、私有研究目录、原答案或第三方 Python 包。

原题来自 `field_round3/tianji`、`field_round3/japan` 和 `field_followups/japan`。四卷《焦氏易林》在 `raw_data/field_sources/reference_texts/yilin`。社区卷中的 `community_cases/engine/yi_rules.py` 用于核对规则版本，`community_cases/raw/yilin_passages.json` 仅用于核对旧版已收栏数。公开构建从四卷录文直接选栏，核对卷级摘要、原印题和逐行见证。初次研究另与本地 4096 栏索引对读；这个派生索引不是复现依赖。

[纯公开输入重建回执](public_rebuild.json)记录了一次从 GitHub 固定提交下载的实测。在隔离的空目录中只放入公开源文件与五个程序文件，重新生成的 26 个案例文件、题目清单、两个研究索引、林辞词典、分组计数、冻结题面摘要与验证记录共 33 个文件，均与发行数据逐字节一致。为兼容已发表摘要，生成器明确使用该冻结版 JSON 的 UTF-8 和 CRLF 换行。

原研究目录仍可通过 `python -B rebuild.py <研究项目根目录> --check` 核验。
