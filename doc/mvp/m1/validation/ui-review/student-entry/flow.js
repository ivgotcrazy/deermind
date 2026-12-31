// 复用已通过的首页、档案与成就交互。仅在本样板接管入口、空间菜单和账号边界。
const homeUI={paint,respond,dismiss,header};
const groupKeys=Object.keys(entryCases);
const goFocus=what=>{
 const el=what?.nodeType?what:document.querySelector(what);
 if(el){el.focus({preventScroll:true});el.scrollIntoView({block:'nearest'})}
};
const activeSpace=()=>ui.page==='home';
const inside=()=>ui.modal?$('layer'):$('app');
const focusAct=key=>inside().querySelector(`[data-do="${key}"]`);
function stopWaiting(){
 clearTimeout(delay);clearInterval(tick);
 if(ui)ui.wait=false;
}
function run(label,fn,ms=380){
 if(ui.wait)return;
 ui.wait=true;
 if($('course'))$('course').disabled=true;
 const b=document.activeElement;
 if(b?.matches('#screen button,#bench #network')){b.setAttribute('aria-disabled','true');b.textContent=label}
 $('entryStatus').textContent=label;
 board.setAttribute('aria-busy','true');
 delay=setTimeout(()=>{
  ui.wait=false;if($('course'))$('course').disabled=false;$('entryStatus').textContent='';board.removeAttribute('aria-busy');
  fn();
 },ms);
}
function openDialog(name,title,html,style=''){
 const replace=!!ui.modal,oldScroll=$('layer').firstChild?.scrollTop||0;
 ui.modal=name;
 show(title,html,'entry-dialog '+style);
 const panel=$('layer').firstChild;
 if(replace&&name==='spaces')panel.scrollTop=oldScroll;
 if(!replace&&!history.state?.dialog)history.pushState({dialog:true},'');
}
function closeDialog(fromBack=false){
 const was=ui.modal;
 ui.modal='';
 if(was&&ui.page==='goals'&&ui.issue==='loading'&&!ui.wait)screen('goals');
 if(was==='spaces'&&ui.issue==='spaceWait'){clearTimeout(delay);ui.issue='';}
 homeUI.dismiss();
 if(was&&history.state?.dialog&&!fromBack)history.back();
}
dismiss=()=>ui?.modal?closeDialog():homeUI.dismiss();
window.addEventListener('popstate',()=>{
 if(!ui.modal)return;
 if(ui.wait)history.pushState({dialog:true},'');
 else closeDialog(true);
});
header=i=>{
 const x=node(homeUI.header(i));
 const g=ui.goals[ui.current],entry=x.querySelector('.course');
 const [groupName,detail]=g.name.split(' · ');
 entry.querySelector('span').innerHTML=`<span><span>${esc(groupName)} · </span>${esc(detail)}</span><b>采用版本 v${g.edition}</b>`;
 entry.setAttribute('aria-label','我的学习空间，当前为'+labelFor(g));
 return x.innerHTML;
};
paint=(...args)=>{
 if(!activeSpace())return;
 $('network').removeAttribute('aria-disabled');
 homeUI.paint(...args);
 if(ui.local&&!offlineNow)$('app').querySelector('main').insertAdjacentHTML('beforebegin','<div class="outage" role="status">暂时只能在本页保存草稿，刷新后可能丢失。</div>');
 if(offlineNow){
  const bar=$('app').querySelector('.outage');
  bar.innerHTML=(ui.reconnectFailed?'暂时还没连上。':'连接中断。')+'你可以继续写，内容不会自动发送。'+linkTo('online','重新连接');
  $('app').querySelectorAll('[data-do="ask"],[data-do="submitTest"],[data-do="submitDaily"],[data-do="chat"]').forEach(b=>b.disabled=true);
 }
};
function screen(page,issue='',focus=''){
 if(dialog)dismiss();
 if(ui.issue==='throttle'&&issue!=='throttle')clearInterval(tick);
 if(ui.issue==='checking'||ui.issue==='loading')clearTimeout(delay);
 ui.page=page;ui.issue=issue;
 if(!['out','login'].includes(page))ui.returnPage=page;
 $('network').removeAttribute('aria-disabled');$('network').hidden=page!=='home';$('fill').hidden=page!=='login'||!['','wrong','throttle','busy'].includes(issue);
 $('entryStatus').textContent='';
 if(page==='assent')ui.assentState=issue;
 if(activeSpace()){paint(true);return}
 const view={login:signIn,assent:consent,goals:pickGoals,spaces:roomList,out:logoutStatus}[page];
 const login=page==='login';
 $('app').innerHTML=subhead()+`<main tabindex="-1" class="gate ${login?'login-sky':''}">${login?`<div class="pasture" aria-hidden="true">${garden}</div>`:''}<div class="gate-center">${page==='spaces'?`<section class="panel choose-panel">${roomList()}</section>`:view()}</div></main>`;
 const main=$('app').querySelector('main');
 goFocus(focus?$(focus):main);
 if(issue==='checking'||issue==='loading'){
  delay=setTimeout(()=>{if(!ui.modal)screen(page)},1250);
 }
 if(issue==='throttle'){
  let time=8;
  tick=setInterval(()=>{
   if(--time>0){$('retryTime').textContent=time;return}
   clearInterval(tick);ui.issue='';$('loginSubmit').disabled=false;
   $('loginForm').querySelector('.hint').remove();$('entryStatus').textContent='现在可以重新登录。';
  },1000);
 }
}
function loadCase(key){
 stopWaiting();clearTimeout(turn);
 board.removeAttribute('aria-busy');homeUI.dismiss();notice('');
 if(history.state?.dialog)history.replaceState(null,'');
 scene=key;day=18;offlineNow=false;
 ui={page:'login',issue:'',modal:'',name:demo.name,prefilled:true,goals:demoGoals(key),
  current:null,has:[],course:0,goalLimit:entryBatch,spaceLimit:entryBatch,seq:0,events:[],pending:null,needGuardian:key==='both'};
 spaces.length=0;storeys=[];
 $('scene').value=key;$('tips').textContent=catalog[key][1]+'　仅供本地评审。请用示例账号，不填真实资料。切换场景会重置数据。';
 $('preview').href='?pure&scene='+key;
 const group=groupKeys.findIndex(g=>Object.hasOwn(entryCases[g],key));
 const receipt=receiptCases[key];
 if(receipt&&key!=='openReceipt')setPending(...receipt);
 if(group===0){
  ui.prefilled=key==='start'||key==='checking';
  if(key==='expired')ui.name='';
  screen('login',key==='start'?'':key,key==='wrong'?'loginPass':'');
 }else if(group===1)screen('assent',key==='both'||key==='assent'?'':key);
 else if(group===2)screen('goals',key);
 else{
  const first=key==='few'?1:0;
  ui.has=[first,1-first,2,3,4,5];
  if(['longSpaces','spaceMore','longAccount'].includes(key))ui.has.push(...ui.goals.slice(12,31).map(g=>g.id));
  for(const id of ui.has){
   const g=ui.goals[id];spaces[id]=g.name;
   storeys[id]=spaceExample(g,id===0?'all':'fresh');
  }
  storeys[0].drafts.lesson1='';
  if(key==='onlySpaces')ui.has=[0,1];
  if(['firstSpace','onlySpaces','hidden','longSpaces'].includes(key)){screen('spaces',key);fit();return}
  ui.local=key==='local';
  if(key==='offline'){offlineNow=true;storeys[0].drafts.home='分数除法为什么要乘倒数？'}
  if(key==='exam')storeys[0].exam={id:0,scope:'分数平均分',items:[0]};
  enter(first);
  if(key==='account'||key==='longAccount')accountDialog();
  if(['switcher','spaceWait','spaceError','spaceMore','openReceipt'].includes(key)){
   if(receipt)setPending(...receipt,1);
   showSpaces(key);
   if(key==='spaceWait')delay=setTimeout(()=>{if(ui.modal==='spaces')showSpaces()},1300);
  }
  if(key==='signUnknown')screen('out');
  if(key==='swapped')signOff('swapped');
 }
 fit();
}
function fillDemo(){
 if(!$('loginForm')||ui.wait)return;
 $('loginId').value=demo.name;$('loginPass').value=demo.pass;
 for(const id of ['loginId','loginPass'])$(id).dispatchEvent(new Event('input',{bubbles:true}));
 goFocus($('loginSubmit'));
}
function invalid(el,msg){
 const target=el.id==='loginId'?'userErr':'passErr';
 $(target).textContent=msg;
 el.setAttribute('aria-invalid','true');el.setAttribute('aria-describedby',target);
 goFocus(el);
}
board.addEventListener('input',e=>{
 const el=e.target;
 if(el.id==='loginId'||el.id==='loginPass'){
  $(el.id==='loginId'?'userErr':'passErr').textContent='';
  el.removeAttribute('aria-invalid');el.removeAttribute('aria-describedby');
  if(ui.issue!=='throttle')$('loginForm')?.querySelector('.hint')?.remove();
 }
 if(offlineNow&&el.dataset.key&&el.nextElementSibling)el.nextElementSibling.disabled=true;
});
board.addEventListener('submit',e=>{
 e.preventDefault();if(ui.wait||ui.issue==='throttle')return;
 const user=$('loginId'),pass=$('loginPass');
 if(!user.value.trim())return invalid(user,'请填写学生账号。');
 if(!pass.value)return invalid(pass,'请填写密码。');
 const ok=user.value.trim()===demo.name&&pass.value===demo.pass;
 ui.name=user.value.trim();ui.prefilled=false;
 if(pass.type==='text')handleEntry('visibility');
 pass.value='';
 user.readOnly=pass.readOnly=true;
 $('loginSubmit').textContent='正在登录…';
 run('正在登录…',()=>ok?resumeDemo():screen('login','wrong','loginPass'));
});
function spaceExample(goal,kind='fresh'){
 return example(kind,goal.n===9?true:goal.n===12?2:false);
}
function enter(id){
 const g=ui.goals[id];
 if(!ui.has.includes(id))ui.has.unshift(id);
 if(!storeys[id]){spaces[id]=g.name;storeys[id]=spaceExample(g)}
 ui.has=[id,...ui.has.filter(i=>i!==id)];
 ui.current=id;spaceId=id;s=storeys[id];s.view=0;s.positions[0]=0;
 ui.pending=null;resetEntryLists();screen('home');
 goFocus($('app').querySelector('main'));
}
function resetEntryLists(){
 ui.course=ui.spaceScroll=ui.goalScroll=0;
 ui.goalLimit=ui.spaceLimit=entryBatch;
 ui.fromList=false;
}
const entryScroller=()=>ui.modal?$('layer').firstChild:$('app').querySelector('main');
function showSpaces(issue=''){
 ui.issue=issue;
 if(!activeSpace())return screen('spaces',issue);
 if(!dialog)opener=document.activeElement;
 openDialog('spaces','我的学习空间',roomList(),'space-card');
}
function showGoals(issue=''){
 ui.issue=issue;
 if(!ui.modal)return screen('goals',issue);
 openDialog('goals','选择学习目标',linkTo('spaceList',icon('chevron-left')+'我的学习空间')+pickGoals(),'space-card');
}
function accountDialog(){
 openDialog('account','我的账号',topSpace(),'account-card');
}
function setPending(kind,outcome,id=null){
 const g=ui.goals[id];
 ui.pending={kind,id:id??(kind==='create'?0:null),edition:g?.edition??ui.goals[0].edition,request:++ui.seq,outcome,state:'unknown'};
 ui.events.push({action:'submit',...ui.pending});
}
function resolveRequest(retry=false){
 const r=ui.pending;
 if(!r)return;
 ui.events.push({action:retry?'retry':'query',...r});
 run(retry?'正在重试…':'正在核对…',()=>{
  if(r.outcome==='done'||r.outcome==='processing'||retry)return complete(r);
  r.state=r.outcome;r.outcome='done';
  if(r.id==null)screen('assent');
  else if(activeSpace())showSpaces();else screen('goals');
  goFocus(focusAct('receipt'));
 },r.outcome==='processing'?1600:380);
}
function complete(r){
 ui.pending=null;
 if(r.kind==='decline')screen('assent','declined');
 else if(r.kind==='accept')ui.needGuardian?screen('assent','guardian'):screen('goals');
 else enter(r.id);
}
function send(kind,id){
 setPending(kind,'done',id);
 const r=ui.pending;
 run(kind==='open'?'正在进入…':kind==='create'?'正在创建…':'正在保存…',()=>{
  if(scene==='changed'&&kind==='create'&&!ui.seen){
   ui.seen=true;ui.pending=null;ui.goals[id].edition++;
   showGoals('versionUpdated');goFocus(focusAct('create:'+id));return;
  }
  if(scene==='exists'&&kind==='create'&&!ui.seen){
   ui.seen=true;ui.has.push(id);storeys[id]=spaceExample(ui.goals[id],'all');spaces[id]=ui.goals[id].name;
   complete(r);notice('这个目标已有学习空间，已为你打开。');return;
  }
  complete(r);
 });
}
// 同一场景内再次登录，模拟按账号重新读取已保存的结果。未提交的输入不回填。
function resumeDemo(){
 const saved=ui.demoAccount;
 if(!saved)return screen('assent');
 ui.has=saved.ids;ui.pending=saved.pending;ui.needGuardian=saved.guardian;
 for(const id of ui.has){
  const g=ui.goals[id];spaces[id]=g.name;
  const record=saved.spaces[id];
  storeys[id]=record?.target===g.target?record.data:spaceExample(g);
 }
 if(saved.page==='home'&&!ui.pending)return enter(ui.has[0]);
 screen(saved.page==='home'?'spaces':saved.page,saved.issue);
}
function signOff(issue=''){
 if(dialog)dismiss();
 stopWaiting();
 if(ui.returnPage&&issue!=='swapped'){
  const page=ui.returnPage;
  const saved={};
  for(const id of ui.has){
   const local=storeys[id];
   if(!local)continue;
   // 留下已交作答与学习结果，退出时丢弃未发送内容和浏览位置。
   const drafts={home:''};
   for(const [lesson,done] of Object.entries(local.exercise)){
    if(done)drafts['lesson'+lesson]=local.drafts['lesson'+lesson];
   }
   const data={...local,drafts,error:'',view:0,positions:{},reading:null,originAbility:null,book:false,original:false};
   saved[id]={target:ui.goals[id].target,data};
  }
  ui.demoAccount={page,ids:[...ui.has],guardian:ui.needGuardian,pending:ui.pending,
   issue:page==='assent'?ui.assentState:'',spaces:saved};
 }
 ui.pending=null;ui.current=null;ui.name='';ui.prefilled=false;ui.has=[];ui.local=false;
 ui.needGuardian=false;resetEntryLists();
 s=null;storeys=[];spaces.length=0;offlineNow=false;
 notice('');screen('login',issue);
}
function reconnect(){
 ui.reconnectFailed=false;
 if(offlineNow&&scene==='offline'&&!ui.triedConnect){
  ui.triedConnect=true;ui.reconnectFailed=true;
 }else offlineNow=false;
 paint();
 if(!offlineNow)notice('已重新连接');
}
function setNetwork(){
 if(!activeSpace()||ui.wait)return;
 if(dialog)dismiss();
 if(offlineNow)return run('正在连接…',reconnect);
 offlineNow=true;paint();
}


