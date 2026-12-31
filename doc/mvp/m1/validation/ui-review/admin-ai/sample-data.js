// 逐项核对 model_catalog.py 的对外步骤及上限。演示不调用供应商。
const scenes={
 "pages": "教材解析",
 "items": "教材原题入库",
 "notebook": "错题本",
 "domain": "领域模型提炼",
 "anchors": "基准题建设",
 "supply": "选题与补题",
 "student": "学生交互",
 "evaluation": "学习评价",
 "materials": "资料与辅助分析"
};
const steps=[
 {"scene": "pages", "key": "pages.outline", "label": "原页初读", "image": true, "limit": 8192},
 {"scene": "pages", "key": "pages.read", "label": "页面复读", "image": true, "limit": 8192},
 {"scene": "pages", "key": "pages.proof", "label": "内容校对", "image": true, "limit": 8192},
 {"scene": "pages", "key": "pages.inventory", "label": "原文清点", "image": true, "limit": 8192},
 {"scene": "pages", "key": "pages.compare", "label": "原文对照", "image": true, "limit": 8192},
 {"scene": "pages", "key": "pages.crop", "label": "局部裁图复读", "image": true, "limit": 8192},
 {"scene": "items", "key": "items.original", "label": "读取原题", "image": true, "limit": 8192},
 {"scene": "items", "key": "items.review", "label": "核对原题", "image": true, "limit": 8192},
 {"scene": "notebook", "key": "notebook.recognize", "label": "识别原题", "image": true, "limit": 8192},
 {"scene": "notebook", "key": "notebook.solve", "label": "原题独立求解", "image": true, "limit": 8192},
 {"scene": "notebook", "key": "notebook.review", "label": "原题判据核验", "image": true, "limit": 8192},
 {"scene": "domain", "key": "domain.intent", "label": "教学意图识别", "image": false, "limit": 65536},
 {"scene": "domain", "key": "domain.knowledge", "label": "知识提炼（KC）", "image": false, "limit": 65536},
 {"scene": "domain", "key": "domain.application", "label": "知识运用任务提炼", "image": false, "limit": 65536},
 {"scene": "domain", "key": "domain.merge_knowledge", "label": "知识去重", "image": false, "limit": 4096},
 {"scene": "domain", "key": "domain.merge_application", "label": "运用任务去重", "image": false, "limit": 2048},
 {"scene": "domain", "key": "domain.understanding", "label": "知识理解任务生成", "image": false, "limit": 65536},
 {"scene": "domain", "key": "domain.use", "label": "预期运用知识判断", "image": false, "limit": 4096},
 {"scene": "domain", "key": "domain.dependency", "label": "任务前置依赖判断", "image": false, "limit": 4096},
 {"scene": "domain", "key": "domain.overlap", "label": "理解要求重叠检查", "image": false, "limit": 4096},
 {"scene": "anchors", "key": "anchors.types", "label": "迁移类型适用性判断", "image": false, "limit": 8192},
 {"scene": "anchors", "key": "anchors.counter", "label": "迁移类型反向核查", "image": false, "limit": 8192},
 {"scene": "anchors", "key": "anchors.generate", "label": "基准题生成", "image": false, "limit": 8192},
 {"scene": "anchors", "key": "anchors.solve", "label": "独立解题", "image": false, "limit": 8192},
 {"scene": "anchors", "key": "anchors.review", "label": "基准题复核", "image": false, "limit": 8192},
 {"scene": "supply", "key": "supply.bank", "label": "题库候选复核", "image": true, "limit": 8192},
 {"scene": "supply", "key": "supply.generate", "label": "临时题生成", "image": false, "limit": 8192},
 {"scene": "supply", "key": "supply.solve", "label": "临时题独立解题", "image": false, "limit": 8192},
 {"scene": "supply", "key": "supply.check", "label": "临时题复核", "image": false, "limit": 8192},
 {"scene": "student", "key": "student.reply", "label": "学生消息与作答反馈", "image": true, "limit": 2048},
 {"scene": "student", "key": "student.verify", "label": "教学检查", "image": false, "limit": 2048},
 {"scene": "student", "key": "student.help", "label": "检测求助后回复", "image": true, "limit": 2048},
 {"scene": "student", "key": "student.follow", "label": "评价后跟进", "image": false, "limit": 2048},
 {"scene": "student", "key": "student.summary", "label": "活动摘要", "image": false, "limit": 2048},
 {"scene": "evaluation", "key": "evaluation.answer", "label": "作答证据判读", "image": true, "limit": 8192},
 {"scene": "evaluation", "key": "evaluation.teaching", "label": "教学证据判读", "image": true, "limit": 8192},
 {"scene": "materials", "key": "materials.extract", "label": "资料内容提取", "image": true, "limit": 8192},
 {"scene": "materials", "key": "materials.intake", "label": "领域资料分析", "image": false, "limit": 3072},
 {"scene": "materials", "key": "materials.match", "label": "材料配题", "image": false, "limit": 8192},
 {"scene": "materials", "key": "materials.check", "label": "配题核验", "image": false, "limit": 8192},
 {"scene": "materials", "key": "materials.assessment", "label": "评价草稿分析", "image": false, "limit": 8192},
 {"scene": "materials", "key": "materials.unit", "label": "整单元教学分析", "image": false, "limit": null}
];

