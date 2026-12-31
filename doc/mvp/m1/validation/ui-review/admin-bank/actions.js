// A45 是完整的评审工作区。菜单和归属审核只承载本轮需要验证的往返路径。
const categories={
 '课程题库':{list:'全部题目',waiting:'待核验 · 第 2 页',last:'最后一项离开末页',chapter:'来自教材第 8 页',same:'同名题 · 页码排序',none:'无匹配结果',empty:'空题库',loading:'读取中',error:'读取失败'},
 '题面与核验':{height:'教材原题 · 辅助图',coat:'教材原题 · 必需图',inverse:'系统生成 · 两小问',locked:'外部原题 · 仅补答案',picgap:'作答底图待确认',satellite:'缺少必需图',noinput:'缺少作答项',rule:'缺判定依据',answers:'逐问答案与多解',approved:'已核验 · 只读',retired:'已停用 · 历史',cross:'跨页对照',pictureFail:'配图加载失败',pageFail:'原页加载失败'},
 '模拟作答':{choice:'选择题 · 单选与多选',judge:'判断题',blank:'填空题',free:'解答题 · 图文输入',mixed:'混合作答',incomplete:'作答受阻'},
 '录题与操作':{new:'手工录题',revise:'修订题目',editLocked:'补充答案与依据',dirty:'未保存修改',failWrite:'保存失败 · 首次触发',stop:'停用确认',conflict:'核验冲突 · 旧回执',parsing:'重新解析中',unknown:'解析进度中断',failed:'重新解析失败'},
 '待办与返回':{inbox:'待处理 · 分类与直达',partial:'部分计数读取失败',queue:'课程归属审核',emptyQueue:'归属审核空队列'}
};
const sceneSelect=$('#scene');
sceneSelect.innerHTML=Object.entries(categories).map(([g,v])=>`<optgroup label="${g}">${Object.entries(v).map(([k,t])=>opt(k,t,'list')).join('')}</optgroup>`).join('');
const isUnavailable=()=>['loading','error'].includes(mode);
const countStatus=s=>bank.filter(q=>q.status===s).length;
const queueRows=[
 ['由彩带剩余长度求原长','待审核','今天 10:32'],['小组活动人数与分率','待审核','今天 09:45'],['用图说明分数除法','已通过','昨天 16:02'],
 ['按比例计算长方形面积','已驳回','昨天 14:18'],['三种材料的用量','已撤回','昨天 09:20'],
 ['果园中苹果树的棵数','已通过','12-24 13:14'],['分数除法的计算顺序','已通过','12-24 08:18'],['把绳子平均分成几段','已通过','12-23 17:10'],
 ['量杯里的水','已通过','12-23 10:18'],['长方形花坛的宽','已通过','12-22 16:42'],['分数混合运算','已通过','12-22 11:40'],['从行驶路程求总路程','已通过','12-21 14:22']
];
const queueData=()=>scene==='emptyQueue'?[]:selectedCourse===otherCourse?[['根据总数和分率求女生人数','待审核','今天 09:12']]:queueRows;
const scopeCount=()=>scene==='emptyQueue'?0:queueRows.filter(a=>a[1]==='待审核').length;
const issueCount=()=>pendingJob&&['failed','uncertain'].includes(pendingJob.status)?1:0;
function todoTitle(){return partial||isUnavailable()?'部分未读':countStatus('待核验')+countStatus('待完善')+scopeCount()+1+issueCount();}
function inbox(){
 const row=(dest,title,c)=>btn('todo:'+dest,`<span>${title}</span><b>${c}</b>${icon('chevron-right',16)}`,'todoRow');
 const unavailable=partial||isUnavailable();
 push('todoPanel','待处理事项',`${titleBar('待处理事项')}<div class="modalBody">
 ${unavailable?`<div class="warnBand">题库数量暂时无法读取，未汇总总数。${btn('retryCount','重新读取')}</div>`:`<p>全部课程 · 共 ${todoTitle()} 项</p>`}
 <h3>题库完善与核验</h3>${unavailable?'<p>数量暂不可用</p>':([2,1].filter(k=>countStatus(states[k])).map(k=>row(k,course+' · '+states[k],countStatus(states[k]))).join('')||'<p>暂无题库待办</p>')}
 <h3>错题归属审核</h3>${scopeCount()?row('scope',course,scopeCount()):''}${row('other',otherCourse,1)}
 ${issueCount()?'<h3>操作核对与异常处理</h3>'+row('job',jobLabel()+' · '+esc(bankItem(pendingJob.id).title),1):''}
 <div class="aMeta">本地样例只展示与课程题库相关的待办。</div></div><div class="modalFoot">${btn('close','关闭','aux')}</div>`);
}
let queueFilter='',queueSize=10,queuePage=1;
function queue(){
 queueFilter='';queueSize=list.size;queuePage=1;
 push('queuePanel','归属审核');paintQueue();
}
function paintQueue(){
 const found=queueData().filter(r=>!queueFilter||queueFilter===r[1]);
 surface().innerHTML=`${titleBar('归属审核')}<div class="modalBody"><h3>${selectedCourse}</h3>
 <p>核对学生上传的题目是否属于这门课程。归属通过后，题目仍须单独核验。</p>
 <div class="queueTools">${select('queueStatus','归属审核状态',['','待审核','已通过','已驳回','已撤回'].map(s=>[s,s||'全部状态']),queueFilter)}${btn('refreshQueue','刷新','aux')}</div>
 <div class="queueLine qHeading"><span>申请题目</span><span>申请时间</span><span>审核状态</span><span>操作</span></div>
 ${found.slice((queuePage-1)*queueSize,queuePage*queueSize).map(r=>`<div class="queueLine"><b>${r[0]}</b><span>${r[2]}</span><span>${tag(r[1],r[1]==='待审核'?'warning':r[1]==='已通过'?'positive':'neutral')}</span>${btn('queueScope:'+queueData().indexOf(r),r[1]==='待审核'?'审核':'查看')}</div>`).join('')||'<div class="blank">当前没有符合条件的申请。</div>'}
 ${found.length?pager(found.length,queuePage,queueSize,'q'):''}</div><div class="modalFoot">${btn('close','关闭','aux')}</div>`;
 initFocus();
}
function jumpTo(dest){
 closeAll();rememberRoute();
 if(!back)back={list:{...list},navPage,selectedCourse,mode};
 selectedCourse=dest==='other'?otherCourse:course;navPage='课程题库';list={...fresh(),size:list.size};
 const toQueue=dest==='other'||dest==='scope';
 if(!toQueue&&dest!=='job')list.status=+dest;
 if(!toQueue)mode='ready';
 render();rememberRoute(true);
 if(toQueue)queue();else if(dest==='job')showDetail(pendingJob.id);
}
const returnStrip=()=>`<div class="sourceNote fromNote">${selectedCourse} · 从待处理事项进入${btn('backWork',icon('arrow-left',15)+'返回原工作位置')}</div>`;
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
 pop.innerHTML=working?btn('detail:'+id,'查看解析进度'):((editable(q)?btn('edit:'+id,editName(q)):'')+(reparseable(q)&&!pendingJob?btn('parse:'+id,'重新解析'):'')+btn('retire:'+id,'停用','danger'));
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
 mode=key==='error'||key==='loading'?key:'ready';partial=key==='partial';stale=key==='conflict'?'inverse':'';failWrite=key==='failWrite';
 navPage='课程题库';selectedCourse=course;list=fresh();back=pendingJob=null;
 bank=key==='empty'?[]:structuredClone(seedBank);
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
 const detailId=({answers:'height',pictureFail:'height',pageFail:'height',free:'height',incomplete:'picgap',parsing:'height',failed:'height',unknown:'height',conflict:'inverse',dirty:'inverse',failWrite:'inverse',revise:'inverse',editLocked:'locked',stop:'approved'})[key]||key;
 const q=bankItem(detailId);
 if(q){list.page=Math.floor(bank.indexOf(q)/list.size)+1;list.selected=q.id;}
 if(['parsing','failed','unknown'].includes(key))pendingJob={id:q.id,status:key==='parsing'?'working':key==='failed'?'failed':'uncertain'};
 if(key==='waiting'){list.sort=1;list.selected=matching().result[10]?.id;}
 if(key==='pictureFail')pictureBroken='height';
 render();rememberRoute();
 if(q)appRoot.querySelector('[data-row="'+q.id+'"]')?.scrollIntoView({block:'nearest'});
 if(['dirty','failWrite','revise','editLocked','new'].includes(key)){
  changeItem(q);
  if(key==='dirty'||key==='failWrite'){
   const f=$('#beTitle');f.value='分数除法 · 辨认并改正错误';f.dispatchEvent(new Event('input',{bubbles:true}));
  }
 }else if(key==='pageFail'||key==='cross'){broken=key==='pageFail';showOriginal(q.pages,q.pages[0],q.pics);}
 else if(key==='stop')decide('retire',q.id);
 else if(key==='inbox'||key==='partial')inbox();
 else if(key==='queue'||key==='emptyQueue')queue();
 else if(q)showDetail(q.id,key==='answers'?1:Object.hasOwn(categories['模拟作答'],key)?2:0);
}
function handle(key,arg,trigger){
 if(writing)return;
 if(key!=='more')closeMenu(true);
 if(key==='close')return closeTop();
 if(key==='confirm'){const accept=layer().accept;pop();return accept?.();}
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
  case 'source':{const q=bankItem(arg);if(!inspect){list.selected=q.id;appRoot.querySelectorAll('[data-row]').forEach(row=>row.classList.toggle('marked',row.dataset.row===q.id));persist();rememberRoute();}return showOriginal(q.pages,q.pages[0],q.pics);}
  case 'clip':return showOriginal(topic().pages.length?topic().pages:[+arg],+arg,topic().pics);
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
  case 'inbox':return inbox();
  case 'retryCount':partial=false;mode='ready';pop();render();return inbox();
  case 'todo':return jumpTo(arg);
  case 'backWork':return returnToWork();
  case 'queue':return queue();
  case 'qturn':queuePage=+arg;paintQueue();surface().querySelector('[aria-current="page"]')?.focus();return;
  case 'refreshQueue':paintQueue();return toast('已更新归属审核队列。');
  case 'queueScope':{
   const r=queueData()[+arg];
   return confirmAction('归属申请 · '+r[1],`<b>${esc(r[0])}</b><p>${selectedCourse}</p><p>本轮只评审队列入口与返回。归属裁决将在 A55 样板中单独评审。</p>`,null,null,'返回队列');
  }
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
 if(id==='queueStatus'){queuePage=1;queueFilter=v;paintQueue();$('#queueStatus').focus();return;}
 if(id==='qjump'){handle('qturn',Math.max(1,Math.min(+e.target.max,Math.round(+v)||1)));return;}
 if(id==='qsize'){queueSize=list.size=+v;queuePage=list.page=1;list.offset=0;render();paintQueue();$('#qsize').focus();return;}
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
 <h3>4　保护与恢复</h3><p>尝试未保存退出、回执过期、解析失败、停用确认，以及从待处理事项进入后返回。归属审核只演示队列和返回，裁决留给 A55。</p>
 </div><div class="modalFoot">${btn('close','关闭','aux')}</div>`);
if(urlParams.has('pure'))pure(true);
let retained=null;
if(performance.getEntriesByType('navigation')[0]?.type==='reload')try{retained=JSON.parse(sessionStorage.getItem(storageKey));}catch{}
preset(retained?.scene||[...sceneSelect.options].find(o=>o.value===urlParams.get('scene'))?.value||'list',retained);
