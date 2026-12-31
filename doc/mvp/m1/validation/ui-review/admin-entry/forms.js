// 逐页评审使用本地示例。只有已提交、待核对的领域请求允许跨刷新恢复。
window.forms=(()=>{
 const key='deermind.review.forms.1';
 const layer=()=>document.getElementById('formLayer');
 const $=s=>layer().querySelector(s);
 const esc=v=>String(v??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
 const button=(id,label,style='')=>`<button type="${id==='submit'?'submit':'button'}" data-form="${id}" class="${style}">${label}</button>`;
 const closeIcon='<button type="button" data-form="cancel" aria-label="关闭" class="fm-close"><svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="m3 3 10 10M13 3 3 13" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg></button>';
 let current=null,receipt=null,opener=null,timer;
 try{
  const obj=JSON.parse(sessionStorage.getItem(key));
  if(typeof obj?.id==='string'&&typeof obj.values?.name==='string'&&typeof obj.values.note==='string')receipt=obj;
 }catch{}
 function remember(obj){
  receipt=obj;
  try{
   if(receipt&&receipt.mode!=='blocked')sessionStorage.setItem(key,JSON.stringify(receipt));
   else sessionStorage.removeItem(key);
  }catch{if(receipt)receipt.mode='blocked'}
 }
 function finish(){
  clearTimeout(timer);
  current=null;
  layer().replaceChildren();
  document.getElementById('base').inert=false;
  if(opener?.dataset.do&&!opener.isConnected)opener=document.querySelector('#base [data-do="'+CSS.escape(opener.dataset.do)+'"]');
  opener?.focus({preventScroll:true});
  opener=null;
 }
 function focus(selector){
  const node=$(selector);
  if(!node)return;
  node.focus({preventScroll:true});
  node.scrollIntoView({block:'nearest'});
 }
 function changed(){
  if(!current||current.remove)return false;
  if(current.request)return current.mode==='blocked';
  return Object.entries(current.initial).some(([k,v])=>current.values[k]!==v);
 }
 function stay(){
  const {returnFocus}=current;
  current.leave=null;
  $('#fmConfirm').remove();
  $('#fmEditor').hidden=false;
  returnFocus.focus({preventScroll:true});
 }
 function guard(next=()=>{}){
  if(!current)return next();
  if(current.busy||current.leave)return;
  if(!changed()){finish();return next()}
  const request=current.request;
  current.leave=next;
  current.returnFocus=layer().contains(document.activeElement)?document.activeElement:$('#formName');
  $('#fmEditor').hidden=true;
  const title=request?'离开前先核对保存结果？':'放弃未保存的修改？';
  const explain=request?'浏览器无法暂存这次请求。离开后可能无法找回请求编号。已经发出的创建请求不会被撤销。':
   `离开后，本次${current.target}表单中的修改会丢失。${current.record?'已保存的课程保持不变。':'本次填写的内容还没有提交。'}`;
  layer().insertAdjacentHTML('beforeend',`<div id="fmConfirm" role="alertdialog" aria-modal="true" aria-labelledby="fmGuardTitle" aria-describedby="fmReason" class="fm-panel fm-small">
   <div class="fm-head"><h2 id="fmGuardTitle">${title}</h2></div><div class="fm-body"><p id="fmReason">${explain}</p></div>
   <div class="fm-foot">${button('stay',request?'留下核对':'继续编辑','fm-primary')}${button('discard',request?'仍要离开':'放弃并离开')}</div></div>`);
  focus('[data-form=stay]');
 }
 function field(name,label,hint,example,area=false){
  const id='form'+name[0].toUpperCase()+name.slice(1);
  const max=name==='note'?500:(name==='name'&&current.kind==='course'?120:0);
  const attr=`id="${id}" name="${name}" placeholder="${example}"${current.request?' readonly':''}${max?' maxlength="'+max+'"':''}${name==='name'?' required aria-describedby="fmNameError"':''}`;
  const value=esc(current.values[name]);
  const count=max?`<span class="fm-count"><span id="${id}Length">${current.values[name].length}</span> / ${max}</span>`:'';
  return `<div><label for="${id}">${label}<span>${hint}</span>${count}</label>
   ${area?`<textarea ${attr}>${value}</textarea>`:`<input ${attr} value="${value}" autocomplete="off">`}
   ${name==='name'?'<div role="alert" class="fm-error" id="fmNameError"></div>':''}</div>`;
 }
 function restriction(){
  const {record,target}=current;
  if(target==='领域'){
   const count=app.courses.filter(c=>c.domainId===record.id).length;
   return count?`该领域下还有 ${count} 门课程。请先处理关联课程，再删除空领域。`:'';
  }
  return record.book?`课程已绑定「${record.book}」，无法删除。请先处理绑定的教材。`:'';
 }
 function draw(){
  const {record,kind,target,mode,remove,request,error,status}=current;
  const book=mode==='fromBook',course=kind==='course';
  const title=remove?'删除'+target:request?'核对领域保存':course?(record?'编辑课程':'创建课程'):book?'新建所属领域':'新建领域';
  const submit=remove?'删除'+target:course?(record?'保存修改':'创建课程'):book?'创建并选用':'保存领域';
  const stop=remove&&(error||restriction());
  let body='',actions='',start='';
  if(remove){
   body=`<div class="fm-record"><strong>${esc(record.name)}</strong><span class="fm-meta">${target} ID　${esc(record.id)}</span></div>`+
    (stop?`<p class="fm-status" role="alert">${esc(stop)}</p>`:`<p>删除后，${target}将从${target==='课程'?'所属领域的课程':'领域'}列表移除。其他${target}不受影响，当前页面无法撤销。</p>`);
   actions=button('cancel',stop?'返回列表':'取消')+(stop?'':button('submit',submit,'fm-danger'));
   start='[data-form=cancel]:not(.fm-close)';
  }else{
   if(course)body=`<p class="fm-meta">所属领域　<strong>${esc(app.domains.find(d=>d.id===current.domainId)?.name)}</strong></p>`;
   if(request)body+=`<div class="fm-status" role="status">${esc(status)}${mode==='blocked'?'<br>浏览器无法暂存请求，请在刷新或离开前核对。':''}</div><div class="fm-meta">原请求编号　${esc(request.id)}</div>`;
   body+=field('name',target+'名称','必填',course?'例如，六年级数学上册':'例如，小学数学')+field('note','备注','选填','补充说明，便于管理时辨认',true);
   if(book)body+=field('coverage','覆盖范围','选填','例如，六年级上册')+field('description','领域说明','选填','说明这个领域包含的学习内容',true);
   if(error)body+=`<p class="fm-status" role="alert">${esc(error)}</p>`;
   if(request){
    actions=button('cancel','关闭')+button('check','查询保存结果',request.retry?'':'fm-primary')+(request.retry?button('retry','用原请求重试','fm-primary'):'');
    start='[data-form=check]';
   }else{
    actions=button('cancel','取消')+button('submit',submit,'fm-primary');
    start='#formName';
   }
  }
  layer().innerHTML=`<form id="fmEditor" role="dialog" aria-modal="true" aria-labelledby="fmTitle" class="fm-panel${remove?' fm-small':''}" novalidate>
   <div class="fm-head"><h2 id="fmTitle">${title}</h2>${closeIcon}</div>
   <div class="fm-body">${body}<p role="status" id="fmProgress"></p></div>
   <div class="fm-foot">${actions}</div></form>`;
  focus(start);
 }
 function open(kind,record=null,mode=''){
  if(current)return;
  if(kind==='domain'&&receipt)return restore();
  if(mode==='pending'){
   remember({id:crypto.randomUUID(),mode:'pending',values:{name:'小学科学 · 探究实践',note:'用于六年级实验与观察活动'}});app.render();return restore();
  }
  const values={name:record?.name||'',note:record?.note||''};
  if(mode==='fromBook')Object.assign(values,{coverage:'',description:''});
  begin(kind,record,mode,values);
 }
 function restore(){
  if(!receipt||current)return;
  begin('domain',null,receipt.mode,receipt.values,receipt);
 }
 function begin(kind,record,mode,values,request=null){
  opener=document.activeElement;
  current={kind,record,mode,domainId:app.domainId,request,initial:{...values},values:{...values},target:kind.toLowerCase().includes('course')?'课程':'领域',remove:kind.startsWith('delete'),status:request?'上次创建请求的结果尚未确认。请先查询原请求。':''};
  document.getElementById('base').inert=true;
  draw();
 }

 function invalid(text){
  $('#fmNameError').textContent=text;
  $('#formName').setAttribute('aria-invalid','true');
  focus('#formName');
 }
 function duplicate(){
  const {kind,values,record,domainId}=current;
  return (kind==='domain'?app.domains:app.courses).some(r=>r.id!==record?.id&&r.name===values.name.trim()&&(kind==='domain'||r.domainId===domainId));
 }
 function wait(action,label,next){
  current.busy=true;
  const btn=$('[data-form="'+action+'"]');
  btn.textContent=label;
  $('#fmEditor').setAttribute('aria-busy','true');
  $('#fmProgress').textContent=label;
  layer().querySelectorAll('input,textarea,button').forEach(el=>el.disabled=true);
  timer=setTimeout(()=>{current.busy=false;next()},500);
 }
 function save(){
  const {kind,target,remove,values,mode,record}=current;
  if(remove){
   if(restriction()||current.error)return;
   return wait('submit','正在删除…',()=>{
    const items=target==='领域'?app.domains:app.courses;
    const index=items.findIndex(r=>r.id===record.id);
    if(index<0||mode==='conflict'||restriction()){
     current.error=restriction()||(index<0?'对象已不存在，请返回列表重新读取。':target==='领域'?'其他管理员刚在此领域创建了课程。本次删除未执行，请返回列表核对。':'此课程刚绑定了教材。本次删除未执行，请返回列表核对。');
     return draw();
    }
    items.splice(index,1);finish();app.saved(kind,record,mode);
   });
  }
  if(!values.name.trim())return invalid('请填写'+target+'名称。');
  if(duplicate())return invalid('已有同名'+target+'，请换一个名称。');
  if(kind==='domain'){
   const request={id:crypto.randomUUID(),mode,values:{...values}};
   current.request=request;
   remember(request);
   current.mode=request.mode;
  }
  wait('submit','正在保存…',()=>{
   if(mode==='fail'&&!current.tried){
    current.tried=true;
    if(kind==='domain'){remember(null);current.request=null}
    current.error='本次保存未成功，填写的内容已保留。请检查后再次保存。';
    return draw();
   }
   if(['lost','missing','blocked'].includes(current.mode)){
    current.status='创建请求已发出，暂时没有收到保存结果。请核对后再操作。';
    app.render();return draw();
   }
   commit();
  });
 }
 function commit(){
  const {kind,mode,record,values,domainId}=current;
  if(duplicate()){
   current.request=null;
   if(kind==='domain')remember(null);
   app.render();draw();return invalid('已有同名'+current.target+'，请换一个名称。');
  }
  const date=new Date();
  const localTime=new Date(date.getTime()-date.getTimezoneOffset()*60000).toISOString().slice(0,16).replace('T',' ');
  const row=record||{id:crypto.randomUUID(),date:localTime};
  for(const [name,v] of Object.entries(values))row[name]=v.trim();
  if(kind==='domain'){
   remember(null);
   app.domains.unshift(row);
  }else if(!record){
   Object.assign(row,{domainId,book:''});
   app.courses.unshift(row);
  }
  finish();app.saved(kind,row,mode);
 }
 function check(){
  const r=current.request;
  wait('check','正在核对…',()=>{
   r.lookups=(r.lookups||0)+1;
   if(r.mode==='missing'){
    r.retry=true;
    current.status='未查到保存记录。可继续查询，或用原请求重试。';
   }else if(r.mode==='lost'&&r.lookups<=2){
    current.status=r.lookups===1?'暂时无法查询结果。请检查连接，再核对原请求。':'请求仍在处理中，请稍后再查。';
   }else return commit();
   remember(r);draw();
  });
 }
 function action(id){
  if(!current||current.busy)return;
  if(id==='stay')return stay();
  if(id==='discard'){
   const next=current.leave;finish();next();return;
  }
  if(id==='cancel')return guard();
  if(id==='check'&&current.request)return check();
  if(id==='retry'&&current.request?.retry)return wait('retry','正在重试…',commit);
  if(id==='submit'&&!current.request)save();
 }
 function reset(keepReceipt=false){
  if(current)finish();
  if(!keepReceipt)remember(null);
 }
 layer().addEventListener('click',e=>{
  const b=e.target.closest('[data-form]');
  if(b&&b.type!=='submit')action(b.dataset.form);
 });
 layer().addEventListener('submit',e=>{e.preventDefault();action('submit')});
 layer().addEventListener('input',e=>{
  const field=e.target;
  current.values[field.name]=field.value;
  const count=$('#'+field.id+'Length');
  if(count)count.textContent=field.value.length;
  if(field.name==='name'){
   $('#fmNameError').textContent='';
   field.removeAttribute('aria-invalid');
  }
 });
 document.addEventListener('keydown',e=>{
  if(!current||e.isComposing)return;
  if(e.key==='Escape'){
   e.preventDefault();e.stopImmediatePropagation();
   if(current.leave)stay();else guard();
  }
  if(e.key==='Tab'){
   const list=[...layer().querySelectorAll('input,textarea,button')].filter(e=>e.offsetWidth&&!e.disabled);
   const next=e.shiftKey?list.at(-1):list[0],edge=e.shiftKey?list[0]:list.at(-1);
   if(!list.includes(e.target)||e.target===edge){e.preventDefault();next?.focus()}
  }
 },true);
 window.addEventListener('beforeunload',e=>{
  if(changed()||current?.busy&&!current.request){e.preventDefault();e.returnValue=''}
 });
 return {open,restore,reset,guard,active:()=>!!current,pending:()=>!!receipt};
})();

