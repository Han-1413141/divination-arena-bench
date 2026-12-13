"""Editorial descriptions for collecting genuine inputs. These are not chart builders."""

# Stage the observations a tradition actually needs. The three texts in each row
# describe structured fields, material for interpretation, and admissible outcomes.
PROFILES = {
    "birth_verify": ("原局四柱、时制、候选刻分、校刻事实及其资料时点、版本所取条号", "同版别计数和考刻约定、获准使用的对应条文", "经当事人同意、有独立记录的个人经历；已用于校刻的事实须排除"),
    "birth_chart": ("原历出生资料、历法换算、版本指定的宫位、星序或骨重", "本法取数表及各派特殊条件", "匿名且能按既定口径核实的经历、事件类别或日期"),
    "birth_astro": ("地点、时制、星历版本、黄道与宫制、行星与宫位", "本法的宫主、星体与时间窗，按出生地点精度标注", "由独立档案核实的出生者经历"),
    "year_astro": ("出生星历、目标年、返照时地、年盘", "该版本年度技法及原先选择的时间范围", "目标年度内预先定义的事件及其日期"),
    "event_astro": ("起盘时间的含义、地点、星历、黄道、宫位、相位", "本流派主星、宫主与适用的事件分组", "同一场事件的实际结果、失物所处类别或已查证事实"),
    "elect_astro": ("候选时段、地点、每一候选的星盘、排除条件", "同一时窗与星历规则", "各候选时段均有可比结果且赛前明确胜负标准时，比较候选"),
    "era": ("确认使用的历元、年序、周期与余数", "对应传本周期定义与换算边界", "有独立年代记录的指定事件；只求周期数属于规则题"),
    "time": ("记录时刻及其含义、所需干支、节气、版本规定的式盘", "给出相应天地盘、宫位或局表与当天可知历法", "原问指定的事实或期限内事件；替换时刻需作为另一条件"),
    "orient_time": ("实测方位、北向基准、占时、时制、本法盘位", "方位测法及相应式盘，不公开真实住址", "有同期方位资料且揭晓方向、结果或物类的原问"),
    "cal": ("原历日期、历区、换日规则、周期、历日所得序号", "该地区历名、值日或时课规则与范围", "有原问和现实揭晓的具体事实；只换算历名不计入断事"),
    "source_first": ("先取得该流派或文本的可定位原件，再定义具体字段", "版本、语言、出处及可确认范围；缺规则的术名只供检索", "需先确定方法、真正输入与实际结果，当前不据名称制定答案"),
    "cast_yi": ("原卦、动位或爻值、初上顺序、之卦与规则指定的衍生卦", "合规底本的对应经文、卦爻关系和本次取法", "有独立揭晓的原问，例如覆物、去向或事成与否"),
    "cast_coin": ("原投各面及顺序、正反约定、逐爻成数、动静", "相应起卦约定；后续判断注明所用方法", "作为另一断法的实投输入；单独还原爻值没有断事准确率"),
    "cast_najia": ("六爻、月建日辰、八宫、世应、纳甲、六亲、六神和伏神", "原案时间窗、可查历日、卦身与各爻字段，以该版为准", "同案当事人或主办方核实的事情、相对日期或物件"),
    "meihua": ("据已记录起数途径排本互变、动爻、体用", "体用五行、月令、可确定的时间窗与版本", "隐匿物或原问的实际结果，按起卦方式分条件"),
    "pair_hex": ("本卦、之卦、卦序、所取篇栏及校录版本", "获得使用权的对应卦条及异文，不给原赛判词", "与卦对关联、有独立揭晓的事件或物件"),
    "tokens": ("器具、每次实得面或数量、顺序、依本规则得到的索引", "本地器具命名、面向定义和有据的对应表", "有原投及独立揭晓的原问，如藏物类别"),
    "ancient": ("原件编号、文字/数符/图式、释读位置、残缺与补读区分", "传本或出土资料的许可释读，不自行补出缺文", "须有可独立核查的原问、真实输入及结局；仅见例辞时留作史料"),
    "landform": ("现场已测的形势、水路、高低、山向及图像注记", "图例、测量精度和对应门派的地形名词", "目标题的客观结果须有独立记录，不能用风水评语作金标"),
    "building": ("坐向测量、建造或入住时期、平面图、本法方位/宅盘", "方位基准、居住与翻修条件、派别约定", "经记录的宅地事实或期限内事件；已明确供作输入的属性不评分"),
    "landorient": ("实测坐向、参照北、水口/来龙、按法所得方位", "量测误差、盘针约定和有关方位表", "同一处宅地独立揭晓的事实，盘针或山名换算列为计算"),
    "name_land": ("原姓氏与说明、所取五音、原宅向和位置", "对应传本的姓音与方位表，不以读音猜测族属", "有授权且可核实的宅地原问题"),
    "portrait": ("经同意的有关部位图像、方向、姿态、可核标注", "该传本的观察部位与图例；图像须有使用权", "有同意且独立证实的非敏感事项；仅有性格自述或相法判断不可评分"),
    "sound": ("事前原录音、语境、录制条件、本法实际观察项", "获准的原声或无损对应的标注及版本术语", "须有与语音输入分离且能核实的公开原问"),
    "sound_body": ("实际征兆、时段、侧别和异常记录", "所据地区及版本的征兆分类", "当时已固定且后来有证据的问事；不当作医疗诊断"),
    "object": ("实物或动物的原始观察、方向、材质/形态与缺失项", "获准的原图或对答题不损失信息的测量记录", "原先隐藏的物件或明确可核的事件"),
    "elect": ("可选日期、活动与地区、版本所需干支宜忌和限制", "原始选择条件、历书或仪式传统说明", "需要比赛在事前界定的结果；仅给吉日无实际对照时不计命中"),
    "sky": ("实际天象、云风物候的时地及方向，另标星历推算量", "可见范围、观测条件与该传统的占候分类", "赛前定义并经独立史料/观测核实的事件或天气"),
    "animal": ("物种或已知类别、实际叫声/动作、方位与时刻", "当地术语、观察环境与资料时点", "有同期真实观测且有后续独立结果的问事"),
    "dream": ("原叙述、首次记录时间、可明辨的意象和问法", "获准的原述或不失真的匿名摘要及指定梦书条目", "须先记录梦境并预定事实标准；梦境含义或事后比附不计"),
    "bone": ("既有标本的部位/面向、原兆纹、次序、实物记录", "原记号与获准使用的图像，注明缺损和读法", "有事前问辞、可辨原兆和独立结果的具体占问"),
    "lot": ("实际抽得签号、签具/庙本、顺序、原载或许可签文", "对应版本的签序和许可签文；不以别庙同号替换", "有原签和明确结果的同一问事"),
    "name": ("获准的原写法、采用字形与字典、音类或笔画数", "所指定字书、姓名版本和局部结果", "与姓名输入独立且可客观核验的原问，不以断语当真值"),
    "glyph": ("原选字/符号、字形、笔序或上下文、取数规则", "必要的原字图、所用字形及解释表", "同一时点实际选字且独立揭晓的事情"),
    "book": ("原用版本、实翻页或段落、取词位置、可用原文", "权利允许的对应段落、行页和取辞规则", "有真实取辞记录且随后独立揭晓的原问题"),
    "transcript": ("事前书迹、谈话、表述的可见记录、时间和出处", "经授权的原词或原影与地方实践语境", "只有事前明确、具体且后来独立核实的事实才可计分"),
    "ifa": ("真实签形两列、上下方向、器具及流派、对应 Odù", "可公开的签形索引及经同意的解释资料；尊重口传限制", "实得签形及独立揭晓的同一原问"),
    "parity": ("实际初始点数/种子母阵、奇偶、顺序、该法子阵", "地方读向、宫位与组合规则，分别处理欧洲、阿拉伯与马达加斯加算法", "有真实母阵且独立揭晓的原问"),
    "cards": ("原牌组、每张牌、正逆或不详、牌位及抽牌/摆放顺序", "对应牌组和牌阵说明、问题及比较双方同样可见的线索", "有原牌和确证答案的藏物、类别或事实；不同原阵保留同案关联"),
    "motion": ("真实动作轨迹、各方向约定、物体与动作的原始记录", "赛前约定的动作解读表及可核轨迹", "仅在原问及原动作均有证据时按揭晓结果计分"),
    "visual_text": ("原观察者事前所见记录、对象、时点与原语", "获准公开的同期观察及材料说明", "事前固定且可独立核对的具体事件"),
    "knots": ("实际结绳、结数、分组与端向", "当地做法、读序和获准使用的实物图例", "事前真实绳结对应的原问与后来揭晓事实"),
    "artifact": ("器物/标本实物、部位、方向、标记与对应铭文", "馆藏定位、方位释读、必要的许可图像", "有原问与独立结果的实际案例；教学模型只作规则资料"),
    "task": ("原问题、备选内容、资料截止、揭晓和原赛评分规则", "各参赛方法按各自资料条件提供本案信息", "按事前承诺的客观答案判对错，题型自身不产生术数分组"),
}

