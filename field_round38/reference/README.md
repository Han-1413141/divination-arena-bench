# 西班牙纸牌占卜 · 48 张牌义索引

本索引采用 Damián Torres 的《Curso Iniciático de Cartomancia con Baraja Española》（El Rey de Copas，2021）第七章。版本标识 `Torres-2021-VF` 取自作者、版权年和原文件名后缀，供本项目区分资料来源。原书[目录](https://elreydecopas.com/wp-content/uploads/2021/07/curso_iniciatico_de_cartomancia_con_baraja_espanola_VF.pdf#page=3)与[作者及版权页](https://elreydecopas.com/wp-content/uploads/2021/07/curso_iniciatico_de_cartomancia_con_baraja_espanola_VF.pdf#page=194)可供核对。

## 查牌

用点数和花色拼成牌号，在 `guide.json` 中查询。例如 `NB` 表示棍棒骑士。A 代表 1，2 至 9 沿用数字，J、N、K 依次为侍从（10，sota）、骑士（11，caballo，书中称 caballero）和王（12，rey）。B 为棍棒（bastos），S 为剑（espadas），C 为杯（copas），D 为钱币（oros）。

`theme` 供检索，`direct` 和 `reverse` 分别用于正位和逆位。先按题面确认牌位和方向，再结合所问事项理解短义。`extension` 只列部分适用条件，空值表示未另列补充。题面未给方向时，不自行添加逆位。

剑六（6S）在[第 111 页](https://elreydecopas.com/wp-content/uploads/2021/07/curso_iniciatico_de_cartomancia_con_baraja_espanola_VF.pdf#page=111)明确不分正逆，因而逆位字段为 `null`，两个方向均读常规义。剑四（4S）在[第 99 页](https://elreydecopas.com/wp-content/uploads/2021/07/curso_iniciatico_de_cartomancia_con_baraja_espanola_VF.pdf#page=99)保留原义，逆位时另有侧重。其余牌均按各自的逆位段落归纳，避免把正位含义机械取反。

## 取材和许可

`sources.json` 的 `cards` 按同一牌号列出西语小节名、常规义所在页和逆位说明所在页。每张牌的补充条件出自同节正文或逆位段。若阅读器未跳页，可按页脚和小节名定位。作者在书末保留版权，复制原书须取得书面许可。此处只发布自拟中文短标签和定位信息，不分发原书、图版、牌阵示例或逐段译文。项目许可不涵盖原著。

本卷固定采用这套含 8、9 的西班牙纸牌读法。其他作者对同张牌、牌的方向和组合另有解释，40 张牌体系也缺少 8、9。请勿混入塔罗牌义。这里记录作者采用的象征解释，现实结果须另据独立记录核验。
