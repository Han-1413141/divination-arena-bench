# 法式纸牌社区实占卷

7 个独立真实事件，均为同一意大利语社区公开所记法式纸牌占问。年代分层为 2019–2022 年 4 案、2023–2025 年 3 案。人类参考含有起牌者自解和普通读者的事前判断，来自实占交流。实际结果依据参加者及代理问事人在公开帖回报。

A、B 只交换选项，沿用原牌序和原帖明确记载的方向。每案按原事件计一次。牌义是供助查的中文通用简释，不含题案解释。只发布白名单中的文件；来源和结果审计由研究者提供，含随机盐的裁判文件独立保存。受试只获取分配的题面，可离线查询牌义。

```text
python -B case_cli.py verify
python -B case_cli.py list
python -B case_cli.py paper F11-FR-01 --form A
python -B case_cli.py paper F11-FR-01 --form B
python -B case_cli.py lookup
python -B case_cli.py score F11-FR-01 --key <裁判文件> --answer <选项文字>
```
