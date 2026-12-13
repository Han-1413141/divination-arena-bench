# 单案图文输入

图像条件使用 PNG。原赛两个挡图都是纯色，PNG 解码像素与原展示图相同。图像条件只用图呈现遮盖。文字条件把同一图的长宽及 RGB 作为文字给出，另计条件。两者均提供原始抽牌顺序及托特牌参考，只需选择实际结果。A/B 只改变选择项位置。[托特参考](../../../charts/reference_cards/README.md)

从完整仓库根目录使用 Python 3.10 或更新版本。以下命令只在本地写入恰好一题的请求与原输入，目录必须尚不存在。

~~~powershell
python -X utf8 -B field_round9/tarot_competition/material.py verify
python -X utf8 -B field_round9/tarot_competition/material.py request --case D09-F8D1 --form A --stimulus image --api-format responses --model gpt-6.2-astra --effort max --out <本地单案目录>
python -X utf8 -B field_round9/tarot_competition/material.py request --case D09-F8D1 --form A --stimulus image --api-format chat-completions --model step-5 --effort high --out <另一目录>
~~~

图像请求包含单条用户消息、当前案文本和所选 PNG 的 data URL。文字请求只有单条用户文本。输出目录保留 request.json、input.txt、用到的 cover.png、各文件 SHA-256 和所选案号。工具不取凭据或派发请求。厂商模型和部署是否能接受相应输入，仍须以研究账户的官方运行回执确认。[OpenAI 图像格式](https://developers.openai.com/api/docs/guides/images-vision) · [StepFun 图像示例](https://platform.stepfun.ai/cookbook/step-5-vision-structured)

按照冻结的试卷执行匹配模型比较。给模型的 body 只含当前案的用户消息。真实作答时由既有采集程序分案保留原始请求、回执、文字、非文本、错误及中断。源站与赛后结果仍在开启文件之外单独持有。现有验证覆盖两种请求形状下的 16 个组合，实际网络送测次数为零。
