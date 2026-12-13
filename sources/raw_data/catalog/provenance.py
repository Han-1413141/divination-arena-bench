"""Source descriptions checked against the source reports. The links are for organizers."""
TIANJI = "https://tj.howzhan.com/post/g108t5998796"
SPAS = "https://spasateli.ucoz.ru/forum/"
RU_RULES = "https://spasateli.ucoz.ru/index/pravila_foruma_spasateli/0-16"
LONGYIN = "https://web.archive.org/web/{}/http://longyin.net/thread-{}-1-2.html"
INTL = "docs/INTERNATIONAL_SOURCES.md"
LIU = "docs/SOURCES_AND_RIGHTS.md"
V13 = "docs/V13_EVENT_SOURCES.md"
V16 = "docs/V16_EVENT_SOURCES.md"
SPANISH_POLISH = "docs/西班牙语及波兰语塔罗论坛附卷.md"
REWRITE = "原站全文、原图与人类原答未取得开放再发行许可；公开限自编匿名题面、事实字段与本库整理的盘面。"
FIXED = "主办方汇录现实结局，采集自已有赛后反馈的历史赛事。公开答题在论坛揭晓前，未逐案证明早于现实事件发生。"
HIDDEN = "题主事前设好目标或已知既往事实，选手在公开揭晓前提交。"
GROUP = "发布栏目。逐案原帖与揭晓的对应表在评分端。"
DIR = "原赛事目录。逐案题位与赛后反馈映射在评分端。"

def info(publisher, urls, locator, witness, when, what, held, report, rights=REWRITE, terms=None):
    return dict(publisher=publisher, upstream_urls=urls, locator_scope=locator,
                evidence_type=witness, outcome_timing=when, original_material_observed=what,
                holder_evidence=held, evidence_docs=[report] if isinstance(report,str) else report,
                third_party_rights=rights, publisher_terms=terms or [])

def tianji(report=LIU, urls=None):
    return info("天机六爻论卦联赛",urls or [TIANJI],DIR if not urls else "本卷原赛期主帖，包括原题与揭晓。",
                "主办方赛帖、参赛者揭晓前作答、当期排名及主办方转录的事后反馈。",FIXED,
                "原卦、起卦信息与原问。分卷中收录的字段以各案可辨记录为准；重算六亲、世应与辅助历表单列。",
                "分期赛帖、榜单、正式原答及反馈的定位与核查记录；没有独立雇主、行政或物流证明时以赛方反馈判定。",report)

def qimen(rounds):
    old={4:("20100612020548id_","255085"),5:("20100612020855id_","291628"),6:("20100612025037id_","301806"),
         9:("20100612014500id_","314822"),10:("20100612023646id_","319489"),12:("20100612020136id_","329319")}
    return info("龙隐奇门遁甲联赛（Internet Archive 所存原论坛）",[LONGYIN.format(*old[n]) for n in rounds],
                "对应各期原论坛的历史快照。","主办方赛期、赛后反馈及当期冠军原答。",FIXED,
                "起局、问事背景及原问；题包按同一局保留多问与条件分支。","原页快照、所用赛后反馈和冠军作答定位；部分留存版本含编辑或主办人批注。",LIU)

def russian(paths,who,when,raw,held,doc=INTL,scope=GROUP):
    return info("СПАСАТЕЛИ（俄语论坛）",[SPAS+x for x in paths],scope,who,when,raw,held,doc,terms=[RU_RULES])

def lenormand(paths,who,scope):
    return russian(paths,who,"发帖、读者回复与揭晓有顺序；真实事件发生时间及各参与者事前知情状况以逐案记录为限。",
                   "出题人公布的同一组雷诺曼牌及可核线索。","首帖、相关回复、必要的更正与揭晓定位。原场可见图片及提示条件依各案标注。",scope=scope)

def contest(slug):
    roles={"closest":"主持人认定描述最接近者","joint-winner":"指定的一位并列获奖者","overall-winner":"各届总冠军或会员赛冠军",
           "ordinary-illustrated":"提供原牌的普通参与者","ordinary-text":"首位提供完整牌阵的普通参与者","round-prize":"该轮获杯者"}
    key=slug.removeprefix("contest-")
    dirs={"closest":["53-249-1"],"joint-winner":["53-746-1"],"overall-winner":["53","53-746-1"],
          "ordinary-illustrated":["53"],"ordinary-text":["53"],"round-prize":["53","53-249-1"]}
    return russian(dirs[key],f"题主或主办方揭晓，历史参照取{roles[key]}的作答。",HIDDEN,
                   "参与者事前公布的牌或符文、题主当时给出的线索。"+("文字题。" if key=="ordinary-text" else "原场有图；匿名卷仅保留核实的文字线索。"),
                   "发题、揭晓、实际作答定位及可核奖项；旧图有缺失，公开仓不分发原图。")

