# 大六壬单题练习

两套卷使用同一真实论坛案例的正时课，题面重新表述，选项次序不同。题中命例以年支呈现，公开卷保留断课所需的四柱、旬空、月将、天地盘关系、四课和三传。两卷只计一次独立事件。普通论坛参照无正式排名或冠军准确率。单题满分 1 分为本卷评分规则。

答案开启文件由裁判另行保管。公开承诺使用 32 字节随机盐和 SHA-256，同时绑定两套卷的字节摘要。离线验证与计分使用 Python 3 标准库。

```powershell
python .\verify_score.py verify PATH_TO_OPENING
python .\verify_score.py score PATH_TO_OPENING --form original --choice A
```

发布仅复制 PUBLIC_FILES.json 所列文件。保存中文 JSON 时保持源文件字节和行尾格式。

