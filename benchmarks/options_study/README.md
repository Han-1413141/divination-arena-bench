# 同一问题在不同选项位置上的准确率

同一个模型可能在只改变选项顺序时给出不同答案。这里保留原卷顺序作为主成绩，另外把原卷明确列出的选项轮换一遍，按模型当次看到的选项内容评分。题主给的实物位置、牌序、盘面、问题顺序和其他选项都照原卷。[Pezeshkpour 与 Hruschka，NAACL 2024](https://aclanthology.org/2024.findings-naacl.130/)

一个问题有五个选项，就有五个位置条件，每个选项恰好在每个位置出现一次。每次只轮换同案中的一个问题，其余问题仍可见，只有目标问题在这一轮计分。多问案例共用一份原序答卷。程序仅采用原题面已经列出候选、且本身有独立计分编号的问题。只有“是非”格式而未列选项的原问、自由陈述和互斥分支不进入此项比较。

## 出卷

从仓库根目录运行。冻结计划是组织者文件。受试者每次只接收指定单案的辅助题面；题目与历史排名的链接、其他条件和答案不提供给模型。正式尝试沿用单案独立进程、独立上下文、原始输入输出留存和研究端盲审。下列命令全部离线。

```powershell
python -B -m options_study inventory
python -B -m options_study describe --plan options_study/runes_example.json
python -B -m options_study paper --plan options_study/runes_example.json --run EV-EA6646BBC5/primary
python -B -m options_study paper --plan options_study/runes_example.json --run EV-EA6646BBC5/Q01/1
python -B -m options_study freeze --edition supplements/russian-physical-targets --out russian_positions.json
```

卢恩真实首饰题的三问各有 7、5、7 个选项。逐问换序需要一份原序和十六份换序案例题面，共涉及三个事实。示例计划保存案号、方法、分卷及每份实发题面的 SHA-256。可用重复的 `--case` 参数预先指定同一分卷中的案例。各模型使用同一份冻结计划，文件已存在时出卷命令拒绝覆盖。

## 计分

组织者保存完整的原始输入与每次尝试的输出，在收件、模型标识和盲审记录之外另行形成计分用 JSON。顶层 `plan_sha256` 取自 `describe`。`runs` 按作答编号索引，逐次给出实际的 `paper_sha256`、`status` 和以原问题编号为键的 `answers`。完整作答用 `completed`，服务端状态不明确用 `unknown`。模型给字母时按当次顺序解码，给文字时按原卷的内容规则判定。所有模型、首轮与补答分别归档，评分器不发请求。

```powershell
python -B -m options_study template --plan russian_positions.json
python -B -m options_study score --plan russian_positions.json --responses submissions.json --key D:/holder/holder_key.json
```

私有评分册与同目录的 `scorebook_nonce.bin` 须符合公开分卷的承诺。输出按术数分别给出三项成绩。

- **原序准确率**。原序答对的问题数除以固定问题数。
- **轮换平均准确率**。先算每道题在所有位置的正确比例，再按题等权平均。七选一问题与二选一问题各占一份权重。
- **所有位置均答对的准确率**。一个问题在每个位置均答对才得一分，除以固定问题数。

缺件、未送或未知回合存在时，受影响的准确率留空，并给出完成全部位置的题数。已收的弃答、格式无效和中断按原卷规则计零。若原判据要求人工复核，未解决项目继续留待裁定。供参考的等概率猜测值按每题恰有一个正确选项计算。位置轮换覆盖了每个选项所处的位置；选项多于两个时，它只取全部排列中的循环序列。
