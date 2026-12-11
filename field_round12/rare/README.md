# 第12批小六壬回顾案例

12 宗案例包括江氏小六壬 11 宗和常用小六壬六宫 1 宗。江氏案例归为同一作者资料簇。作者在事后发表教程，重述事前占断并转述求测者反馈。六宫案来自后发转载，原案公历年未载。把这些案例作为回顾层报告，严格事前时间戳案例和术数赛事成绩另计。资料集中含作者选择发表的案例，个别来问者可能重复。

题卷收录匿名改写题面和起课事实。原文图片、作者判断、反馈和逐案链接留在裁判侧。原载具体钟点仅在文章明示时保留。江氏日时法从农历日起，报数法从原报数起，两法以原载时支继续。六宫月日时法依农历月、农历日、时支递推。核算针对这批的明确输入，盘面文字字段与程序结果分列。原载图片未逐像素核验。六宫转载中间字段和程序有差异，航班案原载六亲重列一宫，两处均逐案记录。

江氏规则出处见[起课](https://jiangyangjun.com/post/89.html)、[地支](https://jiangyangjun.com/post/90.html)、[六亲](https://www.jiangchunyi.com/post/508.html)、[六神](https://jiangyangjun.com/post/94.html)、[六星](https://jiangyangjun.com/post/95.html)。题面和复算盘据公开事实及规则独立整理，来源文章和图像无已核自由许可。

运行方式

```text
python -B bench.py verify
python -B bench.py lookup F12-XLR-01
python -B bench.py score original <外置答案文件> <提交文件>
python -B bench.py score swapped <外置答案文件> <提交文件>
```

提交文件为题号到选项的 JSON 对象，可填该卷选项字母或完整选项文字。计分器先检查两份冻结卷与外置答案盐值，再以选项文字计分，分别报告正确、错误、缺答和格式错误。发布使用 PUBLIC_FILES.json 白名单。
