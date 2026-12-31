// 第一单元本地审核样例。每项任务有独立基准与 A / B / C 三个迁移位置。
const taskIds={1:'t13',2:'t10',3:'t1',4:'t14'};
const sourceTask=Number(Object.keys(taskIds).find(k=>taskIds[k]===AdminDesk.origin.task));
const tasks={
 1:{name:'已知部分量和分率求整体量',goal:'选择与部分量对应的分率，反求整体量。',req:['列出部分量、对应分率和整体量的关系','求出整体量并注明单位']},
 2:{name:'用乘倒数法计算分数除法',goal:'将分数除法转化为乘法，正确计算并化简。',req:['保持被除数不变，乘除数的倒数','正确计算并将结果化为最简形式']},
 3:{name:'说明分数除以整数的意义',goal:'结合图或文字解释平均分后每份的量。',req:['指出平均分的对象和份数','说明商表示每份的量']},
 4:{name:'判断商与被除数的大小',goal:'正数除以正数，根据除数与 1 的关系比较。',req:['正确比较两个量并说明依据']}
};
const labels={I:'独立',A:'A · 解读表征',B:'B · 辨别条件',C:'C · 输入类别'};
const statuses={waiting:'待生成',locked:'等独立题',confirmation:'待确认',review:'待复核',stale:'待补定义',accepted:'已通过',rejected:'已否决',excluded:'已排除',inactive:'原题停用',binding:'待替换',checking:'复核中'};
const phases={idle:'尚未生成',running:'正在生成与复核',stopping:'本步完成后停止',stopped:'本批已停止',finished:'本轮已结束',failed:'本批失败'};
const scenarios={
 queue:'A41 · 基准题队列',entry:'从领域模型进入',fromTask:'从任务详情进入',single:'仅当前任务',empty:'尚未生成',noTasks:'没有可用任务',noMatch:'筛选无结果',loading:'正在读取',loadFail:'读取失败',prepare:'确认生成范围',running:'正在生成与复核',stopping:'等待当前步骤结束',stopped:'已停止 · 继续',failed:'生成失败 · 恢复',unknown:'生成回执未知',history:'处理记录',ready:'全部就绪 · 发布检查',allExcluded:'三类均已排除',oneLeft:'最后一项 · 返回发布',
 compare:'A42 · 迁移与独立题对照',independent:'独立题 · 两个小问',flagged:'有疑点 · 通过说明',checks:'全部检查记录',missing:'题面缺图',incomplete:'复核尚未完成',blocked:'迁移等待独立题',stale:'任务定义待补齐',absent:'无候选题',accepted:'已通过 · 回看',conflict:'审核过程中版本变化',lost:'确认回执未知',detailFail:'确认失败重试',
 exclude:'A43 · 排除迁移类型',reject:'否决本题',rejected:'已否决 · 重出',excluded:'已排除 · 回查',publishedExclude:'已发布 · 迁移范围锁定',noInitial:'缺少适用性判定',
 edit:'A44 · 修订题目',blankEdit:'补建缺失候选',recheckFail:'重新复核失败',regenerate:'重出独立题',recheck:'复核结果待查询',inactive:'停用题 · 生成替代题',replacement:'已发布 · 复核替代题',binding:'确认替换',otherInactive:'同任务另有停用题',bindingFail:'替换失败重试',replaced:'替换完成 · 查看历史'
};
const part=(prompt,answer,solution,basis)=>({prompt,answer,solution,basis,draw:false,responses:[{key:'r1',kind:'free',options:[]}],answer_key:{}});
function sampleCard(task,role,n=1){
 const again=n>1;
 if(task===1){
  const a=role==='A',b=role==='B',num=again?8:6,total=num/2*9;
  return {title:a?'读活动记录求总人数':b?'从两组活动数据中求总人数':'由跳绳人数求活动总人数',
   stem:a?'活动记录（人数占参加活动总人数的几分之几）\n项目　｜　人数　｜　所占分率\n跳绳　｜　'+num+' 人　｜　2/9':b?'跳绳组有 '+num+' 人，占参加活动总人数的 2/9。踢毽组有 9 人。':'跳绳组有 '+num+' 人，占参加活动总人数的 2/9。',
   parts:[part('一共有多少人参加活动？写出数量关系，列式求解。',total+' 人','总人数 × 2/9 ＝ 跳绳人数。'+num+' ÷ 2/9 ＝ '+total+'（人）。','列出数量关系，求出总人数并标明单位。等价的方程解法同样成立。')]};
 }
 if(task===2)return {title:'分数除法的转化与计算',stem:'先把下列除法改写成乘法，再计算并化简。',
  parts:[again?part('3/5 ÷ 9/10','2/3','3/5 × 10/9 ＝ 2/3','保留 3/5，正确转化和化简。'):part('2/5 ÷ 3/4','8/15','2/5 × 4/3 ＝ 8/15','保留 2/5，正确转化和化简。'),part('5/6 ÷ 10','1/12','5/6 × 1/10 ＝ 1/12','除数 10 转为 1/10，结果为最简分数。')]};
 if(task===3)return {title:'说明每份纸占整张纸的几分之几',stem:again?'把一张纸的 6/7 平均分成 2 份。':'把一张纸的 4/5 平均分成 2 份。',parts:[part('算式中的商表示什么？请用文字或图说明。',again?'每份是整张纸的 3/7。':'每份是整张纸的 2/5。',again?'6/7 ÷ 2 ＝ 3/7':'4/5 ÷ 2 ＝ 2/5','指出分的对象和份数，说明每份相对于整张纸的大小。')]};
 return {title:'比较商与被除数的大小',stem:'观察算式 3/4 ÷ 1/2。',parts:[part('商比 3/4 大还是小？说明理由。','商较大。','除以 1/2 等于乘 2。','正确比较，并结合除数与 1 的大小说明依据。')]};
}
const defaultReasons={A:'A1 题外说明已完整给出所需关系，去掉图示仍可直接作答。',B:'B1 各条数据都必须使用，未形成条件取舍。',C:'C1 仅替换同类数值，未改变输入类别。'};
const issue='评分依据是否额外要求写出固定形式的关系式？请检查等价解法。';
let modelNumber,anchorRows,scene,phase,taskScope,view,published,query,filter,roleFilter,page,size,selected,mode,batchScope,records,readState,request,batchId,rounds,detailTab,alertText,reason,reply,rule,changed,returnFocus;
const rowBy=id=>anchorRows.find(r=>r.id===id);
const independent=r=>rowBy(r.task+'I');
const stateOf=r=>r.status==='waiting'&&r.role!=='I'&&independent(r)?.status!=='accepted'?'locked':r.status;
const needs=r=>!['accepted','excluded'].includes(r.status);
const busy=()=>phase==='running'||phase==='stopping';
const usable=r=>r.role==='I'||independent(r)?.status==='accepted';
const inScope=(r,s=taskScope)=>!s||r.task===s;
const matches=r=>inScope(r)&&tasks[r.task].name.includes(query.trim())&&(!roleFilter||roleFilter===r.role)&&(!filter||(filter==='todo'?needs(r):filter===stateOf(r)));
const reviewable=r=>stateOf(r)==='confirmation'&&usable(r)&&r.card&&!r.missing&&r.blind?.length===r.card.parts.length;
const eligible=()=>anchorRows.filter(r=>matches(r)&&reviewable(r));
const record=(r,what,note='',previous=null)=>records.unshift({title:r?tasks[r.task].name+' · '+labels[r.role]:batchScope?tasks[batchScope].name:'整版任务',what,note,previous});
function initRow(task,role,status){
 const card=['waiting','stale','excluded'].includes(status)?null:sampleCard(task,role);
 return {task,role,id:task+role,status,card,attempt:card?1:0,blind:card?.parts.map(p=>p.answer),initial:role!=='I'&&status!=='waiting',challenge:role!=='I'&&!['excluded','rejected'].includes(status),reason:status==='excluded'?defaultReasons[role]:'',reviewer:status==='accepted'?'验收管理员':''};
}
function makeSet(clean){
 const plan=clean?[['accepted','accepted','excluded','excluded'],...Array(3).fill(['accepted','excluded','excluded','excluded'])]:[
  ['accepted','confirmation','review','excluded'],['confirmation','waiting','waiting','waiting'],['accepted','waiting','excluded','rejected'],['stale','waiting','waiting','waiting']];
 anchorRows=plan.flatMap((states,i)=>states.map((s,j)=>initRow(i+1,['I','A','B','C'][j],s)));
 if(!clean){
  Object.assign(rowBy('1A'),{reason:issue});Object.assign(rowBy('1B'),{reason:'已有可行方案，但还需核实额外数据是否真的需要辨别。'});
  Object.assign(rowBy('3C'),{reason:'原候选只换数字，仍在相同类别。'});
  Object.assign(rowBy('4I'),{reason:'请补充对被除数和除数取值范围的说明。'});
 }
}
function reset(key){
 changed=false;scene=key;$('#scene').value=key;dismiss();$('#toast').hidden=true;window.Editor?.clear();selected=null;mode='';request=null;returnFocus='';
 phase='finished';batchScope=taskScope=0;query=filter=roleFilter=readState=alertText='';size=10;page=1;view='queue';batchId=3;rounds=1;
 published=['publishedExclude','inactive','replacement','binding','otherInactive','bindingFail','replaced'].includes(key);
 modelNumber=published?11:12;
 if(AdminDesk.origin.model){
  modelNumber=AdminDesk.origin.model;published=AdminDesk.origin.published;
 }
 makeSet(published||['ready','allExcluded','oneLeft'].includes(key));
 records=[{title:tasks[1].name+' · 独立',what:'已确认独立题',note:'验收管理员 · 已核对题面、解法和评分。'}];
 if(key==='entry')view='versions';
 if(key==='fromTask'){view='task';taskScope=2}
 if(AdminDesk.origin.task){
  taskScope=sourceTask||0;
  if(!sourceTask)readState='noTask';
 }
 if(key==='single')taskScope=1;
 if(key==='allExcluded')taskScope=2;
 if(key==='oneLeft')Object.assign(rowBy('1A'),{status:'confirmation',reviewer:''});
 if(key==='noTasks')anchorRows=[];
 if(key==='noMatch')query='平行四边形';
 if(['loading','loadFail'].includes(key))readState=key;
 if(['empty','prepare','running','stopping','stopped','failed','unknown'].includes(key)){
  anchorRows=anchorRows.map(r=>initRow(r.task,r.role,'waiting'));records=[];phase=key==='empty'||key==='prepare'?'idle':key;batchId=phase==='idle'?0:1;
  if(key==='unknown'){phase='idle';request={action:'batch',id:'',note:''}}
 }
 if(key==='flagged')rowBy('2I').reason='第 2 问能否省略？请核对整数除数这一情形是否需要单独保留。';
 if(key==='missing')Object.assign(rowBy('2I'),{status:'review',missing:true,reason:'设问依赖方格图，但题卡未提供原图。',card:{title:'在方格中表示计算过程',stem:'请在下图中作答。',parts:[part('用方格图表示 4/5 ÷ 2。','2/5','4/5 ÷ 2 ＝ 2/5','正确表示每份的量。')]}});
 if(key==='missing')rowBy('2I').blind=['缺少所指方格图，不能还原画图作答。'];
 if(key==='incomplete')Object.assign(rowBy('2I'),{status:'review',blind:null,reason:'独立试答没有返回完整结果，暂不能确认。'});
 if(key==='noInitial')rowBy('1B').initial=false;
 if(key==='recheck')rowBy('2I').status='checking';
 if(published&&(!AdminDesk.origin.model||AdminDesk.origin.role)&&key!=='publishedExclude'){
  const role=AdminDesk.origin.role||'A';
  const r=rowBy('1'+role);r.attempt=2;r.old=structuredClone(r.card);r.card=sampleCard(1,role,2);r.blind=r.card.parts.map(p=>p.answer);
  r.status=key==='inactive'?'inactive':key==='replacement'?'confirmation':key==='replaced'?'accepted':'binding';
  if(r.status==='inactive'){r.card=r.old;r.attempt=1}
  if(key==='otherInactive')rowBy('1I').status='inactive';
  if(key==='replaced')record(r,'已替换基准题','原题版、学生作答和原迁移范围均保留。',r.old);
 }
 render();
 const direct={compare:'1A',independent:'2I',flagged:'2I',checks:'1A',missing:'2I',incomplete:'2I',blocked:'2A',stale:'4I',absent:'3A',accepted:'1I',conflict:'2I',lost:'2I',detailFail:'2I',exclude:'1B',reject:'2I',rejected:'3C',excluded:'1C',publishedExclude:'1C',noInitial:'1B',edit:'2I',blankEdit:'3A',recheckFail:'2I',regenerate:'2I',recheck:'2I',inactive:'1A',replacement:'1A',binding:'1A',otherInactive:'1A',bindingFail:'1A',replaced:'1A'};
 if(direct[key])inspect(AdminDesk.origin.role?'1'+AdminDesk.origin.role:direct[key],key);
 if(key==='history')historyPanel();
 if(key==='prepare')prepare();
}
