# 波兰塔罗开放事实题的盲判

主持人揭晓的事实是核对依据。每题事先写清完整命中所需的细节、部分命中的最低条件、同义说法和冲突答案的处理方法。人的原答和模型回答共用这份判据。主持人评奖、论坛投票和原作者自评均不参与判定。

## 冻结与匿名化

1. 整理员为每个事件分配一个稳定的 `case_id`。在收集本次受试回答和开始判读前，保存 `cases` 和 `freeze_cases(cases)` 返回的 SHA-256。每项仅含 `case_id`、`question`、`fact`、`criterion` 四个非空字符串。将摘要和时间登记在独立的只读记录中。摘要本身无法证明冻结时间。历史人答已经公开时，记录整理员在写判据前是否见过原答。
2. 原件与匿名副本分开保管。整理员逐项清除题面、事实、判据和答文中的昵称、签名、模型自称、来源链接、奖项和引用他人答卷的标记。保留原有预测、否定、备选说法和不确定程度，按同一规则处理两组。另由一人核对匿名副本。程序只能拦截部分常见标记，无法识别全部自然语言身份线索。有泄露风险时先退回整理员，暂停分发。冻结后若须更改题面或判据，应另存新版本并重新登记。
3. `rows` 为 `list[dict]`。每项在上述四字段上增加全局唯一的内部 `answer_id` 和匿名回答 `text`，六字段都用非空字符串。只传这六个字段。事件集合须与已登记的冻结版本完全相同。同一事件的四字段应逐字一致。先与预定答卷清单核对，缺失、空答和传输故障在收件表中独立列出，不能只选已收部分报告全场成绩。

```python
from field_round27 import open_grade

frozen_sha256 = open_grade.freeze_cases(cases)
```

收件后从独立记录读取原先的 `frozen_sha256`。不要在收件时根据传入答卷重算并替换它。

```python
plan = open_grade.prepare(rows, frozen_sha256)
queue = open_grade.packets(plan)
progress = open_grade.grade(plan, [])
```

`plan` 是私有 JSON 数据，含原始编号映射。只生成一次，保存原件并独立登记 `plan_sha256`。恢复时核对两个外部摘要，再加载同一份计划。重新生成会改变随机编号，旧回执随之失效。程序按事件和回答去重，回答采用 Unicode NFC、去除首尾空白、连续空白合为一个空格。大小写和标点保留，跨事件分别判读。

## 分发与回执

每次调用 `packets(plan)` 均随机排序。字典键 `blind_id` 是调度用的随机编号。评审界面只显示 `queue[blind_id]` 的四个值，即题目 `question`、事实 `fact`、判据 `criterion` 和匿名回答 `text`。禁止分发计划、映射、重复次数、其他人的判读和汇总结果。两名初审人分别独立提交，互相看不到结果。外部系统要控制访问、锁定首次提交、检查利益冲突，并记录操作时间。

```python
receipt = open_grade.make_receipt(
    plan, blind_id, slot, reviewer_id, label, reason
)
payload = open_grade.signed_bytes(receipt)
```

`slot` 为整数 1 或 2。`label` 为 `hit`、`partial` 或 `miss`，依次表示完整命中、部分命中、未命中。`reason` 写清对应事实及判据，不能为空。回执绑定计划摘要、随机编号、四字段材料摘要、席位、人员、标签、理由和前两份判读的摘要。`signed_bytes` 返回固定顺序的 UTF-8 JSON 字节，含内容摘要。签名服务应核对评审实际看到的四字段与回执中 `packet_sha256` 一致，并让本人确认提交的标签和理由。

外部签名系统对 `payload` 签名，将凭证以非空字符串附在 `receipt['signature']`。私钥只留在外部签名系统。本模块不访问任何密钥。`verify(payload, signature)` 必须按已登记的可信身份、公钥、任务、席位和授权范围验签，成功返回该自然人的唯一规范标识，失败返回 `None` 或抛出异常。一个人多个账号须映射到同一身份。直接返回回执自填的 `reviewer_id`、仅核对摘要、使用测试桩均无法证明身份或独立性。有回执而缺少验签函数或签名时，程序拒绝判分。

```python
progress = open_grade.grade(plan, receipts, verify)
for blind_id, prior in progress['needs_third'].items():
    packet = queue[blind_id]
```

初审一致时直接采用该标签。分歧时将同一匿名材料交给另一位评审，仍只显示四个值。第三人独立裁决，可选三种标签中的任意一种。调度程序把 `prior` 传给 `make_receipt(plan, blind_id, 3, reviewer_id, label, reason, prior)`，按相同流程签名。把第三份回执追加到原两份回执，再用全部回执调用 `grade`。同一材料重复席位、人员重复、无分歧却提交第三份、前两份内容失配都会触发错误。每次汇总都从外部只追加档案取得全部回执，避免漏交或选择性替换。

## 成绩解释

`results[answer_id]` 含 `status`、`label`、`correct`。`pending` 表示初审不足两份，`needs_third` 表示等待裁决，两种状态的标签和正误均为 `None`。`agreed` 表示初审一致，`adjudicated` 表示第三人已裁决。仅 `hit` 计为正确。完全相同的回答只判一次，结果映射到每份原始答卷。

顶层 `unique_packets` 为去重后的材料数，`pending` 为尚无最终标签的原始答卷数。任何一份待判时 `accuracy` 为 `None`。全数完成后，`accuracy` 是正确答卷数除以本计划的原始答卷数，范围为 0 至 1。分组比较在锁定判读并核对完整收件表后进行，由保管映射的人员恢复组别并单列各组分母。重复回答共享一次判定，统计不确定性时按事件处理相关性。

## 离线自检

在发布目录运行 `python -B field_round27/check_open.py`。使用 Python 3.12 标准库、虚构事件和内存中的模拟凭证。测试不读取正式答卷、不连接模型。正式身份核验和签名服务需由研究组织方另行接入。
