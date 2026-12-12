# 收件和验签

每次正式尝试应留原件。以下 CLI 输入为经过研究计划核对的主卷首发索引。中断重试、异常和额外原件保留在独立档案中，不能用它们替换主卷的首答。每份索引只含同一模型、同一条件，文件名以该索引所在目录为基准。示例只展示一行，正式卷需要 100 行。

~~~json
{"manifest_sha256":"c1f63f3189c761f48018daa5912cfbd6caac8d36b8fbc4fc3f566853f0cffc8c","rows":[{"case_id":"F26A001","view":"native","provider":"astra","request":"first.json","receipt":"reply.sse"}]}
~~~

先按[主说明](README.md)在隔离裁判进程内执行 `prepare`。按[盲判程序](OPEN_GRADING.md)核对匿名材料。对本卷，完整的 100 条事实绑定在外置裁判册和 `facts_sha256`，待评子集由原始回执重新确定。明确弃答或空白终答按 0 分计，不向评审分发空白答卷。遇到未终结的请求、重复的服务端响应编号或不匹配的模型时不发表准确率。全部收件的所有回答均为空白或明确弃答时，判分计划置为 JSON null，签署列表为空数组，仍核验完整原生回执。

在裁判端保管 `review.json`，另存只含签署回执的 JSON 数组 `votes.json`。外部评审服务签署 `open_grade.signed_bytes(receipt)` 的结果，`signature` 为 64 字节 Ed25519 签名的小写十六进制表示。不得将私钥带入仓库、作答或判分进程。

赛前由独立管理方登记每位审核人的身份、分工与公钥。生成匿名计划后登记对应的审核计划摘要，封存 `trust.json` 并从独立记录取得其 SHA-256。格式示意见下。每个身份只使用一把公钥，管理方须核验不同身份确属不同人员。单靠签名不能核实组织关系或判断独立性。

~~~json
{"manifest_sha256":"冻结清单文件摘要","plan_sha256":"匿名计划内的 plan_sha256","provider":"astra","view":"native","reviewers":{"r1":{"public_hex":"登记的32字节公钥十六进制","slots":[1]},"r2":{"public_hex":"第二把公钥","slots":[2]},"r3":{"public_hex":"第三把公钥","slots":[3]}}}
~~~

使用 [cryptography 46.0.3 的 Ed25519 验证接口](https://cryptography.io/en/46.0.3/hazmat/primitives/asymmetric/ed25519/)核对公钥、席位和计划。公开出卷不需要该依赖。命令中的 `TRUST_SHA256` 用登记值替换。

~~~sh
python -m pip install -r field_round27/requirements-review.txt
python -X utf8 -B field_round27/grade_signed.py --provider astra --view native --receipts index.json --opening ../../judge/field27/opening.json --review review.json --votes votes.json --trust trust.json --trust-sha256 TRUST_SHA256
~~~

仅完整命中得 1 分。存在判读分歧时，`needs_third` 给出须由第三人处理的匿名编号和前两票摘要。第三人看不到旧判断，签署服务把两票摘要绑定到新回执。未判完时，准确率为 null。核对正式发布许可后方可公开模型成绩。原历史答帖的独立编码和正式受试模型的签署回执分开统计。