PUBLISHED_TO_ENTRY = {
    "liuyao": "cn.najia", "qimen": "cn.qimen", "yizhan": "cn.yizhan",
    "xiaochengtu": "cn.xiaocheng", "yilin": "cn.yilin", "meihua_single": "cn.meihua",
    "meihua_time": "cn.meihua", "qimen_time": "cn.qimen", "daliuren": "cn.liuren",
    "xiaoliuren": "cn.xiaoliuren", "taiyi": "cn.taiyi", "petit_lenormand": "eu.lenormand",
    "tarot": "eu.tarot", "tarot_rws": "eu.tarot", "runes": "eu.runes", "yizhan_recorded": "cn.yizhan",
    "oracle_cards": "eu.oraclecards", "is.raml": "is.raml",
    "daliuren_recorded": "cn.liuren", "western_horary": "eu.horary",
}

# These notes describe the input and the human comparison of the released
# historical rounds. Actual packet and question counts come from their manifests.
NATIVE_EVENT_SUPPLEMENTS = {
    "supplements/runes-followup": {
        "method": "runes",
        "source_family": "俄语 Спасатели 实占讨论，自发问事及回访",
        "chart_condition": "按原序给出所问各项的实抽符，保留补符和关联盘。Wyrd 按原帖登记，缺符形、诗节和释义。",
        "human_reference_scope": "普通读符者一人七项，问事人自判一项。有条件和语意宽泛的两次判断另行报告。",
        "reading_program": "method_support/recorded_runes.py",
    },
    "supplements/runes-practice": {
        "method": "runes",
        "source_family": "俄语 Спасатели 论坛的卢恩实占及当事人反馈",
        "chart_condition": "保留答手实录的符序、位置和朝向，未记朝向的符单独标明。",
        "human_reference_scope": "三名普通读符者各自判断一问，问事人随后反馈。没有赛事排名。",
        "reading_program": "method_support/world_charts.py",
    },
    "supplements/russian-physical-targets": {
        "method": ["tarot", "petit_lenormand"],
        "source_family": "俄语 «Спасатели» 论坛现场实物练习",
        "chart_condition": "历史读者见原图。六案的中文题以文字给出可核现场条件和已记录牌序。缺关键图片的手工藏物题另存诊断档案。",
        "human_reference_scope": "原供盘者、全体参与者与明确作答分别统计，未核得正式第一名。",
        "reading_program": "reference_cards/recorded_forum.py",
    },
    "supplements/liuyao-first-question": {
        "method": "liuyao",
        "source_family": "天机公开赛六届，主办方汇录问事人的结果",
        "chart_condition": "按原盘生成六爻盘，保留原载四柱、旬空、农历月日和神煞。",
        "human_reference_scope": "原赛冠军回答复合题。本卷只取原题的独立首问，按逐问的明确结论给分。",
        "reading_program": "method_support/event_family.py",
    },
    "supplements/west-african-geomancy": {
        "method": "is.raml",
        "source_family": "法语西非地占论坛，按首问原盘与题主反馈整理",
        "chart_condition": "四母来自事前原帖，按同站校例的母序排成十六宫。数字表示点数，数位从上至下。",
        "human_reference_scope": "同四母、同问事背景下的普通读者首答。优先原问时限，家属随访改问另报。读者可手排，模型取得预排十六宫。",
        "reading_program": "method_support/west_african_geomancy.py",
    },
    "supplements/daliuren-recorded": {
        "method": "daliuren_recorded",
        "source_family": "元亨利贞国际站大六壬射覆，三位题主公开揭晓",
        "chart_condition": "题主所刊天地盘、十二天将、四课、三传。个别三传与程序复算不同，采用原刊。题面不含原帖附件。",
        "human_reference_scope": "每案首份事前可判的普通回答。原赛未设冠军，部分答者未说明使用大六壬。",
        "reading_program": "method_support/event_family.py",
    },
    "supplements/western-horary-astroland-prospective": {
        "method": "western_horary",
        "source_family": "Astroland 迁档所载事前问事",
        "chart_condition": "按原问时地重建，并列 Regiomontanus、Placidus 和上升等宫三种宫制。",
        "human_reference_scope": "普通答手在所报现实结果发生前作答。原始服务器时戳未保留。",
        "reading_program": "method_support/native_horary.py",
    },
    "supplements/western-horary-astroland-retrospective": {
        "method": "western_horary",
        "source_family": "Astroland 知情题主给读者出的练习",
        "chart_condition": "按原问时地重建，并列 Regiomontanus、Placidus 和上升等宫三种宫制。",
        "human_reference_scope": "发帖人此前已有结果，普通读者先答再揭晓。主管案删去原帖中题主称自己误断的暗示。",
        "reading_program": "method_support/native_horary.py",
    },
    "supplements/western-horary": {
        "method": "western_horary",
        "source_family": "AstroPro 与 Mark Rusborn 工作室的莫斯科卜问占星赛，主办方公布结局",
        "chart_condition": "按原赛公布的问事时刻及城市中心近似坐标重建，提供 Regiomontanus 与 Placidus 两种宫制。原赛所用宫制未公布。",
        "human_reference_scope": "同一届实际第二、第三名均有这两项事实的原答。第一名空缺。",
        "reading_program": "method_support/world_charts.py",
    },
}

