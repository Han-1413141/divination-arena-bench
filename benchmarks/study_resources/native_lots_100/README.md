# 中文庙签百题

从 131 宗现代中文庙签原案中冻结 100 宗，含 62 宗先发问后回报、38 宗回顾。100 宗共有 95 个已知匿名分组。来源按第 7、8、17、21、24、25 批依次为 6、6、12、18、12、46 宗。剩下 31 宗保留为候选。日本御神签、诸葛神数和吕祖太极生生神数单列。

[候选池与原文定位](sources.json)记录全部 131 宗的提问、回报链接、分层、分组及入选状态。分层先取有原问和回报的案例，再取回顾，事后限定不同事实或期限的改问题排在最后。层内按 `SHA256("native-lots-100-v1|" + case_id)` 排序。选取不读取正误或历史命中情况。第 7 批的原诗从原版独立查表取回。第 8 批第一案按相同签系的通行文本对照，未取得当年原图逐字版本。已知的同人事件在区间估计时应按组处理，无法确认跨站账号是否为同一人。

## 同卷条件

| 条件 | 提供资料 | 作用 |
|---|---|---|
| `native` | 题干、选项、签系、编号、原句、逐句白话、关键词及可核的编号校验 | 主成绩 |
| `verse_only` | 同案原签和题面，不附逐句白话 | 衡量辅助解释的影响 |
| `question_only` | 同一问题和选项，去掉签盘和解说，保留题干原有问事背景 | 检查能从情境及选项猜对多少 |

每次只答实际发生了什么。88 宗一支、10 宗两支、1 宗三支、1 宗八支，共 119 支，按原句完全一致合并后有 83 种诗文。相同原句查同一张[逐句释义表](../../../questions/25/lines.json)。同一事件连求多签也只判一次。四句相同的不同问事不会合并成一个事件。

56 道二选、40 道三选、4 道四选。逐题均匀随机选择的期望准确率为 42.33%。按选项数分层平衡正确位置，同一事件三个条件的选项和顺序相同。换序全部循环移位。原序每个条件的分母均为 100，按选项内容判分。弃答和无效为零，未知或不齐时不报完整准确率。原序、换序和三种条件各自统计。配对差值按同一百宗上主卷准确率减对照准确率计算，少一宗也不公布全卷差值。

[与第 25 批的交集](overlap.json)有 46 宗，75 组题面连顺序和请求字节都相同。若同时使用两个发行包，合计 179 个不同现代事件，每个模型 775 个不同请求。不得以新增题卷为由重发已提交或受理未知的请求。相同请求在兼容的盲测计划中复用原始回执时要标明原始出处，不作为独立复测。与前五个来源批次同样存在重合，跨批比较先按事件和请求指纹核查。

## 命令

从仓库根目录用 Python 3.12 或 3.13 标准库运行。公开验收使用合成回执。预算、送审和正式运行另行登记。

```powershell
python -X utf8 -B study_resources/native_lots_100/verify.py
python -X utf8 -B study_resources/native_lots_100/exam.py paper --case F21O012
python -X utf8 -B study_resources/native_lots_100/exam.py lookup --case F21O012
python -X utf8 -B study_resources/native_lots_100/exam.py paper --case F21O012 --view verse_only
python -X utf8 -B study_resources/native_lots_100/exam.py paper --case F21O012 --view question_only --order reordered
python -X utf8 -B study_resources/native_lots_100/exam.py request --case F21O012 --provider step --out step-input.json
```

裁判专用命令如下。公开仓库只有承诺摘要，不含评分册或身份映射。

```powershell
python -X utf8 -B study_resources/native_lots_100/verify.py --opening ../../judge/lots100/opening.json
python -X utf8 -B study_resources/native_lots_100/exam.py score --case F21O012 --answer A --opening ../../judge/lots100/opening.json
python -X utf8 -B study_resources/native_lots_100/exam.py summary --receipts index.json --opening ../../judge/lots100/opening.json
```

每个案号、条件、顺序和模型独立进程，只发该份用户消息。不得联网、检索同源网页、调用其他工具或延续对话。逐次保留请求和原生回执。计划中 `astra` 对应 `gpt-6.2-astra/max`，`step` 对应 `step-5/high`。1200 个请求摘要是完整实验设计。实际回收以归档的服务商记录为准。

[来源与许可](../../../questions/25/RIGHTS.md) · [第 7 批原签版本](../../../questions/07/oracles/LOT_SOURCES.md) · [第 8 批原签版本](../../../questions/08/oracles/README.md) · [第 17 批](../../../questions/17/) · [第 21 批](../../../questions/21/) · [第 24 批](../../../questions/24/)
