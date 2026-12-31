let busy=false,autoTimer,jobTimer,lastEdit,retryIds=[],attempted=0;
const clearTimers=()=>{clearTimeout(autoTimer);clearTimeout(jobTimer);clearTimeout(toastTimer)};
const snap=()=>clone({view,list,g,step,filter,check,mode,origin,pages,pane,other,backTo,save,problem,initial,retryIds});
const remember=()=>{
 try{sessionStorage.setItem(keyFor,JSON.stringify({scene,db,size,serial,now:snap(),lastEdit,attempted}))}catch{}
};
function store(){
 const idx=db.findIndex(x=>x.id===g.id);
 if(idx<0)db.unshift(clone(g));else db[idx]=clone(g);
 remember();
}
function route(add=false){
 const position={review:'targets',scene,where:snap()};
 if(add)history.pushState(position,'');else history.replaceState(position,'');
 remember();
}
function recover(a){
 clearTimers();busy=false;dismiss(false);
 ({view,list,g,step,filter,check,mode,origin,pages,pane,other,backTo,save,problem,initial,retryIds}=clone(a));
 if(view==='edit'){
  const actual=byId(g.id);
  if(g.rev&&!actual){view='list';problem='原目标已无法访问，已返回列表。';mode=''}
  else if(actual&&(actual.published||actual.request||actual.rev!==g.rev)){
   const diff=actual.rev!==g.rev||actual.published!==g.published;
   g=clone(actual);save='clean';
   if(diff){step=g.step;check='ready';mode='';filter=blankTask()}
  }
  if(g.request?.state==='sending'){g.request.state='unknown';store()}
  if(save==='saving'){save='failed'}
 }
 if(view==='models')makeModels(other);
 render();route();
}
function toList(select=''){
 view='list';step=0;origin=null;mode=problem='';list.selected=select||list.selected;
 if(list.selected){
  const i=matching().findIndex(r=>r.id===list.selected);
  if(i>=0)list.page=Math.floor(i/size)+1;
 }
 g=null;render();restoreRow();route(true);
}
function begin(r,at=r.step,source=null){
 g=clone(r);initial=clone(r);view='edit';step=at;origin=source;filter=blankTask();save='clean';
 pages={};pane='status';check='ready';problem=mode='';backTo=null;
 if(g.published||g.request){step=3;filter.only=true}
}
function openGoal(id){
 const r=byId(id);
 if(!r)return;
 list.selected=id;route();
 if(mode==='openError'&&!problem){mode='';problem='未能读取目标详情。筛选和当前位置已保留。';render();return}
 if(r.removing)return removePrompt(id);
 begin(r);render();route(true);
}
function create(model=0){
 const pinned=model?courseFor(other):courseFor(list.course);
 const r=goal('n'+(++serial),'',[],1,false,pinned?.id||'',model||0);
 r.domain=pinned?.domain||list.domain;r.rev=0;route();
 begin(r,1,model?{course:pinned.id,model}:null);
 render('#title');route(true);
}
function makeModels(id){
 other=id;const c=courseFor(id);
 versions=[newModel((c.models[0]||0)+1),...c.models.map(num=>newModel(num,true))];
 ctx=versions[0];current=ctx.num;V.reset('models');V.exportState().size=size;
}
function switchNav(dest){
 const resume=dest==='学习目标';
 if(resume&&view!=='outside'&&view!=='models')return;
 if(resume&&lastEdit)return recover(lastEdit);
 if(resume)return toList();
 if(view==='edit'||view==='list'){lastEdit=snap();route()}
 if(dest==='领域模型'||dest==='领域管理'){
  const id=dest==='领域模型'?g?.course||'div':'div';
  backTo=dest==='领域模型'&&view==='edit'&&!origin?lastEdit:null;
  makeModels(id);
 }else{view='outside';other=dest}
 render();route(true);
}
function saveNow(){
 clearTimeout(autoTimer);
 if(save==='clean'||!isDraft())return true;
 if(mode==='saveFail'||mode==='saveConflict'){
  save=mode==='saveFail'?'failed':'conflict';render();route();return false;
 }
 if(g.title.trim()||g.domain||g.rev){
  g.rev++;g.step=step;initial=clone(g);
  save='clean';store();
 }else save='clean';
 if($('#saveStatus'))$('#saveStatus').textContent=saveText();
 route();return true;
}
function change(redraw=true){
 if(!isDraft())return;
 clearTimeout(autoTimer);save='saving';if(check!=='limited')check='ready';problem='';pages={};
 if(redraw)render();
 if($('#saveStatus'))$('#saveStatus').textContent=saveText();
 autoTimer=setTimeout(saveNow,560);remember();
}
function guard(fn){
 if(busy)return;
 if(!isDraft()||save==='clean')return fn();
 if(saveNow())return fn();
 const abandon=()=>{
  g=clone(byId(g.id)||initial);step=g.step;mode=problem='';save='clean';render();route();fn();
 };
 modal('修改还未保存',`<p>${save==='conflict'?'目标已被其他管理员更新。':'自动保存没有成功。'}可留在当前页处理，或放弃本次未保存的修改。已保存的草稿会保留。</p>`,'放弃修改并离开',abandon,{danger:true,no:'继续编辑'});
 if(save==='failed'){
  const retry=document.createElement('button');retry.className='primary';retry.id='retryLeave';
  retry.textContent='重试并离开';
  retry.onclick=()=>{dismiss(false);mode='';if(saveNow())fn()};
  $('.modalFoot').append(retry);
 }
}
function move(n){
 if(step===n)return;
 if(!readyStep(n)){
  problem='required';render(!g.title.trim()?'#title':!g.domain?'#domain':'#course');return;
 }
 if(!saveNow())return;
 route();step=n;pages={};problem='';pane='status';
 if(n===2&&g.course&&!g.model&&courseFor(g.course).models.length){g.model=courseFor(g.course).models[0];change(false)}
 if(n===3&&!editsLocked()&&check==='ready'){
  if(mode==='blocked'&&scopeFor(g).includes('分数除法（三）'))check='blocked';
  else mode='';
 }
 if(g.rev&&!editsLocked()){g.step=n;if(save==='clean')store()}
 render();route(true);
}
function replaceField(key,value){
 if(!isDraft()||g[key]===value)return;
 const before=clone(g);
 function replace(){
  g[key]=value;
  if(key==='domain')g.course='';
  if(key!=='model'){g.model=0;origin=null;}
  g.ids=[];mode='';check='ready';filter=blankTask();change();
 }
 const loss=g.ids.length||key!=='model'&&g.model||key==='domain'&&g.course;
 if(loss){
  const kind={domain:'领域',course:'课程',model:'领域模型'}[key];
  const next=key==='course'?courseFor(value).name:key==='domain'?value||'未选择':'领域模型 v'+value;
  render();
  modal('更换'+kind+'？',`<p>更换为「${esc(next)}」。</p><p>${key==='domain'?'需重新选择课程与版本。':key==='course'?'需重新选择领域模型。':''}${before.ids.length?'将清空已选的 '+before.ids.length+' 项任务。':''}目标名称保留。</p>`,'确认更换',replace,{no:'保留当前'+kind,cancel:()=>focusOn(key==='model'?'#version':'#'+key)});
 }else replace();
}
function chooseTasks(ids,include){
 if(!isDraft())return;
 const broken=include&&((mode==='selectFail'&&ids.length===1)||mode==='partial'&&ids.length>1);
 retryIds=broken?[ids.at(-1)]:[];
 const set=new Set(g.ids);
 for(const id of ids)if(!retryIds.includes(id))include?set.add(id):set.delete(id);
 const dirty=set.size!==g.ids.length;g.ids=[...set];
 if(ids.length===1)filter.cursor=ids[0];
 if(dirty)change(false);
 problem=broken?'task':'';
 if(broken)mode='';
 render();if(ids.length===1)$('[data-item="'+ids[0]+'"]')?.focus({preventScroll:true});
}
function recheck(){
 const done=g.published;
 const prev=check;
 if(!done)check='checking';
 busy=true;render();const anchor=g.id;
 jobTimer=setTimeout(()=>{busy=false;if(view!=='edit'||g.id!==anchor)return;check=['limited','blocked'].includes(prev)?prev:'ready';mode='';if(g.published&&!g.app)g.app=byId(g.id)?.app||1;render();route()},420);
}
function lockDialog(){
 for(const b of layer.querySelectorAll('button'))b.disabled=true;
 layer.querySelector('section').tabIndex=-1;layer.querySelector('section').focus();
}
function finishPublish(same=false){
 const current=g.id;
 g.published=true;g.app=same?g.app:g.app+1;g.request=null;g.step=step=3;
 save='clean';filter.only=true;check=same?'same':'ready';mode='';list.selected=current;
 busy=false;dismiss(false);store();render();route();
 toast(same?'已核对，继续使用原版本':'学习目标已发布');
}
function publish(retry){
 if(busy||!(retry?g.request?.state==='absent':canPublish()))return;
 if(!retry)g.request={id:'GT-'+(++serial),rev:g.rev,checkRef:'C-'+serial,expected:g.app};
 g.request.state='sending';attempted++;busy=true;store();render();receipt();
 const id=g.id;
 jobTimer=setTimeout(()=>{
  if(id!==g?.id)return;
  busy=false;
  if(mode==='checkChanged'){g.request=null;check='stale';mode='';dismiss(false);store();render();route();return}
  if(mode==='unknown'&&!retry){g.request.state='unknown';mode='';store();render();receipt();route();return}
  finishPublish(mode==='same');
 },510);
}
function queryReceipt(){
 busy=true;
 modal('核对发布结果','<p role="status">正在查询原请求 '+g.request.id+'…</p>');lockDialog();
 jobTimer=setTimeout(()=>{
  busy=false;
  if(g.request.state==='unknown'&&['processing','queryError','incomplete','absent'].includes(mode)){
   g.request.state=mode;mode='';store();render();receipt();route();return;
  }
  finishPublish();
 },410);
}
function finishRemove(r){
 db=db.filter(x=>x.id!==r.id);list.selected='';mode=problem='';render();route();toast('学习目标已删除');
}
function remove(id){
 const r=byId(id);if(!r||r.spaces)return;
 busy=true;modal('删除学习目标','<p role="status">正在删除「'+esc(titleOf(r))+'」…</p>');lockDialog();
 jobTimer=setTimeout(()=>{
  busy=false;dismiss(false);
  if(mode==='deleteUnknown'){r.removing=true;render();route();return removePrompt(id)}
  if(['deleteConflict','newUse','deleteFailure'].includes(mode)){
   if(mode==='deleteConflict')r.rev++;
   if(mode==='newUse')r.spaces++;
   problem={deleteConflict:'目标已变更，删除未执行。请先核对最新修订。',newUse:'已有学习空间引用，不能删除该目标。',deleteFailure:'删除没有成功，原目标已保留。'}[mode];
   mode='';render();route();restoreRow();return;
  }
  finishRemove(r);
 },420);
}