# These words occur as search terms but describe a different level than the main name.
NAME_ROLES = {
    "book_or_text": "大定新编 京氏易传 宿曜经 元包经 果老星宗 太玄经 灵棋经 马王堆《刑德》 推背图 梦书 通书 日书 金云翘传取辞 琴堂步天警句 三元宅经 八宅经 卜葬书 fāl-nāma primbon".split(),
    "step_or_rule": "考时定刻 考六亲 考刻定分 取数 查条文 取卦 分盘 时主 daśā 年计 月计 日计 时计 飞盘 转盘 掌诀 掐指 时间起卦 字数起卦 外应 干支 节气".split(),
    "subschool": "南派 北派 江南派 时家奇门".split(),
    "application_or_object": "实物射覆 蒙图辨物 失物去向 来意 过去经历 未来事件 辨职业 事后断事实 相宅 相墓 阳宅 阴宅 门灶床 分野 日月食占 鸟情".split(),
    "regional_or_related": "pawukon Mahabote Odu 阳宅 四柱 本命 出生星盘 相名 掌诀 掐指 星占 择时 卜问".split(),
}

EXPLICIT_ALIASES = {
    "cn.tieban": ["铁版神数", "鐵板神數", "鐵版神數"],
    "cn.bazi": ["八字", "子平"], "cn.ziwei": ["紫微斗數"],
    "cn.shaozi": ["邵子神數"], "cn.heluo": ["河洛理數"], "cn.xiaoliuren": [],
    "cn.liuren": ["六壬课"], "cn.qimen": ["奇门", "遁甲"],
    "cn.glyph": ["拆字", "相字"], "cn.name": ["姓名数理"],
    "cn.jiaobei": ["掷筊", "卜杯", "擲杯筊"], "cn.face": ["相面"],
    "eu.natal": ["natal astrology"], "eu.horary": ["horary astrology"],
    "eu.elect": ["electional astrology"], "eu.mundane": ["mundane astrology"],
    "eu.tarot": ["Tarot"], "eu.lenormand": ["Lenormand"],
    "yo.ifa": ["Ifá", "Ifa"], "kr.yut": ["윷점", "Yut divination"],
    "jp.omikuji": ["おみくじ", "omikuji"], "in.prasna": ["praśna", "prashna"],
    "in.muhurta": ["muhūrta", "muhurta"], "is.raml": ["ʿilm al-raml", "raml"],
}

