let scrollPosition=0;
function backToQueue(msg){
 const id=selected?.id,idx=anchorRows.filter(matches).findIndex(r=>r.id===id);
 if(idx>=0)page=Math.floor(idx/size)+1;
 dismiss();selected=null;rule=reply=reason='';view='queue';render();
 const body=$('.versionBody');if(body)body.scrollTop=scrollPosition;
 const target=$('[data-act="inspect:'+id+'"]')||$('[data-act="start"]')||$('#status');
 target?.scrollIntoView({block:'nearest'});target?.focus({preventScroll:true});if(msg)toast(msg);
}
function clearFilters(){query=roleFilter=filter='';page=1}
function startCheck(r,card,what){
 const reset=r.role==='I'&&(r.card?.stem!==card.stem||JSON.stringify(r.card?.parts.map(p=>[p.prompt,p.draw,p.responses]))!==JSON.stringify(card.parts.map(p=>[p.prompt,p.draw,p.responses])));
 const run=()=>{
  if(published)r.old??=r.card;
  record(r,what+' · 已提交复核','新题须重新确认，未沿用旧审核结果。',r.card);
  Object.assign(r,{card,attempt:r.attempt+1,missing:false,status:'checking',blind:null,reason:'',reviewer:'',note:''});
  if(reset&&!published)byTask(r.task).filter(x=>x.role!=='I').forEach(x=>Object.assign(x,initRow(x.task,x.role,'waiting')));
  render();inspect(r.id);
 };
 if(reset&&byTask(r.task).some(v=>v.role!=='I'&&v.status!=='waiting')&&what==='修订')return ask('重新核验独立题？',published?'发布范围不变，请按原类型复核后替换。':'本次修改改变学生题面，将重新判断本任务的三个迁移类型。','保存并重新复核',run);
 run();
}
function prepare(){
 if(request||busy())return;
 const scope=phase==='failed'?batchScope:taskScope;
 const num=pendingFor(scope).length;
 ask('生成基准题',`<p>${batchName(scope)} · ${num} 项可生成。</p><p>搜索和筛选只影响审核队列。生成将调用模型并产生费用，独立题须先确认，才能继续生成对应迁移题。</p>`,'开始生成',()=>beginBatch(scope));
}
function beginBatch(scope){
 batchScope=scope;phase='running';batchId++;record(null,'开始生成','第 '+batchId+' 批');render();
}
function advance(){
 if(phase==='failed')return prepare();
 const list=pendingFor(batchScope),stop=phase==='stopping';
 for(const r of stop?list.slice(0,1):list){
  const excluded=r.role!=='I'&&r.id!=='1A';
  Object.assign(r,initRow(r.task,r.role,excluded?'excluded':'confirmation'));
 }
 phase=stop?'stopped':'finished';rounds++;record(null,phases[phase],'已生成题目或完成适用性判断，共 '+(stop?Math.min(1,list.length):list.length)+' 项。');render();
}
function inbox(){
 const pending=anchorRows.filter(needs);
 const rows=[...new Set(pending.map(stateOf))].map(key=>({
  group:2,count:pending.filter(r=>stateOf(r)===key).length,
  label:title()+' · '+statuses[key],open:()=>go('filter',key)
 }));
 AdminDesk.inbox(rows);
}
function publish(){
 const left=anchorRows.filter(needs).length;
 if(!anchorRows.length||left)return ask('暂不能发布',left?'基准题还有 '+left+' 项需处理。':'本模型还没有任务。',left?'查看待处理项':'',()=>go('filter','todo'));
 ask('发布领域模型 v'+modelNumber+'？','本版基准题已就绪。发布后锁定当前迁移类型，调整范围需复制为草稿。','确认发布',()=>{published=true;record(null,'模型已发布');render();toast('已发布，基准题范围已锁定。')});
}
function go(k,arg='',el){
 if(k==='close')return closeDialog();
 if(k==='yes')return pop(true);
 if(k.startsWith('e-'))return Editor.act(k.slice(2),arg,el);
 if(k==='menu'){
  if(compact())return showDialog('导航',side(),'mobileNav');
  collapsed=!collapsed;fit();return;
 }
 if(k==='nav'){
  if(!layer.hidden)dismiss();
  if(arg!=='领域模型')return toast('「'+arg+'」在其他批次评审。');
  k='back';
 }
 if(k==='inbox')return inbox();
 if(k==='back'){taskScope=0;view='versions';return render()}
 if(k==='task'){taskScope=+arg;view='task';return render()}
 if(k==='createGoal'&&published){
  const transfer={};
  for(const [key,id] of Object.entries(taskIds)){
   transfer[id]=byTask(+key).some(r=>r.role!=='I'&&r.status==='accepted');
  }
  return AdminDesk.visit('targets','pinned',{model:modelNumber,transfer,back:'返回模型'});
 }
 if(k==='publish')return publish();
 if(['filter','openTask','openAll','reset'].includes(k)){
  if(!layer.hidden)dismiss();if(k==='openAll'||k==='filter')taskScope=0;
  view='queue';clearFilters();if(k==='filter')filter=arg;return render();
 }
 if(k==='page'){page=+arg;return render()}
 if(k==='retry'){readState='';return render()}
 if(k==='refresh'){if(readState){readState='';return render()}if(request)return receipt();if(busy())return advance();render();return toast('已刷新当前版本。')}
 if(k==='prepare')return prepare();
 if(k==='advance')return advance();
 if(k==='stop')return ask('停止本批？','本次执行范围为'+batchName(batchScope)+'。本步结束后停止，已处理的结果保留。','停止本批',()=>{phase='stopping';render()},true);
 if(k==='start'||k==='inspect'){scrollPosition=$('.versionBody').scrollTop;return inspect(k==='start'?eligible()[0].id:arg)}
 if(k==='history'){selected=null;return historyPanel()}
 if(k==='old')return ask('原题版 · 仅供回看',cardHtml(records[+arg].previous,true),'',null,false,'返回记录');
 return detailAction(k,arg);
}
board.addEventListener('click',e=>{
 const el=e.target.closest('[data-act]');if(!el||el.disabled||el.closest('[inert]'))return;
 const [k,arg]=el.dataset.act.split(':');go(k,arg,el);
});
appRoot.addEventListener('change',e=>{
 const {id,value}=e.target;
 if(id==='page')return go('page',Math.trunc(Number(value))||1);
 if(id==='status')filter=value;else if(id==='role')roleFilter=value;else if(id==='size')size=+value;else return;
 page=1;render();$('#'+id)?.focus();
});
appRoot.addEventListener('input',e=>{
 if(e.target.id!=='query'||e.isComposing)return;
 const caret=e.target.selectionStart;query=e.target.value;page=1;render();$('#query').focus();$('#query').setSelectionRange(caret,caret);
});
appRoot.addEventListener('compositionend',e=>{if(e.target.id==='query')e.target.dispatchEvent(new Event('input',{bubbles:true}))});
function pure(on){document.body.classList.toggle('pure',on);$('#leavePure').hidden=!on||params.has('pure');fit()}
document.addEventListener('keydown',e=>{
 if(e.key==='Enter'&&e.target.id==='page'){e.preventDefault();return go('page',Math.trunc(+e.target.value)||1)}
 if(e.key==='Escape'&&!e.isComposing){
  if(!layer.hidden)closeDialog();else if(document.body.classList.contains('pure'))pure(false);
 }
 if(e.altKey&&e.key.toLowerCase()==='r'){e.preventDefault();pure(!document.body.classList.contains('pure'))}
 if(e.key==='Tab'&&!layer.hidden){
  const f=[...(layer.querySelector('.nested')||layer).querySelectorAll('button:not(:disabled),a[href],input:not(:disabled),textarea,select:not(:disabled),summary')].filter(x=>x.offsetWidth);
  if(e.shiftKey&&document.activeElement===f[0]){e.preventDefault();f.at(-1).focus()}
  else if(!e.shiftKey&&document.activeElement===f.at(-1)){e.preventDefault();f[0].focus()}
 }
});
$('#scene').innerHTML=Object.entries(scenarios).map(([k,n])=>opt(k,n,scene)).join('');
$('#scene').onchange=()=>reset($('#scene').value);
$('#restart').onclick=()=>reset(scene);
$('#guide').onclick=()=>ask('走查提示','本地模拟。选择场景会重置数据。按 Alt + R 切换纯预览。建议从版本入口进入，再试核对迁移题、否决与排除、修订及替换。','',null,false,'知道了');
$('#pure').onclick=()=>pure(true);$('#leavePure').onclick=()=>pure(false);
if(['1366','1024','768'].includes(params.get('device')))$('#device').value=params.get('device');
if(params.has('pure'))pure(true);
function resizeBoard(){
 const was=tall(),pos=$('.versionBody')?.scrollTop;fit();if(was!==tall()){render();if($('.versionBody'))$('.versionBody').scrollTop=pos||0}
}
$('#device').onchange=resizeBoard;window.addEventListener('resize',resizeBoard);
const cacheKey='dm-anchor-v01:'+location.search;
addEventListener('beforeunload',e=>{if(mode==='edit'&&Editor.dirty()||mode==='decision'&&(reason||rule||reply)||mode==='detail'&&reason){e.preventDefault();e.returnValue=''}});
addEventListener('pagehide',()=>{
 try{sessionStorage.setItem(cacheKey,JSON.stringify({scene,view,modelNumber,phase,anchorRows,taskScope,published,query,filter,roleFilter,page,size,batchScope,records,batchId,rounds,request,scroll:$('.versionBody')?.scrollTop||0}))}catch{}
});
function boot(){
 const key=Object.hasOwn(scenarios,params.get('scene'))?params.get('scene'):'queue';
 if(performance.getEntriesByType('navigation')[0]?.type==='reload')try{
  const v=JSON.parse(sessionStorage.getItem(cacheKey));
  if(v?.anchorRows){({scene,view,modelNumber,phase,anchorRows,taskScope,published,query,filter,roleFilter,page,size,batchScope,records,batchId,rounds,request}=v);
   mode=alertText=reason=rule=reply=readState='';$('#scene').value=scene;render();if($('.versionBody'))$('.versionBody').scrollTop=v.scroll;return}
 }catch{}
 reset(key);
}
boot();