function goalJobs(){
 return db.filter(r=>r.request||r.removing).map(r=>({id:r.id,label:titleOf(r)+' · '+(r.request?'核对发布结果 '+r.request.id:'核对删除结果')}));
}
function showInbox(){
 AdminDesk.inbox(goalJobs().map(r=>({group:5,count:1,label:r.label,open:()=>act('job:'+r.id)})));
}
function followGoal(area,adoption){
 const jobs=goalJobs();
 AdminDesk.visit(area,area==='spaces'?(adoption?'goal':'list'):'assign',{back:'返回学习目标',jobs,adoption},result=>{
  if(result.job&&jobs.some(j=>j.id===result.job))act('job:'+result.job);
 });
}
function viewAdoption(){
 const tasks=picked(g).map(({id,name,aspects,ch})=>({id,name,aspects,ch}));
 followGoal('spaces',{id:g.id,title:g.title,app:g.app,rev:g.rev,model:g.model,tasks});
}
function act(key,el){
 if(busy)return;
 const [a,b,c]=key.split(':');
 if(a==='close')return cancelDialog();
 if(a==='yes'){const fn=modalCallback;dismiss();return fn?.()}
 if(a==='menu'){
  if(compact())return modal('主导航','',null,null,{nav:true});
  collapsed=!collapsed;fit();return;
 }
 if(a==='inbox')return showInbox();
 if(a==='adoption'&&g.published&&g.app)return viewAdoption();
 if(a==='nav'&&['学习空间','AI 模型管理'].includes(b)){
  if(!layer.hidden)dismiss();
  return guard(()=>followGoal(b==='学习空间'?'spaces':'ai'));
 }
 if(a==='job'){if(!layer.hidden)dismiss();return guard(()=>{list=blankList();view='list';mode=problem='';g=null;render();openGoal(b)})}
 if(a==='bind'){
  if(!layer.hidden)dismiss();
  return guard(()=>{lastEdit=snap();view='outside';other='领域管理';render();route(true)});
 }
 if(a==='nav'||a==='models'||a==='source'){
  if(!layer.hidden)dismiss();
  return guard(()=>switchNav(a==='nav'?b:'领域模型'));
 }
 if(a==='v-goal'&&courseFor(other).models.includes(+b))return create(+b);
 if(a==='v-page')return V.act('page',b);
 if(a.startsWith('v-'))return modal('领域模型',`<p>本批从已发布版本创建学习目标。其他模型操作请在第四批样板中核对。</p>`);
 if(a==='resume')return recover(backTo||lastEdit);
 if(a==='list')return guard(()=>toList(g?.id));
 if(a==='reset'){list=blankList();problem='';render();return route()}
 if(a==='read'){mode='';render();return route()}
 if(a==='clear'){problem='';render();return route()}
 if(a==='open')return openGoal(b);
 if(a==='create')return create();
 if(a==='remove'){list.selected=b;return removePrompt(b)}
 if(a==='page')return pageTo(b,+c);
 if(a==='pick')return chooseCourse();
 if(a==='choose'){dismiss();return replaceField('course',b)}
 if(a==='retrySave'){mode='';saveNow();return render()}
 if(a==='reloadDraft')return modal('放弃修改并重新读取？','<p>本次未保存的输入将丢失。</p>','重新读取',()=>{begin(byId(g.id));render();route()},{danger:true,no:'继续编辑'});
 if(['prev','next','step'].includes(a))return move(b?+b:step+(a==='next'?1:-1));
 if(a==='only'||a==='clearFilter'){
  filter={...blankTask(),only:editsLocked()||a==='only'&&!filter.only};render();return route();
 }
 if(a==='inspect'){filter.cursor=b;render();$('[data-act="inspect:'+b+'"]').focus({preventScroll:true});return route()}
 if(a==='all'||a==='clearItems')return chooseTasks(filteredTasks().map(t=>t.id),a==='all');
 if(a==='retryTask')return chooseTasks([...retryIds],true);
 if(a==='preview')return preview();
 if(a==='pane'){pane=b;pages.top=0;render();return route()}
 if(a==='publish')return confirmPublish();
 if(a==='recheck')return recheck();
 if(a==='fixTasks'){filter={...blankTask(),only:true,ch:3};move(2);return}
 if(a==='receipt')return receipt();
}
function pageTo(id,n){
 if(!Number.isInteger(n)||n<1)n=1;
 if(id==='goals'){list.page=n;list.scroll=0;list.selected=''}
 else{pages[id]=n;pages.top=0}
 render();route();
}
board.addEventListener('click',ev=>{
 const el=ev.target.closest('[data-act]');
 if(!el||el.disabled||(!layer.hidden&&!layer.contains(el)))return;
 if(el.closest('#layer'))ev.stopPropagation();
 act(el.dataset.act,el);
});
function input(e){
 const el=e.target;if(e.isComposing||busy)return;
 if(el.id==='title'&&isDraft()){
  g.title=el.value;change(false);$('.nameField small').textContent=el.value.length+' / 160';
  $('.path span:last-child').textContent=g.title.trim()||(!g.rev?'新建学习目标':'未命名学习目标');
  if(el.value.trim()){$('#titleError').textContent='';el.setAttribute('aria-invalid','false')}
  document.querySelectorAll('.stepBtn').forEach((b,i)=>b.disabled=!readyStep(i+1));
 }else if(el.id==='find'){
  list.q=el.value;list.page=1;list.scroll=0;list.selected='';$('#results').innerHTML=results();route();
 }else if(el.id==='taskFind'){
  filter.q=el.value;filter.scroll=0;
  const pos=el.selectionStart;$('#taskArea').innerHTML=taskRows();
  $('#taskFind').focus();$('#taskFind').setSelectionRange(pos,pos);route();
 }else if(el.id==='searchCourse'){
  const q=el.value.trim();
  layer.querySelectorAll('.choices button').forEach(x=>x.hidden=!x.textContent.includes(q));
  $('#missingCourse').hidden=!!layer.querySelector('.choices button:not([hidden])');
 }
}
board.addEventListener('input',input);
board.addEventListener('compositionend',input);
board.addEventListener('change',e=>{
 const el=e.target,v=el.value;if(busy)return;
 if(el.matches('[data-size]')||el.id==='modelSize'){
  size=+v;list.page=1;list.scroll=0;pages={};V.exportState().size=size;render();route();
 }else if(el.dataset.jump)pageTo(el.dataset.jump,+v);
 else if(['domainFilter','courseFilter'].includes(el.id)){
  if(el.id==='domainFilter'){list.domain=v;list.course=''}else list.course=v;
  list.page=1;list.scroll=0;list.selected='';render();route();
 }else if(el.id==='domain'||el.id==='version')replaceField(el.id==='domain'?'domain':'model',el.id==='domain'?v:+v);
 else if(el.id==='chapter'){filter.ch=+v;filter.scroll=0;render();route()}
 else if(el.dataset.item)chooseTasks([el.dataset.item],el.checked);
});
board.addEventListener('scroll',e=>{
 if(e.target.id==='goals')list.scroll=e.target.scrollTop;
 else if(e.target.id==='taskList')filter.scroll=e.target.scrollTop;
 else if(e.target.matches('.checkScroll'))pages.top=e.target.scrollTop;
 else return;
 remember();
},true);
document.addEventListener('keydown',ev=>{
 if(ev.key==='Escape'&&!layer.hidden){ev.preventDefault();cancelDialog();return}
 if(ev.key==='Enter'&&ev.target.dataset.jump){ev.preventDefault();pageTo(ev.target.dataset.jump,+ev.target.value)}
 if(ev.key==='Tab'&&!layer.hidden){
  const stops=Array.from(layer.querySelectorAll('button:not(:disabled),input:not(:disabled),select:not(:disabled)')).filter(el=>el.offsetWidth);
  const start=stops[0],last=stops.at(-1);
  if(!stops.length||document.activeElement===(ev.shiftKey?start:last)){
   ev.preventDefault();(ev.shiftKey?last:start)?.focus();
  }
 }
});
window.addEventListener('beforeunload',ev=>{
 if(isDraft()&&save!=='clean'){ev.preventDefault();ev.returnValue=''}
});
window.addEventListener('popstate',ev=>{
 if(busy){route(true);return}
 if(ev.state?.review==='targets'&&ev.state.scene===scene){
  if(!layer.hidden)dismiss(false);
  guard(()=>recover(ev.state.where));
  if(!layer.hidden)route(true);
 }else route();
});
function pure(on){
 document.body.classList.toggle('pure',on);
 $('#leavePure').hidden=!on||params.has('pure');fit();
}
window.addEventListener('resize',()=>{
 const prev=tall(),was=compact();
 fit();
 if((prev!==tall()||was!==compact())&&view==='models')render();
 if(!compact()&&layer.matches('.mobileNav:not([hidden])'))cancelDialog();
});
function preset(key){
 clearTimers();busy=false;dismiss(false);$('#toast').hidden=true;
 const group=Object.values(groups).findIndex(x=>Object.hasOwn(x,key));
 if(group<0)return preset('list');
 scene=key;$('#scene').value=key;
 size=10;list=blankList();db=seed();serial=100;g=null;
 save='clean';mode=problem='';step=0;pages={};pane='status';attempted=0;
 origin=initial=backTo=lastEdit=null;filter=blankTask();collapsed=false;retryIds=[];
 makeModels('div');view='list';
 const base=db[0];
 if(group===0||group===6||['publishedList','models'].includes(key)){
  if(key==='models')makeModels('div');
  if(key==='one')db=[base];
  if(['longList','deleteLast'].includes(key)){
   ['分数除法 · 算理解释','分数除法 · 乘除互逆','分数除法 · 除数与商','分数除法 · 整理与复习'].forEach((name,i)=>db.push(goal('m'+i,name,['t3','t10'],2)));
   list.page=2;
  }
  if(key==='publishedList'){base.published=true;base.app=1;base.step=3;list.selected=base.id}
  if(key==='empty')db=[];
  if(key==='filtered'){list.domain='小学数学';list.course='div'}
  if(key==='noCourseDraft')list.q='自主练习';
  if(key==='none')list.q='几何证明';
  if(['loading','readError','openError'].includes(key))mode=key;
  if(key==='lost')problem='目标已不可访问，已返回学习目标列表。';
  if(key==='openError'){problem='读取目标详情失败，筛选和当前位置已保留。';list.selected=base.id}
 }else{
  let r=['published','publishedTasks','headMissing','headError','legacy'].includes(key)?db[1]:base;
  let at=[0,1,2,2,3,3][group];
  if(['create','missing','pinned','pinnedTasks'].includes(key)){
   const pin=key.startsWith('pinned');
   r=goal('n100','',[],1,false,pin?'div':'',pin?(incoming||11):0);r.rev=0;
   if(key==='pinnedTasks'){r.title='分数除法 · 计算方法';r.rev=1;db.unshift(clone(r))}
  }
  if(['noCourse','unbound'].includes(key)){
   r=goal('u1','新学期 · 预习计划',[],1,false,'');r.domain=key==='noCourse'?'小学科学':'小学数学';db.push(r);
  }
  if(key==='noVersion'){r.course='ratio';r.title='比的认识 · 基础学习';r.model=0}
  if(['noVersion','noRule','noTasks','taskLoading','taskError','noSelection','partial','selectFail'].includes(key))r.ids=[];
  if(['longPreview','allTasks'].includes(key))r.ids=taskPool(r).map(t=>t.id);
  if(key==='longPreview')r.title='第一单元 分数除法 · 数量关系、算理解释与生活应用的阶段目标（六年级上学期）';
  if(key==='onePreview')r.ids=['t1'];
  if(key==='replace'||key==='same')r.app=1;
  if(key==='legacy')r.legacy=true;
  if(key==='publishedTasks'||key==='legacy')at=2;
  r.step=at;
  begin(r,at,key.startsWith('pinned')?{model:r.model,course:'div'}:null);step=at;
  mode=key;
  if(key==='missing')problem='required';
  if(key==='cross'){filter.ch=1;filter.cursor='t10'}
  if(key==='onlySelected')filter.only=true;
  if(key==='noMatch')filter.q='百分数';
  if(key==='partial'){g.ids=['t1','t3'];problem='task';retryIds=['t10'];mode='';store()}
  if(['saving','saveFail','saveConflict','leave'].includes(key)){
   g.title+=' · 修订';save=key==='saving'?'saving':key==='saveConflict'?'conflict':'failed';
   if(key==='saveConflict')byId(g.id).rev++;
   if(key==='leave')mode='saveFail';
  }
  if(group===4)check=key==='criteria'||key.startsWith('published')?'ready':key;
  if(key==='criteria')pane='requirements';
  if(key.startsWith('head'))g.app=0;
  if(['later','sending','processing','queryError','incomplete','absent'].includes(key)){
   g.request={state:key==='later'?'unknown':key,id:'GT-100',rev:g.rev,checkRef:'C-100',expected:g.app};
   attempted=1;store();
  }
 }
 if(group===6)mode=key;
 render();route();
 if(group===3)preview();
 if(key==='switchCourse')replaceField('course','mul');
 if(key==='switchVersion')replaceField('model',11);
 if(key==='unbound')chooseCourse();
 if(key==='leave')guard(()=>toList());
 if(['publish','replace','unknown','checkChanged','same'].includes(key))confirmPublish();
 if(key==='sending'){busy=true;receipt();jobTimer=setTimeout(()=>{busy=false;g.request.state='unknown';store();render();receipt()},1800)}
 if(key==='saving')autoTimer=setTimeout(saveNow,1600);
 if(faults.includes(key)&&key!=='unknown')receipt();
 if(group===6)removePrompt(({deleteLast:'m3',used:'g2',unused:'g6',newUse:'g6'})[key]||'g3');
}
$('#scene').innerHTML=Object.entries(groups).map(([title,items])=>`<optgroup label="${title}">${Object.entries(items).map(([k,v])=>opt(k,v,'')).join('')}</optgroup>`).join('');
$('#scene').onchange=e=>{const key=e.target.value;e.target.value=scene;guard(()=>preset(key))};
$('#restart').onclick=()=>guard(()=>preset(scene));
$('#guide').onclick=guide;
$('#pure').onclick=()=>pure(true);$('#leavePure').onclick=()=>pure(false);
$('#device').onchange=()=>{fit();if(view==='models')render()};
if(params.has('device'))$('#device').value=params.get('device');
pure(params.has('pure'));
let cached;
try{if(performance.getEntriesByType('navigation')[0]?.type==='reload')cached=JSON.parse(sessionStorage.getItem(keyFor))}catch{}
if(cached){
 ({db,scene,size,serial,lastEdit,attempted}=cached);$('#scene').value=scene;
 makeModels('div');recover(cached.now);
}else preset(params.get('scene')||'list');


AdminDesk.protect(guard);