# Only explicitly attested traditions are added to the source taxonomy. The local
# registry remains a separate inventory and keeps its original 68 stable IDs.
REGIONAL_ENTRIES = {
    "merindinlogun": ("yo.merindinlogun", "约鲁巴十六贝占与巴西相应传承", "西非及巴西", "af.cowry", "tokens",
        ["mẹ́rìndínlógún", "eerindinlogun", "jogo de búzios"],
        ["当地版本定名和计数面约定", "原投十六枚贝的各面或原定计数", "原始排列或额外投次如有"],
        "各地对计数面的定义、数字与图名对应依所选传承；不以喀拉拉一百零八贝混入。"),
    "southern_african_bone_cast": ("af.bones_cast", "南部非洲掷骨与杂物占", "南部非洲", None, "object",
        ["南部非洲掷骨", "divination bones", "throwing the bones"],
        ["原案所在社群", "各件占具的原名或标识", "真实落点与面向", "原记录的坐标基准与精度"],
        "对有来源的骨、贝等物只保存其原始空间关系；各社群及占师的物义单独取证。"),
    "zande_iwa": ("az.iwa", "阿赞德摩板占", "中部非洲", None, "motion",
        ["iwa", "rubbing-board oracle"],
        ["问语在本次问占中的陈述次序", "每次板面实际黏滞、滑动或未定的记录"],
        "摩板每次动作保留原序，不从其他阿赞德神判法推定回答或换算得分。"),
    "maya_tzite": ("maya.tzite", "基切玛雅 tz’ite’ 种子占", "危地马拉高地", None, "tokens",
        ["tz’ite’", "tz'ite'", "K’iche’ seed divination"],
        ["一次实抓的种子数", "占者此次指定的起始日名与日数", "本次取法语种及日期命名版本"],
        "一次取种和起始日名日数可生成四粒一组的日序。不同次起数、玛雅历日单独换算与 Ayöök 玉米籽占分开。"),
}

