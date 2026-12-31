// 第一批样板只在本标签页演示。业务组件、服务与真实账号均不接入。
(()=>{
const $=id=>document.getElementById(id), board=$('board'), base=$('base'), layer=$('overlay');
const params=new URLSearchParams(location.search), key='deermind.review.admin-entry.v01';
const categories={'管理员登录':auth.scenes,...batchScenes},sceneLabels=Object.assign({},...Object.values(categories));
const esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const button=(action,text,cls='link',attr='')=>`<button type="button" data-do="${esc(action)}" class="${cls}" ${attr}>${text}</button>`;
const field=(id,title)=>`<label for="${id}">${title}</label>`;
const sections=['original','parse','content','model','bank'],globals=['domains','goals','spaces','models'];
const names=Object.fromEntries([...sections,...globals].map((v,i)=>[v,[...courseItems,...globalItems][i][1]]));
Object.assign(names,{scope:'错题归属审核',knowledge:'知识与任务',anchor:'基准题',register:'教材登记'});
const home=(view='domains',domainId='',courseId='')=>({view,domainId,courseId,page:1,q:'',tab:'全部题目',scroll:0});
let R,scene,mode,store,focused,timer,toastTimer,temporary,composition=false;
const app=window.app={get domainId(){return R?.domainId||''},get domains(){return store.domains},get courses(){return store.courses},render,saved,toast};
const domain=()=>app.domains.find(d=>d.id===R.domainId),course=()=>app.courses.find(c=>c.id===R.courseId);
const currentGroup=()=>globals.includes(R.view)?R.view:'domains';
const courseSection=()=>['knowledge','anchor'].includes(R.view)?'model':R.view==='scope'?'bank':R.view;
const tablet=()=>board.clientWidth<1200;
const jobCourse=i=>i==null?null:app.courses.find(c=>c.id===store.jobCourses[i]);
const jobSize=n=>store.jobs.includes(n)?(n===3?20:1):0;
const jobCount=()=>store.jobs.reduce((sum,n)=>sum+jobSize(n),0)+(forms.pending()?1:0);
function toast(text){
 clearTimeout(toastTimer);$('notice').textContent=text;$('notice').hidden=false;
 toastTimer=setTimeout(()=>$('notice').hidden=true,2400);
}
function save(){
 if(!store||!R)return;
 store.places[currentGroup()]={...R};
 if(course())store.places[R.courseId+':'+courseSection()]={...R};
 if(R.view==='courses'||R.view==='domains')store.places['list:'+R.domainId]={...R};
 try{sessionStorage.setItem(key,JSON.stringify(store))}catch{}
 history.replaceState({token:store.token,R},'');
}
function move(target,push=true){
 close();save();if(store.read){clearTimeout(timer);store.read=''}R=structuredClone(target);
 if(push)history.pushState({token:store.token,R},'');
 render();$('workArea')?.focus({preventScroll:true});
}
function reset(s,keepReceipt=false){
 clearTimeout(timer);$('notice').hidden=true;close();forms.reset(keepReceipt);auth.stop();
 scene=s;$('scene').value=s;
 store={...makeCatalog(),token:crypto.randomUUID(),size:10,places:{},collapsed:false,jobs:[0,1,2,3,4,5],scene};
 store.jobCourses=store.courses.map(c=>c.id);
 if(s==='blank'){store.domains=[];store.courses=[];store.jobs=[]}
 if(s==='courseNav')store.jobs=store.jobs.filter(n=>n!==3);
 if(s==='last')store.domains.splice(21);
 if(s==='long'){
  store.domains[0].name='小学数学 · 六年级上册数学知识理解、运用与综合实践课程';
  store.domains[0].note='通过列式、画图和实际应用，理解分数除法的意义。每个学习目标分别记录进度，切换版本前需要核对已有课程。'.repeat(3);
 }
 const d=store.domains[0],c=store.courses[0];
 R=home();if(s==='last')R.page=3;
 if(s==='empty')R.q='艺术教育';
 if(s.startsWith('course'))R=home('courses',s==='courseEmpty'?store.domains[2].id:d.id);
 if(s==='fromBook')R=home('register',d.id,store.courses[1].id);
 if(['bank','jobs','jobPartial','jobNone','jobGone','longPath','courseNav'].includes(s)){
  R=home('bank',d.id,c.id);if(!['courseNav','jobNone'].includes(s)){R.page=2;R.tab='待核验'}
  if(s==='longPath')c.name='小学数学 · 分数除法的计算、原理与实际问题综合运用 · 课堂拓展';
 }
 if(s==='unbound')R=home('original',d.id,store.courses[1].id);
 if(s==='stale')R=home('original',d.id,'missing');
 store.read=s==='loading'?'loading':['loadError','courseError'].includes(s)?'error':'';
 store.partial=s==='jobPartial';if(s==='jobNone')store.jobs=[];
 store.offline=s==='offline';store.login=Object.hasOwn(auth.scenes,s);
 start();
 if(store.login)return;
 const form=scenarioForm[s];
 if(form){
  const [kind,i,flag]=form,row=i==null?null:(kind.toLowerCase().includes('course')?app.courses:app.domains)[i];
  const action=kind.startsWith('delete')?'delete:'+row.id:row?'edit:'+row.id:'add';
  base.querySelector('[data-do="'+action+'"]')?.focus({preventScroll:true});
  forms.open(kind,row,flag);
 }
 if(s==='copyDenied'){base.querySelector('.ref').focus();copy(d.id,true)}
 if(s.startsWith('job')){base.querySelector('.jobs').focus();showJobs()}
 if(s==='navigation'&&tablet()){base.querySelector('[data-do=menu]').focus();modal('nav')}
 if(s==='loading')load(1800);
}
function start(){
 $('auth').hidden=!store.login;base.hidden=store.login;
 if(store.login){base.innerHTML='';sessionStorage.removeItem(key);history.replaceState(null,'');auth.start(scene);return}
 render();
}
window.authSuccess=()=>reset('domains',true);
function saved(kind,row,source){
 if(source==='fromBook'){R.newDomain=row.id}
 const del=kind.startsWith('delete');
 if(!del){
  if(kind==='domain'&&source!=='fromBook'&&R.view!=='domains')return move({...home(),selected:row.id,notice:'已确认保存「'+row.name+'」。'});
  const matches=kind==='course'?app.courses.filter(c=>c.domainId===R.domainId&&matchQuery(c)):[];
  const index=matches.indexOf(row);
  if(index<0){R.q='';R.page=1;R.scroll=0}else R.page=1+Math.floor(index/store.size);
  R.selected=row.id;
 }
 if(del&&R.selected===row.id)delete R.selected;
 render();
 const dest=base.querySelector('[data-do="open:'+row.id+'"]')||base.querySelector('[data-do="add"]');
 dest?.focus({preventScroll:true});if(!del)dest?.scrollIntoView({block:'nearest'});
 toast((del?'已删除':'已保存')+'「'+row.name+'」');
}
function sidebar(){
 const group=(items,keys,active)=>items.map(([glyph,label],i)=>{
  const disabled=keys===sections&&!course().book&&i>0&&i<4;
  return button('nav:'+keys[i],icon(glyph)+label,'item'+(active===keys[i]?' active':''),(active===keys[i]?'aria-current="page" ':'')+(disabled?'disabled':''))}).join('');
 return `<aside class="leftNav" aria-label="管理导航"><div class="brand">${brand}DeerMind</div><nav>${course()?`<div class="course">${icon('book-marked')}${esc(course().name)}</div>${group(courseItems,sections,courseSection())}${course().book?'':'<p class="soft">先绑定教材，再使用解析、内容和领域模型。</p>'}<hr>`:''}${group(globalItems,globals,course()?'':currentGroup())}</nav></aside>`
}
function crumbs(){
 const list=[['domains',names.domains]];
 if(domain())list.push(['courses',domain().name]);
 if(course()){
  list.push(['',course().name]);
  if(courseSection()!==R.view)list.push([courseSection(),names[courseSection()]]);
  list.push(['',names[R.view]]);
 }else if(globals.includes(R.view))list[0]=['',names[R.view]];
 return list.map(([id,label],i)=>id&&i<list.length-1?button('crumb:'+id,esc(label),'','title="'+esc(label)+'"'):`<span title="${esc(label)}">${esc(label)}</span>`).join(icon('chevron-right',14))
}
function load(ms=550){
 store.read='loading';render();const token=store.token;
 clearTimeout(timer);timer=setTimeout(()=>{if(token===store.token){store.read='';render()}},ms)
}
function render(){
 if(store.login)return;
 if(R.domainId&&!domain()||R.courseId&&!course()){
  R=domain()?home('courses',R.domainId):home();
  R.notice='原位置已不可用，已返回可访问的上级列表。';
 }
 const show=!tablet()&&!store.collapsed;
 base.innerHTML=`${show?sidebar():''}<div class="work"><div class="top">
 ${button('menu',icon(show?'panel-left-close':'panel-left',19),'tool','aria-label="'+(show?'收起':'展开')+'菜单" aria-expanded="'+show+'"')}<div class="divider"></div><nav class="path" aria-label="当前位置">${crumbs()}</nav>
 ${button('jobs',icon('list-checks')+'待处理 <em>'+(store.partial?'部分不可用':jobCount())+'</em>','jobs')}
 ${button('account',icon('user-round')+'<span>管理员</span>'+icon('chevron-down',14),'admin','aria-label="管理员账号"')}</div>
 <div id="workArea" tabindex="-1">${store.offline?`<div class="alert" role="status">${store.connecting?'正在检查连接…':'连接已中断。保留上次读取的内容，暂不能提交。'}${button('reconnect','重新连接','link right',store.connecting?'disabled':'')}</div>`:''}
 ${R.notice?`<div role="status" class="alert">${esc(R.notice)}${button('clearNotice','知道了','link right')}</div>`:''}
 ${forms.pending()?`<div role="status" class="alert">上次新建领域的结果待核对。${button('restore','核对保存','link right')}</div>`:''}
 ${R.job!=null?`<section class="paper bar">${button('backJob',icon('arrow-left',16)+'返回原工作位置')}<span class="soft">待处理 / ${jobGroups[R.job][0]}</span></section>`:''}
 ${['domains','courses'].includes(R.view)?catalog():destination()}</div></div>`;
 const body=$('workArea');body.scrollTop=R.scroll;
 body.onscroll=()=>{if(body.isConnected){R.scroll=body.scrollTop;save()}};
 save();
}
function catalog(){
 const d=domain(),label=d?'课程':'领域';
 if(d&&store.read&&scene==='courseError')return `<section class="paper blank" role="status">${store.read==='loading'?'正在读取领域详情和课程列表…':'暂时无法读取领域详情和课程列表。'+button('retry','重新读取')+'　'+button('crumb:domains','返回领域列表')}</section>`;
 return (d?`<section class="paper"><h2>${esc(d.name)}</h2><dl class="info"><div><dt>领域 ID</dt><dd>${ref(d)}</dd></div><div><dt>创建时间</dt><dd>${esc(d.date)}</dd></div><div><dt>备注</dt><dd>${esc(d.note||'—')}</dd></div></dl></section>`:'')+
 `<section class="paper">${d?'<div class="sectionBar"><strong>课程</strong></div>':''}<div class="filtersRow">${field('query',label+'名称或 ID')}
 <div class="find">${icon('search',16)}<input type="search" id="query" value="${esc(R.q)}" placeholder="搜索${label}名称或 ID" autocomplete="off"></div>
 ${button('reset','重置')}${button('add',icon('plus',16)+(d?'创建课程':'新建领域'),'primary right',store.offline?'disabled':'')}</div>
 <div id="results">${result()}</div></section>`
}
const copySvg='<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><rect x="8" y="8" width="12" height="13" rx="2"/><path d="M15 5V3H3v12h2"/></svg>';
function ref(row){
 return button('copy:'+row.id,esc(row.id.slice(0,8))+'…'+copySvg,'ref','title="'+esc(row.id)+'" aria-label="复制完整编号 '+esc(row.id)+'"')
}
const matchQuery=row=>[row.name,row.id].some(v=>v.toLowerCase().includes(R.q.trim().toLowerCase()));
function result(){
 const d=domain(),label=d?'课程':'领域';
 const records=d?app.courses.filter(c=>c.domainId===R.domainId):app.domains;
 const match=records.filter(matchQuery);
 const line=x=>{
  const disabled=store.offline?'disabled':'',bound=d&&x.book;
  return `<tr data-record="${x.id}" class="${R.selected===x.id?'picked':''}"><td>${ref(x)}<span class="tabDate">${esc(x.date)}</span></td>
   <td>${button('open:'+x.id,esc(x.name),'name')}</td><td class="hidePort">${esc(x.date)}</td>
   ${d?'<td>'+esc(x.book||'未绑定')+'</td>':''}
   <td><div class="memo">${esc(x.note||'—')}</div>${x.note?.length>14?button('note:'+x.id,'查看完整备注'):''}</td>
   <td><div class="rowAct">${d?button('edit:'+x.id,'编辑','link',disabled):''}${button('delete:'+x.id,'删除','link danger',bound?'disabled aria-label="已绑定教材，不能删除"':disabled)}</div>${bound?'<div class="soft" style="text-align:right">已绑定，不可删除</div>':''}</td></tr>`};
 return `<table aria-label="${label}列表"><colgroup><col width="126"><col><col class="hidePort" width="166">${d?'<col width="21%">':''}<col width="${d?'17%':'30%'}"><col width="${d?'130':'82'}"></colgroup>
 <thead><tr><th>${label} ID<span class="tabDate">创建时间</span></th><th>${label}名称</th><th class="hidePort">创建时间</th>${d?'<th>绑定教材</th>':''}<th>备注</th><th>操作</th></tr></thead>
 <tbody>${store.read||!match.length?`<tr><td colspan="${d?6:5}" class="blank" role="status">${store.read==='loading'?'正在读取'+label+'列表…':store.read?'暂时无法读取'+label+'列表。'+button('retry','重新读取'):records.length?'没有匹配的'+label+button('reset','清除搜索条件'):'还没有'+label+'，可从右上角'+(d?'创建课程':'新建领域')+'。'}</td></tr>`:slice(match).map(line).join('')}</tbody></table>${store.read?'':pager(match.length)}`
}
function slice(list){
 R.page=Math.max(1,Math.min(R.page,Math.ceil(list.length/store.size)));
 return list.slice((R.page-1)*store.size,R.page*store.size)
}
function pager(n){
 const max=Math.ceil(n/store.size),disabled=max<=1?'disabled':'';
 if(!n)R.page=1;
 return `<div class="paging"><span aria-live="polite">共 ${n} 条</span><select aria-label="每页条数" id="size" class="right">${[10,20,50,100].map(v=>`<option ${v===store.size?'selected':''} value="${v}">${v} 条/页</option>`).join('')}</select>
 ${button('page:'+(R.page-1),icon('chevron-left',14),'','aria-label="上一页" '+(R.page===1?'disabled':''))}
 ${Array.from({length:max},(_,i)=>button('page:'+(i+1),i+1,'',i+1===R.page?'aria-current="page"':'')).join('')}
 ${button('page:'+(R.page+1),icon('chevron-right',14),'','aria-label="下一页" '+(max<=R.page?'disabled':''))}
 <label>前往<input id="jump" aria-label="跳至页码" inputmode="numeric" value="${R.page}" ${disabled}>页</label></div>`
}
function destination(){
 const c=course(),j=R.job!=null&&jobGroups[R.job];
 const card=(title,body)=>`<div class="paper"><h2>${esc(title)}</h2><div style="margin-top:16px">${body}</div></div>`;
 if(R.view==='register')return card('登记教材','所属领域　'+esc(app.domains.find(a=>a.id===R.newDomain)?.name||'请选择所属领域')+'　'+button('add','新建领域')+'<p class="soft">保存后回到这里，继续填写教材信息。</p>');
 if(R.view==='bank'){
  const items=c===jobCourse(0)&&scene!=='courseNav'?Array.from({length:jobSize(3)+4},(_,i)=>({name:['用乘倒数法计算分数除法','整数除以分数的实际问题','画图表示平均分','由部分量与分率求整体量','填一填，比较商的大小','分数除法的意义'][i%6],id:i+1,status:i>=jobSize(3)?'已核验':i<16?'待核验':'待完善'})):[];
  const list=items.filter(t=>R.tab==='全部题目'||t.status===R.tab);
  return `<div class="paper"><div class="sectionBar">${['全部题目','待核验','待完善','已核验','已停用'].map(t=>button('tab:'+t,t+' '+items.filter(x=>x.status===t||t==='全部题目').length,'','aria-selected="'+(R.tab===t)+'"')).join('')}</div>
   <table aria-label="题库导航示例"><thead><tr><th>题目名称</th><th>所属章节</th><th>来源</th><th>状态</th></tr></thead><tbody>${slice(list).map(x=>`<tr><td>${x.name}（${x.id}）</td><td>分数除法（一）</td><td>教材原题</td><td><span class="tag ${x.status==='已核验'?'positive':'warning'}">${x.status}</span></td></tr>`).join('')||'<tr><td colspan="4" class="blank">暂无对应题目</td></tr>'}</tbody></table>${pager(list.length)}</div>`
 }
 if(j)return card(j[1],R.job===4&&scene==='jobGone'?'申请 021 已撤回，本次无需处理。':`<div class="bar">${esc(c?.name||'全局配置')}　${j[2]}<span class="tag warning">${j[3]}</span></div>`);
 if(!c)return card(({goals:'第一单元 · 分数除法',spaces:'小禾 · 第一单元 · 分数除法',models:'业务场景与处理步骤'})[R.view],({goals:'小学数学　/　小学数学 · 分数除法　　30 项能力',spaces:'学习目标 v2　·　已启用',models:'教学交互　·　默认模型'})[R.view]);
 const info=({original:c.book?'教材原件　·　第 2–10 页，共 9 页':'当前课程尚未绑定教材。请先登记教材。',parse:'教材内容 v4　·　草稿',content:'教材内容 v3　·　已发布',model:'领域模型 v12　·　已发布',knowledge:R.job===1?'领域模型 v13　·　待核对':'领域模型 v12　·　已发布',scope:'暂无其他待审核申请',anchor:'待确认'})[R.view];
 return card(c.book||c.name,info+(R.view==='model'?'　'+button('nav:knowledge','知识与任务'):'')+(!c.book?'　'+button('nav:register','登记教材'):''));
}
function close(){
 if(!layer.firstChild)return;
 layer.replaceChildren();layer.className='';base.inert=false;temporary='';
 if(focused?.isConnected)focused.focus({preventScroll:true});
 focused=null;
}
function modal(type,title,body,focus='close'){
 if(!temporary)focused=document.activeElement;
 temporary=type;layer.className=type;base.inert=true;
 const heading=`<div class="bar"><h2 id="overlayTitle">${esc(title)}</h2>${button('close',icon('x'),'link right','aria-label="关闭"')}</div>`;
 layer.innerHTML=type==='nav'?`<div role="dialog" aria-modal="true" aria-label="管理菜单" style="height:100%;min-height:0">${sidebar()}</div>`:`<section class="dialogBox ${type==='tray'?'trayBox':''}" role="dialog" aria-modal="true" aria-labelledby="overlayTitle">${heading}${body}</section>`;
 (layer.querySelector('[data-do="'+focus+'"]')||layer.querySelector('button:enabled')).focus();
}
function showJobs(){
 const sections=jobGroups.map(([label,dest,obj,status,v,i],n)=>{
  const missing=store.partial&&n===1,available=store.jobs.includes(n),pending=n===5&&forms.pending();
  const entry=(a,name,reason)=>button(a,`<span>${esc(name)}<small class="soft">${esc(reason)}</small></span>${icon('chevron-right',16)}`,'goJob');
  const name=jobCourse(i)?.name||dest;
  const links=n===3?entry('job:3',name,'待核验 · 16 题')+entry('complete:3',name,'待完善 · 4 题'):entry('job:'+n,name,obj+' · '+status);
  return `<section class="jobGroup"><h3>${label}　${missing?'暂不可用':jobSize(n)+(pending?1:0)}</h3>${missing?button('jobsRetry','重新读取'):available?links:''}${pending?entry('restore','新建领域','核对上次保存结果'):''}</section>`
 }).join('');
 modal('tray','待处理事项',`<div class="trayBody">${store.partial?'<div class="alert">部分数量暂不可用，恢复后再显示总数。</div>':jobCount()?'':'<p>当前没有待处理事项。</p>'}${sections}</div>`);
}
async function copy(id,denied=false){
 try{if(denied||scene==='copyDenied')throw Error();await navigator.clipboard.writeText(id);toast('已复制完整编号')}
 catch{
  modal('copy','复制完整编号','<p>浏览器未允许直接复制。请选择下方完整编号，使用系统复制。</p><input class="copyAll" aria-label="完整编号" readonly value="'+esc(id)+'">'+button('selectID','全选编号','aux'));layer.querySelector('input').select();
 }
}
function nav(k){
 const i=globals.indexOf(k);
 if(i>=0)return move(store.places[k]||home(k));
 move(store.places[R.courseId+':'+k]||home(k,R.domainId,R.courseId));
}
function run(code){
 const [action,id]=code.split(':'),isCourse=R.view==='courses';
 const item=(isCourse?app.courses:app.domains).find(v=>v.id===id);
 switch(action){
 case 'close':return close();
 case 'menu':if(tablet())return modal('nav');store.collapsed=!store.collapsed;render();return base.querySelector('[data-do="menu"]').focus();
 case 'nav':return nav(id);
 case 'crumb':if(sections.includes(id))return move(home(id,R.domainId,R.courseId));return move(store.places['list:'+(id==='domains'?'':R.domainId)]||home(id,id==='domains'?'':R.domainId));
 case 'open':R.selected=id;return move(isCourse?home(item.book?'bank':'original',R.domainId,id):home('courses',id));
 case 'copy':return copy(id);
 case 'selectID':return layer.querySelector('input').select();
 case 'note':return modal('note',item.name,`<p>${esc(item.note)}</p>`);
 case 'retry':return load();
 case 'reset':R.q='';R.page=1;R.scroll=0;render();return $('query').focus();
 case 'clearNotice':delete R.notice;return render();
 case 'page':R.page=+id;R.scroll=0;render();return;
 case 'tab':R.tab=id;R.page=1;R.scroll=0;return render();
 case 'add':return forms.open(isCourse?'course':'domain',null,R.view==='register'?'fromBook':'');
 case 'edit':return forms.open('course',item);
 case 'delete':return forms.open(isCourse?'deleteCourse':'deleteDomain',item);
 case 'restore':close();if(R.view!=='domains')move(store.places['list:']||home());return forms.restore();
 case 'jobs':return showJobs();
 case 'jobsRetry':store.partial=false;render();return showJobs();
 case 'complete':
 case 'job':{
  const dest=jobGroups[id],c=jobCourse(dest[5]);
  const target=home(dest[4],c?.domainId,c?.id);
  target.tab=action==='complete'?'待完善':dest[3];target.job=+id;target.origin=R.origin||structuredClone(R);
  if(scene==='jobGone'&&id==='4')store.jobs=store.jobs.filter(n=>n!==4);
  return move(target)
 }
 case 'backJob':return move(R.origin);
 case 'account':return modal('user','管理员账号','<p>当前身份　管理员</p>'+button('logout','退出登录','aux danger'));
 case 'logout':return modal('confirm','退出管理端？','<p>退出后需要重新登录。已提交的请求不会撤销。</p><div class="bar">'+button('cancel','暂不退出','aux right')+button('signOut','确认退出','primary exit')+'</div>','cancel');
 case 'cancel':return close();
 case 'signOut':history.replaceState(null,'','?scene=login'+(params.has('pure')?'&pure':''));return reset('login',true);
 case 'reconnect':store.connecting=true;render();timer=setTimeout(()=>{store.connecting=false;store.offline=false;render();toast('连接已恢复')},560);return;
 }
}
function fit(){
 const frame=$('frame'),w=frame.clientWidth,h=frame.clientHeight,choice=+$('device').value;
 const width=choice||Math.max(w,768),height=choice?(choice===768?1024:768):h;
 const ratio=Math.min(w/width,h/height,1);
 board.style.cssText=`width:${width}px;height:${height}px;transform:scale(${ratio});left:${(w-width*ratio)/2}px;top:${(h-height*ratio)/2}px`;
}
board.addEventListener('click',e=>{
 const target=e.target.closest('[data-do]');
 if(e.target===layer)return close();
 if(!target||target.disabled||!target.closest('#base,#overlay'))return;
 if(!temporary)target.focus({preventScroll:true});
 run(target.dataset.do);
});
document.addEventListener('keydown',e=>{
 if(forms.active()||e.isComposing)return;
 if(!temporary){if(e.key==='Escape'&&document.body.classList.contains('pure')&&!params.has('pure'))togglePure();return}
 if(e.key==='Escape'){e.preventDefault();close()}
 if(e.key==='Tab'){
  const list=[...layer.querySelectorAll('button:enabled,input')];
  if(!list.includes(e.target)||e.target===(e.shiftKey?list[0]:list.at(-1))){e.preventDefault();(e.shiftKey?list.at(-1):list[0]).focus()}
 }
});
function search(el){
 R.q=el.value;R.page=1;R.scroll=0;$('results').innerHTML=result();save()
}
base.addEventListener('compositionstart',()=>composition=true);
base.addEventListener('compositionend',e=>{composition=false;if(e.target.id==='query')search(e.target)});
base.addEventListener('input',e=>{if(!composition&&!e.isComposing&&e.target.id==='query')search(e.target)});
base.addEventListener('change',e=>{
 if(e.target.id==='size'){store.size=+e.target.value;R.page=1;R.scroll=0;render();$('size').focus({preventScroll:true})}
 if(e.target.id==='jump')jump(e.target);
});
function jump(el){if(!el.isConnected)return;R.page=Math.max(1,parseInt(el.value,10)||1);R.scroll=0;render()}
base.addEventListener('keydown',e=>{if(e.target.id==='jump'&&e.key==='Enter'){e.preventDefault();e.target.blur();$('jump')?.focus({preventScroll:true})}});
window.addEventListener('popstate',e=>{
 if(!R)return;
 if(store.login){history.replaceState(null,'','?scene='+scene+(params.has('pure')?'&pure':''));return}
 const next=e.state;
 if(temporary||forms.active()){history.pushState({token:store.token,R},'');if(temporary)close();else forms.guard(()=>{if(next?.token===store.token){R=next.R;render()}});return}
 if(next?.token!==store.token){history.replaceState({token:store.token,R},'');return}
 R=next.R;render()
});
function resize(){const was=tablet();fit();if(was!==tablet()&&!store.login){if(temporary==='nav')close();render()}}
function togglePure(){document.body.classList.toggle('pure');resize()}
function choose(s){$('scene').value=scene;forms.guard(()=>{history.replaceState(null,'','?scene='+encodeURIComponent(s)+'&device='+$('device').value);reset(s)})}
$('scene').innerHTML=Object.entries(categories).map(([name,options])=>`<optgroup label="${name}">${Object.entries(options).map(([id,t])=>`<option value="${id}">${esc(t)}</option>`).join('')}</optgroup>`).join('');
$('scene').onchange=e=>choose(e.target.value);$('device').onchange=resize;$('restart').onclick=()=>choose(scene);
$('pure').onclick=togglePure;
$('guide').onclick=()=>{if(!temporary&&!forms.active()&&!store.login)modal('guide','走查提示',`<p>${esc(hints[scene]||sceneLabels[scene]+'。试用正常操作、取消、返回及重试。')}</p><p class="soft">本批评审登录、导航、领域与课程。其他模块演示入口与返回，业务操作在对应批次核对。</p>`);else alert(hints[scene]||'当前场景为「'+sceneLabels[scene]+'」。使用本地示例，核对操作和取消后的状态。')};
$('device').value=['1366','1024','768'].includes(params.get('device'))?params.get('device'):'fit';
document.body.classList.toggle('pure',params.has('pure'));fit();
const restored=performance.getEntriesByType('navigation')[0]?.type==='reload'&&history.state?.token&&sessionStorage.getItem(key);
if(restored&&JSON.parse(restored).token===history.state.token){
 store=JSON.parse(restored);R=history.state.R;scene=store.scene;$('scene').value=scene;store.read='';store.connecting=false;start();
}else reset(Object.hasOwn(sceneLabels,params.get('scene'))?params.get('scene'):'domains',params.get('scene')==='login');
window.addEventListener('resize',resize);
})();
