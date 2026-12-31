// A13 评审用。只取本地文件元数据，上传、收据和阅读器页数均为模拟。
window.intake=(()=>{
 const layer=document.getElementById('importLayer'),base=document.getElementById('base');
 const $=s=>layer.querySelector(s);
 const esc=v=>String(v).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
 const control=(id,label,attr='')=>`<button type="button" data-import="${id}" ${attr}>${label}</button>`;
 const MiB=1024**2,limits={'image/jpeg':32,'image/png':32,'application/pdf':512};
 const size=n=>n>=MiB?+(n/MiB).toFixed(2)+' MiB':n>=1024?Math.ceil(n/1024)+' KiB':n+' B';
 const imageSizes=[127993,95279,130040,127804,108160,141510,151473,129014,120214];
 const photo=n=>({name:`${String(n).padStart(3,'0')}.jpg`,type:'image/jpeg',size:imageSizes[(n-5)%9],pages:1,photo:2+(n-5)%9});
 const pdf=(name,mb)=>({name,type:'application/pdf',size:mb*MiB,pages:3,photo:2});
 function example(mode){
  switch(mode){
   case 'pick':return [];
   case 'partial':return [5,6,7,8].map(photo);
   case 'badFile':return [photo(5),{...photo(6),name:'讲义.docx',type:'application/msword'},photo(7)];
   case 'importLimit':return [512,512,512,512,1].map((mb,i)=>pdf(`讲义-${i+1}.pdf`,mb));
   case 'importLong':return [pdf('第一部分 · 分数除法例题与练习.pdf',14),...Array.from({length:29},(_,i)=>photo(i+5))];
   default:return [6,5,7].map(photo);
  }
 }
 function issue(file){
  if(!Object.hasOwn(limits,file.type))return '格式不支持，请换成 JPEG、PNG 或 PDF。';
  if(file.size===0)return '文件为空，请重新选择。';
  if(!file.name.trim()||[...file.name.trim()].length>512)return '文件名须为 1 至 512 个字符。';
  if(file.size>limits[file.type]*MiB)return `超过单份 ${limits[file.type]} MiB，请压缩后重选。`;
  return '';
 }
 function invalid(files){
  if(files.length>600)return `本次选择了 ${files.length} 份，超过 600 份。请移除多余文件或重新选择。`;
  if(files.reduce((n,f)=>n+f.size,0)>2048*MiB)return '总量超过 2 GiB，请移除部分文件或压缩后重选。';
  const i=files.findIndex(issue);
  return i<0?'':`第 ${i+1} 份文件无法导入，请移除或重选。`;
 }
 let state=null,timer;
 const pending=()=>Boolean(demo.receipt);
 const active=()=>Boolean(state);
 const wouldLose=()=>state?.request?demo.recoverable===false:Boolean(state?.files.length);
 function focus(node){
  node?.focus({preventScroll:true});
  node?.scrollIntoView({block:'nearest',inline:'nearest'});
 }
 function stop(){
  clearTimeout(timer);
  if(!state)return;
  state=null;
  layer.replaceChildren();
  base.inert=false;
 }
 function close(){
  const opener=state.opener;
  stop();
  const button=opener?.isConnected&&opener!==document.body?opener:base.querySelector(`[data-cmd="${CSS.escape(opener?.dataset.cmd||'')}"]:enabled`);
  (button||base.querySelector('[data-cmd=resume]')||base.querySelector('#workArea'))?.focus({preventScroll:true});
 }
 function guard(next=()=>{}){
  if(!state)return next();
  if(state.busy||state.leave)return;
  if(!wouldLose()){close();return next()}
  state.leave=next;
  const uncertain=Boolean(state.request);
  state.returnFocus=layer.contains(document.activeElement)?document.activeElement:$(uncertain?'[data-import=check]':'[data-import=pick]');
  const warning=uncertain?'浏览器无法暂存本次请求。离开不会撤销登记，刷新或关闭浏览器后可能无法再核对。':
   `离开后，已选的 ${state.files.length} 份文件和排序不会保留。教材仍与课程绑定，原文件不受影响。`;
  $('#intakePanel').hidden=true;
  layer.insertAdjacentHTML('beforeend',`<section role="alertdialog" aria-modal="true" aria-labelledby="intakeLeave" aria-describedby="intakeReason" class="in-panel in-small">
   <header><h2 id="intakeLeave">${uncertain?'离开前先核对登记结果？':'放弃本次导入？'}</h2></header>
   <p id="intakeReason">${warning}</p>
   <footer>${control('keep',uncertain?'留在这里核对':'继续编辑','class="in-primary"')}${control('discard',uncertain?'仍要离开':'放弃并离开')}</footer>
  </section>`);
  focus($('[data-import=keep]'));
 }
 function keep(){
  state.leave=null;
  $('.in-small').remove();
  $('#intakePanel').hidden=false;
  focus(state.returnFocus);
 }
 function fileRow(file,i){
  const problem=issue(file),label=esc(file.name);
  const move=(id,text,disabled)=>control(id,text,`aria-label="${text} ${label}" ${disabled?'disabled':''}`);
  const thumbnail=file.local||problem||file.type==='application/pdf'?icon('file-text',20):
    `<img width="36" height="48" alt="" loading="lazy" src="${esc(demo.photo(file.photo))}">`;
  return `<li data-index="${i}">
   <span class="in-index">${i+1}</span><span class="in-img">${thumbnail}</span>
   <div class="in-file"><strong>${label}</strong>
    ${problem?`<div class="in-error" tabindex="-1" aria-label="${label}，${problem}">${problem}</div>`:`<div class="in-meta">${size(file.size)}${file.local?'':` · ${file.pages} 页`}</div>`}</div>
   ${state.request?'':`<div class="in-sort">${move('up','上移',!i)}${move('down','下移',i===state.files.length-1)}${move('remove','移除')}</div>`}</li>`;
 }
 const notices={
  lost:'原件已上传，尚未收到登记结果。可以稍后核对本次请求，无需再次上传。',
  offline:'暂时无法查询登记结果。请检查网络，恢复连接后继续核对。',
  waiting:'原件正在登记。请稍后继续核对本次请求。'
 };
 function draw(){
  const {files,request,error}=state;
  const blocked=request&&wouldLose();
  const count=files.length,problem=invalid(files),local=files.some(f=>f.local);
  const pick=control('pick',count?'重新选择全部文件':'选择教材文件');
  const pages=local||problem?'':` · 共 ${files.reduce((n,f)=>n+f.pages,0)} 页`;
  const info=count?`<strong>${count} 份文件</strong> · ${size(files.reduce((n,f)=>n+f.size,0))}${pages}`:'尚未选择文件';
  const explanation=local?'仅演示文件排序和导入，不上传或解析内容。页数与预览为示例。':
     request?'已按以下顺序提交，核对期间不能修改。':
     count?'按列表顺序导入，PDF 内页不变。导入后无法追加或调序。':'请一次选齐教材原件。导入后无法追加或调整顺序。';
  layer.innerHTML=`<section id="intakePanel" class="in-panel" role="dialog" aria-modal="true" aria-labelledby="intakeTitle" aria-describedby="intakeBook" tabindex="-1">
   <header><h2 id="intakeTitle">${request?'核对原件登记':'导入原件'}</h2>
    ${control('close',icon('x',16),'aria-label="关闭" class="in-close"')}</header>
   <div class="in-body">
    <div id="intakeBook"><span class="in-meta">教材</span><strong>${esc(state.title)}</strong></div>
    ${request?`<div class="in-status" role="status">${blocked&&request.stage==='lost'?'原件已上传，尚未收到登记结果。':notices[request.stage]}${blocked?'<br>浏览器无法暂存请求，请在离开前核对。':''}</div>
     <div class="in-meta">原请求编号　${esc(request.id)}</div>`:
     `<div class="in-meta" id="intakeLimits">JPEG、PNG 每份最多 32 MiB，PDF 每份最多 512 MiB。每次最多 600 份，总量不超过 2 GiB。</div>
     <input id="intakeFiles" aria-label="教材文件" aria-describedby="intakeLimits" type="file" accept="application/pdf,image/png,image/jpeg" multiple hidden>`}
    ${error||problem?`<div role="alert" class="in-fail">${esc(error||problem)}</div>`:''}
    ${count?`<div class="in-tools"><div>${info}<div class="in-meta">${explanation}</div></div>${request?'':pick}</div>
     <ol aria-label="原件顺序">${files.map(fileRow).join('')}</ol>`:
     `<div class="in-empty">${icon('files',28)}<strong>${info}</strong><span class="in-meta">${explanation}</span>
     <div>${pick}${control('sample','填入示例','class="in-link"')}</div></div>`}
   </div>
   <div class="in-run" role="status" aria-live="polite"></div>
   <footer>${control('cancel',blocked?'关闭':request?'稍后核对':'取消')}
    ${request?control('check','核对登记结果','class="in-primary"'):control('submit',error?'重试导入':'导入原件',`class="in-primary" ${!count||problem?'disabled':''}`)}
   </footer>
  </section>`;
  const firstInvalid=$('li .in-error');
  focus(firstInvalid||$(request?'[data-import=check]':'[data-import=pick]'));
 }
 function begin(mode,request=null){
  const book=demo.book();
  if(!book||book.files.length||request&&request.bookId!==book.id){
   demo.toast('请先核对所属教材及原件状态。');return;
  }
  state={title:book.title,bookId:book.id,opener:document.activeElement,mode,request,files:request?.files||example(mode)};
  base.inert=true;
  draw();
 }
 function restore(){
  if(!state&&pending())begin('importLost',demo.receipt);
 }
 function open(mode='pick'){
  if(state)return;
  if(pending())restore();
  else begin(mode);
 }
 function reorder(id,i){
  const {files}=state;
  const pos=id==='up'?i-1:id==='down'?i+1:i;
  if(pos<0||pos>=files.length)return;
  const [file]=files.splice(i,1);
  if(id!=='remove')files.splice(pos,0,file);
  state.error='';
  const y=$('.in-body').scrollTop;
  draw();
  const row=$(`li[data-index="${Math.min(pos,files.length-1)}"]`);
  if(row){
   $('.in-body').scrollTop=y;
   focus(row.querySelector(`[data-import=${id}]:enabled`)||row.querySelector('button:enabled'));
  }
 }
 function deliver(files,failed=[]){
  if(state.request)demo.receipt=null;
  close();
  demo.imported(files,failed);
 }
 function fail(reason){
  state.busy=false;
  state.error=reason;
  state.mode='import';
  draw();
 }
 function register(){
  const {mode,files,bookId}=state;
  if(demo.book()?.id!==bookId||demo.book().files.length){
   close();demo.toast('教材或原件已变更，本次导入已停止。');return;
  }
  if(mode==='importFail')return fail('本次登记已被拒绝，上传凭据已失效。尚未导入原件，可以重新上传并登记。');
  if(mode==='partial'){
   const failed=[],ok=[];
   for(const f of files){
    if(f.name==='006.jpg')failed.push(f.name+'（上传失败）');
    else if(f.name==='007.jpg')failed.push(f.name+'（收据无效，未登记）');
    else ok.push(f);
   }
   if(!ok.length)return fail('本次没有成功登记的原件。'+failed.join('、')+'。请重试。');
   return deliver(ok,failed);
  }
  if(mode==='importLost'||mode==='importBlocked'){
   state.busy=false;
   state.request={id:crypto.randomUUID(),bookId,files,stage:'lost'};
   demo.receipt=state.request;
   return draw();
  }
  deliver(files);
 }
 function busy(label){
  state.busy=true;
  $('.in-run').textContent=label;
  $('#intakePanel').focus({preventScroll:true});
  layer.querySelectorAll('button,input').forEach(b=>b.disabled=true);
 }
 function submit(){
  if(pending()||!state.files.length||invalid(state.files))return;
  const count=state.files.length;
  let at=1;
  busy(`正在上传 1 / ${count}`);
  function step(){
   if(at<count){
    at=Math.min(count,at+Math.ceil(count/8));
    $('.in-run').textContent=`正在上传 ${at} / ${count}`;
    timer=setTimeout(step,250);
    return;
   }
   if(state.mode==='uploadFail')return fail('网络中断，全部文件上传失败，尚未发起登记。请检查网络后重试。');
   $('.in-run').textContent='上传已结束，正在登记原件…';
   timer=setTimeout(register,440);
  }
  timer=setTimeout(step,250);
 }
 function check(){
  const {request}=state;
  if(!request||request.id!==demo.receipt?.id||demo.book()?.id!==request.bookId){
   close();demo.toast('待核对请求已变化，请重新打开所属教材。');return;
  }
  busy('正在查询本次登记结果…');
  timer=setTimeout(()=>{
   if(request.stage==='waiting')return deliver(request.files);
   state.request={...request,stage:request.stage==='lost'?'offline':'waiting'};
   demo.receipt=state.request;
   state.busy=false;
   draw();
  },420);
 }
 layer.addEventListener('error',e=>{
  if(e.target.matches?.('.in-img img'))e.target.parentElement.innerHTML=icon('file-text',20);
 },true);
 layer.addEventListener('change',e=>{
  if(e.target.id!=='intakeFiles'||!e.target.files.length||state.busy||state.request)return;
  state.files=Array.from(e.target.files,({name,size,type},i)=>({name,size,type,local:true,pages:1,photo:i%9+2}));
  state.error='';
  draw();
 });
 layer.addEventListener('click',e=>{
  const btn=e.target.closest('button[data-import]');
  if(!btn||btn.disabled||!state||state.busy)return;
  const id=btn.dataset.import;
  if(id==='keep')return keep();
  if(id==='discard'){const next=state.leave;close();return next()}
  if(id==='cancel'||id==='close')return guard();
  if(id==='check')return check();
  if(state.request)return;
  if(id==='submit')return submit();
  if(id==='pick')return $('#intakeFiles').click();
  if(id==='sample'){state.files=example('import');state.error='';return draw()}
  reorder(id,Number(btn.closest('li').dataset.index));
 });
 layer.addEventListener('keydown',e=>{
  if(!state)return;
  if(e.key==='Escape'){
   e.preventDefault();e.stopPropagation();
   if(state.leave)keep();else guard();
  }
  if(e.key==='Tab'){
   const keys=[...layer.querySelectorAll('button:enabled')].filter(b=>b.getClientRects().length);
   if(!keys.length){e.preventDefault();return}
   if(document.activeElement===(e.shiftKey?keys[0]:keys.at(-1))){
    e.preventDefault();focus(e.shiftKey?keys.at(-1):keys[0]);
   }
  }
 });
 window.addEventListener('beforeunload',e=>{
  if(wouldLose()){e.preventDefault();e.returnValue=''}
 });
 return {open,stop,active,guard,pending,restore};
})();
