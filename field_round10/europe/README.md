# Vera Sibilla 单案试卷

本卷含一宗真实问事。A、B 两式共用相同题干和从左至右的三张原牌，只交换选项，统计时按一个事件计算。题面仅给事前情境。作答时输出所选选项的文字。牌义助查提供一般解释，对存在分歧的逆位保留不同读法。

运行环境为 Python 3.10 或以上，仅用标准库。

```text
python -B case_cli.py verify
python -B case_cli.py paper A
python -B case_cli.py paper B
python -B case_cli.py lookup
python -B case_cli.py lookup Falsità
python -B case_cli.py score --key <裁判文件> --answer <所选选项文字>
```

只发布 release_whitelist.json 中的文件。来源核查和含随机盐的裁判文件由持有方保管。收卷后用公开 SHA-256 承诺验证裁判文件，再按选项文字评分。受试进程仅接收分配的单题，需要时另给通用牌义。
