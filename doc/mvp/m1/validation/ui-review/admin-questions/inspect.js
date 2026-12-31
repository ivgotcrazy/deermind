// 每一层独立记录触发点，返回时保留下层的输入、预览和滚动位置。
let stack=[],inspect=null,editor=null,paper=null,broken=false,pictureBroken=false,savingTimer;
const layer=()=>stack.at(-1);
const surface=()=>layer()?.root.firstElementChild;
const xBtn=()=>btn('close',icon('x',18),'closeX','aria-label="关闭"');
const titleBar=t=>`<div class="modalTitle"><h2>${esc(t)}</h2>${xBtn()}</div>`;
function push(kind,title,html='',onCancel=null){
 const root=document.createElement('div');
 root.className='aShade '+kind;
 root.innerHTML=`<section role="dialog" aria-modal="true" aria-label="${esc(title)}">${html}</section>`;
 const at=document.activeElement;
 if(layer())layer().root.inert=true;else appRoot.inert=true;
 layers.append(root);stack.push({kind,root,at,onCancel});
 root.addEventListener('pointerdown',e=>{if(e.target===root&&kind!=='ask'&&kind!=='editor')closeTop();});
 initFocus();
 return surface();
}
function initFocus(){
 const el=surface()?.querySelector('[data-safe]')||surface()?.querySelector('.closeX,button:not(:disabled),input:not(:disabled)');
 el?.focus({preventScroll:true});
}
function pop(focus=true){
 const item=stack.pop();if(!item)return;
 if(item.kind==='detail')inspect=null;
 if(item.kind==='editor')editor=null;
 if(item.kind==='original'){paper=null;broken=false}
 item.root.remove();
 if(layer())layer().root.inert=false;else appRoot.inert=false;
 if(focus){
  if(item.at?.isConnected)item.at.focus({preventScroll:true});
  else if(layer())initFocus();else if(list.selected)focusAt('detail:'+list.selected);
 }
}
function closeAll(){while(stack.length)pop(false);}
function closeTop(){
 if(writing)return;
 const top=layer();if(!top)return;
 if(top.kind==='editor')return protect(()=>pop());
 pop();top.onCancel?.();
}
function confirmAction(title,html,yes,callback,no='取消',danger=false,onCancel){
 push('ask',title,`${titleBar(title)}<div class="modalBody">${html}</div><div class="modalFoot">
 ${btn('close',no,'aux','data-safe')}${yes?btn('confirm',esc(yes),danger?'redBtn':'primary'):''}</div>`,onCancel);
 layer().accept=callback;
}
function protect(callback){
 if(writing)return;
 if(!editor?.dirty())return callback();
 confirmAction('放弃尚未保存的修改？','离开后，本次录入的题面、配图和答案修改将丢失。题库中已保存的题目不受影响。','放弃并离开',callback,'继续编辑',true);
}
function showOriginal(pages,page,pics=[],source=null){
 if(!pages.length)return;
 paper={pages,page:+page||pages[0],pics,source,zoom:100};
 push('original','教材原页');paintOriginal(true);
}
function paintOriginal(center){
 const r=paper,root=surface(),prior=root.querySelector('.aSheetScroll');
 const anchor=prior?[(prior.scrollLeft+prior.clientWidth/2)/(prior.firstElementChild?.offsetWidth||1),(prior.scrollTop+prior.clientHeight/2)/(prior.firstElementChild?.offsetHeight||1)]:null;
 const raw=r.source?.originalBox&&r.page===r.pages[0]?r.source.originalBox:null;
 const area=raw?{box:raw}:r.pics.find(p=>p.page===r.page&&p.box);
 root.innerHTML=`${titleBar('教材原页'+(r.source?' · '+r.source.title:''))}<div class="pageTools">
 ${btn('prevPage',icon('chevron-left',16),'aux','aria-label="上一页" '+(r.page===2?'disabled':''))}
 ${select('pageNo','教材原页',[2,3,4,5,6,7,8,9,10].map(n=>[n,'第 '+n+' 页　·　'+String(n+3).padStart(3,'0')+'.jpg']),r.page)}
 ${btn('nextPage',icon('chevron-right',16),'aux','aria-label="下一页" '+(r.page===10?'disabled':''))}
 <div class="scaleCtrl">${btn('smaller','−','','aria-label="缩小原页" '+(r.zoom===50?'disabled':''))}${btn('actual',r.zoom+'%','','aria-label="恢复比例"')}${btn('larger','+','','aria-label="放大原页" '+(r.zoom>=225?'disabled':''))}</div></div>
 <div class="aSheetScroll" tabindex="0" aria-label="教材原页滚动区">${broken?'<div class="blank"><h2>原页暂时无法读取</h2>'+btn('retryPage','重新加载','aux')+'</div>':
 `<div style="width:${r.zoom}%"><img alt="教材第 ${r.page} 页" src="${photo(r.page)}">${raw?`<span class="aBox sourceRange" style="left:${raw[0]}%;top:${raw[1]}%;width:${raw[2]}%;height:${raw[3]}%"></span>`:''}${r.pics.filter(p=>p.page===r.page&&p.box).map(p=>{
  const [x,y,w,h]=p.box;return `<span class="aBox" style="left:${x}%;top:${y}%;width:${w}%;height:${h}%" title="${esc(p.name)}"></span>`;
 }).join('')}</div>`}</div><div class="modalFoot"><span>题目出处</span>${r.pages.map(p=>btn('bookPage:'+p,'第 '+p+' 页','link',p===r.page?'aria-current="page"':'')).join('')}${raw?'<span class="qLegend">虚线为原题，实线为配图</span>':''}${btn('close','返回','aux')}</div>`;
 const sc=root.querySelector('.aSheetScroll'),im=sc.querySelector('img');
 if(im)im.onerror=()=>{if(im.isConnected&&paper===r){broken=true;paintOriginal(true)}};
 if(im)im.onload=()=>{
  if(!im.isConnected)return;
  const [x,y]=!center&&anchor?anchor:area?[(area.box[0]+area.box[2]/2)/100,(area.box[1]+area.box[3]/2)/100]:[.5,0];
  sc.scrollLeft=x*im.width-sc.clientWidth/2;sc.scrollTop=y*im.height-sc.clientHeight/2;
 };
 initFocus();
}
const topic=()=>bankItem(inspect.id);
const sourceTips={
 '教材原题':'对照教材原页，核对题干、小问和配图，再检查答案与解法及学生预览。',
 '系统生成':'请独立试做，核对条件是否充分、各问是否清楚，并检查生成目的。',
 '手工录入':'核对数字、单位和各问的作答项，再检查答案、解法与学生预览。',
 '外部原题':'核对原题、必要配图和作答项，确认答案与判据适用于这份题面。'
};
const jobLabel=()=>({working:'解析中',failed:'解析失败',uncertain:'进度待核对',checking:'核验待核对'}[pendingJob?.status]||'');
function policy(q){
 const job=pendingJob?.id===q.id?pendingJob.status:'';
 if(pictureBroken===q.id)return ['配图未加载','请重新读取，核对图片内容后再通过核验。',btn('retryPicture','重新读取')];
 if(job==='checking')return ['核验结果待核对','暂未收到通过核验的回执。请先查询本次请求的结果。',btn('checkJob','核对结果')];
 if(job==='working')return ['解析中','本次解析完成前保留原题，可关闭后再查看。',btn('checkJob','更新进度')];
 if(job==='uncertain')return ['进度待核对','连接已中断。请先查询本次解析结果。',btn('checkJob','重新连接')];
 if(job==='failed')return ['解析失败','原题已保留。请核对教材原件后重试。',btn('parse:'+q.id,'重新解析')];
 if(q.status==='已核验')return ['已核验','此题可供后续学习活动选用。题面、答案与依据均只读。',''];
 if(q.status==='已停用')return ['已停用','新活动不可选用，历史作答仍可回看。',''];
 const locked=q.locked?'题面已锁定，仅可补充答案、解法和判定依据。':'';
 if(q.status==='待完善')return ['核验前需补齐',gaps(q).join('。')+'。'+locked,btn('edit:'+q.id,'去完善')];
 return ['等待人工核验',sourceTips[q.source]+locked,''];
}
function picGroup(q,i){
 return q.pics.filter(p=>p.scope===i).map(pic=>`<figure class="aFigure">
 ${pictureBroken===q.id?`<div class="pictureProblem">配图未加载${btn('retryPicture','重新读取')}</div>`:clipHTML(pic)}
 <figcaption>${esc(pic.name)} · ${pic.role}${!pic.confirmed?' · 待确认':pic.role==='仅核原文'?' · 学生不可见':''} ${pic.page?btn('clip:'+pic.page,'查看原页'):''}</figcaption>
 </figure>`).join('');
}
function originRecord(q){
 if(!['系统生成','手工录入'].includes(q.source))return '';
 const t=q.trace,generated=q.source==='系统生成';
 return `<details class="qTrace"><summary>${generated?'查看生成依据':'查看录入记录'}</summary>
 ${!t?'<p>原记录未注明其他信息。</p>':`<dl class="aAnswers"><dt>${generated?'生成':'录入'}时间</dt><dd>${t.date}</dd>${generated?
  '<dt>出题任务</dt><dd>'+esc(t.task)+'</dd><dt>出题目的</dt><dd>'+esc(t.purpose)+'</dd><dt>首次核验</dt><dd>'+esc(t.review)+'</dd>':
  '<dt>录入人 ID</dt><dd>'+esc(t.author)+'</dd>'}</dl>`}</details>`;
}
function overview(q){
 const sourceLabel={'系统生成':'生成依据','外部原题':'收录信息','教材原题':'教材出处','手工录入':'录入信息'}[q.source];
 const source=`<div class="aSource"><b>${sourceLabel}</b>${q.pages.length?esc([q.chapter,pageName(q)].filter(Boolean).join(' · '))+btn('source:'+q.id,'对照原页'+icon('chevron-right',14)):esc(q.basis||q.source)}</div>`;
 const shared=picGroup(q,0);
 return `${source}${originRecord(q)}<div class="aContent${shared?' hasSide':''}"><div>${q.stem?`<div class="readingPart"><h3>公共题干</h3><p>${math(q.stem)}</p></div>`:''}${q.parts.map((part,i)=>`<div class="readingPart">
 <div class="partHead"><b>第 ${i+1} 问</b><small>${part.inputs.map(a=>a.kind).join('、')}${part.draw?' · 需作图':''}</small></div>
 <p>${math(part.prompt)}</p>
 ${part.inputs.filter(a=>['单选','多选'].includes(a.kind)).map(a=>'<div class="optionDisplay">'+a.options.map((s,j)=>'<span>'+String.fromCharCode(65+j)+'.　'+math(s)+'</span>').join('')+'</div>').join('')}
 ${picGroup(q,i+1)}</div>`).join('')}
 </div>${shared?`<section class="aSide"><h3>${q.parts.length>1?'共用配图':'题目配图'}</h3>${shared}</section>`:''}</div>
 ${q.note||q.basis&&q.pages.length?`<div class="aMeta"><b>备注</b>${esc([q.note,q.pages.length?q.basis:''].filter(Boolean).join(' · '))}</div>`:''}`;
}
function answers(q){
 const answer=a=>{
  const val=Array.isArray(a.answer)?a.answer:[a.answer];
  return val.filter(v=>v!==''&&v!=null).map(v=>['单选','多选'].includes(a.kind)?String.fromCharCode(65+a.options.indexOf(v))+'．'+math(v):math(v)).join('　')||'<span class="danger">待补答案</span>';
 };
 const proof=q.proof?.length?`<details class="qTrace"><summary>查看已核实判据</summary>
 <p>仅用于核对本版原题。补充答案后仍需人工核验。</p>${q.proof.map((p,i)=>`<b>第 ${i+1} 问</b><dl class="aAnswers"><dt>参考答案</dt><dd>${math(p.answer)}</dd><dt>判定依据</dt><dd>${math(p.basis)}</dd><dt>参考解法</dt><dd>${math(p.solution)}</dd></dl>`).join('')}</details>`:'';
 return proof+q.parts.map((p,i)=>`<section class="readingPart">
 <div class="partHead"><b>第 ${i+1} 问</b><small>${p.inputs.map(a=>a.kind).join('、')}</small></div><p>${math(p.prompt)}</p>
 <dl class="aAnswers"><dt>参考答案</dt><dd>${!p.inputs.length?'<span class="danger">请先补作答项</span>':''}${p.inputs.map((a,j)=>(p.inputs.length>1?esc(a.label||'作答项 '+(j+1))+'　':'')+answer(a)).join('<br>')}</dd>
 <dt>判定依据</dt><dd>${math(p.rubric)||'<span class="danger">待补判定依据</span>'}</dd>
 ${p.solutions.length?p.solutions.map((s,j)=>`<dt>参考解法${p.solutions.length>1?' '+(j+1):''}</dt><dd>${math(s)}${p.origins?.[j]?'　<small>'+esc(p.origins[j])+'</small>':''}</dd>`).join(''):'<dt>参考解法</dt><dd class="danger">待补参考解法</dd>'}${p.explanation?'<dt>补充说明</dt><dd>'+math(p.explanation)+'</dd>':''}</dl>
 </section>`).join('');
}
function showDetail(id,tab=0){
 list.selected=id;appRoot.querySelectorAll('[data-row]').forEach(row=>row.classList.toggle('marked',row.dataset.row===id));persist();rememberRoute();inspect={id,tab,attempt:{},scroll:[0,0,0]};
 push('detail',bankItem(id).title);
 paintDetail();
}
function paintDetail(restoreTab=false){
 const q=topic(),active=inspect.tab,where=matching().result;
 const i=where.indexOf(q),[h,text,action]=policy(q);
 const working=pendingJob?.id===q.id&&pendingJob.status!=='failed';
 const root=surface();root.setAttribute('aria-label',q.title);
 root.innerHTML=`<header class="detailTop"><div>${tag(q.status,tone[q.status])}<small>${q.source}　·　${questionType(q)}　·　${q.parts.length} 个小问</small>${xBtn()}</div>
 <h1>${esc(q.title)}</h1><div class="detailTabs" role="tablist" aria-label="题目详情">${['题目内容','答案与解法','学生预览'].map((t,n)=>btn('tab:'+n,t,'',`role="tab" aria-selected="${active===n}" aria-controls="inspectBody" tabindex="${active===n?0:-1}"`)).join('')}</div></header>
 <div class="modalBody inspectBody" id="inspectBody" role="tabpanel" tabindex="0">
 ${active!==2||working||pictureBroken===q.id?`<div class="inspectNotice ${working?'info':tone[q.status]}"><div><b>${h}</b><p>${esc(text)}</p></div>${action}</div>`:''}
 ${active===0?anchorImpact(q):''}${active===0?overview(q):active===1?answers(q):'<div id="preview"></div>'}</div>
 <div class="modalFoot inspectFoot">
 <div class="stepper">${btn('neighbor:-1',icon('chevron-left',16),'aux','aria-label="上一题" '+(i<=0?'disabled':''))}<span>${i+1} / ${where.length}</span>${btn('neighbor:1',icon('chevron-right',16),'aux','aria-label="下一题" '+(i<0||i===where.length-1?'disabled':''))}</div>
 ${q.status!=='已停用'&&!working?btn('retire:'+q.id,'停用','danger'):''}
 ${reparseable(q)&&!pendingJob?btn('parse:'+q.id,'重新解析'):''}
 <span class="spacer"></span>${editable(q)&&!working?btn('edit:'+q.id,editName(q),'aux')+btn('approve:'+q.id,'通过核验',active===2?'aux':'primary',q.status==='待完善'||gaps(q).length||pictureBroken===q.id?'disabled aria-label="通过核验，需先补齐材料"':''):btn('close','关闭','aux')}</div>`;
 if(active===2)BankPreview.mount($('#preview'),{item:q,state:inspect.attempt,confirm:(t,d,y,ok,no)=>confirmAction(t,esc(d),y,ok,'返回作答',false,no)});
 $('#inspectBody').scrollTop=inspect.scroll[active];
 if(restoreTab)root.querySelector('[aria-selected=true]').focus({preventScroll:true});else initFocus();
}
function switchTab(n){
 if(n===inspect.tab)return;
 inspect.scroll[inspect.tab]=$('#inspectBody').scrollTop;inspect.tab=n;paintDetail(true);
}
function neighbor(step){
 const all=matching().result,next=all[all.indexOf(topic())+step];
 if(!next)return;
 list.selected=next.id;list.page=Math.floor(all.indexOf(next)/list.size)+1;
 inspect={id:next.id,tab:inspect.tab,attempt:{},scroll:[0,0,0]};render();
 const target=$('[data-row="'+next.id+'"]');
 target?.scrollIntoView({block:'nearest'});
 layer().at=target?.querySelector('.rowTools button');paintDetail();
 const b=surface().querySelector('[data-act="neighbor:'+step+'"]');if(!b.disabled)b.focus({preventScroll:true});
}
function changeItem(q){
 if(q&&!editable(q))return;
 const host=push('editor',q?editName(q):'手工录题');
 editor=BankEditor.mount(host,{item:q?structuredClone(q):null,initialTab:q?.locked?1:q?.status==='待完善'?(q.missing||q.pics.some(p=>!p.confirmed)?2:q.parts.every(p=>p.inputs.length)?1:0):inspect?.tab===1?1:0,onCancel:closeTop,onSave:saveEdit,onPage:p=>showOriginal([Number(p)],p,q?.pics||[],q?.pages.includes(+p)?q:null)});
 editor?.focus?.();
}
function saveEdit(data){
 if(writing)return;
 const next=structuredClone(data),isNew=!next.id;
 if(isNew)Object.assign(next,{id:'entry'+Date.now(),source:'手工录入',pages:[],chapter:'',locked:false});
 next.status=gaps(next).length?'待完善':'待核验';
 if(failWrite){
  failWrite=false;
  return confirmAction('保存失败','题库尚未改变，录入的内容已保留。请继续编辑或重试保存。','重试保存',()=>saveEdit(data),'继续编辑');
 }
 if(stale===next.id&&!isNew)return conflict(next.id);
 const root=surface();writing=true;
 const save=root.querySelector('[data-ed=save]');if(save){save.textContent='正在保存…';save.disabled=true;}
 root.inert=true;
 savingTimer=setTimeout(()=>{
  writing=false;
  if(isNew)bank.unshift(next);else bank[bank.indexOf(bankItem(next.id))]=next;
  afterUpdate(next,(isNew?'已录入':'已保存')+'，'+next.status+'。');
 },380);
}
function anchorImpact(q){
 if(!q.references)return '';
 const rows=q.references.map(ref=>{
  const independent=ref.role==='I';
  const status=q.status==='已停用'?'暂停':'停用后暂停';
  const impact=independent?'独立基准 · '+status+'独立和迁移检测':'迁移基准 · '+status+' A 类迁移检测';
  const action=q.status!=='已停用'?'':ref.replaced?' · 已替换至新题版，原题仍停用':btn('replacement:'+ref.model,'核对替代题');
  return `<p>领域模型 v${ref.model} · 已知部分量和分率求整体量<br>${ref.replaced?'已恢复供题':impact}　${action}</p>`;
 });
 return '<h3>基准引用 · '+q.references.length+' 处</h3>'+rows.join('');
}
function openReplacement(model){
 const q=topic(),ref=q.references.find(x=>x.model===model);
 if(!ref||ref.replaced||q.status!=='已停用')return;
 AdminDesk.visit('anchors','binding',{model,role:ref.role,published:true,back:'返回原题'},result=>{
  if(result.bound===model){
   ref.replaced=true;
   persist();rememberRoute();
   paintDetail();
  }
 });
}
function afterUpdate(q,note){
 closeAll();list.selected=q.id;
 if(pendingJob?.id===q.id)pendingJob=null;
 const all=matching().result,index=all.indexOf(q);
 if(index!==-1)list.page=Math.floor(index/list.size)+1;
 render();
 if(index!==-1)focusAt('detail:'+q.id,true);
 else focusAt('state:'+list.status);
 toast(note+(index!==-1?'':'该题已不在当前筛选内。'));
}
function conflict(id){
 const q=bankItem(id);
 confirmAction('题目已更新','其他管理员已更新这道题，当前操作没有生效。重新读取后请核对最新内容。','读取最新题目',()=>{
  stale=false;closeAll();q.note='最新修订 · 已重新核对题面。';render();showDetail(id);
 },'返回查看');
}
function decide(act,id){
 const q=bankItem(id);
 if(q.status==='已停用'||pendingJob?.id===id&&pendingJob.status!=='failed'||act==='approve'&&(q.status!=='待核验'||pictureBroken===q.id||gaps(q).length)||act==='parse'&&!reparseable(q))return;
 const [title,detail,yes]={
  approve:['确认通过核验？','请确认题目内容、逐问答案与解法、学生预览均已核对。通过后可供后续学习活动选用，题目不可再修改。','通过核验'],
  retire:['停用这道题？','停用后，新活动将无法选用这道题。历史作答仍可回看。','确认停用'],
  parse:['重新解析教材原题？','将从教材原页重新提取题面、配图与解法，消耗模型额度。成功后需要重新核验，失败时保留原题。','重新解析']
 }[act];
 confirmAction(title,`<b>${esc(q.title)}</b><p>${detail}</p>${act==='retire'?anchorImpact(q):''}`,yes,()=>{
  if(stale===id)return conflict(id);
  if(act==='retire'&&scene==='retireFail'&&failWrite){
   failWrite=false;return confirmAction('停用失败','原题仍保留当前状态。检查后可重新发起停用。','重新检查',()=>decide('retire',id),'返回题目');
  }
  if(act==='approve'&&scene==='receipt'){
   pendingJob={id,status:'checking'};render();paintDetail();return;
  }
  if(act==='parse'){
   pendingJob={id,status:'working'};render();
   if(inspect)paintDetail();else showDetail(id);return;
  }
  q.status=act==='approve'?'已核验':'已停用';
  afterUpdate(q,act==='approve'?'已通过核验。':'题目已停用。');
  if(act==='retire'&&q.references)showDetail(q.id);
 },'取消',act==='retire');
}
function jobResult(){
 if(!pendingJob||pendingJob.id!==inspect?.id)return;
 if(pendingJob.status==='checking'){
  const q=topic();q.status='已核验';return afterUpdate(q,'已核实原请求，题目已通过核验。');
 }
 if(pendingJob.status==='uncertain')pendingJob.status='working';
 else{
  const q=topic();
  if(q.id==='picgap')q.pics.forEach(p=>p.confirmed=true);
  q.note='本次已从教材原页重新解析，请重新核验。';q.status=gaps(q).length?'待完善':'待核验';
  pendingJob=null;
  if(!matching().result.includes(q))list.status=states.indexOf(q.status);
  toast('重新解析完成，请核对新结果。');
 }
 render();paintDetail();
}
