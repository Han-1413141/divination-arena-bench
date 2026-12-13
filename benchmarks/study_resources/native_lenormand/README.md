# 小雷诺曼固定百题 · native-lenormand-v1

从 13 个发行版本重建 116 宗现代小雷诺曼原案。每宗仅计一个事实。主卷与两组补充材料分别报告准确率。[逐案名单](catalog.json) · [冻结清单](manifest.json) · [答案承诺](commitment.json) · [第十九批题源](../../../questions/19/)

|分组|宗数|收录条件|
|---|---:|---|
|fixed100|100|第十八批及以前的 78 宗，另加第十九批 22 宗先发牌后另帖反馈题|
|same_page_edit|8|第十九批原页面后来补记结果，早期版本未独立保存|
|retrospective|8|第十九批事后回顾|

原盘取原始发行版本的牌序。多份原盘指向同一事件时，按稳定案号顺序取首份小雷诺曼盘。多问原卷取首问，共有 LN217F5A13DC、LN372246CC79、RV-2FFD7342C2FB 三份原卷另有第二问。保留原卷的牌位、位置说明和附牌。按原文牌名或牌号归一至[36 牌词表](../../../charts/reference_cards/lenormand_zh.tsv)，程序为每张牌提供中文名称、核心含义和组合含义。名称变体如猫头鹰与鸟使用同一编号，原名称仍在原盘中。源文件见各批目录，catalog.json 标明事件、原批次、原问项及证据等级。

## 只测事实命中

分母为固定案例数，选对得 1，其余终答包括弃答、拒答和无效格式得 0。未收件或服务端身份不完整时该组准确率为空。主序和换序独立计分，换序只移动选项，每个选项左移一位，牌序原样保留。评分按选项内容匹配。模型间同序同题比较及换序一致性另列。

主卷有 44 道二选一、7 道三选一、49 道四选一。各组按选项数分别平衡正确位置，组内任意两位置的正确次数最多差 1。均匀猜测期望准确率为 **36.58%**。只选字符数最长的选项、并列时均匀选取，期望为 **39.83%**。这两项是按选项结构和外置评分册计算的基线。第十九批新增的 22 宗主卷题已按题内等长处理，前 78 宗沿用原选项。数据集尚未取得这张统一卷的冠军或模型成绩。

部分原帖问题由事后回报改写，旧卷涵盖不同记录方式。主卷包含 6 宗图像条件受限的文字题，涉及 AC4、FC8、FC10 和 RV 系列。程序另报去除这 6 宗的 94 宗子集、按选项数分组以及新 22 宗的结果。这些子集有重叠。每题的解释只限原帖回报和给定选项，不能视作前瞻预测成功率。

## 操作

在完整公开仓库根目录运行 Python 3.11 或 3.12，仅使用本地题库。每个模型、每个案例、每个顺序启独立受试进程，单次只能接收 paper 输出或相应请求。禁止联网、外部工具、跨案会话和额外指令。不得让受试读取来源、清单、其他题、评分册或答卷。lookup 用于检查该案已有的盘面及辅助资料。request 仅写请求文件，不发往服务端。

```sh
python -X utf8 -B study_resources/native_lenormand/verify.py
python -X utf8 -B study_resources/native_lenormand/exam.py list
python -X utf8 -B study_resources/native_lenormand/exam.py paper --case F19D003
python -X utf8 -B study_resources/native_lenormand/exam.py lookup --case F12-EU-05
python -X utf8 -B study_resources/native_lenormand/exam.py request --case F19D003 --provider astra --out request.json
python -X utf8 -B study_resources/native_lenormand/exam.py request --case F19D003 --provider step --order reordered --out swapped.json
```

收件时完整封存输入、原始响应流、可见文字、非文本数据、错误与中断记录。回执索引沿用[前批格式](../../../questions/17/)，cohort 为 lenormand116，manifest_sha256 取本目录 manifest.json 原始字节摘要。每行 provider、case_id、order、request、receipt，文件在索引所在目录或子目录。未完成独立盲审签署时，summary 不传 --opening。验签由研究方另行执行。评分程序核对请求原始字节、服务端回执和外置答案文件承诺。示例 A 仅为参数示意。

```sh
python -X utf8 -B study_resources/native_lenormand/exam.py summary --receipts /archive/index.json
python -X utf8 -B study_resources/native_lenormand/exam.py score --case F19D003 --answer A --opening /judge/field19/opening.json
python -X utf8 -B study_resources/native_lenormand/exam.py summary --receipts /archive/index.json --opening /judge/field19/opening.json
```

公开 verify.py 使用模拟回执，不能生成实测成绩。研究方传入外置评分册后还会核对每题唯一命中内容、字母与全文一致性、位置平衡及两项基线。
