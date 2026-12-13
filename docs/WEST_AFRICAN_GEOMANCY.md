# 法语西非地占附卷

本卷收录六件生活问事，共七个计分项，均由问事人公开反馈。

| 案号 | 事实目标 | 首位普通读者覆盖 |
|---|---|---:|
| EV-C87D6A52B4 | 能否找回失物、最值得寻找的一处地点 | 1/2 |
| EV-D065984EFF | 约 180 公里的行程是否受到阻碍 | 0/1 |
| EV-D855F90C22 | 母子能否健康抵达并过节 | 0/1 |
| EV-8E75C322BC | 特定人士是否提供所求资金 | 1/1 |
| EV-1257E60F3D | 原问指定的八月内经济是否改善 | 1/1 |
| EV-9E32D07358 | 家属报告的约十一天随访窗 | 原时限 0/1，改问 1/1 |

第一案中，失主于 2014 年 3 月 4 日给出四母，后来在首位读者作出实质判断前补充了物品和现场线索。题面把这些线索一并给出。3 月 7 日，失主在同站反馈结果。卷内两问始终按一案出卷，一问判断能否寻回，另一问要求只选一个具体地点。原核证据为失主反馈，缺少独立的物品交接凭证。[匿名题包清单](../questions/contests/supplements/west-african-geomancy/manifest.json)

同盘的第一位普通读者对其中一问给出了唯一结论，该项命中。位置一问的原答列了多处，不能与只选一处的要求等量计分。出行案的首答只谈私事，后来谈行程的读者已收到额外线索。母子过节案的首答评价旅途体验，对能否健康抵达无明确判断。求资案的首答直接回答原问。经济问事限定八月，首答也给出当月方向。就原问本来设定的目标与时限而言，三项可比原答全部命中，覆盖 **3/7**。家属案原问没有设定天数，本卷按实际回访约十一天时的状态判分。把这项改问单列后纳入同四母比较，合计 **4/4，覆盖 4/7**。家属首答引用的第六宫与重算盘不同。六案均无历史读者使用全部十六宫与程序逐宫相同的证明，按这一条件，人答覆盖 0/7。母子案由同行的母亲报告，家属随访案由配偶报告。

母子过节案与家属随访案出现相同公开署名。失物案首答者也是家属随访案的首答者，且在另一宗出行案作过后答。另有不同提问署名，资料不足以核对实名身份。抽卷时保留上述匿名关联。六案取读者作出判断时已有的问事背景及同一组原始四母。历史读者可以自行排盘；本版模型直接收到程序预排的十六宫。历史读者是否取得相同打印盘没有记录。[匿名题源关联](../benchmarks/forms/v15_source_blocks.json)此处没有正式比赛或冠军记录。本卷没有模型作答记录。[分母与输入条件](../results/international_human_reference.json)

## 排盘依据

六帖都给出四母，可用原名或点串辨认。本版逐母从上到下记四行，1 表示单点，2 表示双点。取四个母卦各自的第一行，依原母序连成第五宫，第二至四行分别形成第六至八宫。第九至十六宫分别由第（1，2）、（3，4）、（5，6）、（7，8）、（9，10）、（11，12）、（13，14）、（1，15）宫逐行相加得到，奇数记 1，偶数记 2。三个法语校例包含 48 个宫位，其中 12 个是给定的四母，36 个是可独立重算的派生位。两个校例来自同一位读者，第三个来自另一位读者。失物案另有两位读者分别明确说出第六、十四宫，可与派生结果另行核对。其余十个派生宫只有复排值。[校例点数与本案旁证](../charts/method_support/west_african_geomancy_vectors.json)

目录中的程序 `west_african_raml_16` 按上述顺序排女。已有的 `is.raml` 排盘程序依其刊行版本反向取母卦各行、反向取四母，并可查器物铭文的宫名。`geomantic_shield` 则输出十五图。组织者可按版本选择程序。本附卷的出卷及计分术数 ID 仍为 `is.raml`，单案资料固定使用 `west_african_raml_16`。算法中点形 1121 的当地名称尚未核定，单独起盘时对应名称为 `null`，宫位和点数照常输出。[离线排盘](CHART_CLI.md)

## 使用

在仓库根目录运行，Python 3.10 或以上即可。预排题面和只读查盘均可由公开文件生成。

```text
python -B bench.py --root supplements/west-african-geomancy verify
python -B bench.py --root supplements/west-african-geomancy paper --case EV-C87D6A52B4
python -B bench.py --root supplements/west-african-geomancy lookup --case EV-C87D6A52B4 --section house --value 6
python -B order_check.py --root supplements/west-african-geomancy --case EV-C87D6A52B4 --question Q1 --order rotate --decode A
python -B assist.py paper --method is.raml --case EV-C87D6A52B4
python -B chart.py build west_african_raml_16 --input mothers.json
python -B chart.py query west_african_raml_16 --input mothers.json --field houses --field 14
python -B bench.py --root supplements/west-african-geomancy score --method is.raml --key /path/to/holder_key.json --answers /path/to/submissions.json
```

组织者的 `mothers.json` 只需给四母，如 `{"mothers":["2111","1122","2122","2222"]}`。受试的工具绑定到一案，可请求字段路径 `["reference","houses","14"]` 查看第十四宫的点数、当地名称及父宫。固定选项按内容计分。地点问按具体位置计分，尚未登记的同义表达转入独立裁决。评分册由持有人另存。

## 权利与材料范围

来源为法语站 Géomancie Africaine。六个匿名题包来自三批已核材料，清单保留其字节摘要。[题包与原清单摘要](../benchmarks/forms/v15_geomancy_inputs.json)

此次收录未取得第三方论坛发言或图像的开放再发行许可。公开库仅含本项目编写的中文匿名题面、由原四母计算的点数、传统短名称和核验所需的数值校例。站方章程第 1 条要求使用可辨别的笔名，第 5 条规定站内交流免费，收费服务移至站外。章程未授予第三方发言和盘图开放转载或模型训练许可。公开库未附原帖、图像、账号、直接揭晓链接或人类答卷。[站方章程](https://bodediop.com/wp-content/uploads/2014/09/charte.pdf)校例可从站方单独记录核查；这些链接指向另外三张盘。源站仍可公开检索，不能排除训练语料包含同一案例。正式比较须限制受试联网。[原站](https://bodediop.com/) · [校例一](https://public-api.wordpress.com/wp/v2/sites/29907805/comments/6109) · [校例二](https://public-api.wordpress.com/wp/v2/sites/29907805/comments/6208) · [校例三](https://public-api.wordpress.com/wp/v2/sites/29907805/comments/214041) · [本仓库权利说明](../LICENSE.md)
