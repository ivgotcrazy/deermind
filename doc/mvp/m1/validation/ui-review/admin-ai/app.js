// 第九批离线样板。场景重置清空暂存，资源和分配分别模拟保存。
let st,size=10,delay;
function snapshot(){
 for(const el of appRoot.querySelectorAll('.tgScroll,.sceneRail'))st.pos[el.id||'rail']=el.scrollTop;
}
function focusAction(key){
 const b=board.querySelector('[data-act="'+CSS.escape(key)+'"]');
 if(b){b.focus({preventScroll:true});b.scrollIntoView({block:'nearest'})}
}
function paint(focusKey=''){
 appRoot.innerHTML=`<aside>${side()}</aside><div class="space">${header()}<section class="workArea aiArea">${workspace()}</section></div>`;
 for(const el of appRoot.querySelectorAll('.tgScroll,.sceneRail'))el.scrollTop=st.pos[el.id||'rail']||0;
 if(focusKey)focusAction(focusKey);
}
function jumpStep(key){
 st.tab='assign';st.scene=stepFor(key)?.scene|| (scenes[key]?key:'all');st.highlight=key;
 const id='steps-'+st.scene;
 st.pages[id]=1;st.pos[id]=0;
 paint('choose:'+key);
}
function drawer(panel,focus=''){
 st.panel=panel;
 const title={choose:'设置模型',check:'检查更改',history:'变更记录'}[panel];
 const body=panel==='choose'?editBody():panel==='check'?reviewBody():historyBody();
 const foot=panel==='choose'?optionFooter():`<div class="modalFoot">${panel==='check'?reviewButtons():button('close','关闭','aux')}</div>`;
 const prior=focus?$('#layer .modalBody')?.scrollTop:0;
 if(layer.hidden)opener=document.activeElement;
 layer.hidden=false;appRoot.inert=true;$('#review').inert=true;layer.className='drawer aiDrawer';
 layer.innerHTML=`<section role="dialog" tabindex="-1" aria-modal="true" aria-label="${title}">
 <div class="modalTitle"><h2>${title}</h2>${button('close',icon('x'),'closeX','aria-label="关闭" '+disable(fault('pending')))}</div>
 <div class="modalBody">${body}</div>${foot}</section>`;
 $('#layer .modalBody').scrollTop=prior||0;
 if(focus)focusAction(focus);
 else (fault('pending')?$('#layer section'):$('#layer .closeX')).focus({preventScroll:true});
}
function confirmLoss(kind,destination=''){
 const choice=kind==='choice',reload=kind==='reload',leave=kind==='leave';
 const title=choice?'放弃本次选择？':reload?'放弃暂存并重新加载？':leave?'放弃暂存并离开？':'放弃暂存的分配？';
 const body=choice?'本次选择尚未暂存。之前暂存的分配仍会保留。':
  `将放弃 ${diff().length} 项分配更改。已保存的模型和供应商不会撤销。${reload?'将读取最新生效配置。':''}`;
 st.guard={kind,destination};modal(title,'<p>'+body+'</p>');
 $('#layer .modalFoot').innerHTML=button('close',choice?'继续选择':reload?'返回查看':'继续编辑','aux','id="safe"')+
 button('approve',leave?'放弃并离开':reload?'放弃并重新加载':'确认放弃','danger');
 $('#safe').focus();
}
function close(){
 if(resources.opened())return resources.close();
 if(fault('pending'))return;
 if(st.guard){
  st.guard=null;
  if(st.panel)return drawer(st.panel,st.panel==='choose'?'option:'+st.choice:'');
 }else if(st.panel==='choose'&&st.choice!==(st.draft[st.key]||''))return confirmLoss('choice');
 st.panel='';dismiss();if(!appRoot.contains(document.activeElement))focusAction('tab:'+st.tab);
}
function go(destination){
 dismiss(false);st.outside=destination==='AI 模型管理'?'':destination;
 paint(st.outside?'return':'tab:'+st.tab);
}
function leave(dest){
 if(!layer.hidden)dismiss(false);
 if(lockedAssignment())return drawer('check');
 if(hasDraft()&&dest!=='AI 模型管理')return confirmLoss('leave',dest);
 go(dest);
}
function approve(){
 const {kind,destination}=st.guard;
 st.guard=null;st.panel='';dismiss();
 if(kind==='choice')return;
 if(kind==='leave'&&typeof destination==='string')st.outside=destination;
 if(kind==='reload'){st.live={...initial,domain:'flash'};recordChange('其他管理员更新分配','已重新加载最新配置。',initial)}
 st.draft={...st.live};st.note='';st.restoreAt=0;st.fault='';
 if(typeof destination==='function'){paint();return destination()}
 if(destination){go(destination);if(window===window.top)history.pushState(position(),'');return}
 paint('tab:'+st.tab);toast(kind==='reload'?'已重新加载最新配置':'已放弃暂存的分配');
}
function apply(){
 const keys=diff(),n=impact().length;
 const changes=keys.map(k=>scope(k)+'（'+modelName(st.live[k])+' → '+modelName(st.draft[k])+'）').join('、');
 recordChange(st.restoreAt?'恢复模型分配':'调整模型分配',`${keys.length} 项配置，切换 ${n} 个步骤的模型。${changes} ${st.note}`,{...st.live});
 st.live={...st.draft};st.locked=[...new Set([...st.locked,...Object.values(st.live)])];
 st.fault='success';st.restoreAt=0;st.note='';st.panel='';st.tab='assign';dismiss(false);paint('ack');
}
function submit(){
 if((fault('pending')&&delay)||reason(st.draft)||!hasDraft())return;
 st.fault='pending';drawer('check');delay=setTimeout(()=>{delay=0;apply()},1400);
}
function page(id,p){
 const grid=$('#'+id),max=Math.ceil(+grid.dataset.count/size);
 if(!Number.isInteger(p)||p<1||p>max){
  const input=$('[data-jump="'+id+'"]');input.value=st.pages[id];input.focus();toast('请输入 1 到 '+max+' 之间的页码');return;
 }
 st.pages[id]=p;st.pos[id]=0;paint();$('#size-'+id)?.focus({preventScroll:true});
}
function choose(key,value=st.draft[key]||''){
 st.key=key;st.choice=value;drawer('choose');
}
function handle(key){
 snapshot();
 if(key.startsWith('r:'))return resources.act(key);
 const [op,a,b]=key.split(':');
 switch(op){
  case 'close':return close();
  case 'menu':if(compact())return modal('管理导航','',true);collapsed=!collapsed;fit();return paint('menu');
  case 'nav':return leave(a);
  case 'return':return go('AI 模型管理');
  case 'inbox':return AdminDesk.linkedInbox();
  case 'page':return page(a,+b);
  case 'retryLoad':case 'ack':st.fault='';return paint('tab:assign');
  case 'tab':st.tab=a;return paint(key);
  case 'scene':st.scene=a;st.highlight='';paint();if(!tall())focusAction(key);else $('#scenario').focus();return;
  case 'choose':return choose(a);
  case 'option':st.choice=a;return drawer('choose',key);
  case 'stage':
   if(reason(choosing(st.choice)))return;
   st.draft=choosing(st.choice);st.panel='';st.fault='';st.restoreAt=0;
   if(!hasDraft())st.note='';
   dismiss(false);paint('choose:'+st.key);return toast(hasDraft()?'已暂存，检查后才能生效':'已恢复当前分配');
  case 'send':return submit();
  case 'receipt':return apply();
  case 'check':case 'history':return drawer(op);
  case 'discard':return confirmLoss('discard');
  case 'approve':return approve();
  case 'reload':return confirmLoss('reload');
  case 'restore':{
   const item=st.history[+a];
   if(!item?.previous||hasDraft()||reason(item.previous))return;
   st.draft={...item.previous};st.restoreAt=item.rev;st.fault='';st.tab='assign';paint();opener=$('[data-act="check"]');return drawer('check');
  }
 }
}
function preset(key){
 clearTimeout(delay);delay=0;clearTimeout(toastTimer);$('#toast').hidden=true;dismiss(false);
 const index=Object.values(groups).findIndex(group=>Object.hasOwn(group,key));
 if(index<0)return preset('assign');
 $('#scene').value=key;collapsed=false;fit();size=10;
 st={tab:'assign',scene:'domain',live:{...initial},draft:{...initial},revision:12,history:baseHistory(),note:'',panel:'',fault:key,pages:{},pos:{},highlight:''};
 resources.reset();
 let after;
 if(index>=5)after=resources.preset(key);
 else{
  if(fault('inherited'))st.scene='anchors';
  if(fault('mixed'))st.scene='student';
  if(fault('longName'))st.models.pro.name='领域模型提炼 · DeepSeek Pro High（第一单元教材与长文本专项验证）';
  if(fault('allSteps')){st.scene='all';st.pages['steps-all']=2}
  if(index===2||index===4||fault('historyDraft','staged')){
   st.draft['domain.knowledge']='flash';st.draft['anchors.generate']='pro';
  }
  if(fault('imageChoice','noAlternative'))st.scene='pages';
  if(fault('noAlternative')){
   st.draft.global='vision';delete st.draft.pages;st.live={...st.draft};st.models.responses.enabled=false;
  }
  if(fault('sourceOnly'))st.draft={...st.live,'domain.knowledge':'pro'};
  if(fault('applyBlock'))st.draft['domain.knowledge']='retired';
  if(fault('restore')){st.draft={...st.history[0].previous};st.restoreAt=12}
  if(fault('historyEmpty'))st.history=[];
  if(fault('historyChanged'))st.history[0].previous['domain.discontinued']='flash';
  if(fault('historySame'))st.history[0].previous={...initial};
  if(fault('historyDisabled'))st.history[0].previous.domain='retired';
  if(fault('savedResource')){st.models.spare.name='Flash · 随堂练习';recordChange('已保存模型','Flash · 随堂练习')}
 }
 paint();
 if(after)after();
 if(index===1){
  const point={globalChoice:'global',sceneChoice:'domain',imageChoice:'pages.outline',noAlternative:'global',inheritChoice:'domain.dependency'};
  choose(point[key]||'domain.knowledge',fault('inheritChoice')?'':fault('sameChoice')?'pro':fault('cancelChoice')?'flash':undefined);
  if(fault('cancelChoice'))close();
 }
 if(index===2){
  if(fault('success'))apply();else if(fault('pending'))submit();else drawer('check');
 }
 if(index===3)drawer('history');
 if(index===4)fault('leave','leaveBack')?confirmLoss('leave','学习空间'):confirmLoss('discard');
 if(fault('assignmentLoad'))delay=setTimeout(()=>{delay=0;st.fault='';paint()},2400);
}
board.addEventListener('click',ev=>{
 const b=ev.target.closest('[data-act]');
 if(!b||b.disabled)return;
 const key=b.dataset.act,nav=/^(tab:|scene:|nav:|return$|r:(linked|go|supplier|link))/.test(key);
 if(nav)remember();
 if(layer.hidden)opener=b;
 handle(key);
 if(nav&&!st.guard&&window===window.top)history.pushState(position(),'')
});
board.addEventListener('change',ev=>{
 if(ev.target.id==='scenario'){remember();handle('scene:'+ev.target.value);if(window===window.top)history.pushState(position(),'')}
 if(ev.target.hasAttribute('data-size')){
  size=+ev.target.value;st.pages={};st.pos={};paint();$('#'+ev.target.id)?.focus({preventScroll:true});
 }
});
board.addEventListener('input',ev=>{
 if(ev.target.id==='note'){st.note=ev.target.value;$('#length').textContent=st.note.length+'/100'}
});
document.addEventListener('keydown',ev=>{
 if(ev.key==='Enter'&&ev.target.dataset.jump){ev.preventDefault();page(ev.target.dataset.jump,Number(ev.target.value));return}
 if(layer.hidden)return;
 if(ev.key==='Escape'){ev.preventDefault();close()}
 if(ev.key==='Tab'){
  const els=[...layer.querySelectorAll('button:enabled,input:enabled,select:enabled,summary,textarea:enabled,[tabindex="0"]')].filter(el=>el.getClientRects().length);
  if(!els.length){ev.preventDefault();return}
  if(!els.includes(document.activeElement)||document.activeElement===(ev.shiftKey?els[0]:els.at(-1))){
   ev.preventDefault();(ev.shiftKey?els.at(-1):els[0]).focus();
  }
 }
});
function pure(on){
 document.body.classList.toggle('pure',on);$('#leavePure').hidden=!on||params.has('pure');fit();
}
function unsaved(){return hasDraft()||resources.dirty()||st.panel==='choose'&&st.choice!==(st.draft[st.key]||'')}
window.addEventListener('beforeunload',ev=>{if(unsaved()){ev.preventDefault();ev.returnValue=''}});
window.addEventListener('resize',()=>{
 fit();if(!compact()&&layer.matches('.mobileNav:not([hidden])'))dismiss();
});
$('#scene').innerHTML=Object.entries(groups).map(([label,items])=>`<optgroup label="${label}">${Object.entries(items).map(([k,v])=>opt(k,v,'')).join('')}</optgroup>`).join('');
$('#scene').onchange=e=>{preset(e.target.value);remember()};
$('#restart').onclick=()=>preset($('#scene').value);
$('#guide').onclick=()=>modal('本地评审提示','<h3>模型分配</h3><p>选业务场景，调整默认模型或单步模型。暂存后检查影响，确认生效，再查看变更记录。</p><h3>模型和供应商</h3><p>测试均为离线模拟。请用虚构凭据，勿输入真实密钥。可试用复制、测试、保存、查看使用明细和启停。</p><p>切换演示场景会重置本地样例。</p>');
$('#pure').onclick=()=>pure(true);$('#leavePure').onclick=()=>pure(false);
$('#device').onchange=fit;
if(params.has('device'))$('#device').value=params.get('device');
pure(params.has('pure'));preset(params.get('scene')||'assign');
// 仅保存可恢复的浏览位置。分配、变更说明、编辑值和凭据都不写入历史。
function position(){
 const {tab,scene,pages,pos,filters,highlight,outside}=st;
 return {localAI:true,sample:$('#scene').value,size,tab,scene,pages,pos,filters,highlight,outside};
}
function remember(){
 if(!st||window!==window.top)return;
 snapshot();history.replaceState(position(),'');
}
function restorePosition(data){
 dismiss(false);
 const {tab,scene,pages,pos,filters,highlight,outside}=data;
 Object.assign(st,{tab,scene,pages,pos,filters,highlight,outside,panel:'',guard:null});
 size=data.size;
 for(const [tab,filter] of Object.entries(filters)){
  if(filter.only&&!st[tab==='models'?'providers':'models'][filter.only])filter.only='';
 }
 paint();
}
if(window===window.top){
const reloadState=history.state;
if(!reloadState?.localAI)history.pushState(position(),'');
else if(performance.getEntriesByType('navigation')[0]?.type==='reload'&&reloadState.sample===$('#scene').value){
 st.fault='';st.draft={...st.live};resources.reset();restorePosition(reloadState);
}
window.addEventListener('pagehide',remember);
window.addEventListener('popstate',ev=>{
 const to=ev.state,leaving=!to?.localAI||to.sample!==$('#scene').value||to.outside;
 if(!layer.hidden||leaving&&unsaved()){
  history.pushState(position(),'');
  if(!layer.hidden)close();else leave(to?.outside||'学习空间');
 }else if(leaving&&!to?.outside)go('学习空间');
 else restorePosition(to);
});
}

AdminDesk.protect(next=>{
 if(lockedAssignment())return drawer('check');
 if(hasDraft())return confirmLoss('leave',next);
 next();
});
