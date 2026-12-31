// 课程题库和归属审核在同一工作区切换。
const categories={
 '课程题库':{list:'全部题目',waiting:'待核验 · 第 2 页',last:'最后一项离开末页',chapter:'来自教材第 8 页',same:'同名题 · 页码排序',none:'无匹配结果',empty:'空题库',loading:'读取中',error:'读取失败'},
 '题面与核验':{original:'A47 · 原题与配图',trace:'查看生成依据',manual:'查看录入记录',evidence:'已核实判据 · 仅供参考',height:'教材原题 · 辅助图',coat:'教材原题 · 必需图',inverse:'系统生成 · 两小问',locked:'外部原题 · 仅补答案',picgap:'作答底图待确认',satellite:'缺少必需图',noinput:'缺少作答项',rule:'缺判定依据',answers:'逐问答案与多解',approved:'已核验 · 只读',retired:'已停用 · 历史',cross:'跨页对照',pictureFail:'配图加载失败',pageFail:'原页加载失败'},
 '模拟作答':{choice:'选择题 · 单选与多选',judge:'判断题',blank:'填空题',free:'解答题 · 图文输入',mixed:'混合作答',incomplete:'作答受阻'},
 '录题与操作':{new:'手工录题',revise:'修订题目',editLocked:'补充答案与依据',dirty:'未保存修改',failWrite:'保存失败 · 首次触发',approve:'核验确认',stop:'停用 · 独立基准引用',stopTransfer:'停用 · 迁移基准引用',stopPlain:'停用 · 普通题',parse:'解析前确认',retireFail:'停用失败与重试',receipt:'通过核验 · 回执未知',conflict:'核验冲突 · 旧回执',parsing:'重新解析中',unknown:'解析进度中断',failed:'重新解析失败'},
 '作答项与配图':{editChoice:'A51 · 作答项与选项',editPics:'A52 · 题图与待补材料',crop:'调整配图选区'}
};
const sceneSelect=$('#scene');
sceneSelect.innerHTML=Object.entries(categories).map(([g,v])=>`<optgroup label="${g}">${Object.entries(v).map(([k,t])=>opt(k,t,'list')).join('')}</optgroup>`).join('');
const isUnavailable=()=>['loading','error'].includes(mode);
const countStatus=s=>bank.filter(q=>q.status===s).length;
const issueCount=()=>pendingJob&&['failed','uncertain','checking'].includes(pendingJob.status)?1:0;
let queueFilter='',queueSize=10,queuePage=1;
function todoTitle(){return countStatus('待核验')+countStatus('待完善')+issueCount();}
function jumpTo(dest){
 closeAll();rememberRoute();
 if(!back)back={list:{...list},navPage,selectedCourse,mode};
 selectedCourse=course;navPage='课程题库';list={...fresh(),size:list.size};
 if(dest!=='job')list.status=+dest;
 mode='ready';
 render();rememberRoute(true);
 if(dest==='job')showDetail(pendingJob.id);
}
const returnStrip=()=>`<div class="sourceNote fromNote">${selectedCourse} · ${back?.source||'从待处理事项进入'}${btn('backWork',icon('arrow-left',15)+'返回原工作位置')}</div>`;
function returnToWork(){
 rememberRoute();({list,navPage,selectedCourse,mode}=back);back=null;render();rememberRoute(true);focusAt('detail:'+list.selected);
}
function boundary(){
 const root=navPage==='领域管理',domain=navPage==='小学数学';
 return `<div class="sheet hop"><h2>${root?'领域列表':domain?'小学数学 · 课程列表':navPage}</h2>
 ${root?btn('path:小学数学','小学数学'+icon('chevron-right',16)):domain?btn('nav:课程题库',course+' · 课程题库'+icon('chevron-right',16)):`<p>此处仅演示切换页面和返回原工作位置。</p>${btn('nav:领域管理','返回领域管理','aux')}`}
 ${btn('nav:课程题库','返回课程题库')}</div>`;
}
function rememberRoute(push=false){
 if(!scene)return;
 const state={mode:'A45',list:{...list},navPage,selectedCourse,back};
 try{if(push)history.pushState(state,'');else history.replaceState(state,'');}catch{}
}
function gotoPage(label,path=false){
 if(navPage===label&&!path)return;
 if(label==='课程题库'&&navPage==='小学数学'&&selectedCourse===otherCourse&&back)return returnToWork();
 rememberRoute();
 navPage=label==='领域管理'&&!path?'课程题库':label;
 render();rememberRoute(true);
 if(navPage==='课程题库')focusAt('detail:'+list.selected);
}
function closeMenu(focus=false){
 if(!menu)return;
 const key=menu;menu='';$('.aMenu')?.remove();
 const button=appRoot.querySelector('[data-act="more:'+key+'"]');
 button?.setAttribute('aria-expanded','false');
 if(focus)button?.focus({preventScroll:true});
}
function more(id,el){
 if(menu===id)return closeMenu(true);
 closeMenu();menu=id;el.setAttribute('aria-expanded','true');
 const q=bankItem(id),working=pendingJob?.id===id&&pendingJob.status!=='failed';
 const pop=document.createElement('div');pop.className='aMenu';
 pop.innerHTML=working?btn('detail:'+id,pendingJob.status==='checking'?'核对核验结果':'查看解析进度'):((editable(q)?btn('edit:'+id,editName(q)):'')+(reparseable(q)&&!pendingJob?btn('parse:'+id,'重新解析'):'')+btn('retire:'+id,'停用','danger'));
 board.append(pop);
 const b=board.getBoundingClientRect(),t=el.getBoundingClientRect(),scale=b.width/width;
 const bottom=(t.bottom-b.y)/scale+4;
 pop.style.left=((t.right-b.x)/scale-pop.offsetWidth)+'px';
 pop.style.top=(bottom+pop.offsetHeight>height-10?(t.top-b.y)/scale-pop.offsetHeight-4:bottom)+'px';
 pop.querySelector('button').focus({preventScroll:true});
}
function preset(key,restored){
 closeAll();clearTimeout(savingTimer);closeMenu();$('#toast').hidden=true;
 scene=key;sceneSelect.value=key;collapsed=writing=pictureBroken=broken=false;
 mode=key==='error'||key==='loading'?key:'ready';partial=key==='partial';stale=key==='conflict'?'inverse':'';failWrite=key==='failWrite'||key==='retireFail';
 navPage='课程题库';selectedCourse=course;list=fresh();back=pendingJob=null;
 bank=key==='empty'?[]:structuredClone(seedBank);
 if(['stop','stopTransfer'].includes(key)){
  const q=bankItem('approved');
  const transfer=key==='stopTransfer';
  q.references=(transfer?[11]:[11,10]).map(model=>({model,role:transfer?'A':'I',replaced:false}));
  if(transfer){
   q.title='读活动记录求总人数';q.source='系统生成';q.pics=[];
   q.stem='活动记录（人数占参加活动总人数的几分之几）\n项目　｜　人数　｜　所占分率\n跳绳　｜　6 人　｜　2/9';
  }
 }
 if(restored){
  ({list,bank,navPage,selectedCourse,back,mode,partial,pendingJob}=restored);
  render();rememberRoute();return;
 }
 if(['waiting','last','inbox','partial'].includes(key)){list.status=1;list.page=2;}
 if(key==='last'){
  bank.filter(q=>q.status==='待核验').slice(11).forEach(q=>q.status='已核验');
  list.selected=matching().result.at(-1).id;
 }
 if(key==='chapter')list.sourcePage=8;
 if(key==='same'){list.word='计算四道分数除法';list.sort=1;}
 if(key==='none'){list.word='孵化期';list.kind='判断题';}
 if(key==='error')list.origin='教材原题';
 const detailId=({trace:'inverse',manual:'choice',original:'height',approve:'height',evidence:'locked',parse:'height',retireFail:'approved',receipt:'inverse',editChoice:'choice',editPics:'picgap',crop:'picgap',answers:'height',pictureFail:'height',pageFail:'height',free:'height',incomplete:'picgap',parsing:'height',failed:'height',unknown:'height',conflict:'inverse',dirty:'inverse',failWrite:'inverse',revise:'inverse',editLocked:'locked',stop:'approved',stopPlain:'approved',stopTransfer:'approved'})[key]||key;
 const q=bankItem(detailId);
 if(q){list.page=Math.floor(bank.indexOf(q)/list.size)+1;list.selected=q.id;}
 if(['parsing','failed','unknown'].includes(key))pendingJob={id:q.id,status:key==='parsing'?'working':key==='failed'?'failed':'uncertain'};
 if(key==='waiting'){list.sort=1;list.selected=matching().result[10]?.id;}
 if(key==='pictureFail')pictureBroken='height';
 render();rememberRoute();
 if(q)appRoot.querySelector('[data-row="'+q.id+'"]')?.scrollIntoView({block:'nearest'});
 if(['dirty','failWrite','revise','editLocked','new','editChoice','editPics','crop'].includes(key)){
  changeItem(q);
  if(key==='crop')surface().querySelectorAll('[data-ed=adjustPic]')[1]?.click();
  if(key==='dirty'||key==='failWrite'){
   const f=$('#beTitle');f.value='分数除法 · 辨认并改正错误';f.dispatchEvent(new Event('input',{bubbles:true}));
  }
 }else if(key==='pageFail'||key==='cross'){broken=key==='pageFail';showOriginal(q.pages,q.pages[0],q.pics,q);}
 else if(['stop','stopTransfer','stopPlain','parse','approve','retireFail','receipt'].includes(key)){
  showDetail(q.id);decide(key==='parse'?'parse':['stop','stopTransfer','stopPlain','retireFail'].includes(key)?'retire':'approve',q.id);
 }
 else if(key==='original'){showDetail(q.id);showOriginal(q.pages,8,q.pics,q)}
 else if(key==='manual'||key==='trace'||key==='evidence'){
  showDetail(q.id,key==='evidence'?1:0);
  const d=surface().querySelector('details');if(d)d.open=true;
 }
 else if(q)showDetail(q.id,key==='answers'?1:Object.hasOwn(categories['模拟作答'],key)?2:0);
}
function handle(key,arg,trigger){
 if(writing)return;
 if(key!=='more')closeMenu(true);
 if(key==='close')return closeTop();
 if(key==='confirm'){const accept=layer().accept;pop();return accept?.();}
 if(key==='replacement')return openReplacement(+arg);
 if(key==='more')return more(arg,trigger);
 if(['approve','retire','parse'].includes(key))return decide(key,arg);
 switch(key){
  case 'menu':if(compact())return push('navSheet','课程导航',xBtn()+sidebar());collapsed=!collapsed;fit();render();focusAt('menu');return;
  case 'nav':case 'path':closeAll();return gotoPage(arg,key==='path');
  case 'reset':list={...fresh(),size:list.size};render();return focusAt('reset');
  case 'reload':mode='ready';render();return;
  case 'clearSource':return applyFilters('sourcePage',null);
  case 'state':applyFilters('status',+arg);return focusAt('state:'+arg);
  case 'sort':applyFilters('sort',list.sort===1?-1:list.sort===-1?0:1);return focusAt('sort');
  case 'turn':list.page=+arg;list.offset=0;list.selected=null;render();return focusAt('turn:'+arg);
  case 'source':{const q=bankItem(arg);if(!inspect){list.selected=q.id;appRoot.querySelectorAll('[data-row]').forEach(row=>row.classList.toggle('marked',row.dataset.row===q.id));persist();rememberRoute();}return showOriginal(q.pages,q.pages[0],q.pics,q);}
  case 'clip':return showOriginal(topic().pages.length?topic().pages:[+arg],+arg,topic().pics,topic());
  case 'retryPage':broken=false;return paintOriginal(true);
  case 'retryPicture':pictureBroken=false;return paintDetail();
  case 'nextPage':case 'prevPage':case 'bookPage':paper.page=arg?+arg:paper.page+(key==='nextPage'?1:-1);return paintOriginal(true);
  case 'smaller':case 'larger':case 'actual':paper.zoom=key==='actual'?100:paper.zoom+(key==='larger'?25:-25);return paintOriginal(false);
  case 'detail':return showDetail(arg);
  case 'tab':return switchTab(+arg);
  case 'neighbor':return neighbor(+arg);
  case 'new':return changeItem(null);
  case 'edit':return changeItem(bankItem(arg));
  case 'checkJob':return jobResult();
  case 'todo':return jumpTo(arg);
  case 'backWork':return returnToWork();

 }
}
board.addEventListener('click',e=>{
 const trigger=e.target.closest('[data-act]');
 if(trigger&&!trigger.disabled){
  const [key,arg]=trigger.dataset.act.split(':');handle(key,arg,trigger);return;
 }
 const row=e.target.closest('.bankRow[data-row]');
 if(row&&!layer()&&!getSelection()?.toString()){focusAt('detail:'+row.dataset.row);showDetail(row.dataset.row);}
});
document.addEventListener('pointerdown',e=>{if(menu&&!e.target.closest('.aMenu,.kebab'))closeMenu();});
board.addEventListener('change',e=>{
 const id=e.target.id,v=e.target.value;
 if(id==='pageNo'){paper.page=+v;paintOriginal(true);return;}
 if(layer())return;
 if(['chapter','kind','origin','status','size'].includes(id)){
  applyFilters(id,['status','size'].includes(id)?+v:v);$('#'+id).focus({preventScroll:true});
 }
 if(id==='jump')handle('turn',Math.max(1,Math.min(+e.target.max,Math.round(+v)||1)));
});
function query(input){
 const a=input.selectionStart;
 applyFilters('word',input.value);
 $('#word').focus({preventScroll:true});$('#word').setSelectionRange(a,a);
}
board.addEventListener('input',e=>{if(e.target.id==='word'&&e.target.isConnected&&!e.isComposing)query(e.target);});
board.addEventListener('compositionend',e=>{if(e.target.id==='word')query(e.target);});
document.addEventListener('keydown',e=>{
 if(e.defaultPrevented||e.isComposing)return;
 if(['jump','qjump'].includes(e.target.id)&&e.key==='Enter'){e.preventDefault();e.target.blur();return;}
 if(e.key==='Escape'){
  if(menu)return closeMenu(true);
  if(layer())return closeTop();
  if(document.body.classList.contains('pure'))pure(false);
 }
 if(e.key==='Tab'&&layer()){
  const targets=Array.from(surface().querySelectorAll('button:enabled,select:enabled,textarea:enabled,input:enabled,[tabindex="0"],summary')).filter(el=>el.offsetWidth&&el.tabIndex!==-1&&!el.closest('[inert]'));
  if(!targets.length)return;
  if(e.shiftKey&&document.activeElement===targets[0]){e.preventDefault();targets.at(-1).focus();}
  else if(!e.shiftKey&&document.activeElement===targets.at(-1)){e.preventDefault();targets[0].focus();}
 }
 if(e.target.matches('[role=tab][data-act]')&&['ArrowLeft','ArrowRight'].includes(e.key)){
  e.preventDefault();switchTab((inspect.tab+(e.key==='ArrowLeft'?2:1))%3);
 }
 if(e.altKey&&e.key.toLowerCase()==='r'){e.preventDefault();pure(!document.body.classList.contains('pure'));}
});
document.addEventListener('focusin',e=>{
 if(layer()&&!layer().root.contains(e.target)&&e.target.closest('#board'))initFocus();
 if(menu&&!e.target.closest('.aMenu,.kebab'))closeMenu();
});
window.addEventListener('beforeunload',e=>{
 persist();if(editor?.dirty()){e.preventDefault();e.returnValue=true;}
});
window.addEventListener('popstate',e=>{
 if(e.state?.mode!=='A45')return;
 const requested=e.state;
 if(editor?.dirty()){rememberRoute(true);protect(()=>{closeAll();({list,navPage,selectedCourse,back}=requested);render();rememberRoute();});return;}
 closeAll();({list,navPage,selectedCourse,back}=requested);render();
});
function pure(on){document.body.classList.toggle('pure',on);$('#leavePure').hidden=!on||urlParams.has('pure');fit();}
window.addEventListener('resize',()=>{closeMenu();fit();});
$('#device').onchange=()=>{closeMenu();fit();};
sceneSelect.onchange=()=>{const key=sceneSelect.value;sceneSelect.value=scene;protect(()=>preset(key));};
$('#restart').onclick=()=>protect(()=>preset(scene));
$('#pure').onclick=()=>pure(true);
$('#leavePure').onclick=()=>pure(false);
$('#guide').onclick=()=>push('todoPanel','A45 走查提示',`${titleBar('A45 走查提示')}<div class="modalBody">
 <p>本地样例使用第一单元的教材原页和改编题目。所有操作只影响当前演示。切换场景或重置会重建样例。</p>
 <h3>1　找题和返回</h3><p>在题名或题干中搜索“身高”，切换状态，或试试同名题的页码排序。打开「待核验 · 第 2 页」，切到学习目标，再点领域管理。也可刷新页面检查恢复位置。</p>
 <h3>2　核验和完善</h3><p>对照第 8 页身高图，查看两问的答案与解法。选择「作答底图待确认」后点去完善，确认第二张图。核对外部题只能补充哪些内容。</p>
 <h3>3　模拟作答</h3><p>在混合题只选选项不写理由，尝试提交并返回补答。模拟记录不计学生评价。切换相邻题将从空白作答开始。</p>
 <h3>4　保护与恢复</h3><p>尝试未保存退出、回执过期、解析失败、停用确认，以及从待处理事项进入后返回。归属审核可从「归属审核」进入，核对裁决结果与题库供选状态。</p>
 </div><div class="modalFoot">${btn('close','关闭','aux')}</div>`);
if(['1366','1024','768'].includes(urlParams.get('device')))$('#device').value=urlParams.get('device');
if(urlParams.has('pure'))pure(true);
let retained=null;
if(performance.getEntriesByType('navigation')[0]?.type==='reload')try{retained=JSON.parse(sessionStorage.getItem(storageKey));}catch{}

AdminDesk.protect(protect);
