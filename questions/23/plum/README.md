# 三个多人长帖中的 24 宗梅花易数

[原始盘面与改写题干](cases.json) · [楼层、原答和反馈定位](source_index.json) · [来源与授权范围](../RIGHTS.md) · [试卷及评分程序](../../../benchmarks/study_resources/native_meihua_100/)

按楼层、发问账号、被引用原答、本人反馈和实际问事去重。[主题 1848](https://www.yuanhenglizhen.com/thread-1848-1-1.html)收 2 宗，[主题 16175](https://www.yuanhenglizhen.com/thread-16175-1-1.html)收 3 宗，[主题 28439](https://www.yuanhenglizhen.com/thread-28439-1-1.html)收 19 宗。共 12 个发问账号，其中 5 个可与过往材料匹配。个别账号反复咨询求职，按不同岗位、不同起卦和各自的反馈区分，保留相同组号。

求职双日期题补齐了 #110938 与 #111019 的引用关系。工作变动题沿用同卦追问，只考是否收到变动通知。手机出售、生意洽谈两题无法确定成交时刻相对原答的先后，排除出人工对照。招标题只看首条答帖。时间口径按原盘时钟，不推断求测地点。

```sh
python -X utf8 -B study_resources/native_meihua_100/exam.py paper --case F23P001
python -X utf8 -B study_resources/native_meihua_100/exam.py lookup --case F23P001 --view xiaochengtu_recorded_hexagram
```

增补题使用百题卷的排列和外置答案，公开 [commitment.json](commitment.json) 绑定盘面、来源及增补原始答案摘要。只把出卷程序给出的单份材料交给受试模型。