def provenance(edition,method):
    s=edition.split("/")[-1]
    if s==".":
        return qimen([10,12]) if method=="qimen" else tianji()
    if s in {"liuyao-24","liuyao-additional","liuyao-more"}:return tianji()
    if s=="qimen-more":return qimen([4,5,6,9])
    if s=="liuyao-ranked-recovered":
        return tianji(V16,["https://bbscn-ly.luckerhome.com/posts/list/108/5983203.html","https://bbscn-ly.luckerhome.com/posts/list/108/5984121.html"])
    if s=="liuyao-ranked-23":
        row=tianji("docs/LIUYAO_ROUND23.md",["https://bbscn-ly.luckerhome.com/posts/list/108/5982971.html"])
        row["outcome_timing"]="该事已发生，冠军在截止前作答；最早的精确揭晓时刻未留存。"
        return row
    if s=="liuyao-first-question":
        row=tianji("docs/LIUYAO_FIRST_QUESTION.md")
        row["evidence_type"]+=" 此卷只取原题首问，冠军当时答整题。"
        return row
    if s.startswith("lenormand-"):
        refs={"lenormand-ranked":(["38-642-1"],"主持人点名第一名；题主反馈。","题主的共用牌阵活动规则与原帖。"),
              "lenormand-early":(["38-642-1"],"题主揭晓、普通读者或多名同时获奖。","共用牌阵活动原帖。"),
              "lenormand-late":(["38-642-13","38-642-34"],"同一信息条件下的读者原答及题主揭晓。","查阅的原主题第 13 至 34 页，两端链接。"),
              "lenormand-common":(["38-642-3","38-642-4"],"共用原牌的普通读者及题主反馈。","两案所在的原主题分页。")}
        return lenormand(*refs[s])
    if s.startswith("contest-"):return contest(s)
    if s=="tarot-disc-round":
        return russian(["53-746-15"],"赛方公布实际光盘内容与当轮优胜者的原答。",HIDDEN,"一位参赛者所列牌阵，三张光盘属于同轮一案。","原题图、作答和评分的核查记录；公开题包未附盘面美术或光盘照片。",scope="该轮公开分页。")
    if s=="tarot-hidden-object":
        return info("Aeclectic Tarot Forum",["https://tarotforum.net/threads/divination-game-where-is-it-2.212947/page-4"],"原活动分页。","主持人藏物、揭晓并选出描述最接近的作答者。",HIDDEN,
                    "胜者自抽的三张牌；原场照片内容未核实。","赛前原答、主持人回引及揭晓的记录，未取得完整原图。",INTL)
    if s=="tarot-reader-draw":
        return russian(["53-8796-9","53-8796-10"],"题主公布事实，各取一名普通读者的牌阵。",
                       "两案有人答早于揭晓；返程案的其他回复中还包含实际返程后、揭晓前的判断。","所选读者自抽的牌与题目当时的线索。","同一原帖的时间线、牌和反馈，以及不同时刻的回答条件。",scope="两案所在原主题分页。")
    if s=="jp-shooting":
        return info("日本周易实物射覆活动（X 主持账号）",["https://x.com/KANA9298"],"公开活动主持入口。逐题审定的出题、答帖和揭晓位置由持有人保管。",
                    "主持人发题和开封照片、普通参与者揭晓前公开提交的卦卡、卦骰或文字记卦。",HIDDEN,
                    "实物候选和可核图像线索、参与者实际提交的卦及动爻。","37 条公开回执、43 张来源图片及原答时序已核。个别提示可私取，参与者是否领取未明。",[INTL,"jp_views/RIGHTS.md"])
    if s=="daliuren-recorded":
        return info("元亨利贞国际站·六壬神课",["https://www.yuanhenglizhen.com/forum-24-1.html"],GROUP,
                    "题主发课并在同帖揭晓，取揭晓前首份有明确选项的人答。","射覆在发帖后揭晓。相关事实未必在发帖后才发生。",
                    "原时、四柱、月将、四课三传等文字课式。","逐帖位置、编辑时间及回复记录；有需登录的附件，无法断定历史读者和今卷获得完全相同的图片。",V13)
    if s=="western-horary":
        return info("AstroPro · Mark Rusborn 工作室",["https://astropro.ru/abitva/"],"原活动档案入口。",
                    "比赛主办方原题、公布事实、第二及第三名的作答；第一名空缺。","原题回顾既有事件，选手在本轮揭晓前作答。",
                    "原问事时刻和城市；公开星盘由当地时间、城市代表点按列明的宫制重算。","原帖、参赛者原答和排名定位。事件无病历、交易凭证等独立证明。",V13)
    if s=="tarot-polish-shared-text":
        return info("Gazeta.pl · Szkółka Tarota（波兰语）",["https://forum.gazeta.pl/forum/t,zagadki,46867,Szkolka_Tarota.html"],GROUP,
                    "发题人告知结局，首位明确判断的普通读者使用共用牌面。","四件事均在论坛出题前发生。实际取牌与题主知道结果的先后不详。",
                    "文字牌名、次序、补牌和当时已有的提示；方向未载。","原帖、各楼时间及发题人回访；三案亲历或直接接触，一案亲属转述。",SPANISH_POLISH)
    if s=="tarot-spanish-shared-icons":
        return info("FOROTAROT · Ejercicios（西班牙语）",["https://www.forotarot.net/foro-ejercicios"],GROUP,
                    "发题人揭晓，第一位明确回答的普通读者看到同一组牌图。","多案在开题前已发生；不能逐案核定取牌比知晓结果更早。",
                    "题主贴出的韦特或马赛牌图标；发行题包记录牌名、图示顺序与方向。","原帖、图标核对和首答时间、各项反馈来源；反馈包含亲历和转述。",SPANISH_POLISH)
    if s=="west-african-geomancy":
        return info("Géomancie Africaine（法语）",["https://bodediop.com/"],GROUP,
                    "问事人或家属回访，据原帖四母重排；读者用盘与程序盘的完全等价未证实。",
                    "按回访时间和先答可用事实逐案核对。部分首答没有覆盖原问，一项按实际回访窗口改问。",
                    "四母的点数、次序和当时线索。十六宫多数由程序重算。","发题、实质首答、补充线索及反馈的逐案定位。","docs/WEST_AFRICAN_GEOMANCY.md",terms=["https://bodediop.com/wp-content/uploads/2014/09/charte.pdf"])
    if s=="russian-physical-targets":
        return russian(["53","53-249-1"],"现场出题人公布实物，实际供牌者为普通参与者。",HIDDEN,"塔罗或小雷诺曼原牌和可核的布置线索。","原始活动页、牌和揭晓的核查记录；旧图不齐，也未获整体再发行许可。",V16)
    if s.startswith("western-horary-astroland-"):
        prospective=s.endswith("prospective")
        return info("Astroland 俄语论坛旧站（由管理方迁入只读区）",["https://astroland.ru/astroforum/viewforum.php?f=8","https://astroland.ru/astroforum/viewtopic.php?t=5"],
                    "迁移后的只读板块及管理员的迁移说明。","题主反馈与普通读者的旧帖答复。时序按原站转录日期，缺不可改的事前时间戳。",
                    "两案的预测早于反馈所记现实结果；其中一案可能受读者建议影响。" if prospective else "五案开题时发帖者已知道结果，普通读者在揭晓前作答。",
                    "当地民用时刻、地点和原载坐标精度；星位、宫头和敏感性分析均为重算。","原楼、回访、时间与当地时刻的核查记录。没有独立的银行或行政回执。",["docs/WESTERN_HORARY_ASTROLAND.md","docs/ASTROLAND_RIGHTS.md"],terms=["https://astroland.ru/astroforum/viewtopic.php?t=86"])
    if s in {"runes-practice","runes-followup"}:
        return russian(["48-371-1"],"发帖者记录的事前符序和判断，同一问事账号事后反馈。","按原帖，预测发表于反馈之前；没有独立取符时间戳或外部办事凭证。","原符名、序位及可核的方向、主符和补符；未载信息保留为空或标未知。","原问、原答与后续反馈的楼层和匿名角色映射。","docs/RUNES_PRACTICE.md" if s=="runes-practice" else "docs/RUNES_FOLLOWUP.md",scope="卢恩解盘活动原主题；逐案账号和揭晓对应表隔离。")
    raise ValueError(f"缺少来源说明 {edition!r}")
