# 知识卷收件和判分

每个索引限定一种术数、一个接口和首答。可只登记主卷，也可在主卷之外加入换序检查。所有路径以索引目录为基准。收件端保留原始请求、完整流式字节、工具及非文本返回、可见文字与错误、终止状态、HTTP 状态和用量。原始失败和补答不覆盖首答。鉴权头、密钥及服务端隐藏推理不进入档案。

```json
{
  "track": "knowledge",
  "manifest_sha256": "<sha256 of knowledge/edition4/manifest.json>",
  "method": "jinkoujue",
  "provider": "astra",
  "attempt": "first",
  "orders": ["main", "reordered"],
  "rows": [
    {
      "case_id": "KJK001", "order": "main",
      "request": "first/KJK001.json", "receipt": "first/KJK001.sse",
      "request_sha256": "<lowercase hex>", "receipt_sha256": "<lowercase hex>"
    }
  ]
}
```

`method` 取 `jinkoujue` 或 `wordtell`。受试接口标签 `astra` 绑定 gpt-6.2-astra/max，`step` 绑定 step-5/high。模型具体返回标识从原生回执核对。所有工具均离线运行，不发起计费请求。

```sh
python -X utf8 -B knowledge/edition4/score.py inventory --receipts /archive/index.json
python -X utf8 -B knowledge/edition4/score.py controls --opening /judge/knowledge4/opening.json
python -X utf8 -B knowledge/edition4/score.py signed --receipts /archive/index.json --opening /judge/knowledge4/opening.json --trust /review/trust.json --trust-sha256 TRUST_SHA256
```

## 盲签

正式使用前在外部登记两把不同的 Ed25519 验签公钥。授权人先对 H1 签字，收件人再对 H2 签字。验签配置的摘要须来自独立登记，发布前由负责人核对签署人及评分报告。配置文件只需 `h1_public_b64`、`h2_public_b64`、`h1_signature_b64`、`h2_signature_b64`，均为标准 Base64 编码。

H1 的签名对象包含 `track`、`version`、`manifest_sha256`、`method`、`provider`、`orders`、`attempt` 和 `gate`。取值与本版及索引一致，`gate` 取 `h1`。H2 将其改为 `h2` 并加入包含全部收件索引原始字节摘要的 `receipts_sha256`。使用 exam.canon 的 UTF-8 JSON，键按字典序、紧凑分隔、保留非 ASCII 字符，末尾一个 LF。私钥始终由外部署名者保管。脚本只做验签，未实现账户授权、计费和派题。

离线 `diagnostic` 用于持有封存答案的内部核对。该命令不验签，不作为正式成绩。公开验证使用合成响应。正式结果须经独立发布确认。

## 分母

- 按冻结总题数计算。一次明确选择对应的选项内容正确得 1，错误、拒答、弃答、无效格式或空答均为 0。可接受选项字母、完整原文，或只包含一个 choice 字段的 JSON。换序后映射到相同内容再核对。
- 字节不符、重复回执、错误模型、非预期工具调用、流中断、未提交、未知终态都会阻止该组出分。未明确受理的请求不再次提交。
- 逐题准确率为主。证据组等权准确率先在组内算平均，再在组间等权平均。每组一题用固定版本和题号的 SHA-256 排序取第一条。换序一致率只用两次均作出有效选择的配对，同时报有效对数及两次都答对占全部主卷的比例。


`by_source` 按具体转录页统计，`by_book` 合并同一著作的不同卷页。每个批次的方法分开报告。《艺术典》卷七百四十七与七百四十八只在 `by_source` 拆开。每次仅发单题。不得把同一来源组的例题、同案改写和标准解放在另一题的对话里。