ADDITIONAL_SOURCES = {
    "innu.scapula": ("因努族肩胛骨占", "北美东北部", "bone", ["Innu scapulimancy", "Naskapi scapulimancy"],
        ["原件的动物及部位", "占时真实裂纹、方向与原记读法", "原问和可核的独立结果"],
        "因努材料记载驯鹿或豪猪肩胛骨。保存社群和既有记录，不借用中国羊胛骨卜的规则。",
        [("Innu Education，Peter Armitage 的因努民族志", "https://innueducation.ca/wp-content/uploads/2022/11/The-Innu_Armitage-1.pdf#page=41"),
         ("Western University，Naskapi Innu 与 Eastern Cree 肩胛骨占研究", "https://anthropology.uwo.ca/PDF/Grad/Documents/UWOJAVolume24.pdf#page=71")]),
    "maori.niu": ("毛利 niu 占仪", "新西兰", "tokens", ["niu", "Māori stick divination"],
        ["所据部族与原记仪式", "实际小木条或蕨茎的布置及次序", "各方位、所指对象和原问题"],
        "国家图书馆记录了使用木条与蕨茎的 niu 仪式。只有仪式名称时，无法推出一次问占实际所见。",
        [("新西兰国家图书馆 Ngā Upoko Tukutuku，Niu", "https://natlib.govt.nz/librarians/nga-upoko-tukutuku/niu")]),
    "kuba.itombwa": ("库巴 itombwa 摩擦占", "刚果民主共和国", "motion", ["itombwa", "itoom"],
        ["当地器具与传统", "逐次问语", "圆木片的真实动作记录", "本次的口头约定及事后揭晓"],
        "按库巴器物和原问题登记。相似动作不能证明可沿用阿赞德 iwa 的判法。",
        [("史密森尼国立非洲艺术博物馆 98-15-7", "https://africa.si.edu/collection/object/nmafa_98-15-7"),
         ("密歇根大学艺术博物馆 1988/1.131", "https://umma.umich.edu/objects/rubbing-oracle-1988-1-131/")]),
}

