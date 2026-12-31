// 本地样板间只传本次操作的上下文。返回时保留来源页的筛选、滚动和暂存。
const AdminDesk=(()=>{
 const params=new URLSearchParams(location.search);
 const origin=JSON.parse(params.get('handoff')||'{}');
 const categories=['教材核对','领域模型核对','基准题处理','题库完善与核验','错题归属审核','操作核对与异常处理'];
 const board=document.querySelector('#board');
 let leave=next=>next(),results={},child;
 function dialog(name,css){
  const d=document.createElement('dialog');
  d.className='deskDialog '+css;
  d.setAttribute('aria-label',name);
  board.append(d);
  d.onclose=()=>d.remove();
  d.addEventListener('keydown',event=>event.stopPropagation());
  d.showModal();
  return d;
 }
 function button(text,onClick,cls=''){
  const b=document.createElement('button');
  b.type='button';b.textContent=text;b.className=cls;b.onclick=onClick;
  return b;
 }
 function visit(area,scene,context={},onReturn=()=>{}){
  if(child)return;
  const d=dialog('关联页面','deskPage'),frame=document.createElement('iframe');
  const url=new URL('../admin-'+area+'/index.html',location.href);
  url.searchParams.set('pure','');
  url.searchParams.set('scene',scene);
  url.searchParams.set('handoff',JSON.stringify({...context,back:context.back||'返回来源'}));
  frame.title=context.back||'关联页面';
  frame.src=url.href;
  d.oncancel=e=>e.preventDefault();
  d.append(frame);
  child={frame,close(data){child=null;d.close();onReturn(data)}};
 }
 function back(){
  leave(()=>parent.postMessage({deskReturn:results},'*'));
 }
 window.addEventListener('message',e=>{
  if(child&&e.source===child.frame.contentWindow&&e.data?.deskReturn)child.close(e.data.deskReturn);
 });
 const jobs=origin.jobs||[];
 function linkedInbox(){
  inbox(jobs.map(j=>({group:5,count:1,label:j.label,open:()=>{
   leave(()=>parent.postMessage({deskReturn:{job:j.id}},'*'));
  }})));
 }
 function account(){
  const d=dialog('管理员账号','deskUser');
  const title=document.createElement('h2');
  title.textContent='管理员账号';
  const cancel=button('关闭',()=>d.close());
  const logout=button('退出登录',()=>{
   title.textContent='退出管理端？';
   cancel.textContent='暂不退出';
   logout.textContent='确认退出';
   logout.onclick=()=>{
    d.close();
    leave(()=>{location.href='../admin-entry/index.html?pure&scene=login'});
   };
   cancel.focus();
  },'danger');
  d.append(title,cancel,logout);
  cancel.focus();
 }
 function inbox(rows){
  const d=dialog('待处理事项','deskInbox');
  const title=document.createElement('h2');
  title.textContent='待处理事项';
  const close=button('关闭',()=>d.close());
  title.append(close);d.append(title);
  if(!rows.length)d.append('当前没有待处理事项。');
  categories.forEach((label,i)=>{
   const group=rows.filter(r=>r.group===i);
   const h=document.createElement('h3');
   h.textContent=label+'　'+group.reduce((sum,r)=>sum+r.count,0);
   d.append(h);
   for(const r of group)d.append(button(r.label,()=>{d.close();r.open()},'deskTask'));
  });
  close.focus();
 }
 const user=()=>`<button class="deskUserBtn" aria-label="管理员账号" data-desk="account">${icon('user-round',17)}<span>管理员</span>${icon('chevron-down',14)}</button>`;
 const returnLink=()=>origin.back?`<button data-desk="back" class="deskBack">${icon('chevron-left',16)}${String(origin.back).replaceAll("&","&amp;").replaceAll("<","&lt;")}</button>`:'';
 document.addEventListener('click',e=>{
  const action=e.target.closest('[data-desk]')?.dataset.desk;
  if(!action)return;
  e.stopPropagation();
  if(action==='back')back();
  if(action==='account')account();
 },true);
 return {origin,visit,jobs,linkedInbox,user,returnLink,back,inbox,account,protect(fn){leave=fn},update(data){Object.assign(results,data)}};
})();
