// 演示数据仅驻留在当前评审标签页。
const makeCatalog=()=>{
 const names=['小学数学','小学语文','小学科学','初中数学','小学英语','初中物理','初中化学','初中生物','初中历史','初中地理','小学道德与法治','初中语文','初中英语','高中数学','高中语文','高中英语','高中物理','高中化学','高中生物','高中历史','高中地理','高中信息技术','数学思维拓展'];
 const lessons=['小学数学 · 分数除法','分数除法 · 拓展练习','分数乘法','圆的认识','观察物体','百分数','比的认识','数据处理','整理与复习','分数加减法','小数除法','小数乘法','综合与实践'];
 const stamp=i=>'2026-12-'+String(18-i%16).padStart(2,'0')+' 09:30';
 const domains=names.map((name,i)=>({id:i===0?'98c2c7f6-e338-4899-b67a-65c655cee726':(0xa4bd2ace+i*2743611).toString(16)+'-3433-41dc-912e-'+String(i+1).padStart(12,'0'),name,date:stamp(i),note:['六年级上册 · 北师大版','阅读与表达','探究实践','','词汇与阅读','以实验观察为主，结合生活中的物理现象，帮助学生理解测量、力和运动之间的关系。'][i]||''}));
 const courses=lessons.map((name,i)=>({id:(0x11a3b8f6+i*1638919).toString(16)+'-1122-4333-8444-'+String(i+1).padStart(12,'0'),name,date:stamp(i),domainId:domains[0].id,note:['六年级上册','课后练习','五年级下册','六年级上册'][i]||'',book:['第一单元 分数除法','','第三单元 分数乘法','第一单元 圆','','第四单元 百分数'][i]||''}));
 return {domains,courses};
};
const batchScenes={
 '入口与导航':{domains:'A04　领域列表',navigation:'A02　全局导航',jobs:'A02　待处理事项',jobPartial:'A02　部分数量不可用',jobNone:'A02　暂无待处理',jobGone:'A02　待办已由他人处理',offline:'A02　连接断开',stale:'A02　历史地址失效',courseNav:'A10　课程导航',bank:'A10　待核验 · 第 2 页',unbound:'A10　课程未绑定',longPath:'A10　超长课程名'},
 '列表与领域':{copyDenied:'A03　复制受限',last:'A03　删除末页最后一项',long:'A03　长备注与长名称',blank:'A04　首次进入',empty:'A04　没有搜索结果',loading:'A04　正在读取',loadError:'A04　读取失败',domainCreate:'A05　新建领域',fromBook:'A05　从教材登记新建',domainLost:'A05　保存回执未到',domainPending:'A05　重进核对',domainMissing:'A05　待查原请求',domainBlocked:'A05　无法暂存',domainFail:'A05　保存失败',domainDelete:'A06　删除空领域',domainLinked:'A06　领域已有课程',domainConflict:'A06　删除时依赖变化'},
 '课程管理':{courses:'A07　领域详情与课程',courseEmpty:'A07　暂无课程',courseError:'A07　读取失败',courseCreate:'A08　创建课程',courseEdit:'A08　编辑课程',courseFail:'A08　保存失败',courseDelete:'A09　删除空课程',courseLinked:'A09　课程已绑定教材',courseConflict:'A09　删除时依赖变化'}
};
const scenarioForm={
 domainCreate:['domain'],domainFail:['domain',null,'fail'],domainLost:['domain',null,'lost'],domainPending:['domain',null,'pending'],domainBlocked:['domain',null,'blocked'],domainMissing:['domain',null,'missing'],fromBook:['domain',null,'fromBook'],
 domainDelete:['deleteDomain',2],domainLinked:['deleteDomain',0],domainConflict:['deleteDomain',2,'conflict'],
 courseCreate:['course'],courseEdit:['course',1],courseFail:['course',1,'fail'],courseDelete:['deleteCourse',1],courseLinked:['deleteCourse',0],courseConflict:['deleteCourse',1,'conflict']
};
const hints={
 domains:'搜“小学”或编号前缀 98c2。打开小学数学，再进入课程。操作只影响本次演示。',bank:'切到学习目标，再点侧栏领域管理，检查待核验第 2 页。点顶栏领域管理回到列表。',domainCreate:'留空提交，试试同名“小学数学”，再改名保存。关闭有修改的弹窗时可继续编辑。',domainLost:'保存后先核对。第一次查询失败，第二次仍在处理，第三次确认成功。可以关闭后再从“核对保存”进入。',domainMissing:'提交后核对，只有明确没有收到时，才允许重试同一请求。',domainBlocked:'尝试取消、保留输入与离开。没有可靠暂存时，要先说明丢失风险。',last:'删除本页唯一的空领域，列表应回到最后一个有效页。',navigation:'电脑端试折叠侧栏。平板用 Tab、Esc 检查菜单开合。进入课程后可在课程内五个入口之间切换。',jobPartial:'部分统计暂不可用。观察顶栏总数，重试后再进入对应事项。',jobGone:'打开错题归属审核，目标已撤回，检查提示和返回位置。',jobs:'六类待办。试试从分数除法待核验第 2 页进入另一课程的错题审核，再回原位置。',fromBook:'从教材登记发起，保存后回到教材登记并选中新领域。',copyDenied:'浏览器没有剪贴板权限时，手动复制完整编号，关闭后焦点回到原入口。',long:'展开长备注，查看完整编号，再切换竖屏。'
};
const jobGroups=[
 ['教材核对','教材解析','教材内容 v4','待核对','parse',0],
 ['领域模型核对','知识与任务','领域模型 v13','待核对','knowledge',0],
 ['基准题处理','基准题','领域模型 v13','待确认','anchor',0],
 ['题库完善与核验','课程题库','题目','待核验','bank',0],
 ['错题归属审核','错题归属审核','申请 021','待审核','scope',2],
 ['操作核对与异常处理','AI 模型管理','处理步骤配置','待核对','models',null]
];
