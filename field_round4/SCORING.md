# 第四版裁判端离线评分

在公开第四版目录运行 score.py。题库文件由四组白名单安装；私有开启文件、评分册及原始答卷放在裁判端。按组和卷序分别运行。程序只打印汇总统计。

~~~powershell
python -B -X utf8 score.py --group aeclectic --order original --key <answer_opening.json> --answers <仅A卷答卷.json>
python -B -X utf8 score.py --group taiwan --order reordered --key <key.json> --answers <换序卷答卷.json>
python -B -X utf8 score.py --group japan --order original --key <key.json> --salt <salt.bin> --answers <原版格式答卷.json>
python -B -X utf8 score.py --group russian --order original --answers <本组独立裁决.json>
~~~

Aeclectic 和台湾的答卷使用一个 JSON 对象。group 填 aeclectic 或 taiwan，order 填 original 或 reordered，cases 为案号到回答的映射。每个回答使用本卷选项的原文字，或按该卷显示顺序用 A、B 等字母。JSON 的 null 或“弃答”计弃答；省略案号计未收件。Aeclectic 开启文件须匹配公开承诺、清单和题号。台湾键使用原裁判文件，逐题核对承诺。外置键的内容和编码应照原档保存。

日本使用公开仓根目录的 bench.py，可用 --bench 指定其路径。原序和换序各用对应的 key.json 与 32 字节 salt.bin。两者的原始字节必须匹配公开加盐承诺。答卷格式沿用原评分程序，包含 manifest_sha256 和 cases。cases 按案号保存 status 及 answers，answers 的键使用原题号。程序不输出逐题原生评分结果。

俄语开放式题先由独立审核按原卷事实规则判定。裁决采用相同的 group、order、cases 结构，group 填 russian。cases 必须包含该组全部五个题号，各值限 correct、incorrect、partial、abstain、invalid、unreceived。partial 不计完整命中。裁判先完成独立核对，评分程序汇总已裁决状态。

统计分母为该组登记题数。还有未收件时，正式准确率为空，同时给出已确认完整命中数除以全组题数。各组独立报告。使用 --root 可指定含四个子组的公开目录。
