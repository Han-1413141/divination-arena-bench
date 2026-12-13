# 排盘和辅助查表

程序按每道题可核到的原始信息排盘。缺少时刻、地点、抽牌顺序或原报数时，处理方式见分卷中的参数说明。提供给模型的盘面和参考表不能使用事后反馈。

| 用途 | 查看内容 |
| --- | --- |
| 查找程序与输入格式 | [排盘接口](../docs/CHART_CLI.md) · [术数分组](method_support/术数分组目录.md) |
| 读取卦爻、转宫和传统表值 | [排盘插件](chart_plugins/) · [灵棋](chart_plugins/lingqi/) · [规则核对](rules/) |
| 查询牌义、引申义及牌系边界 | [牌义资料](reference_cards/) · [塔罗百题](../benchmarks/study_resources/native_tarot_100/) |
| 比较同题不同盘面 | [同案迁移说明](../docs/CHART_TRANSFERS.md) · [KP 与西洋、印度卜问](../questions/44/) |

```sh
python -X utf8 -B bench.py run questions/44/plates.py --case P079B2D --body Moon
python -X utf8 -B bench.py run questions/44/plates.py --case P079B2D --view prashna --house 2
```

[查看题库](../questions/) · [如何运行旧卷](../evaluation/) · [主目录](../)
