// Review decisions are simulated locally. The item index distinguishes two checks on one node.
function readProblem(){
 const missing=problem==='treeMissing';
 return `<section class="sheet blank" role="alert"><h2>${missing?'教材内容 v5 已不可用':'暂时无法读取教材内容 v4'}</h2>
 <p>${missing?'当前地址指向的版本已移除或无法访问。请选择其他可用版本。':'还没有取得该版的内容树和核对记录。'}</p>
 <div class="rowActions">${!missing?button('retryTree','重新读取','primary'):''}${button('versions','返回版本列表',missing?'primary':'aux')}</div></section>`;
}
function jumpCheck(i){
 const item=ctx.checks[i];if(!item||!find(item.id))return;
 guard(()=>{
  if(item.result){records=true;filter=false;}
  locate(item.id,item);page=item.refPage||page;tab='tree';render(true);
 });
}
function checkTabs(n,c){
 const list=ctx.checks.filter(t=>t.id===n.id);
 if(list.length<2)return '';
 return '<div class="rowActions pairs">'+list.map((t,i)=>button('jumpCheck:'+ctx.checks.indexOf(t),'核对 '+(i+1)+(t.result?' · 已核对':''),'link','aria-pressed="'+(t===c)+'"')).join('')+'</div>';
}
function waiting(c){
 return lostDecision?.version===current&&ctx.checks.indexOf(c)===lostDecision.index;
}
function rememberCheck(c){
 c.by='管理员';c.time=new Date().toLocaleTimeString('zh-CN',{hour:'2-digit',minute:'2-digit',hour12:false});
}
function checkStatus(c){
 if(waiting(c))return `<div role="status" class="notice warn">结果待核对。请先查本次提交。${button('verifyCheck','核对结果','aux')}</div>`;
 if(reviewError===c)return `<div role="alert" class="notice warn">本次操作未保存，原记录未变。请重试。</div>`;
 if(c.result&&c.by)return `<small class="trace">${esc(c.by)} · ${esc(c.time)} · 教材内容 v${current}</small>`;
 return '';
}
function applyCheck(c,reopen){
 if(reopen){delete c.result;delete c.note;delete c.time;delete c.by;}
 else{
  c.result=c.missing?'无需补录':'原内容正确';c.note='管理员对照原页后保留原内容，未修改截图。';rememberCheck(c);
 }
 activeCheck=c;records=true;filter=false;reviewError=null;
 render(true);toast(reopen?'已重新列为待核对。':'已完成核对，还剩 '+pending().length+' 处。');
}
let testDecision;
function decide(reopen=false){
 const c=review();
 if(!c||busy||ctx.published||waiting(c))return;
 const save=()=>{
  busy=true;
  const footer=$('.decision');
  if(footer)footer.innerHTML='<span role="status">正在提交核对结果…</span>';
  saveTimer=setTimeout(()=>{
   busy=false;
   const fault=testDecision;testDecision='';
   if(fault==='decisionLost'){
    lostDecision={version:current,index:ctx.checks.indexOf(c)};render(true);
   }else if(fault){reviewError=c;render(true);}
   else applyCheck(c,reopen);
  },280);
 };
 if(reopen)return save();
 modal(c.missing?'确认无需补录？':'确认原内容正确？',
  `<b>${esc(name(picked()))}</b><p>教材内容 v${current} · ${pages(picked())}</p><p>将原样保留节点和截图，并记录本次核对结果。之后可重新核对。</p>`,
  c.missing?'无需补录':'确认原内容正确',save);
}
function returnToCheck(){
 guard(()=>{
  const v=versions.find(v=>v.num===lostDecision.version);
  if(!v)return toast('该版本已不可用，请核对版本列表。');
  if(v!==ctx)chooseVersion(v);
  view='parse';problem=null;
  jumpCheck(lostDecision.index);
 });
}
// Persist the local fixture only for reload in this tab. Normal sample links always open their own scenario.
const tabKey='deermind.review.editions.1';
window.addEventListener('pagehide',()=>{
 remember();
 try{
  sessionStorage.setItem(tabKey,JSON.stringify({scene,versions,current,job,jobSerial,jobVersion,view: view==='submitting'?'unknown':view,
   page:editing?originalPage:page,zoom,selected,filter,records,expanded:[...expanded],tab:editing?'tree':tab,
   index:ctx.checks.indexOf(review()),problem,lostDecision,sourcePosition,scrolls:editing?{}:scrolls,versionPage,pageSize,
   extra:window.exportVersionState?.()}));
 }catch{try{sessionStorage.removeItem(tabKey);}catch{}}
});
function resumePosition(){
 if(performance.getEntriesByType('navigation')[0]?.type!=='reload')return;
 let s;
 try{s=JSON.parse(sessionStorage.getItem(tabKey));}catch{return;}
 if(!s?.versions)return;
 if(s.scene!==scene)reset(s.scene);
 dismiss(false);clearTimeout(requestTimer);clearTimeout(saveTimer);
 editing=null;adjusting=busy=focused=false;problem=null;
 versions=s.versions;versionPage=s.versionPage;pageSize=s.pageSize;
 job=s.job==='submitting'?'unknown':s.job;jobSerial=s.jobSerial;jobVersion=s.jobVersion;
 view=s.view;lostDecision=s.lostDecision;sourcePosition=s.sourcePosition||null;
 const v=versions.find(t=>t.num===s.current);
 if(v){
  chooseVersion(v,s.selected);page=s.page;zoom=s.zoom;filter=s.filter;records=s.records;expanded=new Set(s.expanded);
  activeCheck=v.checks[s.index];tab=s.tab;scrolls=s.scrolls;
 }else if(view==='parse')view='versions';
 if(lostDecision)testDecision='';
 if(['treeFail','treeMissing'].includes(scene)&&s.problem)problem=s.problem;
 window.importVersionState?.(s.extra);
 render();
}