function handleEntry(code){
 const [cmd,arg]=code.split(':'),id=+arg;
 if(ui.wait)return;
 switch(cmd){
 case 'visibility':{
  const input=$('loginPass'),revealNow=input.type==='password',button=focusAct('visibility');
  input.type=revealNow?'text':'password';button.setAttribute('aria-pressed',String(revealNow));
  button.setAttribute('aria-label',revealNow?'隐藏密码':'显示密码');button.innerHTML=glyph(revealNow?'shut':'open');break;
 }
 case 'admin':ui.adminRole=ui.issue==='role';screen('login','admin');break;
 case 'fromAdmin':screen('login',ui.adminRole?'role':'');break;
 case 'backLogin':screen('login');break;
 case 'checkSession':run('正在检查…',()=>screen(ui.issue==='found'?'assent':'login'));break;
 case 'readAgain':screen('assent');break;
 case 'readConditions':
  run('正在检查…',()=>{
   if(['verifyGuardian','guardianNo'].includes(ui.issue)){ui.checked=true;return screen('assent',ui.issue)}
   if(ui.issue!=='guardian')return screen('assent');
   if(!ui.checked){ui.checked=true;return screen('assent','guardian')}
   screen('goals');
  });break;
 case 'decline':send('decline');break;
 case 'accept':
  openDialog('approve','确认参与测试吗？',`<p>确认后，系统会记下你的选择。这里不能撤回已同意的决定。</p><div class="actions">${primary('dismiss','返回阅读')}${linkTo('approve','确认参与')}</div>`);
  goFocus($('layer').querySelector('.actions button'));break;
 case 'approve':send('accept');break;
 case 'receipt':if(ui.pending)resolveRequest();else homeUI.respond(code);break;
 case 'repeat':resolveRequest(true);break;
 case 'reloadGoals':run('正在读取…',()=>showGoals());break;
 case 'create':case 'go':send(cmd==='create'?'create':'open',id);break;
 case 'seeGoals':
  ui.spaceScroll=entryScroller().scrollTop;ui.fromList=true;showGoals();
  entryScroller().scrollTop=ui.goalScroll||0;break;
 case 'spaceList':
  ui.goalScroll=entryScroller().scrollTop;ui.fromList=false;showSpaces();
  entryScroller().scrollTop=ui.spaceScroll||0;focusAct('seeGoals').focus({preventScroll:true});break;
 case 'entryTop':
  entryScroller().scrollTop=0;
  ($('course')||inside().querySelector('.goal-item button')).focus({preventScroll:true});break;
 case 'reloadSpaces':run('正在读取…',()=>showSpaces());break;
 case 'moreRooms':case 'moreGoals':{
  const rooms=cmd==='moreRooms',key=rooms?'spaceLimit':'goalLimit';
  const nextId=rooms?ui.has[ui[key]]:available()[ui[key]]?.id;
  if(nextId==null)return;
  const pos=entryScroller().scrollTop,refresh=rooms?showSpaces:showGoals;
  run('加载中…',()=>{
   const fail=scene===(rooms?'spaceMore':'moreRetry')&&!ui.moreTried;
   if(fail)ui.moreTried=true;
   else ui[key]+=entryBatch;
   refresh(fail?'moreError':'');
   entryScroller().scrollTop=pos;
   goFocus(focusAct(fail?cmd:(rooms?'go:':'create:')+nextId));
  });
  focusAct(cmd).closest('.dm-pager').outerHTML=entryFooter(ui[key],rooms?ui.has.length:available().length,rooms,'busy');
  break;
 }
 case 'popover':
  if(arg==='space')showSpaces();else accountDialog();
  break;
 case 'leave':
  openDialog('confirmOut','要退出登录吗？',`<p>${ui.pending?'这次操作还没核对完。退出不会撤销已经提交的请求，下次登录后请重新核对。':activeSpace()?'本页未发送的内容将不会保留。已经保存的学习记录还在。':'退出后需要重新登录。'}</p>
   <div class="actions">${primary('dismiss','暂不退出')}${linkTo('exitNow','退出登录')}</div>`);
  goFocus($('layer').querySelector('.actions button'));break;
 case 'verifyExit':run('正在核对…',()=>{offlineNow=false;screen('out','stillHere')});break;
 case 'exitNow':
  if(ui.modal)dismiss();
  screen('out','leaving');
  run('正在退出…',()=>offlineNow?screen('out'):signOff());break;
 case 'online':run('正在连接…',reconnect);break;
 case 'dismiss':dismiss();break;
 default:homeUI.respond(code);
 }
}
respond=code=>{
 if(offlineNow&&activeSpace()&&!['online','dismiss','stop','stopNow','leave','exitNow'].includes(code)){
  if(code==='popover:user')accountDialog();
  else notice('请先重新连接，当前内容会保留。');
  return;
 }
 handleEntry(code);
};
board.addEventListener('change',e=>{
 if(e.target.id!=='course')return;
 ui.course=+e.target.value;ui.goalLimit=entryBatch;ui.goalScroll=0;showGoals();
 goFocus($('course'));
});
board.addEventListener('click',e=>{
 const el=e.target.closest('[data-do]');
 if(ui.wait){e.preventDefault();e.stopImmediatePropagation();return}
 if(el&&['popover:user','popover:space','accept','leave'].includes(el.dataset.do)&&!dialog)el.focus({preventScroll:true});
},true);
document.addEventListener('keydown',e=>{
 if(e.isComposing||e.keyCode===229){
  if(e.key==='Enter'&&e.target.closest('#loginForm'))e.preventDefault();
  return;
 }
 if(ui.wait&&['Enter','Escape',' '].includes(e.key)){e.preventDefault();e.stopImmediatePropagation();return}
 if(ui.modal&&e.key==='Tab'){
  const choices=[...$('layer').querySelectorAll('button:not(:disabled),select:not(:disabled)')];
  const first=choices[0],last=choices.at(-1);
  if(e.shiftKey&&e.target===first||!e.shiftKey&&e.target===last){
   e.preventDefault();(e.shiftKey?last:first).focus();
  }
  e.stopImmediatePropagation();
 }
},true);
$('scene').innerHTML=Object.entries(entryCases).map(([g,items])=>`<optgroup label="${g}">${Object.entries(items).map(([id,v])=>`<option value="${id}">${v[0]}</option>`).join('')}</optgroup>`).join('');
$('scene').onchange=()=>loadCase($('scene').value);
$('reset').onclick=()=>loadCase(scene);
$('fill').onclick=fillDemo;
$('network').onclick=setNetwork;
loadCase(Object.hasOwn(catalog,params.get('scene'))?params.get('scene'):'start');

