// 沿用 A45 的题库、页头和弹层。A55 只接管归属审核、关联待办和评审场景。
(()=>{
const prior={handle,render,closeTop,protect,preset,bankView,clipHTML};
// 外部原题借用本地教材的裁切图作样例，题库中不产生虚假的教材出处。
clipHTML=pic=>prior.clipHTML(pic?.samplePage?{...pic,page:pic.samplePage}:pic);
const levels=['待审核','已通过','已驳回','已撤回','已失效'];
const student=['待审核','已收录','未通过','已撤回','已失效'];
const stamp=status=>tag(status,['warning','positive','fix','neutral','neutral'][levels.indexOf(status)]);
const cache=storageKey+'-reviews';
const sampleKey=new URLSearchParams(location.search).get('joint')==='F61'?'deermind.F61.u6':'';
let dataset,current,view,offset,focusKey,fault,timer,serial;
const get=id=>dataset.rows.find(r=>r.id===id);
const active=()=>layer()?.kind==='scope';

const linked=r=>r.space===course?bankItem(r.item):dataset.extra.find(q=>q.id===r.item);
const allFor=space=>dataset.rows.filter(r=>r.space===space);
const unhandled=r=>r.status==='待审核'&&!r.attempt;
const reviewCount=space=>allFor(space).filter(unhandled).length;
const waiting=()=>dataset.rows.filter(r=>r.attempt);
const total=()=>waiting().length+dataset.rows.filter(unhandled).length;
const rowKey=r=>'request:'+r.id;
const dirty=()=>!!(current&&view?.reject&&view.note.trim()&&!current.attempt&&current.status==='待审核');
const reasonForArea='这道题主要考查比例尺和面积换算，请在学习比例尺的课程中上传。';
const selectAct=(key,root=surface())=>root?.querySelector('[data-act="'+key+'"]');
const persistReviews=(sending=null)=>{
 try{sessionStorage.setItem(cache,JSON.stringify({scene,dataset,sending}));}catch{}
};
const controls=()=>surface().querySelector('.scopeFoot');
const atTop=()=>surface().querySelector('.scopeBody');
const focusInside=(el,scroll=false)=>el?.focus({preventScroll:!scroll});
const shade=(cls,name,html)=>{
 const box=surface();
 layer().root.className='aShade '+cls;
 box.setAttribute('aria-label',name);
 box.innerHTML=html;
};
const x=()=>btn('close',icon('x',18),'closeX','aria-label="关闭"');
const title=(name)=>`<div class="modalTitle"><h2>${name}</h2><span class="scopeCourse">${selectedCourse}</span>${x()}</div>`;
const badge=(r)=>r.attempt?tag('结果待核对','warning'):stamp(r.status);
const actionName=r=>r.attempt?'核对':unhandled(r)?'审核':'查看';
const shortText=r=>r.attempt?'上次提交的结果尚未确认':r.reason||({'已通过':'已收录至学生错题本','已撤回':'学生已撤回申请','待审核':'—'})[r.status];
const outline=(head,body)=>`<div class="scopeLine"><span>${head}</span><div>${body}</div></div>`;
function setupQueue(filter='待审核',page=1){
 queueFilter=filter;queuePage=page;queueSize=list.size;offset=0;focusKey='';
 current=null;view=null;
 if(!layer())focusAt('queue');
 push('scope','归属审核');drawQueue();
}
function drawQueue(note=''){
 const full=allFor(selectedCourse);
 const found=full.filter(r=>!queueFilter||r.status===queueFilter);
 const busy=['loading','listError'].includes(fault);
 queuePage=Math.min(queuePage,Math.max(1,Math.ceil(found.length/queueSize)));
 const page=found.slice((queuePage-1)*queueSize,queuePage*queueSize);
 const row=r=>`<div class="scopeRow${focusKey===rowKey(r)?' picked':''}" role="row">
 <div role="cell"><b>${esc(r.title)}</b>${!unhandled(r)?`<small class="sBrief">${esc(shortText(r))}</small>`:''}</div><span role="cell">${r.time}</span>
 <div role="cell">${badge(r)}</div><div role="cell" class="scopeSummary">${esc(shortText(r))}</div>
 <div role="cell">${btn(rowKey(r),actionName(r),'link',`aria-label="${actionName(r)}，${esc(r.title)}"`)}</div></div>`;
 const empty=!full.length?'本课程还没有归属申请。':queueFilter==='待审核'?'暂无待审核的申请。':'没有符合当前条件的申请。';
 const info=busy?`<div class="scopeEmpty" role="status">${fault==='loading'?'正在读取归属审核列表…':'归属审核列表读取失败，请重新读取。'}${btn('sReload',fault==='loading'?'查看读取结果':'重新读取','aux')}</div>`:
 !page.length?`<div class="scopeEmpty">${empty}${full.length?btn('allReviews','查看全部申请','aux'):''}</div>`:'';
 shade('queuePanel sQueue'+(queueFilter==='待审核'?' sWaiting':''),'归属审核',`${title('归属审核')}
 <div class="sFilters"><div>${select('sFilter','审核状态',['',...levels].map(s=>[s,s||'全部状态']),queueFilter)}
 ${btn('sReload','刷新','aux',busy?'disabled':'')}</div><span>审核通过后收录到学生错题本，题目质量仍需单独核验。</span></div>
 ${note?`<div class="sInline" role="status">${esc(note)}</div>`:''}
 <div class="scopeBody" tabindex="0" aria-label="归属申请列表">
 <div role="table" aria-label="课程归属申请"><div class="scopeRow qHeading" role="row">${['申请题目','提交时间','审核状态','说明','操作'].map(t=>'<span role="columnheader">'+t+'</span>').join('')}</div>
 ${busy?'':page.map(row).join('')}</div>${info}
 ${!busy&&page.length?pager(found.length,queuePage,queueSize,'s'):''}</div>
 <div class="modalFoot">${btn('close','关闭','aux')}</div>`);
 atTop().scrollTop=offset;
 const target=selectAct(focusKey)||surface().querySelector('#sFilter');
 focusInside(target);
 if(focusKey&&!selectAct(focusKey))atTop().scrollTop=0;
 else if(focusKey)target.closest('.scopeRow')?.scrollIntoView({block:'nearest'});
}
function openReview(r){
 offset=atTop().scrollTop;focusKey=rowKey(r);
 if(dataset.target!==r.id&&fault!=='gone')fault='';
 current=r;view={reject:false,note:'',message:'',hint:''};
 if(fault==='gone'&&r.id==='other'){finish(r,'已撤回');view.message='申请已更新，学生已撤回。';fault='';}
 drawReview();
}
function backQueue(){
 const hint=current.status==='待审核'?'':view?.message;
 const removed=queueFilter&&current.status!==queueFilter;
 const was=current;
 current=view=null;
 drawQueue(removed?`「${was.title}」${was.status}，已离开当前筛选范围。`:hint||'');
}
function cardView(r){
 const q=r.card;
 if(!q)return `<div class="sInline" role="alert">暂时没有可核对的题面，不能通过归属审核。${btn('readAgain','重新读取')}</div>`;
 const pictures=i=>q.pics.map((p,n)=>p.scope!==i?'':fault==='picError'?
 `<div class="sInline" role="alert">题图未能加载，核对前请重新读取。 ${btn('readAgain','重新读取')}</div>`:
 `<figure class="sFig${p.box[2]>p.box[3]*3?' widePic':''}">${btn('enlarge:'+n,clipHTML(p),'sPicture','aria-label="放大题图，'+esc(p.name)+'"')}
 <figcaption>${esc(p.name)}${btn('enlarge:'+n,'查看大图')}</figcaption></figure>`).join('');
 return `<div class="sPaper"><div class="sSubhead">${icon('file-text',16)}学生确认的原题 <span>${questionType(q)}　·　${q.parts.length} 个小问</span></div>
 ${q.stem?`<p>${math(q.stem)}</p>`:''}${pictures(0)}
 ${q.parts.map((p,i)=>`<div class="sPart"><div class="sPrompt">${q.parts.length>1?`<b>${i+1}</b>`:''}<div>${math(p.prompt).replaceAll('___','<span class="sBlank" aria-label="填空"></span>')}</div></div>
 ${p.inputs.map(input=>['单选','多选'].includes(input.kind)?`<div class="sOptions">${input.options.map((s,j)=>`<span>${String.fromCharCode(65+j)}.　${math(s)}</span>`).join('')}</div>`:
 input.kind==='判断'?'<div class="sOptions"><span>○　正确</span><span>○　错误</span></div>':'').join('')}${pictures(i+1)}</div>`).join('')}</div>`;
}
function openFigure(i){
 const p=(layer().linkedPics||current.card.pics)[i];
 push('sZoom',p.name,`${titleBar(p.name)}<div class="modalBody">${clipHTML(p)}</div><div class="modalFoot">${btn('close','返回审核','aux')}</div>`);
}
function drawReview(){
 const r=current;
 if(fault==='readError'){
  shade('sCase sReceipt','读取失败',`${title('归属审核')}<div class="scopeBody"><h2>${esc(r.title)}</h2>
  <div class="scopeEmpty" role="alert">暂时无法读取这条申请，其他申请不受影响。${btn('readAgain','重新读取','aux')}</div></div>
  <div class="modalFoot">${btn('close','返回列表','aux')}</div>`);
  return focusInside(selectAct('readAgain'));
 }
 const head=`${title('归属审核')}<div class="sSubject">${badge(r)}<h1>${esc(r.title)}</h1><span>${r.time} 提交</span></div>`;
 if(!unhandled(r))return receipt(r,head);
 const caution=fault==='picError'||!r.card;
 const reject=view.reject;
 const form=`<section class="sDecision">
 <h3>归属依据</h3><p>${esc(r.basis)}</p>
 ${reject?`<div class="sReason">
 <label for="sReason"><span aria-hidden="true">*</span> 驳回原因</label><p id="visibleHint">学生会看到这段话。请说明题目为什么不属于这门课程。</p>
 <textarea id="sReason" rows="4" maxlength="500" required aria-describedby="visibleHint reasonError" placeholder="请填写具体原因">${esc(view.note)}</textarea>
 <div><span id="reasonError" role="alert"></span><span id="sLength">${view.note.length} / 500</span></div></div>`:
 `<div class="sEffect"><h3>通过并收录后</h3><p>题目进入学生错题本，计入已见。同题只补充来源。</p><p>课程题库优先复用已有题。新题须另行完善和核验。</p></div>`}
 </section>`;
 shade('sCase','归属审核 · '+r.title,`${head}
 <div class="scopeBody" tabindex="0" aria-label="申请详情"><div class="sColumns">${cardView(r)}${form}</div></div>
 <div id="sMessage" aria-live="polite" ${!view.message?'hidden':''}>${esc(view.message)}</div>
 <div class="modalFoot scopeFoot">${btn('close',icon('arrow-left',16)+'返回列表','link')}<span class="spacer"></span>
 ${reject?btn('stopReject','取消驳回','aux')+btn('sendReject','确认驳回','redBtn'):
 btn('reject','驳回','sDanger')+btn('approveScope','通过并收录','primary',caution||view.blocked?'disabled':'')}</div>`);
 if(reject)focusInside($('#sReason'),true);else focusInside(selectAct('close'));
}

function receipt(r,head){
 const attempt=r.attempt,status=r.status;
 const seen=status==='已通过';
 const q=linked(r);
 const info=attempt?`<div class="sCallout warning" role="status">${esc(view.hint||'上次提交的结果还未确认。请先核对原请求，避免重复处理。')}</div>
 ${outline('上次操作',attempt.action==='approve'?'通过并收录':'驳回申请')}${attempt.reason?outline('原驳回原因',esc(attempt.reason)):''}`:
 `${view.message?`<div class="sCallout" role="status">${esc(view.message)}</div>`:''}
 ${outline('学生端状态',`<b>${student[levels.indexOf(status)]}</b>${seen?(r.inBook?'　原来已有，仅补充来源，不重复计入已见。':'　已计入已见题。'):'　本次申请未新增错题或已见记录。'}`)}
 ${r.reason?outline(status==='已驳回'?'驳回原因':'失效原因',esc(r.reason)):''}
 ${q?outline('课程题库',`${tag(q.status,tone[q.status])}　${q.status==='已核验'?'已完成质量核验。':q.status==='已停用'?'当前不可供选。':'未通过质量核验前不可供选。'} ${btn('linked','查看题库记录'+icon('chevron-right',14))}`):''}`;
 shade('sCase sReceipt',r.title+' · '+(attempt?'结果待核对':status),`${head}<div class="scopeBody">${info}
 ${outline('归属依据',esc(r.basis)||'—')}
 <div class="sEnd">${attempt?'核对期间不可重新裁决。':'申请已结束，审核记录只读，不再保留申请题面。'}</div></div>
 <div class="modalFoot scopeFoot">${btn('close','返回列表','aux')}${attempt?btn('checkOriginal',attempt.retry?'重试原请求':'核对结果','primary'):''}</div>`);
 focusInside(selectAct(attempt?'checkOriginal':'close'));
}
function linkedRecord(record=current){
 const q=linked(record);
 if(!q)return;
 const source=`<div class="sCallout">题库中的当前题目 · ${esc(q.source)}。${q.locked?'学生确认的题面已锁定。':''}${gaps(q).length?'尚需补充答案、解法或判据。':''}</div>`;
 const pics=q.pics.filter(p=>p.role!=='仅核原文');
 push('sLinked','题库记录',`${titleBar('题库记录')}<div class="modalBody"><div class="partHead"><b>${esc(q.title)}</b>${tag(q.status,tone[q.status])}</div>${source}
 ${cardView({card:{...q,pics}}).replace('学生确认的原题','当前题面')}</div>
 <div class="modalFoot">${btn('close',current?'返回审核记录':'关闭','aux')}${record.space===course?btn('openBankRecord','在题库中打开','primary'):''}</div>`);
 layer().linkedPics=pics;
}
function openInBank(r){
 const q=linked(r);
 if(!q||r.space!==course)return;
 closeAll();current=view=null;
 rememberRoute();
 if(!back)back={list:{...list},navPage,selectedCourse,mode,source:'从归属审核进入'};
 list={...fresh(),size:list.size,selected:q.id};
 list.page=Math.floor(matching().result.indexOf(q)/list.size)+1;
 navPage='课程题库';selectedCourse=course;mode='ready';
 render();rememberRoute(true);focusAt('detail:'+q.id,true);showDetail(q.id);
}
function askApprove(){
 if(!unhandled(current)||!current.card||view.reject||view.blocked||fault==='picError')return;
 confirmAction('确认通过并收录？',`<b>${esc(current.title)}</b><p>将按「${selectedCourse}」收录至学生错题本并计入已见。已有同题不会重复收录。</p><p>通过后不能在此撤销。题目质量由课程题库另行核验。</p>`,'通过并收录',()=>decide('approve'));
}
function askReject(){
 if(!unhandled(current)||!view.reject)return;
 const reason=view.note.trim();
 if(!reason){
  $('#sReason').setAttribute('aria-invalid','true');
  $('#reasonError').textContent='请填写驳回原因。';
  focusInside($('#sReason'),true);return;
 }
 confirmAction('确认驳回申请？',`<b>${esc(current.title)}</b><p>这次申请不会收录。学生会看到以下原因，提交后不可更改。</p><div class="sQuote">${esc(reason)}</div>`,'确认驳回',()=>decide('reject',reason),'继续编辑',true);
}
// 新题只接收净题面。复用已有题目时保留其核验状态和来源。
function collect(r){
 const q=r.match&&bankItem(r.match);
 if(q?.status==='已停用')return false;
 if(q){
  r.inBook=dataset.rows.some(row=>row.status==='已通过'&&row.space===r.space&&row.item===q.id);
  if(editable(q))q.locked=true;
  r.item=q.id;
 }else{
  const newQ={...structuredClone(r.card),id:'intake-'+r.id,source:'外部原题',title:r.title,chapter:'',pages:[],status:'待完善',
   locked:true,missing:'',note:'',basis:'归属审核已通过。学生确认的题面已锁定。'};
  newQ.parts.forEach(p=>{p.rubric='';p.solutions=[];p.inputs.forEach(i=>i.answer=i.kind==='多选'?[]:'');});
  newQ.pics.forEach(p=>{p.samplePage=p.page;delete p.page;});
  r.item=newQ.id;
  (r.space===course?bank:dataset.extra).unshift(newQ);
 }
 return true;
}
function finish(r,status,reason=''){
 if(r.status!=='待审核')return;
 if(status==='已通过'&&!collect(r))return false;
 Object.assign(r,{status,reason,rev:2,card:null});
 if(sampleKey&&r.id==='u6')sessionStorage.setItem(sampleKey,JSON.stringify({status,reason}));
 delete r.attempt;delete r.match;
 persistReviews();render();rememberRoute();
}
function warn(message,block=false){
 view.message=message;view.blocked=block;
 const messageBar=$('#sMessage');messageBar.hidden=false;messageBar.textContent=message;
 if(block)selectAct('approveScope').disabled=true;
}
function endDecision(cmd,problem){
 const r=current;
 if(problem==='busy')return warn('该学习空间正在检测，暂时不能收录。请稍后再试。');
 if(problem==='failed')return warn('提交失败，申请仍待审核。已保留本次输入，请重试。');
 if(problem==='race'){
  finish(r,'已撤回');view.message='学生已先撤回申请，本次操作未生效。';
 }else if(problem==='taken'){
  finish(r,'已驳回','这道题主要涉及比例尺，请在对应课程中上传。');view.message='其他管理员已先处理，以下为最新结果。本次操作未生效。';
 }else if(problem==='change'||problem==='removedNow'){
  finish(r,'已失效',problem==='change'?'课程已变化，请重新上传。':'原题已移出，请重新上传。');
  view.message='申请已失效，本次操作未生效。';
 }else if(problem==='timeout'){
  r.attempt={...cmd,lookup:'complete',step:0};view.note='';
  persistReviews();render();
 }else if(cmd.action==='reject'){
  finish(r,'已驳回',cmd.reason);view.message='已驳回申请。学生可以查看以下原因。';
 }else{
  const same=!!r.match;
  if(finish(r,'已通过')===false){
   if(r.attempt){delete r.attempt;persistReviews();render();drawReview();}
   return warn('题库中相同题目已停用，无法收录。申请仍待审核，请先核实题库状态。',true);
  }
  view.message=same?'归属审核已通过。已复用课程题库中的同题。':'归属审核已通过。已新增外部原题，等待补充答案与依据。';
 }
 view.note='';drawReview();
}
function pending(button,label,run){
 writing=true;
 const activeBtn=selectAct(button);
 const locked=[...surface().querySelectorAll('button:enabled,textarea:enabled')];
 locked.forEach(el=>el.disabled=true);
 const old=activeBtn.innerHTML;
 activeBtn.textContent=label;
 controls().setAttribute('role','status');
 timer=setTimeout(()=>{
  writing=false;locked.forEach(el=>el.disabled=false);
  activeBtn.innerHTML=old;focusInside(activeBtn);
  run();
 },560);
}
function decide(action,reason=''){
 if(writing||!unhandled(current))return;
 const cmd={id:current.id,rev:current.rev,token:++serial,action,reason};
 const problem=fault==='busy'&&action!=='approve'?'':fault;
 fault='';
 persistReviews({...cmd,problem});
 pending(action==='approve'?'approveScope':'sendReject','正在提交…',()=>{endDecision(cmd,problem);persistReviews();});
}
function checkOriginal(){
 const r=current,cmd=r.attempt;
 if(!cmd||writing)return;
 pending('checkOriginal',cmd.retry?'正在重试…':'正在核对…',()=>{
  if(cmd.lookup==='retry'&&!cmd.retry){
   cmd.retry=true;
   view.hint='已核对，原申请仍待处理。只可用上次的操作和原因重试原请求。';
  }else if(cmd.lookup==='delayed'&&cmd.step<2){
   view.hint=cmd.step++===0?'暂时无法查询本次结果。请稍后继续核对。':'上次操作仍在处理中，请稍后继续核对。';
  }else{
   if(cmd.lookup==='interrupted'){
    delete r.attempt;
    view.note=cmd.reason;view.reject=cmd.action==='reject';
    drawReview();
    endDecision(cmd,cmd.problem==='timeout'?'':cmd.problem);persistReviews();
    return;
   }
   return endDecision(cmd,'');
  }
  persistReviews();drawReview();
 });
}
function leave(next){
 if(writing)return;
 if(!dirty())return next();
 confirmAction('放弃尚未提交的驳回原因？','离开后，本次填写的驳回原因将丢失。申请仍待审核，也不会向学生发送任何意见。','放弃并离开',()=>{view.note='';next();},'继续编辑',true);
}


// 题库工作位置沿用 A45。未决请求从普通待审数移入操作核对，不重复计数。
todoTitle=()=>partial||isUnavailable()?'部分未读':countStatus('待核验')+countStatus('待完善')+dataset.extra.length+total()+issueCount();
bankView=()=>{
 if(selectedCourse!==otherCourse)return prior.bankView();
 return `${back?returnStrip():''}<div class="sheet hop"><h2>${otherCourse}</h2>${btn('queue','归属审核','aux')}
 ${dataset.extra.map(q=>btn('extraRecord:'+q.id,esc(q.title)+'　'+tag(q.status,tone[q.status]))).join('')}
 <p>本课程仅演示跨课程申请及其收录结果。</p></div>`;
};
render=(key)=>{
 prior.render(key);
 const entry=selectAct('queue',appRoot);
 if(entry)entry.textContent='归属审核'+(partial?'':reviewCount(selectedCourse)?' '+reviewCount(selectedCourse):'');
 if(navPage!=='课程题库')return;
 const op=waiting().find(r=>r.space===selectedCourse);
 if(op){
  pos().insertAdjacentHTML('afterbegin',`<div class="warnBand sPending">上次归属审核结果待核对 · ${esc(op.title)}${btn('scopeTask:check-'+op.id,'核对结果')}</div>`);
 }
};
function openTasks(){
 const action=(id,name,n)=>btn('scopeTask:'+id,`<span>${esc(name)}</span><b>${n}</b>${icon('chevron-right',16)}`,'todoRow');
 const unavailable=isUnavailable();
 const perCourse=[course,otherCourse].filter(space=>reviewCount(space)).map(space=>action(space===course?'here':'other',space,reviewCount(space))).join('');
 const operations=waiting().map(r=>action('check-'+r.id,r.space+' · '+r.title,1)).join('')+(issueCount()?action('job',jobLabel()+' · '+bankItem(pendingJob.id).title,1):'');
 push('todoPanel','待处理事项',`${titleBar('待处理事项')}<div class="modalBody">
 ${partial||unavailable?`<div class="warnBand">部分数量未读取，暂不显示总数。${btn('scopeRetry','重新读取')}</div>`:`<p>全部课程 · 共 ${todoTitle()} 项</p>`}
 <h3>教材核对　0</h3><h3>领域模型核对　0</h3><h3>基准题处理　0</h3>
 <h3>错题归属审核</h3>${partial?'<p>申请数量暂不可用</p>':perCourse||'<p>暂无待审核的申请。</p>'}
 ${operations?'<h3>操作核对与异常处理</h3>'+operations:''}
 <h3>题库完善与核验</h3>${unavailable?'<p>题库数量暂不可用</p>':[2,1].filter(n=>countStatus(states[n])).map(n=>action(n,course+' · '+states[n],countStatus(states[n]))).join('')||'<p>暂无题库待办</p>'}
 ${dataset.extra.length?action('extras',otherCourse+' · 待完善',dataset.extra.length):''}
 ${!operations?'<h3>操作核对与异常处理　0</h3>':''}</div><div class="modalFoot">${btn('close','关闭','aux')}</div>`);
}
function jumpScope(key){
 if(['1','2','job'].includes(key))return jumpTo(key);
 const r=key.startsWith('check-')?get(key.slice(6)):null;
 closeAll();rememberRoute();
 if(!back)back={list:{...list},navPage,selectedCourse,mode};
 selectedCourse=r?.space||(['other','extras'].includes(key)?otherCourse:course);
 navPage='课程题库';list={...fresh(),size:list.size};mode='ready';
 render();rememberRoute(true);
 if(key==='extras')return;
 setupQueue();
 if(r)openReview(r);
 else if(fault==='gone'&&key==='other')openReview(get('other'));
}
closeTop=()=>{
 if(!active())return prior.closeTop();
 if(writing)return;
 if(current)return leave(backQueue);
 pop(false);focusAt('queue');
};
function turnPage(n){
 queuePage=n;offset=0;focusKey='';drawQueue();
 focusInside(surface().querySelector('[aria-current=page]'),true);
}
function refreshList(){
 offset=0;focusKey='';
 if(['loading','listError'].includes(fault))fault='';
 drawQueue('已更新申请列表。');
}
handle=(key,arg,trigger)=>{
 if(writing)return;
 switch(key){
 case 'queue':return setupQueue();
 case 'inbox':return openTasks();
 case 'scopeRetry':partial=false;if(isUnavailable())mode='ready';pop();render();focusAt('inbox');return openTasks();
 case 'scopeTask':return jumpScope(arg);
 case 'extraRecord':return linkedRecord({item:arg,space:otherCourse});
 case 'sReload':return refreshList();
 case 'allReviews':queueFilter='';queuePage=1;return refreshList();
 case 'sturn':return turnPage(+arg);
 case 'request':return openReview(get(arg));
 case 'approveScope':return askApprove();
 case 'reject':view.reject=true;return drawReview();
 case 'stopReject':return leave(()=>{view.reject=false;view.note='';drawReview();focusInside(selectAct('reject'));});
 case 'sendReject':return askReject();
 case 'checkOriginal':return checkOriginal();
 case 'enlarge':return openFigure(+arg);
 case 'linked':return linkedRecord(current);
 case 'openBankRecord':return openInBank(current);
 case 'readAgain':
  if(!current.card)current.card=sampleReviews().find(r=>r.id===current.id).card;
  fault='';persistReviews();return drawReview();
 }
 prior.handle(key,arg,trigger);
};
board.addEventListener('change',e=>{
 if(!active())return;
 const {id,value}=e.target;
 if(id==='sFilter'){
  queueFilter=value;queuePage=1;offset=0;focusKey='';drawQueue();
 }else if(id==='ssize'){
  list.size=queueSize=+value;list.page=queuePage=1;list.offset=offset=0;focusKey='';
  if(back){back.list.size=queueSize;back.list.page=1;back.list.offset=0;}
  render();drawQueue();focusInside($('#ssize'),true);
 }else if(id==='sjump')turnPage(Math.max(1,Math.min(+e.target.max,Math.round(+value)||1)));
});
board.addEventListener('input',e=>{
 if(e.target.id!=='sReason')return;
 view.note=e.target.value;$('#sLength').textContent=view.note.length+' / 500';
 if(view.note.trim()){
  e.target.removeAttribute('aria-invalid');$('#reasonError').textContent='';
 }
});
board.addEventListener('keydown',e=>{
 if(e.target.id==='sjump'&&e.key==='Enter'){e.preventDefault();e.target.blur();}
});
board.addEventListener('pointerdown',e=>{
 if(active()&&current&&e.target===layer().root)e.stopPropagation();
},true);
window.addEventListener('beforeunload',e=>{
 if(dirty()||active()&&writing){e.preventDefault();e.returnValue=true;}
});
window.addEventListener('popstate',e=>{
 if(!stack.some(x=>x.kind==='scope'))return;
 if(!dirty()&&!writing){current=view=null;return;}
 e.stopImmediatePropagation();rememberRoute(true);
 if(writing||!e.state)return;
 leave(()=>{closeAll();current=view=null;({list,navPage,selectedCourse,back}=e.state);render();rememberRoute();});
},true);
function guide(){
 push('todoPanel','A55 走查提示',`${titleBar('A55 走查提示')}<div class="modalBody">
 <p>使用第一单元题库和模拟申请。切换场景或重置会重建样例，不写入正式系统。</p>
 <h3>1　通过并收录</h3><p>检查题面与原图。依次试「新题待完善」「同题 · 已在待核验中」「同题 · 已核验」，比较三次处理后的题库状态和待处理数量。</p>
 <h3>2　驳回与离开</h3><p>先提交空白原因，再填写学生能读懂的原因。按 Esc 保留编辑，核对确认框和学生可见的最终说明。</p>
 <h3>3　冲突与结果未知</h3><p>选择「提交时」或「通过时」场景，点通过并确认，观察最新状态。结果未知时可关闭后从待处理重新进入，核对原请求。</p>
 <h3>4　跨课程与返回</h3><p>由题库第 2 页从待处理进入分数乘法申请，关闭详情回队列，再关闭队列并返回原工作位置。不会自动审核下一条。</p>
 </div><div class="modalFoot">${btn('close','关闭','aux')}</div>`);
}
const presets=Object.assign({},...Object.values(scopeCases));
const isScope=name=>name?.startsWith('scope-')&&Object.hasOwn(presets,name.slice(6));
sceneSelect.insertAdjacentHTML('beforeend',Object.entries(scopeCases).map(([group,items])=>`<optgroup label="归属 · ${group}">${Object.entries(items).map(([key,t])=>opt('scope-'+key,t,'')).join('')}</optgroup>`).join(''));
function start(name,restored){
 clearTimeout(timer);current=view=null;fault='';serial=0;dataset={rows:sampleReviews(),extra:[]};
 if(restored){
  try{
   const previous=JSON.parse(sessionStorage.getItem(cache));
   if(previous?.scene===name){
    dataset=previous.dataset;
    const interrupted=previous.sending;
    if(interrupted&&get(interrupted.id)?.rev===interrupted.rev)get(interrupted.id).attempt={...interrupted,lookup:'interrupted'};
    serial=Math.max(0,...waiting().map(r=>r.attempt.token));
   }
  }catch{}
  prior.preset(name,restored);persistReviews();return;
 }
 if(!isScope(name)){
  if(name==='empty')dataset.rows=dataset.rows.filter(r=>r.space!==course);
  prior.preset(name);persistReviews();return;
 }
 const key=name.slice(6);
 if(key.startsWith('student'))dataset.rows=sampleReviews(true);
 prior.preset('list');scene=sceneSelect.value=name;fault=key;
 if(['position','partial','inbox','gone'].includes(key)){list.status=1;list.page=2;list.sort=1;list.selected=matching().result[10]?.id;}
 partial=key==='partial';
 if(key==='empty')dataset.rows=[];
 if(key==='done')dataset.rows=dataset.rows.filter(r=>!unhandled(r));
 if(key==='none')dataset.rows=dataset.rows.filter(r=>r.status!=='已驳回');
 const id=({student:'u6',studentQueue:'u6',studentItem:'u6',newItem:'read',reuse:'mix',multiple:'mix',long:'compare',verified:'group',collected:'tape',disabledMatch:'rule',
   reject:'area',taken:'area',dirty:'area',failed:'area',pendingReject:'area',approved:'pass',rejected:'reject',withdrawn:'withdraw',expired:'expired',removed:'removed',gone:'other'})[key]||'price';
 const r=get(id);
 dataset.target=id;
 if(key==='noCard')r.card=null;
 if(key==='unresolved'||key==='pendingReject'){
  const refuse=key==='pendingReject';
  r.attempt={id,rev:1,action:refuse?'reject':'approve',token:++serial,reason:refuse?reasonForArea:'',lookup:refuse?'retry':'delayed',step:0};
 }
 persistReviews();render();rememberRoute();
 if(key==='position')return;
 if(sampleKey&&id==='u6'){
  const result=JSON.parse(sessionStorage.getItem(sampleKey)||'{}');
  if(!result.status){
   dataset.rows=dataset.rows.filter(row=>row.id!==id);
   persistReviews();render();setupQueue();drawQueue();return;
  }
  if(['已通过','已驳回','已撤回'].includes(result.status))finish(r,result.status,result.reason);
 }
 if(key==='studentItem'){
  if(!sampleKey)finish(r,'已通过');
  if(r.item)return showDetail(r.item);
 }
 if(key==='studentQueue'){setupQueue(unhandled(r)?'待审核':r.status);focusKey=rowKey(r);drawQueue();return;}
 if(partial||key==='inbox'||key==='gone'){focusAt('inbox');return openTasks();}
 setupQueue(key==='all'?'':key==='none'?'已驳回':r&&!unhandled(r)&&!r.attempt?r.status:'待审核',key==='last'?2:1);
 if(Object.hasOwn(scopeCases['队列与定位'],key)||['loading','listError'].includes(key))return;
 openReview(r);
 if(['dirty','reject','failed'].includes(key)){
  view.reject=true;view.note=key==='reject'?'':reasonForArea;drawReview();
 }
 if(key==='zoom')openFigure(0);
}
preset=start;
function move(key){
 sceneSelect.value=scene;
 if(writing)return;
 const next=()=>start(key);
 if(dirty())return leave(next);
 prior.protect(next);
}
sceneSelect.onchange=()=>move(sceneSelect.value);
$('#restart').onclick=()=>move(scene);
const bankGuide=$('#guide').onclick;
$('#guide').onclick=()=>{if(!writing)(isScope(scene)||active()?guide:bankGuide)();};
const first=retained?.scene||urlParams.get('scene');
start([...sceneSelect.options].some(o=>o.value===first)?first:'list',retained);
})();
