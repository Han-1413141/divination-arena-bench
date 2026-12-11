# 离线出卷与评分

需要 Python 3.10 或更高版本，无需安装依赖、登录或联网。命令从仓库根目录运行。公开仓库只收录具备发行条件的题包，计数以本版清单为准。每题来自哪个来源、哪些资料可再发行，以发行版的数据说明为准。

```shell
python -B bench.py verify
python -B bench.py list --method liuyao
python -B bench.py paper --case CASE_ID
python -B bench.py lookup --case CASE_ID --section all
python -B -m unittest discover -s tests -p "test_*.py" -v
```

把 `CASE_ID` 替换为 `list` 输出的编号。`paper` 一次只导出该案的匿名编号、术数、完整题面及预排盘，问题和选项保持清单锁定的顺序。`lookup` 只能读取当前公开盘。六爻可用 `--section line --value 1` 查初爻，奇门可用 `--section palace --value 1` 查一宫，其他预排字段可用字段名查询。若题包含预先计算的 `lookup[section][value]`，优先返回其中的记录，空字符串对应未传值。盘上不存在的分区不会临时推算。

收卷方应为每个案例新建独立受试进程，只给这一份 `paper`，查盘回调固定当前案号；私有答案、出处索引、其他题包、网络及通用文件工具不得交给模型。此 CLI 没有模型连接，也不负责限制由调用方启动的任意进程。主办方应把输入输出、调用参数和返回、弃答、错误、中断等原件单独保存。

## 持有人评分

```shell
python -B bench.py score --method qimen --answers /private/submissions.json --key /private/key.json
python -B bench.py score --answers /private/submissions.json --key /private/key.json --decisions /private/decisions.json
```

三个输入均为 UTF-8 JSON。答卷、评分册及可选裁决文件的顶层字段 `manifest_sha256` 必须等于 `verify` 输出的清单文件 SHA-256。将真实答案和裁决原件保存在仓库之外。这里的“私有评分册”指答案数据，不是服务凭据、密码或加密私钥。

以下结构只说明接口。示例中的案例、问项和事实均为合成数据。

```json
{
  "manifest_sha256": "<本版清单文件的SHA-256>",
  "cases": {
    "SYN1": {
      "status": "completed",
      "answers": {"Q1":"B","Q2":"圆","Q3":{"形状":"方","颜色":"蓝"}}
    }
  }
}
```

评分册按 `cases[case_id][slot_id]` 保存规则。计分位来自公开清单的 `qids`。若未指定 `field`，读取与计分位同名的题面字段。

如评分册额外登记了原赛冠军在对应原问上的已核事实判定 `champion_hit`，可在评分命令中加 `--include-champion`。各术数分别报告有证据的题数、正确数及覆盖率，并列出材料相同、背景改写、答题方式改变等关系。冠军曾在原赛事实际作答。发行版有改写，其冠军参考值只表示原答对相同事实的命中情况。缺证用 `null`。

| 私有规则 | 判定 |
|---|---|
| `{"kind":"choice","expected":"甲类"}` | 字母先映射为该卷对应的选项内容，再与 `expected` 和可选的 `aliases` 比较。也可直接提交选项内容。 |
| `{"kind":"exact","expected":"-3","aliases":["负三"]}` | 仅按登记内容及同义项评分；规范化保留正负号和小数点。原题允许日期或单位换算时，持有人可预先登记等值表达，或采用下述专用裁决。 |
| `{"kind":"open","expected":"合成圆形","aliases":["圆"],"rejected":["三角形"]}` | 既有同义项判对，事先登记的反例判错，其他新说法待盲审。 |
| `{"kind":"all","parts":{"形状":{"expected":"方"},"颜色":{"expected":"蓝"}}}` | 多个必要组成部分同时正确才得一项。结构化答案缺项、添项或有一项错误都判错；整段自由回答需盲审。 |
| `recorded_time_prediction` | 单一应期。隔离规则给定 `month_ganzhi`、`day_ganzhi`、`civil_date`、`days_after_cast` 及 `expected`。支持单月、单日、月日合答和起卦后天数。多个不同候选按错，未能解释的自由措辞交双盲复核。 |
| `{"kind":"private"}` | 此项需要持有人的专用判分规则。非空答复保留待审，直到有两份符合要求的独立裁决。 |
| `{"kind":"calendar_day","expected":"2032-02-29","year":2032}` | 统一核对公历月日。可写中文数字，写年份时须匹配，区间与多日不算单日。 |
| `{"kind":"integer","expected":12,"units":["人"]}` | 精确整数，可写中文数字或登记的单位，含范围或其他含义的表述不直接命中。 |

有互斥后续题时，使用一个中性计分位，例如 `Q_BRANCH`。仅在隔离答案里登记应判的字段、路线及互斥关系。以下为合成路线，和任何公开比赛事实无关。

```json
{"kind":"choice","field":"Q6","when":{"Q4":"南线"},"exclusive_fields":["Q5","Q6"],"expected":"东站"}
```

评分时先将路线选项还原为原卷所指内容。路线选错，后续项为零；两条互斥后续都填，后续项也为零。决定路线的小问按其自身规则另计。两条原题均出现在题面，分母始终只含一个后续项。换序实验应另建清单并绑定新的文件摘要。

已经改写为开放作答的路线，可用 `requires_correct_slots` 指向先前的路线计分位。路线尚待盲审时，不提前将其后续项判对。两条后续的互斥规则仍然生效。

## 盲审与分组结果

裁决放在 `cases[case_id][slot_id]`。每项含 `answer_sha256`、`rule_sha256` 和 `reviews`。前者是该案例完整 `answers` 对象的摘要，后者是单项规则对象的摘要，计算前补齐默认 `field=slot_id`。摘要均以 UTF-8 JSON 的排序键、无缩进、无多余空格及保留 Unicode 字符形式计算；程序函数为 `bench.digest`。两份裁决各提供不同的 `reviewer`、`receipt_sha256`、布尔值 `hit` 与 `blinded=true`。只有同一答卷、同一规则上的两个独立且一致的意见才采用。离线程序检查这些绑定，裁决原件的真实性与独立性由持有人核验。用于自动化的完整合成例见 [测试文件](test_bench.py)。

结果的 `by_method` 分别列出六爻、奇门和占星；没有跨术数总分。每组包含案例数、原计分位数、状态、正确数及逐项判定。已完成组的准确率为正确数除以原计分位数。未出卷、缺答卷或提交状态未知会保留在分母，正式准确率显示 `null`；待盲审或盲审意见不一致时也显示 `null`。`confirmed_correct_over_all` 仅表示已确认正确数占本组全部机会的比例。明确弃答、拒答、格式无效及已经确认中断的尝试均保留在分母中按零分处理。
