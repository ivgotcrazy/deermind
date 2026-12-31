// 逐页样板共用同一份空间名称、版本和账号操作。各页沿用自己的弹层和离开保护。
const studentNav=(()=>{
 const primary='第一单元 · 分数除法';
 const version=name=>name===primary?2:1;
 function spaceLabel(name){
  const [unit,topic]=name.split(' · ');
  return `<span><span>${unit} · </span>${topic}</span><b>采用版本 v${name===primary?3:1}</b>`;
 }
 function title(name){
  return name+' · 采用版本 v'+(name===primary?3:1)+' · 目标修订 v'+version(name);
 }
 function head(i,mode,space=primary){
  const box=document.createElement('div');
  box.innerHTML=mode==='room'?header(i):masthead(i);
  const course=box.querySelector('.course');
  course.querySelector('span').innerHTML=spaceLabel(space);
  course.setAttribute('aria-label','我的学习空间，当前为'+title(space));
  if(mode!=='room'){
   const user=box.querySelector('.mast>svg');
   user.outerHTML=`<button class="avatar-button" aria-label="账号" data-do="popover:user">${user.outerHTML}</button>`;
   const button=document.createElement('button');
   button.className='course';button.dataset.do='popover:space';
   button.setAttribute('aria-label',course.getAttribute('aria-label'));
   button.innerHTML=course.innerHTML;course.replaceWith(button);
   box.querySelectorAll('.links span').forEach((node,j)=>{
    node.tabIndex=0;node.setAttribute('role','button');
    node.dataset.do='nav:'+node.textContent;
    if(i===j)node.setAttribute('aria-current','page');
   });
  }
  return box.innerHTML;
 }
 function page(group,scene){
  const params=new URLSearchParams(location.search);
  const suffix=(params.has('pure')?'pure&':'')+'scene='+scene+'&device='+(params.get('device')||'fit');
  const base=location.pathname.includes('/output/playwright/')?'../../../doc/mvp/m1/validation/ui-review/':'../';
  return base+'student-'+group+'/index.html?'+suffix;
 }
 const btn=(code,label,style='entry')=>`<button type="button" data-do="${code}" class="${style}">${label}</button>`;
 function account(info){
  const quit='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" width="20" height="20" aria-hidden="true"><path d="M10 3H5a2 2 0 00-2 2v14a2 2 0 002 2h5m6-14 5 5-5 5M9 12h12"/></svg>';
  return `<div class="person">${stamp('avatar',54)}<div><h3>小禾</h3><div>${info}</div></div></div>`+
   btn('popover:space',icon('book-open')+'切换学习空间'+icon('chevron-right'))+btn('leave',quit+'退出登录');
 }
 function menu(which,names=[primary,primary],current=0,pending=false){
  if(which==='user')return ['我的账号',account(title(names[current])),'account-card'];
  if(which==='out')return ['要退出登录吗？','<p>'+(pending?'还有请求没核对完。退出不会撤销已提交的请求，下次登录后请先核对结果。':'已经保存的学习记录还在。')+'未发送的提问和未提交的作答将不会保留。</p><div class="actions">'+btn('dismiss','暂不退出','action primary')+btn('exitNow','退出登录','link')+'</div>','nav-confirm'];
  return ['我的学习空间','<p>每个空间单独保存学习记录，切换后会回到所选空间的首页。</p>'+names.map((name,id)=>{
   const v=id===1&&name===primary?1:version(name);
   return btn('switch:'+id,
    `<span><strong>${name}</strong><small>采用版本 v${v===2?3:1} · 目标修订 v${v}</small></span>${id===current?'当前':icon('chevron-right')}`,'entry nav-space')
  }).join(''),'nav-switch'];
 }
 function actions(cmd,arg,open,names,current,pending){
  if(cmd==='exitNow')location.replace(page('archive','all')+'&signedOut=1');
  else if(cmd==='leave'||cmd==='popover')open(...menu(cmd==='leave'?'out':arg,names,current,pending));
  else return false;
  return true;
 }
 return {head,actions,page,account};
})();
