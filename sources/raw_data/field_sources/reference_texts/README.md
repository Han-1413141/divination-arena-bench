# 查盘采用的原版经文

[逐文件来源、许可、长度与 SHA-256](files.json)。本目录共 68 个源文本、380,498 字节。这些文本解释给模型提供的卦辞、爻辞及林辞；其中没有新增断事案例。

| 原始来源 | 公开内容 | 与当前盘面的核对 |
|---|---|---|
| [中文维基文库《周易》贡献者](https://zh.wikisource.org/wiki/周易)，原作属公版，现代校录按 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | [64 个页面修订的原始 wikitext](zhouyi/)。文件名是 MediaWiki 修订号。保留 API 返回的完整主内容栏，按 UTF-8 编码，无增删、无换行规范化。清单每项均列出旧版本永久地址，从原页历史可查贡献者。 | 与已发行的[64 卦修订和摘要](../../../../questions/community/raw/zhouyi_revisions.json)逐页相符。使用的清理、选读和标点规则仍见原卷。 |
| [Kanseki Repository 及 KR3g0029 录入者](https://github.com/kanripo/KR3g0029/tree/764e995ce74aa249081918ca1b0c23bbca62bec8)，[发布机构许可声明](https://github.com/kanripo)，[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | [《焦氏易林》卷一至卷四](yilin/)，文渊阁《四库全书》本，旧题汉焦赣撰。四个完整 Git blob 原样提供，不含未用于查盘的卷前文件。 | 对照 Git 对象和冻结卷的卷级摘要。[所用 65 栏](../../../../questions/community/raw/yilin_passages.json)逐栏核到对应行，保留原夹注与页码标记。 |

[离线检查](../verify.py)不联网。需独立重新从原站取数时，在完整 Git 仓库执行 `python -X utf8 -B raw_data/field_sources/reference_texts/recover.py`。恢复程序只接收冻结清单中摘要一致的文本。新取证时应在干净检出中操作。
