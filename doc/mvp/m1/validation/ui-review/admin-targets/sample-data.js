// 第七批隔离样例。借用第四批第一单元的任务定义，课程、目标、空间引用和回执均仅供评审。
const groups={
 'A56 学习目标列表':{list:'目标列表',one:'仅一个目标',longList:'长列表 · 末页',filtered:'课程筛选',noCourseDraft:'未选课草稿',empty:'尚未创建',none:'没有匹配项',loading:'读取中',readError:'列表读取失败',lost:'目标已不可访问',openError:'目标详情加载失败'},
 'A57 选择课程':{course:'名称与课程',create:'全局新建',models:'从已发布领域模型发起',pinned:'预选较早版 v11',missing:'必填项未完成',unbound:'有课程待绑定教材',noCourse:'领域尚无课程',switchCourse:'更换课程确认',saving:'正在自动保存',saveFail:'保存失败 · 输入保留',saveConflict:'草稿已被其他人更改',leave:'离开前保存失败'},
 'A58 达标要求':{tasks:'选择目标任务',pinnedTasks:'源版本 v11 的任务',noVersion:'尚无发布版',noRule:'缺少任务判据',noTasks:'没有可选任务',taskError:'版本读取失败',taskLoading:'正在读取任务',selectFail:'单项加载失败',partial:'批量读取部分失败',switchVersion:'更换领域模型',allTasks:'全部纳入',onlySelected:'仅看已选',cross:'跨章节任务',noMatch:'筛选无结果',noSelection:'尚未选择任务',legacy:'历史版本只读'},
 'A59 学生端预览':{preview:'当前目标',longPreview:'多项与长名称',onePreview:'单项预览'},
 'A60 检查与发布':{ready:'允许发布',checking:'正在检查',checkError:'检查失败',blocked:'章节与任务不符',limited:'阅读受限 · 可发布',stale:'原检查已失效',criteria:'核对达标要求',published:'已发布 · 采用结果',publishedTasks:'已发布 · 只读回看',headError:'采用版本读取失败',headMissing:'发布记录不完整'},
 'A61 发布与核对回执':{publish:'首次发布确认',replace:'已有采用版 · 原空间保留',sending:'正在发布',unknown:'发布超时 · 待核对',later:'稍后核对',processing:'原请求处理中',queryError:'回执查询失败',incomplete:'回执信息不足',absent:'明确未受理 · 原请求重试',checkChanged:'确认时条件变化',same:'与已采用内容一致',publishedList:'发布后返回列表'},
 'A62 删除目标':{remove:'删除草稿',unused:'删除未被引用的已发布目标',used:'已有学习空间引用',deleteLast:'删除末页最后一项',deleteConflict:'确认时版本变化',newUse:'确认时已有空间引用',deleteFailure:'删除未成功',deleteUnknown:'删除结果待核对'}
};
const courses=[
 {id:'div',domain:'小学数学',name:'小学数学 · 分数除法',book:'第一单元　分数除法',models:[12,11]},
 {id:'mul',domain:'小学数学',name:'小学数学 · 分数乘法',book:'分数乘法',models:[5]},
 {id:'ratio',domain:'小学数学',name:'小学数学 · 比的认识',book:'比的认识',models:[]},
 {id:'circle',domain:'小学数学',name:'小学数学 · 圆',book:'',models:[]},
 {id:'lang',domain:'小学语文',name:'小学语文 · 诗词赏读',book:'古诗词选读',models:[2]}
];
const domains=['小学数学','小学语文','小学科学'];
const courseFor=id=>courses.find(c=>c.id===id);
const chapterNames=id=>id==='div'?chapters:id==='lang'?['诗词赏读']:['分数乘法'];
const incoming=AdminDesk.origin.model;
if(incoming&&!courses[0].models.includes(incoming))courses[0].models.unshift(incoming);
function modelTasks(num){
 const master=newModel(num,true);
 return master.tasks.map(t=>{
 const kc=master.kcs.find(k=>k.id===(t.core||t.related[0].id));
 const numbers=[...new Set(t.main.map(node=>sources.find(s=>s.id===node).chapter))];
 if(t.id==='t10')numbers.push(1);
 const adopted=num===incoming?AdminDesk.origin.transfer?.[t.id]:undefined;
 const transfer=adopted??(num===12?['t12','t13']:['t10','t12','t13','t14']).includes(t.id);
 const aspects=['独立',...(t.understanding?['理解']:[]),...(transfer?['迁移']:[])];
 return {id:t.id,name:t.name,kc:kc.name,aim:t.goal,req:t.requirements.map(r=>r.text),kind:t.core?'知识理解任务':'知识运用任务',
  ch:[...new Set(numbers)].sort(),aspects,under:t.understanding?.goal,pre:t.prereqs.map(p=>master.tasks.find(a=>a.id===p.id).name)};
 });
}
const taskSets=new Map(courses[0].models.map(num=>[num,modelTasks(num)]));
function taskPool(g){
 if(!g?.model)return [];
 if(g.course==='div')return taskSets.get(g.model)||[];
 const items=g.course==='lang'?[['解释诗句的意思','古诗词的意象','结合上下文说清诗句描写的内容。']]:
 [['解释分数乘整数的意义','分数乘整数','说明几个相同分数相加与乘法算式的对应关系。'],['计算分数乘整数','分数乘法','正确计算并将结果化成最简形式。']];
 return items.map(([name,kc,aim],i)=>({id:'x'+i,name,kc,aim,req:[aim],kind:i?'知识运用任务':'知识理解任务',ch:[1],aspects:['独立'],pre:[]}));
}
function goal(id,title,ids=[],step=1,published=false,course='div',model=12){
 return {id,title,domain:courseFor(course)?.domain||'',course,model:course?model:0,ids,step,rev:published?6:3,published,app:published?1:0,spaces:0};
}
function seed(){
 const a=goal('g1','分数除法 · 理解与运用',['t1','t3','t10','t13'],2);
 const b=goal('g2','分数除法 · 计算与原理',['t1','t3','t10','t11'],3,true,'div',11); b.spaces=3;
 return [a,b,goal('g3','分数除法 · 单元巩固',['t10','t11','t13'],3),goal('g4','分数乘法 · 计算基础',['x0','x1'],3,true,'mul',5),
 goal('g5','六年级 · 自主练习',[],1,false,''),goal('g6','分数除法 · 数量关系',['t6','t13'],3,true),
 goal('g7','诗词中的景物',['x0'],3,true,'lang',2)];
}
const titleOf=g=>g.title.trim()||'未命名学习目标';
const picked=g=>taskPool(g).filter(t=>g.ids.includes(t.id));
const scopeFor=g=>[...new Set(picked(g).flatMap(t=>t.ch))].sort((a,b)=>a-b).map(n=>chapterNames(g.course)[n-1]);
const labels=(g,t)=>t.ch.map(n=>chapterNames(g.course)[n-1]).join('、');
const blankList=()=>({domain:'',course:'',q:'',page:1,scroll:0,selected:''});
const blankTask=()=>({q:'',ch:0,only:false,cursor:'',scroll:0});
const byId=id=>db.find(x=>x.id===id);
const editsLocked=()=>!!(g?.published||g?.request||g?.removing);
const stepNames=['选择课程','达标要求','检查与发布'];
let g,db,list,filter,step,check,mode,origin,save,size,pages,pane,serial,other,problem,backTo,restoreRoute,initial;
const keyFor='dm-targets-v01:'+location.pathname+location.search;
const clone=structuredClone;
const isDraft=()=>view==='edit'&&!editsLocked();
const noVersion=()=>!courseFor(g.course)?.models.length;
const taskState=()=>g.course==='div'&&g.model===12&&['noRule','noTasks','taskError','taskLoading'].includes(mode)?mode:'';
const faults=['unknown','processing','queryError','incomplete','absent'];
const pendingLabel={unknown:'尚未收到发布回执。请先查询本次结果。',processing:'原请求仍在处理中，请稍后查询。',queryError:'暂时无法读取发布回执，请稍后再查。',incomplete:'回执缺少采用版本，暂时无法确认发布结果。',absent:'已确认未找到原请求。可按原检查结果重试。',sending:'正在提交发布请求…'};