TASK_SOURCES = {
    "task.shefu": ("《汉书》东方朔传，题型历史见证", "https://zh.wikisource.org/wiki/漢書/卷065"),
    "task.choice": ("The Astrology Book，择时词条", "https://ndl.ethernet.edu.et/bitstream/123456789/38614/1/16.pdf.pdf#page=250"),
    "task.event": ("原赛活动规则，卜问赛题实例", "https://westernastrology.net/the-august-2020-horary-competition-championship-trophy/"),
}

SPECIALIST_REFERENCES = {
    "cn.xingzhan": ("美国国会图书馆藏《大唐开元占经》", "https://www.loc.gov/item/2021666403/"),
    "cn.elect": ("美国国会图书馆，明《新刊类编阴阳选择合并通书大全》", "https://www.loc.gov/resource/lcnclscd.2012402919/"),
    "yo.ifa": ("UNESCO 伊法传统条目", "https://ich.unesco.org/en/RL/ifa-divination-system-00146"),
}

# Several umbrella profiles refer to place, dates, or raw casts that a documented
# variant does not need. Describe the alternatives before requesting observations.
MINIMUM_INPUTS = {
    "cn.tieban": ["原版别、占法和参数", "田园派取首条数用已定出生四柱，或可按所据时制换算的生时",
                  "八刻录盘用原件逐刻直录的八个卦", "只有在原法要求并获同意时才录入校刻事实和提供时点"],
    "cn.kaoke": ["本流派与文献", "原案实际列出的候选刻及已知校验事实", "事实在作答前的提供时点"],
    "cn.liuren": ["原占日干支、时支、月将，或能按中气确定月将的时刻与时区", "昼夜贵人和月将取法版本"],
    "cn.xiaoliuren": ["真实农历月、日、原时支，或足以换算的历日", "该版本的闰月处理"],
    "cn.qimen": ["原案明确的问时或所用参考局时刻", "时区与时家排法、日界、置闰或拆补规则",
                 "需原盘定局的版本另附原局；只有按地方太阳时起局时才需地点"],
    "cn.taiyi": ["明确时间层级及传本", "本卷时计用占日干支、时支", "冬至或夏至所在一侧的可核依据"],
    "cn.yizhan": ["原卦及明确的动爻或原载之卦，或原投爻值、逐投记录", "初爻至上爻的方向、取卦版本"],
    "cn.xiaocheng": ["可确定本卦和之卦的真实同一次起卦记录", "所用小成图布宫版本"],
    "cn.yilin": ["真实本卦及之卦，先后有据", "林辞及栏序所据底本"],
    "cn.meihua": ["农历年支、月日和时支，或原案固定的数、字、物、声音，或已成的单动爻卦",
                  "取数起卦规则、读序和指定月令"],
    "cn.jinkou": ["日干支、时支和月将，或可换算的原占时刻", "本案实际地分", "贵神起例、昼夜版本"],
    "cn.najia": ["足以确定原本卦与动静状态的记录", "所用年月日时中有据的部分，纳甲及六神版别"],
    "cn.mountain24": ["原实测坐山或向首的角度", "真北或磁北约定、测量精度与盘针版本"],
    "cn.face": ["经授权的原始面部观察或图像", "观察部位、方向、已有标注及资料截止时点"],
    "cn.hand": ["经授权的原始掌部观察或图像", "左右手、观察部位、已有标注及资料截止时点"],
    "cn.cal": ["与本案角色相符的时刻或四柱、时制、日期界限", "历法和术法版本及任务所要的时段"],
}