const groups={
 'A69 模型分配':{
  assign:'场景默认与步骤例外',allSteps:'全部步骤 · 第二页',inherited:'沿用全局默认',mixed:'图文与文字步骤',staged:'跨场景暂存',longName:'长模型名称',assignmentLoad:'正在加载配置',assignmentFail:'配置读取失败',noPermission:'无管理权限'},
 'A70 设置模型':{
  choose:'单独指定模型',globalChoice:'更换全局默认',sceneChoice:'设置场景默认',imageChoice:'必须支持图片',noAlternative:'暂无兼容的替换项',inheritChoice:'撤销单步指定',sameChoice:'固定为相同模型',cancelChoice:'关闭未暂存的选择'},
 'A71 检查更改与生效':{
  check:'多处调整与实际影响',sourceOnly:'只改变配置来源',restore:'恢复后重新核对',applyBlock:'引用模型已停用',applyFail:'提交失败 · 明确未生效',conflict:'另一管理员已先保存',pending:'生效处理中',unknown:'提交结果待核对',receiptFail:'回读失败',success:'已生效并回读'},
 'A72 变更记录与恢复':{
  history:'分配与资源变更',historyEmpty:'仅初始化记录',historySame:'当前与变更前相同',historyDraft:'已有其他暂存',historyDisabled:'历史模型已停用',historyChanged:'原处理步骤已移除'},
 'A73 放弃更改与离开':{
  discard:'放弃分配 · 保留已存资源',leave:'切菜单前保护暂存',leaveBack:'浏览器返回前确认',savedResource:'已保存资源与暂存并存'},
 ...resources.groups
};
const initial={global:'flash',domain:'pro','domain.dependency':'flash',pages:'vision',items:'vision',notebook:'vision',
 'supply.bank':'vision','student.reply':'vision','student.help':'vision',evaluation:'vision','materials.extract':'vision'};
const baseHistory=()=>[
 {rev:12,at:'12-30 10:35',summary:'调整领域模型提炼',details:'任务前置依赖判断由场景默认改为单独指定 DeepSeek Flash。',previous:Object.fromEntries(Object.entries(initial).filter(([key])=>key!=='domain.dependency'))},
 {rev:11,at:'12-30 09:46',summary:'更新供应商凭据',details:'DeepSeek · 凭据版本 3。仅记录变更，不保留凭据内容。'},
 {rev:10,at:'12-29 14:20',summary:'更换教学模型',details:'停用前已将学习场景切换至全局默认。',previous:{...initial,student:'retired'}},
 {rev:9,at:'12-28 16:12',summary:'添加图文模型',details:'智谱 · 图文识别 · 连接已验证。'}
];
const sceneIcons={pages:'book-open',items:'files',notebook:'book-marked',domain:'network',anchors:'list-checks',supply:'library',student:'graduation-cap',evaluation:'target',materials:'file-text'};
const effective=(step,d)=>d[step.key]??d[step.scene]??d.global;
const source=(step,d)=>d[step.key]?'单独指定':d[step.scene]?'场景默认':'全局默认';
const stepFor=key=>steps.find(s=>s.key===key);
function scope(key){
 const s=stepFor(key);
 return key==='global'?'全局默认':scenes[key]?scenes[key]+' · 场景默认':s?scenes[s.scene]+' · '+s.label:'已移除的步骤';
}
const modelName=id=>id?(st.models[id]?.name||'原模型不可用'):'沿用上级';
const nameOf=id=>esc(modelName(id));
const diff=(a=st.live,b=st.draft)=>[...new Set([...Object.keys(a),...Object.keys(b)])].filter(k=>a[k]!==b[k]);
const impact=(a=st.live,b=st.draft)=>steps.filter(s=>effective(s,a)!==effective(s,b));
const sourceOnly=(a=st.live,b=st.draft)=>steps.filter(s=>source(s,a)!==source(s,b)&&effective(s,a)===effective(s,b));
function reason(d){
 for(const [key,id] of Object.entries(d)){
  const m=st.models[id];
  if(key!=='global'&&!scenes[key]&&!stepFor(key))return '原处理步骤已移除';
  if(!m?.enabled)return modelName(id)+' · 模型已停用或不可用';
  if(!st.providers[m.provider]?.enabled)return modelName(id)+' · 供应商已停用';
 }
 const bad=steps.find(s=>s.image&&!st.models[effective(s,d)]?.image);
 return bad?bad.label+'需要图片输入':'';
}
const power={high:'高',disabled:'关闭',provider_default:'供应商默认'};
const choosing=id=>{
 const d={...st.draft};
 if(id)d[st.key]=id;else delete d[st.key];
 return d;
};
function recordChange(summary,details,previous){
 st.revision++;
 st.history.unshift({rev:st.revision,summary,details,previous,at:new Date().toLocaleTimeString('zh-CN',{hour:'2-digit',minute:'2-digit',hour12:false})+' · 刚刚'});
}
