// 由 sync.py 从清单、评审规范与阶段 1 全局评审生成。
window.CATALOG = {
  "items": [
    {
      "id": "S01",
      "name": "首页",
      "type": "主页面",
      "entry": "选好空间或从学习页返回",
      "actions": "查看寄语、点击学习天数查日历、从最近徽章或「全部成就」进入成就墙并查看徽章详情、按能力状态查看明细、接着学、每日挑战、复测提醒、输入并发送、看教材、测一测",
      "states": "首访、已学未评且仍有目标总数、评价未完成保留上次结果、三项引导同时出现或全无、挑战已完成、带未发送的提问切走再回、加载失败、续学展开最多三条、查看全部教学记录",
      "expect": "电脑和平板横竖屏均可从首屏一级菜单一步进入学习室。三项引导齐全也不重复放学习室按钮，未交挑战不重复列入续学",
      "source": [
        "StudentHome",
        "CourseSelection"
      ],
      "group": "首页与空间",
      "side": "学生端"
    },
    {
      "id": "S02",
      "name": "登录学习空间",
      "type": "页面",
      "entry": "学生端入口",
      "actions": "账号密码、显示或隐藏密码、登录、重新检查连接、切到管理端",
      "states": "验证中、凭据错误、连接失败、角色不符",
      "expect": "成功进入授权步骤，错误后可重试或前往正确入口",
      "source": [
        "StudentSignIn",
        "AuthGate",
        "StudentApp"
      ],
      "group": "首页与空间",
      "side": "学生端"
    },
    {
      "id": "S03",
      "name": "使用确认",
      "type": "条件页",
      "entry": "登录后使用条件尚未满足",
      "actions": "阅读条件、参与或暂不使用、查询结果、原请求重试、重新检查",
      "states": "本人待确认、待管理员补齐、提交结果未知",
      "expect": "确认意愿准确保存，条件满足后进入空间",
      "source": [
        "UsageConfirmation"
      ],
      "group": "首页与空间",
      "side": "学生端"
    },
    {
      "id": "S04",
      "name": "选择学习目标与创建空间",
      "type": "页面",
      "entry": "没有空间或切换空间时有可用目标",
      "actions": "切换课程、浏览目标、加载更多、创建空间、刷新或重试",
      "states": "无可选目标、已有同版空间、请求待核对、跨批选择、切课程重置",
      "expect": "只创建一次，进入选定课程与目标版本",
      "source": [
        "CourseSelection"
      ],
      "group": "首页与空间",
      "side": "学生端"
    },
    {
      "id": "S05",
      "name": "我的学习空间",
      "type": "弹窗",
      "entry": "顶部切换学习空间，或有多个可选空间",
      "actions": "选择课程、进入空间、继续学习、更多空间、查看可选目标、关闭",
      "states": "当前空间、多个版本、读取中、失败、卡片追加和回顶",
      "expect": "打开所选空间，学习记录与草稿按空间隔离",
      "source": [
        "CourseSelection"
      ],
      "group": "首页与空间",
      "side": "学生端"
    },
    {
      "id": "S06",
      "name": "导航、账号与连接",
      "type": "全局",
      "entry": "登录后的顶部导航或连接异常",
      "actions": "切换首页、学习室、错题本、学习档案，切换空间、重连、退出登录",
      "states": "断连、重连、暂存不可用、检测独占、选择层与整页各自保留范围",
      "expect": "在同一空间内切回菜单保留位置，指定跳转优先，点「返回」回到来源，数据按最新结果显示。学习室返回当前学习现场。退出与重连时辨明待确认请求",
      "source": [
        "CourseSelection",
        "AuthGate",
        "LearningWorkspace"
      ],
      "group": "首页与空间",
      "side": "学生端"
    },
    {
      "id": "S07",
      "name": "学习目标",
      "type": "页签",
      "entry": "学习档案或首页查看目标及未评价能力",
      "actions": "按章节查看全部目标能力、查看能力要求、切换掌握情况",
      "states": "未评过、部分已评、目标读取失败、按章加载、收起再展开",
      "expect": "与教材按同一套章节关联计数，跨节能力在各相关节展示，单元按能力身份去重。未评价保持未知",
      "source": [
        "StudentLearning"
      ],
      "group": "学习档案与记录",
      "side": "学生端"
    },
    {
      "id": "S08",
      "name": "掌握情况",
      "type": "页签",
      "entry": "学习档案直接进入或首页选择已评价状态",
      "actions": "上方多维统计首次无指定条件看整体及 7 天数量变化，可切到按章节、按评价方面。选择统计项查看对应能力和状态、清除筛选",
      "states": "无记录、无匹配、计算中、缺可比历史、存在上次结果、按完整结果统计、末批与回顶",
      "expect": "数量和分布条展示已达标、待加强、暂无法判断，不显式展示达标率。保持单列建议复测数量，未评价从目标查看。下方共用一个列表，标明条件和数量。新筛选替换旧筛选，统计不变，突出所选方面",
      "source": [
        "StudentLearning"
      ],
      "group": "学习档案与记录",
      "side": "学生端"
    },
    {
      "id": "S09",
      "name": "能力详情",
      "type": "详情面板",
      "entry": "从学习目标或掌握情况选择能力",
      "actions": "查看关联知识、要求、各方面状态、掌握概率、评价依据及复测需要，请老师讲解、测一测、关闭",
      "states": "部分未评、估计值、待复测、操作忙碌、跨批返回原能力",
      "expect": "两处共用同一能力详情，未评价的方面不显示概率。关闭保留所选统计项、列表筛选和滚动位置",
      "source": [
        "StudentLearning"
      ],
      "group": "学习档案与记录",
      "side": "学生端"
    },
    {
      "id": "S10",
      "name": "学习记录与学习日历",
      "type": "页签",
      "entry": "学习档案或首页点击学习天数",
      "actions": "左侧月历换月、选日期、再次点击取消。右侧列表按关键词、类型、状态查找，清除筛选、加载更多、继续或回顾",
      "states": "无记录、无匹配、跨天、未打卡但有记录、过期挑战只读、重试、进行中、已结束、搜索未加载项、追加失败重试",
      "expect": "默认按最近学习时间倒序，显示主题、类型、最近学习时间和状态。按根活动树计数，按实际参与日期筛选，打卡独立判断。菜单切回保留月份、日期、搜索条件和列表位置",
      "source": [
        "StudentRecords",
        "CourseSelection"
      ],
      "group": "学习档案与记录",
      "side": "学生端"
    },
    {
      "id": "S11",
      "name": "学习回顾与断点恢复",
      "type": "工作区",
      "entry": "记录中选择继续或回顾，或从证据及错题定位",
      "actions": "读历史、加载更多、按来源返回。从错题详情回看时只保留「返回原题」",
      "states": "暂停、已结束、原记录不可用、仅图片、往前加载保持阅读位置",
      "expect": "暂停教学可继续，每日挑战仅当天可继续，关闭或过期只读。回看结束回到来源位置，返回不重复恢复教学",
      "source": [
        "LearningWorkspace",
        "StudentRecords"
      ],
      "group": "学习档案与记录",
      "side": "学生端"
    },
    {
      "id": "S12",
      "name": "教材阅读与翻页",
      "type": "工作区",
      "entry": "首页看教材、教学中阅读、教材引用",
      "actions": "上一页、下一页、目录、缩放、适应整页、返回",
      "states": "首末页、长页、原页不可用、版本异常",
      "expect": "原页与页码相符，从目录继续阅读时恢复原页位置",
      "source": [
        "BookReader",
        "StudyPage",
        "OriginalPage"
      ],
      "group": "教材与阅读",
      "side": "学生端"
    },
    {
      "id": "S13",
      "name": "教材选区与提问",
      "type": "浮层",
      "entry": "原页点题目、按名称选题或框选提问",
      "actions": "拖选、取消、引用选区、移除引用、发送、查看选区",
      "states": "触控拖动、缩放后重选、已有引用、相邻小题点选、未交作答、旧版引用",
      "expect": "引用精确到所选题或原图范围，能重新定位",
      "source": [
        "StudyPage",
        "StudyComposer",
        "LearningWorkspace"
      ],
      "group": "教材与阅读",
      "side": "学生端"
    },
    {
      "id": "S14",
      "name": "教材目录",
      "type": "辅助面板",
      "entry": "阅读教材时打开目录，或从能力项点教材目录",
      "actions": "看单元标题、本节首页缩略图、原名、简介及页码。点卡片主体读本节，点继续阅读回到原页，点能力入口查本节或全单元能力",
      "states": "当前节、跨节、章节长标题、无关联能力、原页不可用、横竖屏切换、长目录独立展开下级",
      "expect": "每节一张卡，无须展开。当前章节有阅读页码。入口可独立聚焦，点击看能力不翻页，点击阅读不发消息",
      "source": [
        "BookDirectory",
        "BookReader"
      ],
      "group": "教材与阅读",
      "side": "学生端"
    },
    {
      "id": "S15",
      "name": "教材与能力卡片",
      "type": "页签",
      "entry": "从教材目录选择本节、全单元或切换到能力项",
      "actions": "按章节和状态筛选，查要求、整体状态与任务定义启用的方面，整项提供引用、讲一讲、练一练、测一测",
      "states": "无结果、跨节、未评价、资料不全、目标外、部分方面未启用、按章节筛选整组卡片",
      "expect": "从目录进入按所选范围显示全部状态。筛选不改目标，跨节能力结果一致。学习室教材目录的「知识汇总」入口保持收起",
      "source": [
        "BookReader",
        "KnowledgeOverview"
      ],
      "group": "教材与阅读",
      "side": "学生端"
    },
    {
      "id": "S16",
      "name": "能力分项与教材出处",
      "type": "卡片",
      "entry": "学习室能力卡选择方面或教材出处",
      "actions": "点独立或迁移显示练一练、测一测。理解另有讲一讲。再点所选方面或点卡片非操作区回到整项。点出处去原页",
      "states": "无证据、估计值、待复测、未纳入目标、读取失败、后批能力定位",
      "expect": "切换不展开、不改变卡片高度，教材链接和按钮不误切范围。未评价方面仍可点选，保留所选方面对应的操作。无有效概率不填零，未启用方面不显示。仅在到期方面标「待复测」，选中后「复测」替换「测一测」。保持不可选。回卡保留筛选和位置",
      "source": [
        "BookTaskDetail",
        "AspectEvidence",
        "BookReader"
      ],
      "group": "教材与阅读",
      "side": "学生端"
    },
    {
      "id": "S17",
      "name": "已采用章节的阅读与引用",
      "type": "条件页",
      "entry": "空间只有已采用章节时的阅读入口",
      "actions": "切换章节、引用本节或此处、查看图表原始数据、定位来源",
      "states": "无章节、单节、内容缺失、图表降级、段落出处缺失、只读回顾、加载重试与切节",
      "expect": "只能引用已采用材料，图表缺失有明确反馈",
      "source": [
        "AdoptedChapter",
        "RichContent",
        "ContentDiagram",
        "ContentTable",
        "ContentChart"
      ],
      "group": "教材与阅读",
      "side": "学生端"
    },
    {
      "id": "S18",
      "name": "学习室双面板",
      "type": "工作区",
      "entry": "一级菜单「学习室」、首页发送、接着学或打开教材",
      "actions": "切换教材、能力项、错题本，隐藏材料、调宽、最大化与还原。卡片就地查阅、引用和请求讲练，保留对话",
      "states": "新空间、历史较长、窄屏、已有活动、教师回复带引用、带图错题、切面板保留批次",
      "expect": "菜单返回当前学习现场，当前是每日挑战时保留原题，不设「新对话」按钮。能力与错题卡片不弹整项详情抽屉。续学回到所选断点。浏览不改变对话上下文，调整面板或临时切走再回来，保留对话位置、面板状态、阅读位置、草稿和作答进度",
      "source": [
        "LearningWorkspace",
        "CourseSelection"
      ],
      "group": "学习对话",
      "side": "学生端"
    },
    {
      "id": "S19",
      "name": "消息编辑与教师回复",
      "type": "区块",
      "entry": "学习对话底部与消息流",
      "actions": "中文输入法确认选词不误发、换行、引用材料、移除引用、发送、查看随内容变化的快捷回复、修改预填语句",
      "states": "处理中、长公式、分步图示、来源、历史只读、向上查看更早消息",
      "expect": "快捷回复最多 3 条，允许没有。保留原草稿，不自动发送。教师引用由学生点击打开，消息到达不自动切换材料。教师发言标明头像、姓名和时间。检测邀请由老师发出，异常用系统提示。相邻独立消息间距 20 CSS 像素",
      "source": [
        "StudyComposer",
        "TutorText",
        "LearningWorkspace"
      ],
      "group": "学习对话",
      "side": "学生端"
    },
    {
      "id": "S20",
      "name": "教学进度与阶段确认",
      "type": "对话",
      "entry": "学生询问进度或教师说明当前安排",
      "actions": "询问学到哪一步，表达已懂或继续提问",
      "states": "计划为空、计划改变、教师等待反馈",
      "expect": "学生用自己的话询问，答复与当前内容相符，对话栏无固定进度按钮",
      "source": [
        "LearningWorkspace"
      ],
      "group": "学习对话",
      "side": "学生端"
    },
    {
      "id": "S21",
      "name": "补讲、继续与结束",
      "type": "对话",
      "entry": "教师建议补讲、学生换话题或表达结束意愿",
      "actions": "接受或拒绝、临时离开、返回原教学、换主题、结束后回看",
      "states": "有待处理消息、补讲结束、已暂停、只读",
      "expect": "离开保留断点，结束后只读，学生用自然语言表达去留，对话栏无需活动管理按钮",
      "source": [
        "LearningWorkspace"
      ],
      "group": "学习对话",
      "side": "学生端"
    },
    {
      "id": "S22",
      "name": "消息待确认与恢复",
      "type": "状态页",
      "entry": "对话发送后断连或教师处理失败",
      "actions": "先核对原消息，已收只查进度或继续处理，明确未收且可重试再重发，保留文字和引用",
      "states": "处理中、已保存、结果未知、重连失败",
      "expect": "恢复后只产生一次消息或作答，保留输入",
      "source": [
        "LearningWorkspace",
        "StudyComposer"
      ],
      "group": "学习对话",
      "side": "学生端"
    },
    {
      "id": "S23",
      "name": "复测提醒",
      "type": "操作区",
      "entry": "S01 首页有到期方面，能力卡及档案详情可主动复测",
      "actions": "去复测、明天再说、重新进入",
      "states": "无到期项、多项到期、暂缓后跨日与换设备、中断后再发起",
      "expect": "提醒按方面表述，进入学习室不弹出提醒。能力卡只标到期方面。同一空间暂缓至次日，暂缓不构成失败",
      "source": [
        "StudentHome",
        "LearningWorkspace"
      ],
      "group": "学习对话",
      "side": "学生端"
    },
    {
      "id": "S24",
      "name": "随堂练习题卡",
      "type": "区块",
      "entry": "教学内请求练习、由错题进入或从首页开始每日挑战",
      "actions": "从小鹿老师的发言中阅读题卡、逐问作答、提交、查看反馈",
      "states": "普通练习、每日挑战、重做、未准备好、处理中",
      "expect": "明确只练习。可选引导语与题卡同属一条发言。交卷后原答留在原卡只读回看",
      "source": [
        "QuestionCard",
        "DeliveredQuestion"
      ],
      "group": "随堂练习与作答",
      "side": "学生端"
    },
    {
      "id": "S25",
      "name": "判断与选择作答",
      "type": "共用控件",
      "entry": "题面含判断、单选或多选",
      "actions": "选择正确或错误、改选、勾选多项、撤销、键盘切换",
      "states": "未选、明确选错、长选项、只读",
      "expect": "真假值与未作答可区分，多选按内容回显",
      "source": [
        "ChoiceResponse",
        "QuestionPrompt",
        "QuestionText"
      ],
      "group": "随堂练习与作答",
      "side": "学生端"
    },
    {
      "id": "S26",
      "name": "填空与数学输入",
      "type": "共用控件",
      "entry": "题面有一个或多个填空，或输入数学符号",
      "actions": "定位空位、切换小问、输入零或分数、退格、收起数学键盘",
      "states": "连续空、未填、数字零、公式、平板软键盘",
      "expect": "符号进入当前输入位置，空位顺序与原题相同",
      "source": [
        "BlankPrompt",
        "MathKeys",
        "QuestionPrompt"
      ],
      "group": "随堂练习与作答",
      "side": "学生端"
    },
    {
      "id": "S27",
      "name": "解答与混合作答",
      "type": "共用控件",
      "entry": "解答题含推导、多问或选择加说明",
      "actions": "按题号输入文字、算式、理由，组合选择或填空",
      "states": "长推导、单问多句、明确多问、容量将满",
      "expect": "能看清每个作答项，整题一次提交，原答不串问",
      "source": [
        "DeliveredQuestion",
        "QuestionText",
        "QuestionCard"
      ],
      "group": "随堂练习与作答",
      "side": "学生端"
    },
    {
      "id": "S28",
      "name": "配图放大与图上作答",
      "type": "浮层",
      "entry": "题面公共图、小问图或绘图区域",
      "actions": "放大关闭、重载、画线、撤销、清除笔迹、改用照片",
      "states": "必要图失败、辅助图失败、无底图、只读",
      "expect": "缺必要图能恢复，笔迹与原图和小问对应",
      "source": [
        "DeliveredQuestion"
      ],
      "group": "随堂练习与作答",
      "side": "学生端"
    },
    {
      "id": "S29",
      "name": "拍照与上传作答",
      "type": "弹窗",
      "entry": "某一小问选择拍照或传图",
      "actions": "授权、拍下、重拍、选图、使用、取消、上传重试",
      "states": "拒绝权限、无设备、弱网、格式或容量受限",
      "expect": "上传失败仍保留文字与可恢复的照片",
      "source": [
        "AnswerPhotos"
      ],
      "group": "随堂练习与作答",
      "side": "学生端"
    },
    {
      "id": "S30",
      "name": "作答照片范围与查看",
      "type": "弹窗",
      "entry": "已有照片或其他小问可复用",
      "actions": "调整所答项目、复用其他问照片、放大、移除",
      "states": "多问共图、仅照片、附件加载失败、已提交",
      "expect": "移除只影响选择范围，回看对应原图",
      "source": [
        "AnswerPhotos",
        "DeliveredQuestion"
      ],
      "group": "随堂练习与作答",
      "side": "学生端"
    },
    {
      "id": "S31",
      "name": "漏答确认与提交恢复",
      "type": "确认框",
      "entry": "练习或正式检测中提交整题",
      "actions": "全空尝试、部分遗漏、返回补答、仍然提交、核对并重试",
      "states": "零值、错误选项、留空、提交中、结果未知",
      "expect": "全空禁用提交，部分未答先定位缺项。结果未知只核对，已收不重交，明确未收且允许重试时才用原请求再交",
      "source": [
        "QuestionCard",
        "DeliveredQuestion",
        "LearningWorkspace"
      ],
      "group": "随堂练习与作答",
      "side": "学生端"
    },
    {
      "id": "S32",
      "name": "练习反馈与解法",
      "type": "区块",
      "entry": "随堂练习提交后",
      "actions": "对照各问原答、查看解法、追问、再次练习",
      "states": "待反馈、部分未答、证据不足、只读回顾",
      "expect": "讲评对应原题和小问，不覆盖原作答、不重复插入。学生知道哪里要改，练习反馈不计掌握",
      "source": [
        "QuestionCard",
        "LearningWorkspace"
      ],
      "group": "随堂练习与作答",
      "side": "学生端"
    },
    {
      "id": "S33",
      "name": "选择检测范围",
      "type": "弹窗",
      "entry": "首页测一测或调整范围",
      "actions": "按章节、按能力搜索和选择，或自己说，确认范围、取消",
      "states": "全目标、仅选一节、同名不同能力、跨节同一能力、多选、无匹配、超目标范围、跨批选择和全量搜索",
      "expect": "三种方式都能确认正确范围且受学习目标约束",
      "source": [
        "ScopePicker"
      ],
      "group": "正式检测",
      "side": "学生端"
    },
    {
      "id": "S34",
      "name": "准备与确认题单",
      "type": "弹窗",
      "entry": "教师确认检测意图后准备题单",
      "actions": "核对范围、所选方面、题量与缺题，调整范围、暂不开始、确认并开始",
      "states": "准备中、部分缺题、全部缺题、过期、重复点按",
      "expect": "尊重明确指定的方面，缺题不改测。确认后仅开启一次检测",
      "source": [
        "DetectionPlanCard",
        "LearningWorkspace"
      ],
      "group": "正式检测",
      "side": "学生端"
    },
    {
      "id": "S35",
      "name": "检测答题与下一题",
      "type": "全屏弹窗",
      "entry": "确认题单后进入",
      "actions": "查看进度、整题作答、提交、继续下一题、末题完成",
      "states": "首题、中间题、末题、保存中、系统未测",
      "expect": "检测中只处理当前轮，已提交后不能改答",
      "source": [
        "LearningWorkspace",
        "DeliveredQuestion"
      ],
      "group": "正式检测",
      "side": "学生端"
    },
    {
      "id": "S36",
      "name": "疑问、跳过与中断",
      "type": "确认框",
      "entry": "检测中选择有疑问、跳过或结束",
      "actions": "查看提示、取消、确认跳过、确认中断",
      "states": "首题未答、已有提交、最后一题、提交竞争",
      "expect": "跳过后不补答，已提交保留，取消中断留在原题，确认后才能离开，不允许用后退续答",
      "source": [
        "LearningWorkspace"
      ],
      "group": "正式检测",
      "side": "学生端"
    },
    {
      "id": "S37",
      "name": "原页刷新与异窗占用",
      "type": "状态页",
      "entry": "检测中刷新、复制标签或关闭后重新进入",
      "actions": "重新检查、原页面继续、结束检测回首页",
      "states": "原页仍活跃、重进无权、部分草稿、附件缺失、回执待核对、网络恢复、重复操作",
      "expect": "作答权唯一，其他窗口能看懂恢复方式",
      "source": [
        "LearningWorkspace"
      ],
      "group": "正式检测",
      "side": "学生端"
    },
    {
      "id": "S38",
      "name": "检测讲评与逐题回看",
      "type": "区块",
      "entry": "完成或中断后查看讲评",
      "actions": "对照原题、逐问作答和反馈，讲讲第几题、回看能力",
      "states": "已跳过、系统未测、等待反馈、迟到反馈、曾中断",
      "expect": "区分未测、未答和答错，定位正确题目与能力",
      "source": [
        "DetectionReport",
        "LearningWorkspace"
      ],
      "group": "正式检测",
      "side": "学生端"
    },
    {
      "id": "S39",
      "name": "错题本列表与搜索",
      "type": "主页面",
      "entry": "顶部错题本",
      "actions": "按来源或题型筛选、关键词搜索、加载更多、添加、打开收录进度",
      "states": "没有错题、无匹配、读取失败、双来源、卡片分批、全量统计、重试",
      "expect": "返回保留关键词、筛选、已加载范围、原题与列表位置，题目状态按最新结果显示",
      "source": [
        "StudentMistakes"
      ],
      "group": "错题本",
      "side": "学生端"
    },
    {
      "id": "S40",
      "name": "错题详情与原检测",
      "type": "详情面板",
      "entry": "从列表选择错题",
      "actions": "查看原题和必要配图、放大、进入讲解或练习、查看原检测记录、返回",
      "states": "仅上传、检测来源、双来源、停用、题版变化、返回原题及所在批次",
      "expect": "错题本展示原题，原始作答可在授权记录中回看，点「返回原题」回同一道错题详情",
      "source": [
        "StudentMistakes",
        "DeliveredQuestion"
      ],
      "group": "错题本",
      "side": "学生端"
    },
    {
      "id": "S41",
      "name": "拍照或选图添加错题",
      "type": "弹窗",
      "entry": "错题本添加错题",
      "actions": "拍照、重拍、选图、预览、开始识别、取消",
      "states": "权限拒绝、过大图片、上传或识别超时",
      "expect": "确认前不收录，失败能重试或重拍",
      "source": [
        "MistakeUpload",
        "MistakePhoto"
      ],
      "group": "错题本",
      "side": "学生端"
    },
    {
      "id": "S42",
      "name": "识别结果与勾选收录",
      "type": "步骤页",
      "entry": "照片识别完成",
      "actions": "对照原图、逐题勾选、确认收录、提交审核、分批完成",
      "states": "多题、漏题、待补全、范围外、归属待审、重复",
      "expect": "只提交勾选的完整原题，剩余候选可继续处理",
      "source": [
        "MistakeUpload"
      ],
      "group": "错题本",
      "side": "学生端"
    },
    {
      "id": "S43",
      "name": "更正识别内容",
      "type": "编辑区",
      "entry": "核对时选择更正",
      "actions": "更正题干、设问、数字和公式，保存或取消",
      "states": "空位变动、再次核对、提交后只读",
      "expect": "保留原结构与空位，已改题按最新内容确认",
      "source": [
        "CandidateEdit",
        "MistakeUpload"
      ],
      "group": "错题本",
      "side": "学生端"
    },
    {
      "id": "S44",
      "name": "框选补识别与补图",
      "type": "步骤页",
      "entry": "题目缺失、不完整或图不全",
      "actions": "拖动或键盘框选、取消、重新识别、拍摄补图、重核",
      "states": "无结果、框选过小、缺必要图、取消补图",
      "expect": "区分整页补识别与单题补图，保留其他选择",
      "source": [
        "PhotoRegion",
        "MistakeUpload",
        "MistakePhoto"
      ],
      "group": "错题本",
      "side": "学生端"
    },
    {
      "id": "S45",
      "name": "收录进度与撤回",
      "type": "弹窗",
      "entry": "错题本打开收录进度",
      "actions": "按状态查看、读题、刷新、更多、撤回确认或取消",
      "states": "待审核、已通过、已驳回、并发处理",
      "expect": "学生看懂意见，待审题经通过后才进入已见",
      "source": [
        "NotebookReviews"
      ],
      "group": "错题本",
      "side": "学生端"
    },
    {
      "id": "S46",
      "name": "指定错题讲解",
      "type": "弹窗",
      "entry": "错题详情选择讲讲这道题",
      "actions": "整题或指定小问、补充问题、开始讲解、返回",
      "states": "单问、多问、停用、读取失败",
      "expect": "教师围绕指定原题，返回原位置",
      "source": [
        "MistakeStudy",
        "LearningWorkspace"
      ],
      "group": "错题本",
      "side": "学生端"
    },
    {
      "id": "S47",
      "name": "重做与同构练习",
      "type": "弹窗",
      "entry": "错题详情重做原题或照题练",
      "actions": "直接重做、输入练习要求、确认开始、重试、返回",
      "states": "未备妥、默认同构、明确改题、已停用",
      "expect": "区分原题和新练习，保留只练习语义",
      "source": [
        "MistakeStudy",
        "QuestionCard"
      ],
      "group": "错题本",
      "side": "学生端"
    },
    {
      "id": "S48",
      "name": "移出错题本",
      "type": "确认框",
      "entry": "错题详情选择移出",
      "actions": "阅读影响、取消或确认，刷新列表",
      "states": "多来源、已移出、状态变化、后续再答错",
      "expect": "确认后列表更新，历史学习记录仍可回看",
      "source": [
        "StudentMistakes"
      ],
      "group": "错题本",
      "side": "学生端"
    },
    {
      "id": "A01",
      "name": "管理端登录",
      "type": "页面",
      "entry": "管理后台入口",
      "actions": "账号、密码、登录、重新检查连接、切换学生端",
      "states": "登录中、失败、已有学生会话",
      "expect": "进入授权管理入口，角色不符可正确返回",
      "source": [
        "AdminSignIn",
        "AuthGate",
        "AdminApp"
      ],
      "group": "账号与导航",
      "side": "管理端"
    },
    {
      "id": "A02",
      "name": "全局导航与连接",
      "type": "全局",
      "entry": "登录后顶栏和侧栏",
      "actions": "按类别查看全部待处理事项、直达业务页面、切换模块、收起展开、面包屑返回、重连、退出",
      "states": "窄屏菜单遮罩与常驻侧栏、草稿未保存、连接断开、历史地址、待办直达",
      "expect": "不设分类标题，依次平铺领域管理、学习目标、学习空间、AI 模型管理。当前菜单与访问权限一致。侧栏恢复上次工作位置，面包屑前往指定层级。离开前判断修改是否会丢失，刷新或关页有风险时请求原生提醒",
      "source": [
        "AdminApp",
        "AuthGate"
      ],
      "group": "账号与导航",
      "side": "管理端"
    },
    {
      "id": "A03",
      "name": "列表与通用操作",
      "type": "共用控件",
      "entry": "领域、课程、题库、模型或空间的列表",
      "actions": "搜索重置、翻页、每页条数、跳页、复制编号、展开说明",
      "states": "空结果、刷新后页数减少、长编号、剪贴板拒绝",
      "expect": "在支持的列表中保留合理页码，能取完整编号",
      "source": [
        "PagedTable",
        "RecordId",
        "AdminDisclosure"
      ],
      "group": "账号与导航",
      "side": "管理端"
    },
    {
      "id": "A04",
      "name": "领域列表",
      "type": "主页面",
      "entry": "领域管理",
      "actions": "按名称或 ID 搜索、打开领域、新建、删除、重新读取",
      "states": "空列表、无匹配、读取失败、待核对保存",
      "expect": "可唯一识别领域并进入正确对象",
      "source": [
        "DomainWorkspace",
        "PagedTable"
      ],
      "group": "领域与课程",
      "side": "管理端"
    },
    {
      "id": "A05",
      "name": "新建领域与保存核对",
      "type": "弹窗",
      "entry": "新建领域、待核对保存或教材登记中创建所属领域",
      "actions": "填写名称、备注和可用说明、取消、保存、查询结果、原请求重试",
      "states": "同名、必填、断连、无法暂存、从教材进入",
      "expect": "仅创建一次，回到发起页并选中新领域",
      "source": [
        "DomainCreateDialog"
      ],
      "group": "领域与课程",
      "side": "管理端"
    },
    {
      "id": "A06",
      "name": "删除领域",
      "type": "确认框",
      "entry": "领域行删除",
      "actions": "核对对象、取消、确认、查看拒绝原因",
      "states": "有课程、可删除、并发失效",
      "expect": "只影响指定领域，失败保留上下文",
      "source": [
        "DomainWorkspace"
      ],
      "group": "领域与课程",
      "side": "管理端"
    },
    {
      "id": "A07",
      "name": "领域详情与课程列表",
      "type": "页面",
      "entry": "选择领域名称",
      "actions": "查看领域信息、课程搜索、创建、打开、编辑、删除、返回",
      "states": "无课程、未绑定、已绑定、详情失败",
      "expect": "课程与所属领域对应，列表可恢复",
      "source": [
        "DomainWorkspace",
        "CourseCatalogPanel"
      ],
      "group": "领域与课程",
      "side": "管理端"
    },
    {
      "id": "A08",
      "name": "创建与编辑课程",
      "type": "弹窗",
      "entry": "领域详情创建课程或编辑",
      "actions": "填名称与备注、取消、创建、保存",
      "states": "空名称、长备注、请求失败",
      "expect": "回到所属领域，课程名称与备注更新",
      "source": [
        "CourseCatalogPanel"
      ],
      "group": "领域与课程",
      "side": "管理端"
    },
    {
      "id": "A09",
      "name": "删除空课程",
      "type": "确认框",
      "entry": "课程行删除",
      "actions": "核对空课程、取消、确认",
      "states": "有关联教材、空课程、并发变化",
      "expect": "限制原因可见，列表和剩余条目正确",
      "source": [
        "CourseCatalogPanel"
      ],
      "group": "领域与课程",
      "side": "管理端"
    },
    {
      "id": "A10",
      "name": "课程内导航",
      "type": "全局",
      "entry": "打开课程",
      "actions": "切换教材原件、教材解析、教材内容、领域模型、课程题库，返回领域",
      "states": "未绑定、正在编辑、切换后返回、刷新",
      "expect": "课程名及五项入口在上，分隔线下保留全局菜单，不显示「课程管理」标题。知识与任务从属于领域模型。刷新重读数据并保留有效位置",
      "source": [
        "TextbookWorkspace",
        "CourseCatalogPanel"
      ],
      "group": "课程与教材原件",
      "side": "管理端"
    },
    {
      "id": "A11",
      "name": "绑定与创建教材",
      "type": "弹窗",
      "entry": "未绑定课程选择绑定教材",
      "actions": "填教材名、来源说明、保存或取消、继续本次登记",
      "states": "未绑定、保存待确认、读取失败",
      "expect": "课程绑定唯一，登记和原件导入步骤分明",
      "source": [
        "TextbookWorkspace"
      ],
      "group": "课程与教材原件",
      "side": "管理端"
    },
    {
      "id": "A12",
      "name": "教材直达与教材列表",
      "type": "条件页",
      "entry": "带教材参数的地址或目标配置跳转，非课程内打开",
      "actions": "定位指定教材、按领域或名称找教材、创建、进入或返回",
      "states": "直达有效、无效、教材未选中、领域不可用",
      "expect": "核对实际可达分支和返程，旧地址不混入主菜单",
      "source": [
        "AdminApp",
        "TextbookWorkspace",
        "DomainCreateDialog"
      ],
      "group": "课程与教材原件",
      "side": "管理端"
    },
    {
      "id": "A13",
      "name": "导入原件与文件排序",
      "type": "弹窗",
      "entry": "绑定教材后尚无原件",
      "actions": "选择文件、顺序上移下移、导入、查看进度、继续登记",
      "states": "文件不支持、部分失败、首尾移动、结果未知",
      "expect": "最终页序、页数和导入信息正确",
      "source": [
        "TextbookWorkspace"
      ],
      "group": "课程与教材原件",
      "side": "管理端"
    },
    {
      "id": "A14",
      "name": "教材详情与原件预览",
      "type": "页面",
      "entry": "课程管理下的教材原件",
      "actions": "查看教材信息、切换缩略图、翻页、跳页、整页或宽度适应、缩放、全屏",
      "states": "首末页、无原页、加载失败、长教材",
      "expect": "选中缩略图与原页一致，退出全屏保持页码",
      "source": [
        "TextbookWorkspace",
        "BookOriginal",
        "PageThumbnail"
      ],
      "group": "课程与教材原件",
      "side": "管理端"
    },
    {
      "id": "A15",
      "name": "删除教材",
      "type": "确认框",
      "entry": "教材详情或列表删除教材",
      "actions": "核对关联影响、取消、确认",
      "states": "已有内容、未解析、删除失败",
      "expect": "已有内容受保护，允许删除时保留课程",
      "source": [
        "TextbookWorkspace"
      ],
      "group": "课程与教材原件",
      "side": "管理端"
    },
    {
      "id": "A16",
      "name": "教材内容版本列表",
      "type": "主页面",
      "entry": "课程菜单教材内容",
      "actions": "打开版本、创建、去核对、查看生成状态、复制、发布、删除",
      "states": "无版本、草稿、已发布、生成失败",
      "expect": "操作指向正确教材版本，返回可辨识",
      "source": [
        "EditionWorkspace"
      ],
      "group": "教材解析与内容",
      "side": "管理端"
    },
    {
      "id": "A17",
      "name": "创建教材内容",
      "type": "弹窗",
      "entry": "内容版本列表创建",
      "actions": "核对原件页数和消耗、开始生成、取消",
      "states": "无原件、正在生成、提交待核对",
      "expect": "能找到本次新草稿及其进度",
      "source": [
        "EditionWorkspace"
      ],
      "group": "教材解析与内容",
      "side": "管理端"
    },
    {
      "id": "A18",
      "name": "解析与提炼进度",
      "type": "状态区",
      "entry": "教材内容或领域模型生成行",
      "actions": "查看步骤、重新连接、核对提交、重试请求、继续提炼",
      "states": "提交中、排队、生成中、失败、完成",
      "expect": "区分重试原请求与新一轮生成，已完成结果可进入",
      "source": [
        "EditionWorkspace"
      ],
      "group": "教材解析与内容",
      "side": "管理端"
    },
    {
      "id": "A19",
      "name": "教材解析与专注核对",
      "type": "工作区",
      "entry": "教材解析或打开教材内容版本",
      "actions": "切版本、翻原页、缩放、专注核对、下一处、退出专注",
      "states": "空内容、草稿、已发布、无待办",
      "expect": "原页、选区、内容树和核对项同步",
      "source": [
        "EditionWorkspace",
        "OriginalPage",
        "ClipLegend",
        "ClipReference"
      ],
      "group": "教材解析与内容",
      "side": "管理端"
    },
    {
      "id": "A20",
      "name": "内容树与节点定位",
      "type": "区块",
      "entry": "教材解析右侧内容树",
      "actions": "展开、选择、过滤待核对、显示已核对、定位、查看详情",
      "states": "多层目录、跨页、仅目录、无匹配",
      "expect": "当前节点和左侧原页互相对应",
      "source": [
        "BookTreeEditor"
      ],
      "group": "教材解析与内容",
      "side": "管理端"
    },
    {
      "id": "A21",
      "name": "原文核对项",
      "type": "区块",
      "entry": "定位待核对项",
      "actions": "展开依据、对照原页、编辑、补节点、标记原内容正确、重新核对",
      "states": "边缘裁切、正文缺失、已处理、无位置",
      "expect": "区分参考范围与实际截图，决定可以追溯",
      "source": [
        "BookSourceChecks",
        "ClipReference"
      ],
      "group": "教材解析与内容",
      "side": "管理端"
    },
    {
      "id": "A22",
      "name": "节点详情与结构化原文",
      "type": "弹窗",
      "entry": "选择内容节点查看详情",
      "actions": "看结构化原文、题干图、原件、编辑、添加或删除",
      "states": "无原图、题内图表、已发布只读",
      "expect": "正文、原图及节点操作对应同一位置",
      "source": [
        "BookNodeDetail"
      ],
      "group": "教材解析与内容",
      "side": "管理端"
    },
    {
      "id": "A23",
      "name": "新增与编辑内容节点",
      "type": "弹窗",
      "entry": "树或节点详情中添加、编辑或补内容",
      "actions": "选子级或同级、类型、教学性质、标题、正文、结构化内容、来源页、保存",
      "states": "无效结构、未填、取消、由核对项进入",
      "expect": "节点落在预期层级，保存与核对状态一致",
      "source": [
        "BookTreeEditor"
      ],
      "group": "教材解析与内容",
      "side": "管理端"
    },
    {
      "id": "A24",
      "name": "原图选区编辑",
      "type": "编辑区",
      "entry": "编辑节点调整原图选区",
      "actions": "重画、拖边、移动、方向键微调、清除、取消或确认",
      "states": "已有选区、只读参考、多页、图片加载失败",
      "expect": "核对框和保存裁图含义清楚，重新打开能复现",
      "source": [
        "BookClipEditor",
        "ClipLegend",
        "ClipReference"
      ],
      "group": "教材解析与内容",
      "side": "管理端"
    },
    {
      "id": "A25",
      "name": "删除节点",
      "type": "确认框",
      "entry": "树或详情中删除",
      "actions": "核对子节点及影响、取消或确认",
      "states": "非叶节点、受引用、只读、失败",
      "expect": "删除范围清楚，选中项与待办同步更新",
      "source": [
        "BookTreeEditor"
      ],
      "group": "教材解析与内容",
      "side": "管理端"
    },
    {
      "id": "A26",
      "name": "内容或模型版本操作",
      "type": "确认框",
      "entry": "版本行发布、复制或删除",
      "actions": "检查版本、待处理项和操作后果，确认或取消",
      "states": "未通过核对、发布受阻、复制已发布、新旧草稿",
      "expect": "操作不会误指向另一版本，已发布记录可追溯",
      "source": [
        "EditionWorkspace"
      ],
      "group": "教材解析与内容",
      "side": "管理端"
    },
    {
      "id": "A27",
      "name": "领域模型版本列表",
      "type": "主页面",
      "entry": "课程菜单领域模型",
      "actions": "查看来源版本、生成、继续、打开知识与任务、基准题、复制、发布或删除。仅已发布版本显示「创建学习目标」按钮",
      "states": "无内容、生成中、失败、未核对、已发布",
      "expect": "清楚模型依赖哪一版教材及下一操作",
      "source": [
        "EditionWorkspace"
      ],
      "group": "领域模型与任务",
      "side": "管理端"
    },
    {
      "id": "A28",
      "name": "生成模型草稿",
      "type": "弹窗",
      "entry": "领域模型生成模型草稿",
      "actions": "选择已发布教材内容、核对消耗、取消或生成",
      "states": "无可用版本、已有版本、处理中",
      "expect": "来源与新模型一致，能进入结果或恢复执行",
      "source": [
        "EditionWorkspace"
      ],
      "group": "领域模型与任务",
      "side": "管理端"
    },
    {
      "id": "A29",
      "name": "知识与任务工作区",
      "type": "工作区",
      "entry": "打开某个领域模型版本",
      "actions": "切知识或任务、搜索、按章或类型筛选、只看待核对、切版本、看自动原稿、返回列表",
      "states": "草稿、原稿、发布只读、无匹配",
      "expect": "列表、详情、版本和面包屑同步",
      "source": [
        "EditionWorkspace",
        "TeachingTaskEditor",
        "KnowledgeList"
      ],
      "group": "领域模型与任务",
      "side": "管理端"
    },
    {
      "id": "A30",
      "name": "知识详情",
      "type": "页签",
      "entry": "工作区选择知识",
      "actions": "查含义、适用条件、直接考查与教学中运用、跳到任务、上一项下一项",
      "states": "无直接考查、多任务、无关联、旧版",
      "expect": "区分评价与教学引用，能从任务返回知识",
      "source": [
        "TeachingTaskEditor",
        "KnowledgeList"
      ],
      "group": "领域模型与任务",
      "side": "管理端"
    },
    {
      "id": "A31",
      "name": "知识与任务提炼依据",
      "type": "页签",
      "entry": "知识详情或任务详情的提炼依据",
      "actions": "查看意图、原文、判断标准、逐项理由、疑点和轮次",
      "states": "手工修订、缺原记录、两轮有分歧、合并",
      "expect": "能识别原稿与当前稿差异，复核理由可定位",
      "source": [
        "KnowledgeEvidence",
        "TeachingIntentEvidence",
        "TeachingTaskEditor"
      ],
      "group": "领域模型与任务",
      "side": "管理端"
    },
    {
      "id": "A32",
      "name": "教材出处与原页对照",
      "type": "页签",
      "entry": "知识、任务或核对事项的教材出处",
      "actions": "展开主教学与复用节点、对照原页、看相关题目、返回",
      "states": "多处复用、来源失效、无出处",
      "expect": "版本和教材节点对应，返回保留处理位置",
      "source": [
        "TaskSources",
        "OriginalPage",
        "TeachingTaskEditor",
        "TeachingReviewPanel"
      ],
      "group": "领域模型与任务",
      "side": "管理端"
    },
    {
      "id": "A33",
      "name": "知识与配套任务编辑",
      "type": "编辑区",
      "entry": "新增知识、编辑或新增知识与理解任务",
      "actions": "名称、含义、条件、章节、主与复用出处、配套任务、保存或取消",
      "states": "缺教学依据、未绑定理解任务、未保存",
      "expect": "新增知识和直接考查关系一致，保存后可查",
      "source": [
        "TeachingTaskEditor"
      ],
      "group": "领域模型与任务",
      "side": "管理端"
    },
    {
      "id": "A34",
      "name": "任务定义与评估要求",
      "type": "页签",
      "entry": "任务列表或知识关联任务",
      "actions": "查描述、能力要求、四方面、对应教材、原版方法和基准题",
      "states": "理解任务、运用任务、理解未启用、迁移待定",
      "expect": "能识别任务目标和评估边界",
      "source": [
        "TeachingTaskEditor",
        "TeachingTaskDetails"
      ],
      "group": "领域模型与任务",
      "side": "管理端"
    },
    {
      "id": "A35",
      "name": "新增与编辑任务",
      "type": "编辑区",
      "entry": "新增运用任务、为知识添加理解任务或编辑已有任务",
      "actions": "设置来源与能力要求、增删条目和依据、理解目标与要求、迁移约束、保存草稿",
      "states": "缺项、启停理解、取消、核对带入",
      "expect": "必填与互斥清楚，已保存要求可读回",
      "source": [
        "TeachingTaskEditor"
      ],
      "group": "领域模型与任务",
      "side": "管理端"
    },
    {
      "id": "A36",
      "name": "任务关系",
      "type": "编辑区",
      "entry": "任务编辑或查看关系",
      "actions": "核心知识、移除直接考查、搜索教学运用知识和前置任务、理由、教材依据与反向引用",
      "states": "失效、重复、自指、循环、最后一项直接考查",
      "expect": "不同关系的用途和影响可区分",
      "source": [
        "TaskRelations",
        "TeachingTaskEditor"
      ],
      "group": "领域模型与任务",
      "side": "管理端"
    },
    {
      "id": "A37",
      "name": "移除知识或任务",
      "type": "确认框",
      "entry": "选中草稿条目后移除",
      "actions": "核对关系、整组影响、取消或删除",
      "states": "被依赖、唯一直接任务、整组移除、失败",
      "expect": "影响范围可预见，返回正确条目",
      "source": [
        "TeachingTaskEditor"
      ],
      "group": "领域模型与任务",
      "side": "管理端"
    },
    {
      "id": "A38",
      "name": "发布前核对与重新打开",
      "type": "区块",
      "entry": "整体事项或单项待核对",
      "actions": "定位出处、保留现状、修订、补建、移出、完成核对、说明原因并重新打开",
      "states": "多项关联、已处理、需另行确认、待发布",
      "expect": "修改草稿与完成核对的结果可分辨",
      "source": [
        "TeachingReviewPanel",
        "TeachingTaskEditor"
      ],
      "group": "领域模型与任务",
      "side": "管理端"
    },
    {
      "id": "A39",
      "name": "未入选候选与详情",
      "type": "抽屉",
      "entry": "知识与任务中查看未入选候选",
      "actions": "选候选、查看提炼依据或原文、返回列表、关闭",
      "states": "已核对、合并、排除、无候选",
      "expect": "核实原始取舍，返回保留筛选",
      "source": [
        "TeachingTaskEditor",
        "KnowledgeEvidence"
      ],
      "group": "领域模型与任务",
      "side": "管理端"
    },
    {
      "id": "A40",
      "name": "历史模型只读视图",
      "type": "条件页",
      "entry": "打开仅有旧定义的历史模型",
      "actions": "切换知识与任务、查看历史定义及详情抽屉",
      "states": "仅有名称、缺任务、方法型旧定义",
      "expect": "历史数据边界清楚，缺项不造成误读",
      "source": [
        "LegacyTeachingView",
        "TeachingTaskDetails"
      ],
      "group": "领域模型与任务",
      "side": "管理端"
    },
    {
      "id": "A41",
      "name": "基准题批次与审核队列",
      "type": "工作区",
      "entry": "模型行基准题或任务详情基准题页签",
      "actions": "生成、停批、继续、刷新、按状态和任务筛选、处理记录、进入审核",
      "states": "独立待确认、迁移待生成、排除、已停用、失败",
      "expect": "区分整批与当前任务，进度和剩余工作清楚",
      "source": [
        "AnchorPanel"
      ],
      "group": "基准题",
      "side": "管理端"
    },
    {
      "id": "A42",
      "name": "逐张审核与独立题对照",
      "type": "弹窗",
      "entry": "从队列审核、处理或查看",
      "actions": "查目标、学生题面、答案、评分、解法、独立试答、迁移对照、全部检查、跳过、确认下一题",
      "states": "缺题、疑点、未完成复核、独立或迁移",
      "expect": "能完整比较参照和候选，回队列位置准确",
      "source": [
        "AnchorReview",
        "AnchorPanel"
      ],
      "group": "基准题",
      "side": "管理端"
    },
    {
      "id": "A43",
      "name": "裁决与排除迁移类型",
      "type": "编辑区",
      "entry": "审核时否决、排除此类或处理疑点",
      "actions": "核对判据、反例与排除理由，填说明、取消或提交",
      "states": "理由不足、需先确认独立题、已发布限制",
      "expect": "只否决候选和排除类型的影响可辨",
      "source": [
        "AnchorPanel",
        "AnchorReview"
      ],
      "group": "基准题",
      "side": "管理端"
    },
    {
      "id": "A44",
      "name": "修订、重出与替换",
      "type": "编辑区",
      "entry": "审核时修订题目、重新生成或替换停用基准",
      "actions": "改题面、增删问、作图、答案解法依据、重新复核、确认替换",
      "states": "修订中、复核失败、发布后替题、取消",
      "expect": "新题重新核验，旧记录与原迁移类型可追踪",
      "source": [
        "AnchorPanel"
      ],
      "group": "基准题",
      "side": "管理端"
    },
    {
      "id": "A45",
      "name": "课程题库列表",
      "type": "主页面",
      "entry": "课程题库或从教材出处定位题目",
      "actions": "状态页签、题名题干、章节、来源、题型、状态、重置、页码排序、翻页、更多操作",
      "states": "空库、无匹配、筛选返回、切换标签、读失败",
      "expect": "筛选与总数一致，返回保留操作位置",
      "source": [
        "CourseItemBank",
        "PagedTable"
      ],
      "group": "课程题库",
      "side": "管理端"
    },
    {
      "id": "A46",
      "name": "题目内容与核验提示",
      "type": "弹窗",
      "entry": "题库行核验、完善或查看",
      "actions": "查看公共题干、小问、辅助图、必需图、生成依据或录入信息、待补项、相邻题切换",
      "states": "教材题、系统题、手工题、外部题、锁面、停用",
      "expect": "理解待核验与待完善的区别，可定位处理",
      "source": [
        "CourseItemBank",
        "BankText"
      ],
      "group": "课程题库",
      "side": "管理端"
    },
    {
      "id": "A47",
      "name": "原题与配图对照",
      "type": "弹窗",
      "entry": "题库页码、详情或编辑中的查看原页",
      "actions": "对照教材截图、打开所在原页、翻页、返回",
      "states": "无出处、配图读取失败、跨页",
      "expect": "显示正确出处和原版，返回保持所选题",
      "source": [
        "BankSourceClips",
        "CourseItemBank",
        "OriginalPage"
      ],
      "group": "课程题库",
      "side": "管理端"
    },
    {
      "id": "A48",
      "name": "答案与解法",
      "type": "页签",
      "entry": "核验弹窗切到答案与解法",
      "actions": "逐问核对参考答案、评分依据、参考解法、已核实判据、修订",
      "states": "多问多解、缺依据、答案锁定、只读",
      "expect": "答案与每问对应，私有信息不出现在学生题面",
      "source": [
        "CourseItemBank",
        "BankText"
      ],
      "group": "课程题库",
      "side": "管理端"
    },
    {
      "id": "A49",
      "name": "学生预览与模拟提交",
      "type": "页签",
      "entry": "核验弹窗学生预览",
      "actions": "按学生视角作答、检查图与空位、模拟提交、检查反馈",
      "states": "缺作答项、必要图未确认、四题型、混合输入",
      "expect": "预览保持整题结构，模拟不计学生评价",
      "source": [
        "BankPreview",
        "DeliveredQuestion",
        "CourseItemBank"
      ],
      "group": "课程题库",
      "side": "管理端"
    },
    {
      "id": "A50",
      "name": "手工录题与修订",
      "type": "弹窗",
      "entry": "手工录题、去完善、编辑或修订答案",
      "actions": "填题名题干、增删问、作图要求、参考答案、解法、依据、材料和备注，保存或放弃",
      "states": "新题、锁面仅可补答案、未保存退出、已核验只读",
      "expect": "保存回原列表，变更权限与状态一致。未保存时取消或关闭需确认，继续编辑保留输入",
      "source": [
        "BankItemEditor"
      ],
      "group": "课程题库",
      "side": "管理端"
    },
    {
      "id": "A51",
      "name": "作答项与选项编辑",
      "type": "编辑区",
      "entry": "题目编辑的每一小问",
      "actions": "切作答方式、增删空位、设置判断值、排列选项、选择答案、增删作答项",
      "states": "缺答案、空位不符、切换题型、混合问",
      "expect": "自动题型与整题相符，答案键跟随调整",
      "source": [
        "ResponseEditor",
        "BankItemEditor"
      ],
      "group": "课程题库",
      "side": "管理端"
    },
    {
      "id": "A52",
      "name": "题图与待补材料",
      "type": "编辑区",
      "entry": "编辑题目结构与材料",
      "actions": "登记缺失、标记补齐、添加或调整配图、设定用途与归属、取消或移除",
      "states": "共用图、小问图、作答底图、不可编辑",
      "expect": "必要图与辅助图、仅核原文与学生可见可辨",
      "source": [
        "BankItemEditor",
        "BookClipEditor"
      ],
      "group": "课程题库",
      "side": "管理端"
    },
    {
      "id": "A53",
      "name": "核验、停用与重新解析",
      "type": "确认框",
      "entry": "题目详情或更多操作",
      "actions": "核验通过、停用、教材题重新解析、取消",
      "states": "材料不足、已锁面、解析失败、旧回执、已停用",
      "expect": "每项后果明确，历史可回看，解析成功重新核验",
      "source": [
        "CourseItemBank"
      ],
      "group": "课程题库",
      "side": "管理端"
    },
    {
      "id": "A54",
      "name": "课程归属审核队列",
      "type": "弹窗",
      "entry": "课程题库归属审核",
      "actions": "按审核状态筛选、刷新、打开审核或查看、分页",
      "states": "无申请、待处理、已裁决、已撤回",
      "expect": "区分归属审核和题目质量核验",
      "source": [
        "ScopeReviews"
      ],
      "group": "课程题库",
      "side": "管理端"
    },
    {
      "id": "A55",
      "name": "归属审核详情与裁决",
      "type": "详情面板",
      "entry": "选择一条归属申请",
      "actions": "看题与依据、填学生可见意见、驳回或通过并收录、返回",
      "states": "驳回缺原因、并发撤回、已处理",
      "expect": "正确更新申请和个人可见性，题目供选资格独立",
      "source": [
        "ScopeReviews"
      ],
      "group": "课程题库",
      "side": "管理端"
    },
    {
      "id": "A56",
      "name": "学习目标列表",
      "type": "主页面",
      "entry": "全局菜单「学习目标」",
      "actions": "筛领域与课程、关键词、新建、打开草稿或已发布目标、删除",
      "states": "空列表、无结果、不同版本",
      "expect": "显示正确任务数和版本，能继续未完配置",
      "source": [
        "TargetWorkspace"
      ],
      "group": "学习目标",
      "side": "管理端"
    },
    {
      "id": "A57",
      "name": "选择课程与目标名称",
      "type": "步骤页",
      "entry": "全局新建、从已发布领域模型创建学习目标或继续草稿第一步",
      "actions": "名称、领域、查课程、绑定教材入口、更换课程确认、下一步",
      "states": "课程未绑定、已有选项、取消替换",
      "expect": "明确切换后果，转到目标范围配置",
      "source": [
        "TargetWorkspace"
      ],
      "group": "学习目标",
      "side": "管理端"
    },
    {
      "id": "A58",
      "name": "达标要求与任务选择",
      "type": "步骤页",
      "entry": "目标配置第二步",
      "actions": "切已发布领域模型、章与关键词筛选、批量选择或清空、单项详情、前后移动",
      "states": "无可用模型、无任务、变更版本、已有选择",
      "expect": "从模型创建时预选指定的已发布版本，筛选不丢已选任务，整项采用定义",
      "source": [
        "TargetWorkspace"
      ],
      "group": "学习目标",
      "side": "管理端"
    },
    {
      "id": "A59",
      "name": "目标学生端预览",
      "type": "弹窗",
      "entry": "选中目标任务后预览学生端",
      "actions": "核对目标名称、任务、要求，返回",
      "states": "未选任务、多任务、长文本",
      "expect": "预览与所选任务一致，关闭保留配置",
      "source": [
        "TargetWorkspace"
      ],
      "group": "学习目标",
      "side": "管理端"
    },
    {
      "id": "A60",
      "name": "发布前检查与课程应用",
      "type": "步骤页",
      "entry": "目标第三步或打开已发布目标",
      "actions": "核对课程、模型、章节、准备情况、缺项、重新检查、返回调整",
      "states": "缺项阻断、检查中、已发布、可发布",
      "expect": "缺口能追到正确步骤，已发布状态可查",
      "source": [
        "CourseApplication",
        "TargetWorkspace"
      ],
      "group": "学习目标",
      "side": "管理端"
    },
    {
      "id": "A61",
      "name": "确认发布与核对回执",
      "type": "弹窗",
      "entry": "检查可发布后发布学习目标",
      "actions": "确认、取消、稍后核对、查询结果、原请求重试",
      "states": "新版替代、已存在旧空间、结果未知",
      "expect": "新建空间可选新版，原空间保留所选版本",
      "source": [
        "CourseApplication"
      ],
      "group": "学习目标",
      "side": "管理端"
    },
    {
      "id": "A62",
      "name": "删除学习目标",
      "type": "确认框",
      "entry": "目标列表删除",
      "actions": "阅读影响、取消、确认",
      "states": "不可删除、成功、并发变化",
      "expect": "删除对象明确，列表与可选目标一致",
      "source": [
        "TargetWorkspace"
      ],
      "group": "学习目标",
      "side": "管理端"
    },
    {
      "id": "A63",
      "name": "学习空间列表",
      "type": "主页面",
      "entry": "左侧学习空间",
      "actions": "按学生、账号、空间编号、教材或目标查找、分页、进入、返回",
      "states": "空列表、长名称、无匹配、读取失败",
      "expect": "选对学生和目标版本，返回保留查询",
      "source": [
        "SpaceWorkspace"
      ],
      "group": "学习空间",
      "side": "管理端"
    },
    {
      "id": "A64",
      "name": "空间教材",
      "type": "页签",
      "entry": "进入一个学习空间",
      "actions": "切换已采用章节、查看图表、教材引用和来源",
      "states": "无采用章节、旧版、数据表降级",
      "expect": "展示该空间采用的材料",
      "source": [
        "SpaceWorkspace",
        "AdoptedChapter",
        "RichContent"
      ],
      "group": "学习空间",
      "side": "管理端"
    },
    {
      "id": "A65",
      "name": "空间目标与掌握结果",
      "type": "页签",
      "entry": "空间详情切到学习目标",
      "actions": "刷新、按知识汇总、定位任务、查看各方面和证据",
      "states": "待计算、失败、保留上次、未测、估计、待复测",
      "expect": "区分观测与估计、当前与旧结果",
      "source": [
        "SpaceWorkspace",
        "KnowledgeOverview"
      ],
      "group": "学习空间",
      "side": "管理端"
    },
    {
      "id": "A66",
      "name": "评价证据与来源事实",
      "type": "抽屉",
      "entry": "从任务或事件打开评价证据",
      "actions": "查看更多、核资格与用题依据、看原题原答、系统帮助、来源事实、返回",
      "states": "无证据、未更新、图像作答、来源缺失",
      "expect": "证据、当时题版与判据可互相定位",
      "source": [
        "EvidenceDrawer",
        "EvidenceSource"
      ],
      "group": "学习空间",
      "side": "管理端"
    },
    {
      "id": "A67",
      "name": "空间事件",
      "type": "页签",
      "entry": "空间详情切到空间事件",
      "actions": "按日期、事件类型、活动或编号筛选、分页、看详情",
      "states": "无记录、无匹配、迟到更新",
      "expect": "顺序可辨，筛选对象正确",
      "source": [
        "SpaceEvents"
      ],
      "group": "学习空间",
      "side": "管理端"
    },
    {
      "id": "A68",
      "name": "事件详情与证据跳转",
      "type": "抽屉",
      "entry": "从空间事件选择详情",
      "actions": "查消息、原答、目标变化、评价更新、关联编号、跳到证据、关闭",
      "states": "仅消息、多个引用、待确认、无引用",
      "expect": "往返对应事件和证据，筛选不丢失",
      "source": [
        "SpaceEvents",
        "EvidenceDrawer"
      ],
      "group": "学习空间",
      "side": "管理端"
    },
    {
      "id": "A69",
      "name": "模型分配",
      "type": "主页面",
      "entry": "全局菜单「AI 模型管理」",
      "actions": "切业务场景、查看默认模型与步骤、配置来源、图片能力和生效差异",
      "states": "全局继承、场景默认、步骤例外、读取失败",
      "expect": "能追溯某一步实际模型，跨场景保留暂存",
      "source": [
        "ModelWorkspace"
      ],
      "group": "AI 模型管理",
      "side": "管理端"
    },
    {
      "id": "A70",
      "name": "设置模型",
      "type": "抽屉",
      "entry": "全局更换、设置场景默认或指定步骤",
      "actions": "选择可用模型、沿用上级、查看影响、暂存、取消",
      "states": "依赖图片、结构化、无兼容项",
      "expect": "影响步数明确，暂存与生效可辨",
      "source": [
        "ModelWorkspace"
      ],
      "group": "AI 模型管理",
      "side": "管理端"
    },
    {
      "id": "A71",
      "name": "检查更改与生效",
      "type": "抽屉",
      "entry": "有暂存更改后检查",
      "actions": "核对实际变化及来源变化、填说明、返回调整、确认生效",
      "states": "无实际切换、旧修订、重复提交、冲突",
      "expect": "新配置只影响后续受理的执行",
      "source": [
        "ModelWorkspace"
      ],
      "group": "AI 模型管理",
      "side": "管理端"
    },
    {
      "id": "A72",
      "name": "变更记录与恢复",
      "type": "抽屉",
      "entry": "AI 模型管理右上变更记录",
      "actions": "查看历史、恢复到变更前、检查暂存、关闭",
      "states": "初始配置、不可用历史模型、空记录",
      "expect": "只恢复分配，核对后再生效",
      "source": [
        "ModelWorkspace"
      ],
      "group": "AI 模型管理",
      "side": "管理端"
    },
    {
      "id": "A73",
      "name": "放弃更改与离开",
      "type": "确认框",
      "entry": "分配有暂存时放弃、切菜单或浏览器返回",
      "actions": "取消离开、确认放弃",
      "states": "已有新资源、暂存多项、返回路由",
      "expect": "仅放弃未生效的分配，已保存资源保留",
      "source": [
        "ModelWorkspace",
        "AdminApp"
      ],
      "group": "AI 模型管理",
      "side": "管理端"
    },
    {
      "id": "A74",
      "name": "模型列表",
      "type": "页签",
      "entry": "AI 模型管理切模型列表",
      "actions": "搜索、状态筛选、重置、添加、配置、测试、引用、启停",
      "states": "停用、无匹配、关联供应商、已分配",
      "expect": "识别当前能力、可用状态和被引用范围",
      "source": [
        "ResourceList"
      ],
      "group": "AI 模型管理",
      "side": "管理端"
    },
    {
      "id": "A75",
      "name": "供应商列表",
      "type": "页签",
      "entry": "AI 模型管理切供应商",
      "actions": "搜名称或地址、筛选、添加、管理、测试、看模型、启停",
      "states": "无结果、被使用、不可用",
      "expect": "识别连接状态和关联模型",
      "source": [
        "ResourceList"
      ],
      "group": "AI 模型管理",
      "side": "管理端"
    },
    {
      "id": "A76",
      "name": "供应商配置与凭据",
      "type": "抽屉",
      "entry": "供应商添加或管理",
      "actions": "配置名称、协议、允许的地址、填写或更换凭据、测试、保存",
      "states": "凭据留空、校验失败、旧地址只读、在用",
      "expect": "敏感值受保护，影响范围与处理结果明确",
      "source": [
        "ResourceList"
      ],
      "group": "AI 模型管理",
      "side": "管理端"
    },
    {
      "id": "A77",
      "name": "模型配置与复制",
      "type": "抽屉",
      "entry": "模型添加、配置或复制为新模型",
      "actions": "选供应商、标识、输入能力、推理、Token 和超时，测试或保存",
      "states": "引用后只读、参数变化、供应商未启用",
      "expect": "区分配置、测试与业务分配",
      "source": [
        "ResourceList"
      ],
      "group": "AI 模型管理",
      "side": "管理端"
    },
    {
      "id": "A78",
      "name": "测试、启停和使用明细",
      "type": "抽屉",
      "entry": "资源列表或配置抽屉",
      "actions": "查生效步骤或关联模型、前往对应资源、测试、验证并启用、确认停用",
      "states": "测试过期、引用阻断、暂存占用、失败",
      "expect": "能判断测试成本和停用阻断原因，回到原对象",
      "source": [
        "ResourceList",
        "ModelWorkspace"
      ],
      "group": "AI 模型管理",
      "side": "管理端"
    },
    {
      "id": "F01",
      "name": "首次进入并创建空间",
      "entry": "测试学生未创建空间，目标已发布",
      "steps": [
        [
          "S02",
          "登录"
        ],
        [
          "S03",
          "按账号条件完成使用确认"
        ],
        [
          "S04",
          "选择可用目标创建空间"
        ],
        [
          "S01",
          "核对首页目标"
        ]
      ],
      "states": "暂不参与、无可用课程、请求结果未知",
      "expect": "条件满足后只出现一个对应空间",
      "group": "学生端",
      "side": "学生端"
    },
    {
      "id": "F02",
      "name": "切换空间与退出",
      "entry": "同一账号有两个目标版本，能力总数分别为 9 项和 12 项，成就进度不同",
      "steps": [
        [
          "S06",
          "打开顶部切换"
        ],
        [
          "S05",
          "进入另一空间"
        ],
        [
          "S01",
          "核对目标、成长和引导内容，进入「我的成就」点选徽章后返回"
        ],
        [
          "S06",
          "退出"
        ],
        [
          "S02",
          "检查登录入口"
        ]
      ],
      "states": "取消切换、断连、重复点击、尚无徽章、已获得和未获得、目标 12 项只评价了 9 项",
      "expect": "目标和记录隔离，10 项档只在 12 项目标下可见，进度与获得日期只来自当前空间，不重播庆祝，退出后不再显示内容",
      "group": "学生端",
      "side": "学生端"
    },
    {
      "id": "F03",
      "name": "菜单返回与首页提问",
      "entry": "分别准备新空间和身高题第二问未完成的空间",
      "steps": [
        [
          "S01",
          "输入问题但不发送"
        ],
        [
          "S06",
          "点一级菜单「学习室」"
        ],
        [
          "S18",
          "核对当前现场"
        ],
        [
          "S39",
          "临时查错题"
        ],
        [
          "S18",
          "切回核对第二问草稿和面板"
        ],
        [
          "S19",
          "追问当前题"
        ],
        [
          "S01",
          "核对原位置和提问，直接发送新问题"
        ],
        [
          "S18",
          "核对新问题"
        ],
        [
          "S20",
          "查看讲解进度"
        ]
      ],
      "states": "草稿未发送、输入法回车、重试、拒绝讲解、从错题本返回、当前是每日挑战时切回仍在同一题",
      "expect": "首页无重复按钮。菜单不代发消息、不改原活动，不覆盖作答。学习室追问沿用当前上下文。首页发送只开启一次独立自由交谈，不误接原题",
      "group": "学生端",
      "side": "学生端"
    },
    {
      "id": "F04",
      "name": "从目标和掌握情况查看同一能力",
      "entry": "目标 30 项，已评价 12 项，整体待加强 3 项",
      "steps": [
        [
          "S01",
          "点未评价的「看看有哪些」"
        ],
        [
          "S07",
          "核对 18 项未评价能力并查看全部目标"
        ],
        [
          "S09",
          "查看一项已评价能力"
        ],
        [
          "S08",
          "从第一节待加强切到迁移待加强"
        ],
        [
          "S39",
          "切到错题本"
        ],
        [
          "S08",
          "菜单切回核对 2 项及位置"
        ],
        [
          "S01",
          "点整体待加强"
        ],
        [
          "S08",
          "核对 3 项"
        ],
        [
          "S09",
          "关闭详情核对列表"
        ],
        [
          "S01",
          "返回原位置"
        ],
        [
          "S08",
          "菜单切回并清除筛选"
        ],
        [
          "S09",
          "核对同一能力后请求讲解"
        ],
        [
          "S18",
          "核对主题"
        ]
      ],
      "states": "首页按状态进入、跨节去重、整体已达标但迁移待加强、多个方面到期、全未知、暂无可比历史、目标读取失败",
      "expect": "首页与整体待加强均列相同的 3 项。迁移待加强 2 项须包含只属于第三节的示例能力，突出迁移列。详情一致，关闭保留筛选，清除筛选回到 12 项，统计不变。未评价从目标查看",
      "group": "学生端",
      "side": "学生端"
    },
    {
      "id": "F05",
      "name": "按日期查找、继续与回顾",
      "entry": "同一教学周一听讲、周三提交随堂练习，周二只有独立闲聊",
      "steps": [
        [
          "S01",
          "点击学习天数"
        ],
        [
          "S10",
          "逐日选择、取消和清除筛选，搜索并继续"
        ],
        [
          "S11",
          "定位断点"
        ],
        [
          "S21",
          "结束本次教学"
        ],
        [
          "S10",
          "选回周一查同一记录"
        ],
        [
          "S11",
          "只读回看"
        ],
        [
          "S10",
          "返回原日期、筛选和列表位置"
        ]
      ],
      "states": "另从 S01 展开多条续学记录选较早的教学、挑战中恢复原教学再从记录续做当天挑战、嵌套补讲、跨月、加载更多、已关闭记录",
      "expect": "周一和周三都能查到同一条教学记录，清除筛选不重复。周二不点亮，仍可查交谈。仅普通教学计入首页续学，恢复所选根活动的实际断点，普通随堂练习随原教学恢复",
      "group": "学生端",
      "side": "学生端"
    },
    {
      "id": "F06",
      "name": "教材定位与能力追溯",
      "entry": "第一单元读到第 3 页，分别核对已评价和未评价状态",
      "steps": [
        [
          "S01",
          "看教材"
        ],
        [
          "S18",
          "打开辅助面板"
        ],
        [
          "S12",
          "从第 3 页打开目录"
        ],
        [
          "S14",
          "继续阅读并核对原位置"
        ],
        [
          "S14",
          "点第一节主体"
        ],
        [
          "S12",
          "核对第 2 页并重开目录"
        ],
        [
          "S14",
          "点第二节能力入口"
        ],
        [
          "S15",
          "核对 14 项"
        ],
        [
          "S16",
          "查看分项状态或出处"
        ],
        [
          "S12",
          "打开出处所在页"
        ]
      ],
      "states": "切换屏幕方向、长标题、页面读取失败、草稿与未交作答、目标外任务、旧方法、无证据。另试从目录打开全部 30 项能力",
      "expect": "阅读位置、章节范围与教材出处相符。分节统计 7、14、6、5，去重后 30。已启用方面均可选，未评价不显示概率，操作对应所选方面。评价依据在学习档案查看",
      "group": "学生端",
      "side": "学生端"
    },
    {
      "id": "F07",
      "name": "查阅材料与引用提问",
      "entry": "教材书页上有多道题，同一空间有能力项和带图错题，对话中留有草稿",
      "steps": [
        [
          "S12",
          "缩放、翻页"
        ],
        [
          "S18",
          "最大化辅助面板再还原"
        ],
        [
          "S13",
          "点击题目或拖出选区"
        ],
        [
          "S19",
          "带引用发送"
        ],
        [
          "S13",
          "从回复看选区"
        ]
      ],
      "states": "取消框选、移除引用、横竖切换、隐藏后重开。另从 S18 按章节查能力项、搜索筛选错题，分别在 S19 引用、移除和发送。先选理解，再点卡片空白处回到整项并引用，操作不误发也不覆盖草稿，错题默认练同构题",
      "expect": "浏览不代发，草稿保留。引用唯一，能在原书页复位。引用错题再翻书，发送时仍指向原题及必要配图",
      "group": "学生端",
      "side": "学生端"
    },
    {
      "id": "F08",
      "name": "已采用章节与图表",
      "entry": "仅提供已采用章节的空间",
      "steps": [
        [
          "S05",
          "切到对应空间"
        ],
        [
          "S17",
          "读章节与数据表"
        ],
        [
          "S19",
          "引用此处提问"
        ]
      ],
      "states": "图表无法绘制、章节不可用",
      "expect": "从降级内容仍能认出引用对象",
      "group": "学生端",
      "side": "学生端"
    },
    {
      "id": "F09",
      "name": "推进教学和返回父活动",
      "entry": "正在分数除法讲解",
      "steps": [
        [
          "S19",
          "收到「查看教材第 5 页」"
        ],
        [
          "S18",
          "点击引用后核对页码并收起面板"
        ],
        [
          "S19",
          "要求换方法或继续追问"
        ],
        [
          "S20",
          "询问学到哪一步"
        ],
        [
          "S21",
          "插入讲解并返回"
        ],
        [
          "S19",
          "反馈疑问或已懂"
        ]
      ],
      "states": "面板已收起、正在查看错题、忽略引用继续交流、拒绝、切换主题、用自然语言结束、快捷回复数量随情境变化",
      "expect": "消息到达不展开面板、不替换错题。点击后才定位到教材第 5 页，保留草稿和作答进度。学生能辨认当前主题和原进度",
      "group": "学生端",
      "side": "学生端"
    },
    {
      "id": "F10",
      "name": "消息断连与恢复",
      "entry": "刚发出消息",
      "steps": [
        [
          "S19",
          "发送"
        ],
        [
          "S22",
          "保留未确认消息"
        ],
        [
          "S06",
          "重连"
        ],
        [
          "S22",
          "查原请求，已收只读进度或继续处理，明确未收且可重试才重发"
        ],
        [
          "S18",
          "查回复"
        ]
      ],
      "states": "断网、迟到响应、暂存失败、查询失败",
      "expect": "无重复消息，草稿和引用不串活动，未确认时不报成功",
      "group": "学生端",
      "side": "学生端"
    },
    {
      "id": "F11",
      "name": "随堂练习与反馈",
      "entry": "普通教学中可请求练习，或首页有当天挑战",
      "steps": [
        [
          "S19",
          "请求试一试"
        ],
        [
          "S24",
          "在教师发言中读题"
        ],
        [
          "S27",
          "分问作答"
        ],
        [
          "S31",
          "提交"
        ],
        [
          "S32",
          "接收教师讲评、查看解法并追问"
        ]
      ],
      "states": "另测 S01 开始每日挑战，临时查错题后从学习室切回，再从学习记录恢复原教学。分别测试当天继续、略过、全空、答错与跨日。随堂练习另测临时无题、待反馈、漏答、题卡前后均有学生发言",
      "expect": "相邻消息间距 20 CSS 像素，题卡内不重复加距。讲评单独发出，原卡只读。挑战为独立的根教学活动。切回仍在当前挑战，恢复原教学后挑战暂停。当日从「继续挑战」或学习记录接回同一题，不计入续学列表，次日只读。练习不计入能力评价",
      "group": "学生端",
      "side": "学生端"
    },
    {
      "id": "F12",
      "name": "客观与混合题",
      "entry": "分别准备判断、单选、多选和选择加理由",
      "steps": [
        [
          "S24",
          "查看题卡"
        ],
        [
          "S25",
          "选项改选或撤销"
        ],
        [
          "S27",
          "混合题补理由"
        ],
        [
          "S31",
          "确认"
        ],
        [
          "S32",
          "对照反馈"
        ]
      ],
      "states": "选错讲对、选对讲错、判断为假",
      "expect": "选项回显与反馈逐项一致",
      "group": "学生端",
      "side": "学生端"
    },
    {
      "id": "F13",
      "name": "数学输入与漏答",
      "entry": "含两小问、多个空，至少一处可填 0",
      "steps": [
        [
          "S24",
          "读空位"
        ],
        [
          "S26",
          "输入零和分数"
        ],
        [
          "S31",
          "留一处并返回补答"
        ],
        [
          "S26",
          "定位缺项"
        ],
        [
          "S31",
          "再提交"
        ],
        [
          "S32",
          "核对"
        ]
      ],
      "states": "全空、仍然提交、输入法切换",
      "expect": "零值算已答，回填位置正确",
      "group": "学生端",
      "side": "学生端"
    },
    {
      "id": "F14",
      "name": "看图与电子笔迹",
      "entry": "含必要配图与作答底图",
      "steps": [
        [
          "S24",
          "读题"
        ],
        [
          "S28",
          "放大、画线、撤销、重画"
        ],
        [
          "S31",
          "提交"
        ],
        [
          "S32",
          "回看"
        ]
      ],
      "states": "必要图失败、只缺辅助图、旋转",
      "expect": "图、笔迹与所属问一致",
      "group": "学生端",
      "side": "学生端"
    },
    {
      "id": "F15",
      "name": "拍照、共用与移除",
      "entry": "多问练习有一张合写照片",
      "steps": [
        [
          "S24",
          "选小问"
        ],
        [
          "S29",
          "拍照或传图"
        ],
        [
          "S30",
          "复用并只移除第二问"
        ],
        [
          "S31",
          "确认"
        ],
        [
          "S32",
          "查看原答"
        ]
      ],
      "states": "相机拒绝、上传中取消、仅照片",
      "expect": "保留正确问的照片，另一问可补答",
      "group": "学生端",
      "side": "学生端"
    },
    {
      "id": "F16",
      "name": "选择检测与调整题单",
      "entry": "目标含多章节、多项能力",
      "steps": [
        [
          "S01",
          "测一测"
        ],
        [
          "S33",
          "分别按章节、能力、自己说指定"
        ],
        [
          "S34",
          "调整或暂不开始"
        ],
        [
          "S33",
          "重新选范围"
        ],
        [
          "S34",
          "核对题量"
        ]
      ],
      "states": "另从 S18 能力卡分别选择整项、单一方面。已有草稿、待确认题单、缺题、只测部分、准备失败",
      "expect": "同一能力跨节不重复选，同名不同能力可辨认。选测不超目标。指定理解时只准备理解，有歧义先澄清。取消后不占用检测",
      "group": "学生端",
      "side": "学生端"
    },
    {
      "id": "F17",
      "name": "完成正式检测",
      "entry": "已准备含多问题目的题单",
      "steps": [
        [
          "S34",
          "确认开始"
        ],
        [
          "S35",
          "填答第一题"
        ],
        [
          "S31",
          "提交"
        ],
        [
          "S35",
          "继续至末题"
        ],
        [
          "S38",
          "核对逐问反馈"
        ],
        [
          "S09",
          "查看对应能力"
        ]
      ],
      "states": "部分未答、最后一题缺失、迟到反馈",
      "expect": "每题只提交一次，区分讲评与评价进度",
      "group": "学生端",
      "side": "学生端"
    },
    {
      "id": "F18",
      "name": "跳过或中断检测",
      "entry": "有多道题的检测",
      "steps": [
        [
          "S35",
          "在当前轮点有疑问"
        ],
        [
          "S36",
          "取消后再确认跳过"
        ],
        [
          "S35",
          "到下一题"
        ],
        [
          "S36",
          "尝试离开，先取消核对原题，再确认中断"
        ],
        [
          "S11",
          "回看"
        ]
      ],
      "states": "首题中断、提交同时中断、末题跳过",
      "expect": "跳过不可补答，已交作答可回看",
      "group": "学生端",
      "side": "学生端"
    },
    {
      "id": "F19",
      "name": "刷新、关页与占用",
      "entry": "检测中已输入部分答案",
      "steps": [
        [
          "S35",
          "原页刷新"
        ],
        [
          "S37",
          "在另一窗口重新检查"
        ],
        [
          "S35",
          "原窗口继续或关闭"
        ],
        [
          "S37",
          "重开后结束占用"
        ],
        [
          "S01",
          "返回首页"
        ]
      ],
      "states": "提交回包丢失时先核对原答、原窗口仍在、部分草稿和附件无法恢复",
      "expect": "原窗口独占答题，关页后不从其他页续答",
      "group": "学生端",
      "side": "学生端"
    },
    {
      "id": "F20",
      "name": "到期复测",
      "entry": "有上次达标且到期的评价方面",
      "steps": [
        [
          "S01",
          "进入首页"
        ],
        [
          "S23",
          "核对提醒、暂缓后再次发起"
        ],
        [
          "S34",
          "核实范围"
        ],
        [
          "S35",
          "完成复测"
        ],
        [
          "S38",
          "查讲评"
        ],
        [
          "S08",
          "回看掌握情况"
        ]
      ],
      "states": "另从能力卡选择标有「待复测」的方面，点「复测」核对题单。切换到未到期方面仍为「测一测」。多项到期、整项仍达标、双击、当晚换设备与次日早晨回访、转入对话、中断后再约",
      "expect": "说明与被复测方面一致。22 时暂缓，当晚换设备不重复提醒，次日 8 时仍到期才重现。只更新被复测的方面",
      "group": "学生端",
      "side": "学生端"
    },
    {
      "id": "F21",
      "name": "上传多题并选择收录",
      "entry": "准备一张含多题的练习照片",
      "steps": [
        [
          "S39",
          "添加错题"
        ],
        [
          "S41",
          "选择并识别"
        ],
        [
          "S42",
          "对照原图勾选其中一题"
        ],
        [
          "S39",
          "查收录"
        ],
        [
          "S40",
          "核对原题"
        ]
      ],
      "states": "未勾选、重拍、部分提交、已有题",
      "expect": "仅所选完整原题入册，不带外部作答",
      "group": "学生端",
      "side": "学生端"
    },
    {
      "id": "F22",
      "name": "识别错误与补图",
      "entry": "数字识别有误或漏掉必要图",
      "steps": [
        [
          "S41",
          "识别"
        ],
        [
          "S42",
          "找到不完整题"
        ],
        [
          "S43",
          "更正文字"
        ],
        [
          "S44",
          "补图或框选重识别"
        ],
        [
          "S42",
          "重新核对"
        ]
      ],
      "states": "零候选、取消补图、超范围",
      "expect": "当前候选与其他候选互不覆盖",
      "group": "学生端",
      "side": "学生端"
    },
    {
      "id": "F23",
      "name": "收录进度与撤回",
      "entry": "存在归属待审核的题目",
      "steps": [
        [
          "S42",
          "提交审核"
        ],
        [
          "S45",
          "查看进度并取消一次撤回，再确认撤回"
        ],
        [
          "S39",
          "刷新错题列表"
        ]
      ],
      "states": "审核先到、驳回、无申请",
      "expect": "最终状态与审核结果一致，未通过不计已见",
      "group": "学生端",
      "side": "学生端"
    },
    {
      "id": "F24",
      "name": "查看错题原始检测",
      "entry": "当前练习第二问有未交作答，另有一道错题带检测与个人上传来源",
      "steps": [
        [
          "S39",
          "按来源和题型查找"
        ],
        [
          "S40",
          "查看原检测记录"
        ],
        [
          "S11",
          "只读核对作答和反馈，点「返回原题」"
        ],
        [
          "S40",
          "回到同一错题详情"
        ],
        [
          "S39",
          "关闭详情核对筛选和列表位置"
        ],
        [
          "S18",
          "点一级菜单「学习室」核对第二问"
        ]
      ],
      "states": "只有上传来源、停用题、旧版本、原检测嵌在已暂停的教学中",
      "expect": "回看页只保留「返回原题」，保留列表选择。查看原题版不恢复已暂停的教学，不改当前练习作答",
      "group": "学生端",
      "side": "学生端"
    },
    {
      "id": "F25",
      "name": "按错题讲解",
      "entry": "含两个小问的错题",
      "steps": [
        [
          "S40",
          "选择讲解"
        ],
        [
          "S46",
          "指定第二问并补充问题"
        ],
        [
          "S18",
          "查看讲解"
        ],
        [
          "S40",
          "返回同一道错题"
        ],
        [
          "S39",
          "关闭详情核对列表位置"
        ]
      ],
      "states": "整题提问、取消、必要图",
      "expect": "教师聚焦指定原问，仍能回原题",
      "group": "学生端",
      "side": "学生端"
    },
    {
      "id": "F26",
      "name": "错题重做与同构练习",
      "entry": "已有错题可练",
      "steps": [
        [
          "S40",
          "先选择重做"
        ],
        [
          "S47",
          "再按同构或指定要求练"
        ],
        [
          "S24",
          "核对原题或新题"
        ],
        [
          "S32",
          "对照反馈"
        ]
      ],
      "states": "指定题型、改题要求、不可重做",
      "expect": "题面与意图对应，练习不改变原检测",
      "group": "学生端",
      "side": "学生端"
    },
    {
      "id": "F27",
      "name": "移出错题",
      "entry": "已有单来源和多来源记录",
      "steps": [
        [
          "S40",
          "看来源"
        ],
        [
          "S48",
          "取消后确认移出"
        ],
        [
          "S39",
          "查筛选结果"
        ],
        [
          "S10",
          "核对历史"
        ]
      ],
      "states": "移出前收到迟到反馈、之后再次答错",
      "expect": "不丢原记录，新的有效错答按规则再收录",
      "group": "学生端",
      "side": "学生端"
    },
    {
      "id": "F28",
      "name": "登录与全局导航",
      "entry": "管理员或不匹配身份",
      "steps": [
        [
          "A01",
          "登录"
        ],
        [
          "A02",
          "切换模块、折叠、返回和重连"
        ],
        [
          "A03",
          "查分页和编号"
        ],
        [
          "A02",
          "退出"
        ]
      ],
      "states": "权限不符、窄屏菜单打开时 Tab 与 Enter 不触发背景筛选、Esc 回到入口、常驻侧栏不锁焦点、剪贴板拒绝",
      "expect": "四项全局菜单无分类标题，导航与当前位置一致，编号可取。题库切到学习目标后点侧栏领域管理回原题库，点顶栏领域管理回列表。前进、后退按各自历史定位。待处理事项分类齐全，同一事项只计一次，跨课程直达时带入目标条件，返回保留原位置",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F29",
      "name": "新建并查找领域",
      "entry": "可创建领域的测试账号",
      "steps": [
        [
          "A04",
          "按名称与 ID 查找"
        ],
        [
          "A05",
          "新建并核对保存"
        ],
        [
          "A07",
          "打开详情"
        ]
      ],
      "states": "同名、回包丢失、暂存不可用",
      "expect": "只建一条，备注能回读。结果未知且原请求可恢复时允许离开后核对，无法恢复先提示风险",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F30",
      "name": "课程创建与改名",
      "entry": "有空领域",
      "steps": [
        [
          "A07",
          "搜索课程"
        ],
        [
          "A08",
          "创建再编辑"
        ],
        [
          "A07",
          "按新名或 ID 查找"
        ],
        [
          "A10",
          "进入课程"
        ]
      ],
      "states": "同名、长备注、取消",
      "expect": "各层级名称和所属领域一致，课程入口与全局入口分隔，区分领域模型和 AI 模型管理",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F31",
      "name": "删除空课程和领域",
      "entry": "隔离的空对象和已有依赖对象",
      "steps": [
        [
          "A07",
          "查待删课程"
        ],
        [
          "A09",
          "先取消再试删除"
        ],
        [
          "A04",
          "找所属领域"
        ],
        [
          "A06",
          "检查删除"
        ]
      ],
      "states": "已绑定、已有课程、并发变化",
      "expect": "仅清除允许对象，拒绝原因可见",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F32",
      "name": "绑定教材与导入",
      "entry": "未绑定的课程与多份原件",
      "steps": [
        [
          "A10",
          "进入教材原件"
        ],
        [
          "A11",
          "登记教材"
        ],
        [
          "A13",
          "排序导入"
        ],
        [
          "A14",
          "核对总数和顺序"
        ]
      ],
      "states": "失败续登、文件顺序颠倒、已有绑定",
      "expect": "登记与文件导入状态可独立核对",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F33",
      "name": "查阅和删除教材",
      "entry": "有多页教材及可删除的隔离样本",
      "steps": [
        [
          "A12",
          "从直达地址进入"
        ],
        [
          "A14",
          "翻页缩放和全屏"
        ],
        [
          "A15",
          "核对删除限制"
        ],
        [
          "A10",
          "返回课程"
        ]
      ],
      "states": "无效教材参数、已有内容、取消删除",
      "expect": "原页可读，删除后课程仍保留",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F34",
      "name": "生成教材内容与恢复",
      "entry": "原件导入完成",
      "steps": [
        [
          "A16",
          "进入版本列表"
        ],
        [
          "A17",
          "确认生成"
        ],
        [
          "A18",
          "查看进度、按需续跑"
        ],
        [
          "A19",
          "打开草稿"
        ]
      ],
      "states": "重复请求、断连、额度或处理失败",
      "expect": "同一执行可追溯到草稿",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F35",
      "name": "教材核对与选区修正",
      "entry": "待核对项含截图边缘问题",
      "steps": [
        [
          "A19",
          "定位下一处"
        ],
        [
          "A20",
          "选节点"
        ],
        [
          "A21",
          "核对依据"
        ],
        [
          "A23",
          "编辑"
        ],
        [
          "A24",
          "对比参考框并调选区"
        ],
        [
          "A21",
          "复核"
        ]
      ],
      "states": "仅缺装饰、缺必要标注、取消重画",
      "expect": "核对所见与保存截图相符",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F36",
      "name": "节点增删改和重开",
      "entry": "草稿中有缺漏或错误节点",
      "steps": [
        [
          "A20",
          "展开内容树"
        ],
        [
          "A22",
          "查看详情"
        ],
        [
          "A23",
          "新增同级或子节点"
        ],
        [
          "A25",
          "删除测试节点"
        ],
        [
          "A21",
          "重新核对"
        ]
      ],
      "states": "已发布、结构无效、删除受阻",
      "expect": "树层级、原文与待核对数量同步",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F37",
      "name": "内容版本发布与复制",
      "entry": "可发布草稿及含待办草稿",
      "steps": [
        [
          "A16",
          "核对来源"
        ],
        [
          "A26",
          "发布、复制或删除隔离草稿"
        ],
        [
          "A16",
          "核对状态"
        ],
        [
          "A19",
          "只读查阅"
        ]
      ],
      "states": "受阻、取消、复制后编辑",
      "expect": "原发布版和草稿状态可辨",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F38",
      "name": "从教材提炼模型",
      "entry": "已有已发布教材内容",
      "steps": [
        [
          "A27",
          "打开模型列表"
        ],
        [
          "A28",
          "选择依据"
        ],
        [
          "A18",
          "查看执行与失败恢复"
        ],
        [
          "A29",
          "进入知识与任务"
        ]
      ],
      "states": "没有已发布内容、继续未完步骤",
      "expect": "模型与教材版本相符",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F39",
      "name": "追溯知识与任务",
      "entry": "已生成含出处及原稿的模型",
      "steps": [
        [
          "A29",
          "搜索并对照原稿"
        ],
        [
          "A30",
          "查知识"
        ],
        [
          "A34",
          "打开关联任务"
        ],
        [
          "A31",
          "查提炼依据"
        ],
        [
          "A32",
          "对照原页"
        ]
      ],
      "states": "复用章节、手工修订、旧版少依据",
      "expect": "来回定位保持正确版本与选择",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F40",
      "name": "新增知识及直接考查",
      "entry": "可编辑模型草稿",
      "steps": [
        [
          "A29",
          "新增知识"
        ],
        [
          "A33",
          "填来源及配套任务"
        ],
        [
          "A35",
          "设置能力要求"
        ],
        [
          "A36",
          "确认核心知识"
        ],
        [
          "A30",
          "回读"
        ]
      ],
      "states": "只存知识、取消、最后一条关系",
      "expect": "能识别缺直接考查的影响",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F41",
      "name": "配置知识运用任务",
      "entry": "有可用知识和前置任务",
      "steps": [
        [
          "A29",
          "新增运用任务"
        ],
        [
          "A35",
          "编辑能力和评估要求"
        ],
        [
          "A36",
          "选关系与依据"
        ],
        [
          "A34",
          "核查定义"
        ]
      ],
      "states": "切理解、无迁移约束、自指、循环",
      "expect": "直接考查和教学依赖可区分",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F42",
      "name": "处理争议与未入选项",
      "entry": "有待核对和未入选项",
      "steps": [
        [
          "A29",
          "筛待核对"
        ],
        [
          "A39",
          "查看未入选项"
        ],
        [
          "A38",
          "打开关联事项"
        ],
        [
          "A32",
          "查教材"
        ],
        [
          "A38",
          "补建、保留或移出后复核"
        ]
      ],
      "states": "已处理再打开、跨条目、原因不全",
      "expect": "结论与来源可回查",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F43",
      "name": "移除与回看旧版",
      "entry": "隔离草稿、仅含旧定义的版本",
      "steps": [
        [
          "A29",
          "选草稿"
        ],
        [
          "A37",
          "取消或确认移除"
        ],
        [
          "A29",
          "切历史版本"
        ],
        [
          "A40",
          "看只读详情"
        ]
      ],
      "states": "最后一条关联、历史格式不可获得",
      "expect": "当前编辑和历史查阅互不干扰",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F44",
      "name": "生成与审核独立基准",
      "entry": "可建题的领域草稿",
      "steps": [
        [
          "A27",
          "选本版"
        ],
        [
          "A41",
          "准备、停批或继续"
        ],
        [
          "A42",
          "核对题面、判据、试答和疑点"
        ],
        [
          "A41",
          "确认下一张并查队列"
        ]
      ],
      "states": "缺图、复核未完、跳过",
      "expect": "队列与每张确认记录一致",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F45",
      "name": "迁移基准与发布",
      "entry": "独立题已确认",
      "steps": [
        [
          "A41",
          "准备迁移"
        ],
        [
          "A42",
          "对照独立题"
        ],
        [
          "A43",
          "按依据裁决"
        ],
        [
          "A27",
          "返回版本"
        ],
        [
          "A26",
          "核实发布条件"
        ]
      ],
      "states": "单题错误、类型不适用、理由缺失",
      "expect": "排除原因和最终启用范围可解释",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F46",
      "name": "基准修订与替换",
      "entry": "有需修改候选或已停用的发布基准",
      "steps": [
        [
          "A34",
          "打开基准题"
        ],
        [
          "A41",
          "定位角色"
        ],
        [
          "A44",
          "修订或重出"
        ],
        [
          "A42",
          "再核实"
        ],
        [
          "A44",
          "确认替换"
        ]
      ],
      "states": "复核失败、旧题停用、已发布",
      "expect": "正确引用新题，保留原类型及审阅记录",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F47",
      "name": "定位题目与教材对照",
      "entry": "含多来源、多状态题目",
      "steps": [
        [
          "A45",
          "筛选、排序和翻页"
        ],
        [
          "A46",
          "切相邻题"
        ],
        [
          "A47",
          "看教材原页"
        ],
        [
          "A45",
          "返回"
        ]
      ],
      "states": "切菜单、无匹配、同名不同页、非教材来源",
      "expect": "来源无误。跨模块返回或刷新保留有效筛选、排序、页码、选中题及滚动位置，不重开临时弹窗和确认框",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F48",
      "name": "手工录题与图文编辑",
      "entry": "课程内允许录题",
      "steps": [
        [
          "A45",
          "手工录题"
        ],
        [
          "A50",
          "录题干和小问"
        ],
        [
          "A51",
          "增删作答项与选项"
        ],
        [
          "A52",
          "调整可用图或登记缺项"
        ],
        [
          "A50",
          "保存"
        ]
      ],
      "states": "多问、混合作答、放弃编辑、缺材料",
      "expect": "题型与空位一致，私有答案独立",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F49",
      "name": "逐问核验与预览",
      "entry": "有待完善或待核验题",
      "steps": [
        [
          "A46",
          "看缺项"
        ],
        [
          "A48",
          "核答案和解法"
        ],
        [
          "A49",
          "模拟作答"
        ],
        [
          "A53",
          "确认通过"
        ],
        [
          "A45",
          "查状态"
        ]
      ],
      "states": "锁面、未补齐、已核验只读",
      "expect": "学生题面与预览相同，模拟不影响评价",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F50",
      "name": "重新解析与停用",
      "entry": "教材题及允许停用的测试题",
      "steps": [
        [
          "A46",
          "选择题目"
        ],
        [
          "A53",
          "确认重新解析"
        ],
        [
          "A48",
          "复核新结果"
        ],
        [
          "A53",
          "核对停用影响"
        ]
      ],
      "states": "失败、取消、过期回执",
      "expect": "失败时原题可查，停用后退出供选",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F51",
      "name": "创建与预览学习目标",
      "entry": "两门课程，同一课程有两个已发布版本和一个草稿版本",
      "steps": [
        [
          "A56",
          "全局新建"
        ],
        [
          "A57",
          "选择领域和课程"
        ],
        [
          "A58",
          "选择模型和任务"
        ],
        [
          "A59",
          "预览"
        ],
        [
          "A60",
          "核对发布条件"
        ],
        [
          "A27",
          "另选较早的已发布版本点「创建学习目标」"
        ],
        [
          "A57",
          "核对预选领域和课程"
        ],
        [
          "A58",
          "核对指定模型版本与可选任务"
        ]
      ],
      "states": "草稿版本无创建按钮、未选课的目标草稿仍可找到、换课程或版本、跨章筛选、无可用任务",
      "expect": "两个入口共用同一编辑页。从发布版本进入无需重选领域和课程，不擅自换成最新版，不自动发布目标。修改后立即切菜单须等最新草稿写入成功，失败保留输入供重试或放弃",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F52",
      "name": "目标发布与生命周期",
      "entry": "有草稿与既有目标",
      "steps": [
        [
          "A56",
          "进入目标"
        ],
        [
          "A60",
          "补齐发布条件"
        ],
        [
          "A61",
          "发布并核对回执"
        ],
        [
          "A56",
          "回读"
        ],
        [
          "A62",
          "核实删除限制"
        ]
      ],
      "states": "旧版已有空间、取消、回包未知、离开后查回执",
      "expect": "新旧版本可区分，原空间不串用。处理中、查询失败和信息不足先继续核对，不引导重复发布",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F53",
      "name": "从目标回查评价证据",
      "entry": "已有检测与教学记录",
      "steps": [
        [
          "A63",
          "按账号查空间"
        ],
        [
          "A64",
          "核对采用章节"
        ],
        [
          "A65",
          "按知识查看"
        ],
        [
          "A65",
          "定位任务及独立方面"
        ],
        [
          "A66",
          "查原题、原答和评价依据"
        ]
      ],
      "states": "未测、依据不足、结果过期、处理中或失败保留上次",
      "expect": "核实账号和采用版本，能解释显示值来自哪次作答",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F54",
      "name": "从事件追溯原答",
      "entry": "有多个活动和事件",
      "steps": [
        [
          "A63",
          "选空间"
        ],
        [
          "A67",
          "查空间事件"
        ],
        [
          "A67",
          "筛选活动并翻至第二页"
        ],
        [
          "A68",
          "打开第 123 号事件"
        ],
        [
          "A68",
          "核对两条引用"
        ],
        [
          "A66",
          "查看独立证据和原答"
        ],
        [
          "A68",
          "返回原事件"
        ],
        [
          "A67",
          "回到筛选第二页"
        ]
      ],
      "states": "多证据、仅消息、无引用、迟到记录",
      "expect": "事件序号、活动、原题与作答对应，逐层返回保留条件及位置",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F55",
      "name": "建立供应商与模型",
      "entry": "使用隔离的配置样本",
      "steps": [
        [
          "A75",
          "查供应商"
        ],
        [
          "A76",
          "新建或管理"
        ],
        [
          "A74",
          "切模型列表"
        ],
        [
          "A77",
          "新增或复制"
        ],
        [
          "A78",
          "查测试与启用条件"
        ]
      ],
      "states": "过期、凭据留空、不支持图片、历史引用",
      "expect": "敏感值保护，资源保存不等于分配生效",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F56",
      "name": "分配、检查与恢复模型",
      "entry": "已有兼容资源",
      "steps": [
        [
          "A69",
          "查场景和步骤"
        ],
        [
          "A70",
          "设置默认与例外"
        ],
        [
          "A71",
          "检查变化"
        ],
        [
          "A72",
          "选择历史恢复"
        ],
        [
          "A71",
          "复核后生效"
        ]
      ],
      "states": "修订冲突、无实际切换、反复确认",
      "expect": "生效对象和配置来源可解释",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F57",
      "name": "未保存离开与停用依赖",
      "entry": "有暂存变更和关联资源",
      "steps": [
        [
          "A70",
          "暂存"
        ],
        [
          "A73",
          "取消离开后再放弃"
        ],
        [
          "A78",
          "查看明细并核实启停"
        ],
        [
          "A69",
          "回读"
        ]
      ],
      "states": "浏览器返回、被使用、连接失败",
      "expect": "默认继续编辑，明确放弃才丢弃暂存分配。已存资源和生效配置不变",
      "group": "管理端",
      "side": "管理端"
    },
    {
      "id": "F58",
      "name": "目标发布到学生首次学习",
      "entry": "可发布目标与新空间样本",
      "steps": [
        [
          "A61",
          "核对已发布版本"
        ],
        [
          "S04",
          "选择该目标"
        ],
        [
          "S07",
          "对照任务范围"
        ],
        [
          "A65",
          "在相同空间复查"
        ]
      ],
      "states": "已有旧版空间、目标变化",
      "expect": "学生采用范围与管理员所见一致",
      "group": "跨端联动",
      "side": "跨端联动"
    },
    {
      "id": "F59",
      "name": "题库预览到实际作答",
      "entry": "分别准备四种题型和混合问的可用题版",
      "steps": [
        [
          "A49",
          "模拟预览"
        ],
        [
          "S24",
          "按实际供题核对"
        ],
        [
          "S27",
          "核对各问"
        ],
        [
          "S31",
          "提交"
        ],
        [
          "S32",
          "看反馈"
        ]
      ],
      "states": "待核验、锁面、停用在途、图失效",
      "expect": "只在满足资格且同版时比对，模拟和练习均不计掌握",
      "group": "跨端联动",
      "side": "跨端联动"
    },
    {
      "id": "F60",
      "name": "检测、掌握度与错题收录",
      "entry": "正式检测有一问错一问空",
      "steps": [
        [
          "S35",
          "提交"
        ],
        [
          "S38",
          "对照讲评"
        ],
        [
          "S40",
          "核对收录"
        ],
        [
          "S09",
          "核对能力"
        ],
        [
          "A66",
          "查判据与原答"
        ]
      ],
      "states": "全空时提交禁用，另验明确跳过、已知错选加理由、系统未测",
      "expect": "核实是否按证据更新，避免把未答当错题",
      "group": "跨端联动",
      "side": "跨端联动"
    },
    {
      "id": "F61",
      "name": "错题归属审核与题库核验",
      "entry": "学生勾选一题待审核",
      "steps": [
        [
          "S42",
          "提交"
        ],
        [
          "A54",
          "查申请"
        ],
        [
          "A55",
          "裁决"
        ],
        [
          "S45",
          "查结果"
        ],
        [
          "S39",
          "查收录"
        ],
        [
          "A46",
          "查对应题面状态"
        ]
      ],
      "states": "学生撤回、管理员驳回、与已有题重复",
      "expect": "归属通过且收录成功才因本次上传计已见。撤回或驳回不新增。归属与质量核验分开，复用已有题不重复计待办",
      "group": "跨端联动",
      "side": "跨端联动"
    },
    {
      "id": "F62",
      "name": "基准题变更与历史回看",
      "entry": "有已出示过的旧基准、新基准",
      "steps": [
        [
          "A44",
          "在隔离环境替换"
        ],
        [
          "A53",
          "核实旧题状态"
        ],
        [
          "S11",
          "查看原记录"
        ],
        [
          "S35",
          "核对新检测"
        ],
        [
          "A66",
          "追溯两次依据"
        ]
      ],
      "states": "题单备好后失效、重试",
      "expect": "历史仍指向原版，新出示遵守当前资格",
      "group": "跨端联动",
      "side": "跨端联动"
    },
    {
      "id": "F63",
      "name": "跨账号与断线恢复",
      "entry": "两名合成学生、一个管理员，各自使用独立会话",
      "steps": [
        [
          "S22",
          "模拟断连"
        ],
        [
          "S06",
          "重连"
        ],
        [
          "S05",
          "另一个空间核对"
        ],
        [
          "A63",
          "查对应空间"
        ],
        [
          "A68",
          "查看提交事件"
        ]
      ],
      "states": "另用 F19 的 S31 作答回执丢失重走核对，查是否重复计入。覆盖重试、过期登录、另一账号、重复窗口",
      "expect": "提交唯一，账号与空间隔离，无越权内容",
      "group": "跨端联动",
      "side": "跨端联动"
    }
  ],
  "rules": [
    {
      "id": "R1",
      "name": "页面定位",
      "how": "从不同入口到达，请按首屏说出当前对象、所在位置和下一步，再试返回",
      "example": "浏览另一份历史题目时仍像在答题",
      "group": ""
    },
    {
      "id": "R2",
      "name": "功能合理性",
      "how": "逐项说明目标、使用人和结果，比较重复入口与遗漏操作",
      "example": "查看已关闭记录仍能发送，或列表查不到详情",
      "group": ""
    },
    {
      "id": "R3",
      "name": "信息架构",
      "how": "先找决策依据和主操作，再找次要信息，核对名称、层级和出现时机",
      "example": "将没有证据展示成没有掌握，或把题目状态和审核结论混在一起",
      "group": ""
    },
    {
      "id": "R4",
      "name": "操作效率",
      "how": "记录一次高频操作的必要步骤、来回跳转和重新输入，比较可达的最短路径",
      "example": "连续审核每题都要返回首页，筛选和页码反复丢失",
      "group": ""
    },
    {
      "id": "R5",
      "name": "视觉设计",
      "how": "在真实数据和长文本下检查层次、对齐、字号、对比、公式、题图和滚动",
      "example": "分数被截断、次按钮比提交更突出、仅靠颜色区分结果",
      "group": ""
    },
    {
      "id": "R6",
      "name": "交互一致性",
      "how": "对照同端相同操作及跨端同一对象的名称、回执和返回方式",
      "example": "预览和学生端小问顺序不同，相同操作有时直接执行有时须确认",
      "group": ""
    },
    {
      "id": "R7",
      "name": "状态完整性",
      "how": "对照加载、空白、正常、禁用、提交中、成功、只读和失败，逐一验证适用状态",
      "example": "上传后没有进度或结果，未评价时显示零分",
      "group": ""
    },
    {
      "id": "R8",
      "name": "容错恢复",
      "how": "分别试取消、漏填、连击、断线、刷新和重进，检查数据、提示和恢复入口",
      "example": "超时后重复计分，关闭检测后还能恢复，撤回后仍被当成已收录",
      "group": ""
    },
    {
      "id": "R9",
      "name": "设备可用性",
      "how": "切换目标尺寸和输入方式，检查触控目标、软键盘、焦点、横竖切换与内容保留",
      "example": "竖屏提交被键盘覆盖，旋转后图片和答案错位",
      "group": ""
    }
  ],
  "paths": {
    "AdminSignIn": "admin/AdminSignIn.vue",
    "AdminApp": "admin/App.vue",
    "AdminDisclosure": "admin/components/AdminDisclosure.vue",
    "CourseCatalogPanel": "admin/features/domain/CourseCatalogPanel.vue",
    "DomainCreateDialog": "admin/features/domain/DomainCreateDialog.vue",
    "DomainWorkspace": "admin/features/domain/DomainWorkspace.vue",
    "CourseApplication": "admin/features/learning/CourseApplication.vue",
    "EvidenceDrawer": "admin/features/learning/EvidenceDrawer.vue",
    "EvidenceSource": "admin/features/learning/EvidenceSource.vue",
    "SpaceEvents": "admin/features/learning/SpaceEvents.vue",
    "SpaceWorkspace": "admin/features/learning/SpaceWorkspace.vue",
    "TargetWorkspace": "admin/features/learning/TargetWorkspace.vue",
    "AnchorPanel": "admin/features/materials/AnchorPanel.vue",
    "AnchorReview": "admin/features/materials/AnchorReview.vue",
    "BankItemEditor": "admin/features/materials/BankItemEditor.vue",
    "BankPreview": "admin/features/materials/BankPreview.vue",
    "BankSourceClips": "admin/features/materials/BankSourceClips.vue",
    "BankText": "admin/features/materials/BankText.vue",
    "BookClipEditor": "admin/features/materials/BookClipEditor.vue",
    "BookNodeDetail": "admin/features/materials/BookNodeDetail.vue",
    "BookOriginal": "admin/features/materials/BookOriginal.vue",
    "BookSourceChecks": "admin/features/materials/BookSourceChecks.vue",
    "BookTreeEditor": "admin/features/materials/BookTreeEditor.vue",
    "ClipLegend": "admin/features/materials/ClipLegend.vue",
    "ClipReference": "admin/features/materials/ClipReference.vue",
    "CourseItemBank": "admin/features/materials/CourseItemBank.vue",
    "EditionWorkspace": "admin/features/materials/EditionWorkspace.vue",
    "KnowledgeEvidence": "admin/features/materials/KnowledgeEvidence.vue",
    "KnowledgeList": "admin/features/materials/KnowledgeList.vue",
    "LegacyTeachingView": "admin/features/materials/LegacyTeachingView.vue",
    "PageThumbnail": "admin/features/materials/PageThumbnail.vue",
    "ResponseEditor": "admin/features/materials/ResponseEditor.vue",
    "ScopeReviews": "admin/features/materials/ScopeReviews.vue",
    "TaskRelations": "admin/features/materials/TaskRelations.vue",
    "TaskSources": "admin/features/materials/TaskSources.vue",
    "TeachingIntentEvidence": "admin/features/materials/TeachingIntentEvidence.vue",
    "TeachingReviewPanel": "admin/features/materials/TeachingReviewPanel.vue",
    "TeachingTaskDetails": "admin/features/materials/TeachingTaskDetails.vue",
    "TeachingTaskEditor": "admin/features/materials/TeachingTaskEditor.vue",
    "TextbookWorkspace": "admin/features/materials/TextbookWorkspace.vue",
    "ModelWorkspace": "admin/features/models/ModelWorkspace.vue",
    "ResourceList": "admin/features/models/ResourceList.vue",
    "PagedTable": "admin/features/PagedTable.vue",
    "RecordId": "admin/features/RecordId.vue",
    "AuthGate": "shared/auth/AuthGate.vue",
    "UsageConfirmation": "shared/auth/UsageConfirmation.vue",
    "BlankPrompt": "shared/BlankPrompt.vue",
    "KnowledgeOverview": "shared/book/KnowledgeOverview.vue",
    "OriginalPage": "shared/book/OriginalPage.vue",
    "ChoiceResponse": "shared/ChoiceResponse.vue",
    "AdoptedChapter": "shared/content/AdoptedChapter.vue",
    "ContentChart": "shared/content/ContentChart.vue",
    "ContentDiagram": "shared/content/ContentDiagram.vue",
    "ContentTable": "shared/content/ContentTable.vue",
    "RichContent": "shared/content/RichContent.vue",
    "DeliveredQuestion": "shared/DeliveredQuestion.vue",
    "QuestionPrompt": "shared/QuestionPrompt.vue",
    "QuestionText": "shared/QuestionText.vue",
    "StudentApp": "student/App.vue",
    "BookReader": "student/components/BookReader.vue",
    "StudentHome": "student/components/StudentHome.vue",
    "StudentLearning": "student/components/StudentLearning.vue",
    "StudentMistakes": "student/components/StudentMistakes.vue",
    "StudentRecords": "student/components/StudentRecords.vue",
    "StudyPage": "student/components/StudyPage.vue",
    "CourseSelection": "student/CourseSelection.vue",
    "AspectEvidence": "student/features/book/AspectEvidence.vue",
    "BookDirectory": "student/features/book/BookDirectory.vue",
    "BookTaskDetail": "student/features/book/BookTaskDetail.vue",
    "AnswerPhotos": "student/features/conversation/AnswerPhotos.vue",
    "DetectionPlanCard": "student/features/conversation/DetectionPlanCard.vue",
    "DetectionReport": "student/features/conversation/DetectionReport.vue",
    "MathKeys": "student/features/conversation/MathKeys.vue",
    "QuestionCard": "student/features/conversation/QuestionCard.vue",
    "ScopePicker": "student/features/conversation/ScopePicker.vue",
    "StudyComposer": "student/features/conversation/StudyComposer.vue",
    "TutorText": "student/features/conversation/TutorText.vue",
    "CandidateEdit": "student/features/mistakes/CandidateEdit.vue",
    "MistakePhoto": "student/features/mistakes/MistakePhoto.vue",
    "MistakeStudy": "student/features/mistakes/MistakeStudy.vue",
    "MistakeUpload": "student/features/mistakes/MistakeUpload.vue",
    "NotebookReviews": "student/features/mistakes/NotebookReviews.vue",
    "PhotoRegion": "student/features/mistakes/PhotoRegion.vue",
    "LearningWorkspace": "student/layouts/LearningWorkspace.vue",
    "StudentSignIn": "student/StudentSignIn.vue"
  },
  "review": {
    "topics": [
      {
        "id": "D1",
        "title": "同一项能力怎么数",
        "question": "学习档案和教材目录是否都按章节关联列出能力？",
        "proposal": "已确认。沿用现有 API，两处共用前端统计逻辑。同一能力在每个相关小节各计一次，在单元合计中只计一次。",
        "tradeoff": "各节数字不能直接相加。只保留第一条记录的章节会使其他相关章节找不到这项能力。「学习档案」中的掌握情况仍只列有评价依据的能力。",
        "group": "5.3 阶段 2 样板建议",
        "state": "2026-12-27 已确认，待实施",
        "boundary": "不改变 Task、评价算法、目标定义或检测资格"
      },
      {
        "id": "D2",
        "title": "学生从哪里开始、如何回来",
        "question": "怎样让学生看见成长、开始学习，切换页面后还能找到原处？",
        "proposal": "已确认首页视觉优先级为成长感知 → 学习状态 → 学习引导 → 自主学习。成长感知主卡展示小鹿老师、寄语、本空间学习天数、今日打卡状态和最近徽章，点击学习天数进入学习记录的月历，点击徽章进入「我的成就」。成就墙每类一行，下一枚可获得的徽章显示进度，点击可查详情。每日挑战只做巩固，需有学习记录。",
        "tradeoff": "首屏能一步进入学习室，首访不虚构进度。寄语按学习突破、成就获得、积极参与、学习关怀排序，每次只说一件事。已评价及其中的已达标、待加强、暂无法判断与 7 天前比较，未评价单列。首页不单独展示具体能力列表，点击状态可查看对应能力。学习档案分别保留学习目标和掌握情况。学习目标列全部目标能力，掌握情况提供多维统计和已评价能力明细。统计用数量和分布条，不显式展示达标率。三种统计视图共用一个能力列表，新选择替换旧筛选，掌握概率可在学习档案详情和学习室能力卡查看。M1 暂时取消首页教师建议。接着学、每日挑战、复测提醒独立显示，三项都没有时隐藏学习引导区。接着学按根活动树计数，默认展示最近一条。每日挑战每天最多一道，完成后当天保留卡片。复测提醒只展示一项，学生确认题单后开测。自主学习区保留一个输入框和「看教材」「测一测」两个快捷入口。一级菜单「学习室」返回当前学习现场，不设「新对话」按钮。首页直接发送开启独立自由交谈。每日挑战是独立的根教学活动，切回学习室可继续当前挑战，首页不重复列入「接着学」。学习室用紧凑卡片呈现能力项和错题，可从卡片提问或针对目标内的能力发起检测。学生浏览不自动改变上下文。教师引用的材料由学生点击打开。",
        "group": "5.3 阶段 2 样板建议",
        "state": "首页四区与六项复审结论已确认。确认学习室双面板、三类材料、紧凑卡片、分项掌握概率与针对性检测。目标和掌握情况分开，四个维度的统计口径已确认。掌握情况布局与联动已确认。学习记录与日历布局已确认。成就墙布局已确认。跨页规则已确认。每日挑战的活动归属已确认。错题回看只保留「返回原题」，D2 全局决策已确认，待样板验证",
        "boundary": "菜单切回保留现场，指定入口优先，点「返回」回到来源。首页提问开启自由交谈，续学返回指定断点。每日挑战沿用教学活动切换规则，当天可续做。统计与明细一致，复测按方面说明、按自然日暂缓。日历按参与日期查找，跨天不拆记录。检测保持独占"
      },
      {
        "id": "D3",
        "title": "管理端导航与工作位置",
        "question": "同类页面的操作位置、筛选反馈和返回规则是否统一？",
        "proposal": "已确认保留全局「学习目标」菜单，在已发布的领域模型上增加「创建学习目标」按钮，带入领域、课程和所选版本，共用编辑页。侧栏取消分类标题，四项全局菜单平铺，末项改为「AI 模型管理」。进入课程后在上方显示课程名及五个入口，用分隔线与全局入口区分。",
        "tradeoff": "已完成三套官方设计规范对照。建议用 Ant Design 组织页面、Carbon 指导数据与状态处理、Element Plus 实现控件。基础视觉、全局布局和通用组件已确认。菜单切回恢复上次工作位置，面包屑直达指定层级。离开可能丢失修改时才保护。待处理事项全部纳入，按类别展示。页面模板与验收规则在样板阶段核对。",
        "group": "5.3 阶段 2 样板建议",
        "state": "学习目标的两个入口、侧栏顺序与命名已确认。管理端基础视觉、全局布局、通用组件、工作位置恢复和未保存保护已确认。待处理事项全部纳入，按类别展示。具体分组和直达路径待样板验证",
        "boundary": "不移除原有查找范围、审核入口或版本能力"
      }
    ],
    "findings": [
      {
        "id": "G01",
        "topic": "D2",
        "path": "首页选择",
        "result": "同名动作不同",
        "evidence": "输入区和建议卡都叫「请老师讲解」。前者只填入「我想学」，后者会直接发送指定话题。样本没有评价记录，页面仍称「学习建议」。",
        "suggestion": "M1 首页取消建议卡和默认话题补位。保留学生主动提问。填写、发送和只进入学习室的操作要能区分。",
        "refs": [
          "S01",
          "F03"
        ],
        "photos": [
          [
            "首页",
            "01-home.png"
          ],
          [
            "输入区点击后",
            "31-ask.png"
          ]
        ],
        "group": "D3 管理端全局评审（全局取舍已确认）"
      },
      {
        "id": "G02",
        "topic": "D1",
        "path": "从目标查到教材",
        "result": "章节计数不一致",
        "evidence": "我的学习显示 6、14、6、4，教材目录显示 7、14、6、5，总数都是 30。「乘倒数」在我的学习只列于第二节，教材同时关联第一、二节。",
        "suggestion": "两处按相同章节关系查找。各节显示涉及数，单元显示去重总数。相关章节对应同一能力和分项结果。",
        "refs": [
          "S07",
          "S14",
          "S15",
          "S16",
          "F04",
          "F06"
        ],
        "photos": [
          [
            "我的学习",
            "02-learning.png"
          ],
          [
            "教材目录",
            "06-book.png"
          ],
          [
            "第一节七项",
            "12-chapter.png"
          ],
          [
            "两处来源",
            "15-task.png"
          ],
          [
            "我的学习第二节",
            "28-section2.png"
          ]
        ],
        "group": "D3 管理端全局评审（全局取舍已确认）"
      },
      {
        "id": "G03",
        "topic": "D2",
        "path": "看掌握情况与记录",
        "result": "空状态容易误读",
        "evidence": "学习记录里有正在进行的教学，掌握情况却显示「这里还没有符合条件的评价记录」。管理员同时看到「待确认」「本次评价已完成」「未测」。三者回答不同问题。",
        "suggestion": "先说明「有学习记录，暂时没有可展示的评价」，提供查看目标或测一测。管理端把处理状态和目标结论分行，暂无证据时无需管理员确认。",
        "refs": [
          "S08",
          "S09",
          "S10",
          "A65",
          "F05",
          "F53"
        ],
        "photos": [
          [
            "掌握情况",
            "03-mastery.png"
          ],
          [
            "学习记录",
            "04-history.png"
          ],
          [
            "能力详情",
            "21-detail.png"
          ],
          [
            "同一空间的目标",
            "33-spacegoal.png"
          ]
        ],
        "group": "D3 管理端全局评审（全局取舍已确认）"
      },
      {
        "id": "G04",
        "topic": "D2",
        "path": "切换学习入口",
        "result": "返回位置丢失",
        "evidence": "在掌握情况切到错题本再回我的学习，落回学习目标。学习记录的 Esc 能回到原按钮。空错题本里的相机图标高 110 像素，超过 36 像素的按钮。",
        "suggestion": "菜单切回保留页签和筛选，指定入口按本次选择打开，返回到来源位置。学习记录从档案和首页学习天数进入。限制空状态插画样式，按钮图标按控件尺寸显示。",
        "refs": [
          "S05",
          "S10",
          "S39",
          "F02",
          "F21"
        ],
        "photos": [
          [
            "空错题本",
            "05-notebook.png"
          ],
          [
            "回到我的学习",
            "23-return.png"
          ],
          [
            "竖屏空状态",
            "20-port.png"
          ]
        ],
        "group": "D3 管理端全局评审（全局取舍已确认）"
      },
      {
        "id": "G05",
        "topic": "D1",
        "path": "选择检测范围",
        "result": "全目标样本可用，子集待验",
        "evidence": "按章节、按能力、自己说三个入口都可到达。选择器直接取教材任务，按名称勾选。当前样本不能证明部分目标或同名能力也能准确选择。",
        "suggestion": "保留三种入口。只列目标内能力，必要时附章节消歧。准备前能核对范围，题单仍须确认。不扩大检测范围。",
        "refs": [
          "S33",
          "S34",
          "F16"
        ],
        "photos": [
          [
            "按章节",
            "22-detect.png"
          ],
          [
            "按能力",
            "26-by-ability.png"
          ]
        ],
        "group": "D3 管理端全局评审（全局取舍已确认）"
      },
      {
        "id": "G06",
        "topic": "D3",
        "path": "课程内切换与跨模块返回",
        "result": "同课程可恢复，跨模块失位",
        "evidence": "题库选待核验，切到教材原件再回题库，筛选保留。从题库到学习目标再按浏览器返回，落在领域列表。题库刷新也回列表。",
        "suggestion": "保留同课程的有效行为。跨模块返回定位到原课程、页面、筛选和分页。记录失效时回到最近可用上级并提示原因。",
        "refs": [
          "A02",
          "A10",
          "A45",
          "A56",
          "F28",
          "F47"
        ],
        "photos": [
          [
            "课程题库",
            "08-bank.png"
          ],
          [
            "选待核验",
            "24-filter.png"
          ],
          [
            "同课程返回",
            "25-return.png"
          ],
          [
            "学习目标",
            "10-target.png"
          ],
          [
            "浏览器返回",
            "11-back.png"
          ]
        ],
        "group": "D3 管理端全局评审（全局取舍已确认）"
      },
      {
        "id": "G07",
        "topic": "D3",
        "path": "识别当前位置",
        "result": "路径分了三种写法",
        "evidence": "题库、教材解析、教材内容和领域模型列表的顶栏均停在课程名，知识与任务有完整路径。目标和空间详情又在正文显示路径。",
        "suggestion": "统一使用顶栏，补齐课程内当前页。详情保留对象名称，移除正文重复路径。归属审核保留在题库，明确其判断对象。",
        "refs": [
          "A19",
          "A29",
          "A45",
          "A54",
          "A60",
          "A63",
          "F39",
          "F61"
        ],
        "photos": [
          [
            "解析",
            "27-parse.png"
          ],
          [
            "内容",
            "29-content.png"
          ],
          [
            "领域模型",
            "13-model.png"
          ],
          [
            "知识与任务",
            "14-work.png"
          ],
          [
            "目标详情",
            "30-goal.png"
          ],
          [
            "空间详情",
            "32-space.png"
          ],
          [
            "归属审核",
            "09-queue.png"
          ]
        ],
        "group": "D3 管理端全局评审（全局取舍已确认）"
      },
      {
        "id": "G08",
        "topic": "D3",
        "path": "窄屏侧栏与键盘",
        "result": "遮罩后仍能操作",
        "evidence": "768 像素宽打开管理端导航，连续按 Tab 能走到遮罩后的「待核验」。按 Enter 后筛选已改变，导航仍开着。",
        "suggestion": "覆盖内容的导航打开时焦点进面板，限制背景操作。Esc 关闭并返回触发按钮。常驻侧栏保持正常键盘访问。",
        "refs": [
          "A02",
          "A03",
          "A45",
          "F28"
        ],
        "photos": [
          [
            "竖屏题库",
            "18-bank-port.png"
          ],
          [
            "打开菜单",
            "19-nav.png"
          ],
          [
            "背后筛选改变",
            "35-keyboard.png"
          ]
        ],
        "group": "D3 管理端全局评审（全局取舍已确认）"
      }
    ]
  }
};
