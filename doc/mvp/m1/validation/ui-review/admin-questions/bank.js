// 评审窗口独立保存样例状态。页面重载恢复列表，不复开弹窗。
const $=s=>document.querySelector(s), board=$('#board'), appRoot=$('.appShell'), layers=$('#layers');
const urlParams=new URLSearchParams(location.search);
const esc=v=>String(v??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'","&#39;");
const btn=(act,body,cls='link',attrs='')=>`<button type="button" data-act="${act}" class="${cls}" ${attrs}>${body}</button>`;
const opt=(v,label,val)=>`<option value="${esc(v)}" ${String(val)===String(v)?'selected':''}>${esc(label)}</option>`;
const select=(key,label,list,val)=>`<label class="selectBox"><select id="${key}" aria-label="${label}">${list.map(([v,t])=>opt(v,t,val)).join('')}</select>${icon('chevron-down',15)}</label>`;
const photo=p=>window.photos?.[p]||`../../../../../../.tmp/bnu-books-nov27/6a/${String(+p+3).padStart(3,'0')}.jpg`;
function clipHTML(pic){
 if(!pic?.box||!pic.page)return '<small>缺少配图</small>';
 const [x,y,w,h]=pic.box;
 return `<span class="bankClip" style="aspect-ratio:${w*1087}/${h*1536};max-width:${Math.min(500,w*1087*240/(h*1536))}px"><img src="${photo(pic.page)}" alt="${esc(pic.name||'教材配图')}" style="width:${10000/w}%;left:${-100*x/w}%;top:${-100*y/h}%"></span>`;
}
function math(s){
 return esc(s).replace(/(\d+)\/(\d+)/g,'<span class="unitFraction"><span>$1</span><span class="fracSeparator">/</span><span>$2</span></span>').replaceAll('\n','<br>');
}
function questionType(q){
 const kinds=q.parts.flatMap(p=>p.inputs.map(i=>i.kind));
 if(!kinds.length||q.parts.some(p=>!p.inputs.length))return '待完善';
 return kinds.every(k=>k==='判断')?'判断题':kinds.every(k=>k==='填空')?'填空题':kinds.every(k=>['单选','多选'].includes(k))?'选择题':'解答题';
}
const missingFigure=(q,i)=>q.parts[i].requiresImage&&!q.pics.some(pic=>['必需图','作答底图'].includes(pic.role)&&(!pic.scope||+pic.scope===i+1)&&pic.confirmed&&pic.box);
function gaps(q){
 const items=[];
 if(q.missing?.trim())items.push(q.missing);
 if(!q.parts.length)items.push('请至少添加一个小问');
 for(const pic of q.pics)if(['必需图','作答底图'].includes(pic.role)&&(!pic.confirmed||!pic.box))items.push((pic.name||pic.role)+'尚未确认');
 q.parts.forEach((p,i)=>{
  const lack=[];
  if(!p.prompt?.trim())lack.push('设问');
  if(missingFigure(q,i)&&!q.pics.some(pic=>!pic.confirmed&&['必需图','作答底图'].includes(pic.role)&&(!pic.scope||+pic.scope===i+1)))lack.push('必要配图');
  if(!p.inputs.length)lack.push('作答项');
  if(p.inputs.some(a=>!(Array.isArray(a.answer)?a.answer.length:String(a.answer??'').trim())))lack.push('参考答案');
  if(!p.solutions.some(s=>s.trim()))lack.push('参考解法');
  if(!p.rubric?.trim())lack.push('判定依据');
  if(lack.length)items.push('第 '+(i+1)+' 问缺少'+lack.join('、'));
 });
 return [...new Set(items)];
}
const states=['全部题目','待核验','待完善','已核验','已停用'];
const tone={'待核验':'warning','待完善':'fix','已核验':'positive','已停用':'neutral'};
const chapters=['分数除法（一）','分数除法（二）','分数除法（三）','整理与复习'];
const kinds=['选择题','判断题','填空题','解答题'];
const origins=['教材原题','系统生成','手工录入','外部原题'];
const course='小学数学 · 分数除法',otherCourse='小学数学 · 分数乘法';
const editable=q=>['待核验','待完善'].includes(q.status);
const reparseable=q=>editable(q)&&!q.locked&&q.source==='教材原题';
const editName=q=>q.locked?'补充答案与依据':'修订题目';
const caption=q=>q.status==='待核验'?'核验':q.status==='待完善'?'完善':'查看';
const pageName=q=>q.pages.length?'第 '+(q.pages.length===1?q.pages[0]:q.pages[0]+'–'+q.pages.at(-1))+' 页':'—';
const bankItem=id=>bank.find(q=>q.id===id);
const fresh=()=>({word:'',status:0,origin:'',kind:'',chapter:'',sort:0,sourcePage:null,page:1,size:10,selected:null,offset:0});
const storageKey='dm-questions-review-v01'+location.pathname+location.search;
let bank=[],list=fresh(),scene,mode,partial=false,selectedCourse=course,navPage='课程题库',back=null;
let width=1366,height=768,collapsed=false,menu='',pendingJob=null,toastTimer,writing=false,stale=false,failWrite=false;
const compact=()=>width<1200,tall=()=>width<960;
const pos=()=>$('.workArea');
function persist(){
 if(!bank||!scene)return;
 try{sessionStorage.setItem(storageKey,JSON.stringify({scene,bank,list,navPage,selectedCourse,back,mode,partial,pendingJob}));}catch{}
}
function fit(){
 const preset=+$('#device').value,f=$('#frame');
 width=preset||Math.max(768,f.clientWidth);height=preset?(width===768?1024:768):Math.max(620,f.clientHeight);
 const s=Math.min(1,f.clientWidth/width,f.clientHeight/height);
 const nav=appRoot.querySelector('.toggleNav'),expanded=!compact()&&!collapsed;
 if(nav&&nav.getAttribute('aria-expanded')!==String(expanded)){
  nav.innerHTML=icon(expanded?'panel-left-close':'panel-left');
  nav.setAttribute('aria-expanded',expanded);nav.setAttribute('aria-label',(expanded?'收起':'打开')+'导航');
 }
 Object.assign(board.style,{width:width+'px',height:height+'px',transform:'scale('+s+')',left:(f.clientWidth-width*s)/2+'px',top:(f.clientHeight-height*s)/2+'px'});
 appRoot.className='appShell components'+(compact()?' tablet':'')+(tall()?' tall':'');
 board.className='sample layout a45'+(compact()?' tablet':'')+(tall()?' tall':'')+(collapsed?' closed':'');
}
function toast(text){
 clearTimeout(toastTimer);$('#toast').textContent=text;$('#toast').hidden=false;
 toastTimer=setTimeout(()=>$('#toast').hidden=true,2700);
}
const inCourse=()=>courseItems.some(([,name])=>name===navPage);
function sidebar(){
 const group=items=>items.map(([glyph,name])=>btn('nav:'+name,icon(glyph)+name,'item'+((name===navPage||name==='领域管理'&&navPage==='小学数学')?' active':''),name===navPage?'aria-current="page"':'')).join('');
 return `<div class="brand">${brand}DeerMind</div>${inCourse()?`<div class="course">${icon('book-marked',19)}${selectedCourse}</div>${group(courseItems)}<hr>`:''}${group(globalItems)}`;
}
function header(){
 const trail=!inCourse()&&navPage!=='小学数学'?[navPage]:navPage==='小学数学'?[btn('path:领域管理','领域管理'),'小学数学']:[btn('path:领域管理','领域管理'),btn('path:小学数学','小学数学'),selectedCourse,navPage];
 const opened=!compact()&&!collapsed;
 return `<div class="top">${btn('menu',icon(opened?'panel-left-close':'panel-left'),'toggleNav',`aria-label="${opened?'收起':'打开'}导航" aria-expanded="${opened}"`)}
 ${AdminDesk.returnLink()}<nav class="path" aria-label="当前位置">${trail.map(x=>'<span>'+x+'</span>').join(icon('chevron-right',14))}</nav>
 <div class="admin">${btn('inbox',icon('list-checks',17)+'待处理 <b>'+todoTitle()+'</b>','inbox')}${AdminDesk.user()}</div></div>`;
}
function matching(){
 const word=list.word.trim().toLowerCase();
 const pool=bank.filter(q=>(!list.sourcePage||q.source==='教材原题'&&q.pages.includes(list.sourcePage))&&
  (!list.chapter||q.chapter===list.chapter)&&(!list.origin||q.source===list.origin)&&(!list.kind||questionType(q)===list.kind)&&
  [q.title,q.stem,...q.parts.map(p=>p.prompt)].join(' ').toLowerCase().includes(word));
 const counts=states.map((name,i)=>i?pool.filter(q=>q.status===name).length:pool.length);
 const result=pool.filter(q=>!list.status||q.status===states[list.status]);
 if(list.sort)result.sort((a,b)=>!a.pages.length||!b.pages.length?Number(!a.pages.length)-Number(!b.pages.length):list.sort*(a.pages[0]-b.pages[0]));
 return {result,counts};
}
function pager(n,page,size,prefix=''){
 const last=Math.max(1,Math.ceil(n/size));
 const start=Math.min(Math.max(1,page-2),Math.max(1,last-4));
 const numbers=Array.from({length:Math.min(5,last)},(_,i)=>i+start);
 return `<div class="pager"><span>共 ${n} 条</span>
 ${select(prefix+'size','每页条数',[10,20,50,100].map(n=>[n,n+' 条/页']),size)}
 ${btn(prefix+'turn:'+(page-1),icon('chevron-left',15),'','aria-label="上一页" '+(page===1?'disabled':''))}
 ${numbers.map(i=>btn(prefix+'turn:'+i,i,'',i===page?'aria-current="page"':'')).join('')}
 ${btn(prefix+'turn:'+(page+1),icon('chevron-right',15),'','aria-label="下一页" '+(page===last?'disabled':''))}
 <label for="${prefix}jump">前往</label><input type="number" id="${prefix}jump" min="1" max="${last}" value="${page}" ${last===1?'disabled':''} aria-label="跳转到页码">页</div>`;
}
function bankRow(q){
 const page=q.pages.length?btn('source:'+q.id,pageName(q),'link',`aria-label="${esc(q.title)}的教材原页，${pageName(q)}"`):'—';
 const hasFig=q.pics.some(pic=>pic.box&&pic.role!=='仅核原文');
 const summary=[q.parts.length>1?q.parts.length+' 个小问':'整题',hasFig?'含配图':'',q.locked&&editable(q)?'题面已锁定':''].filter(Boolean).join(' · ');
 const issue=pendingJob?.id===q.id?jobLabel():'';
 return `<div class="bankRow ${list.selected===q.id?'marked':''}" data-row="${q.id}" role="row">
  <div class="object" role="cell"><span class="docIcon ${hasFig?'figure':''}">${icon(hasFig?'shapes':'file-text')}</span><div><b>${esc(q.title)}</b>
  <small>${summary}<span class="metaType"> · ${questionType(q)}</span>${issue?' · '+issue:''}</small><div class="metaMore">${[q.chapter,q.source,q.pages.length?page:null].filter(Boolean).join(' · ')}</div></div></div>
  <span role="cell" class="type">${questionType(q)}</span><span role="cell" class="chapter">${q.chapter||'—'}</span><span role="cell" class="source">${q.source}</span><span role="cell" class="pageno">${page}</span>
  <span role="cell">${tag(q.status,tone[q.status])}</span>
  <span class="rowTools" role="cell">${btn('detail:'+q.id,caption(q),'link',`aria-label="${caption(q)}，${esc(q.title)}" aria-haspopup="dialog"`)}
  ${q.status==='已停用'?'':btn('more:'+q.id,icon('ellipsis'),'kebab',`aria-label="${esc(q.title)}的更多操作" aria-expanded="false"`)}</span></div>`;
}
function bankView(){
 if(selectedCourse===otherCourse)return `${back?returnStrip():''}<div class="sheet hop"><h2>${otherCourse}</h2><p>跨课程样例仅展示错题归属审核队列。</p>${btn('queue','归属审核','aux')}</div>`;
 const {result,counts}=matching();
 const loaded=!['loading','error'].includes(mode);
 list.page=Math.min(list.page,Math.max(1,Math.ceil(result.length/list.size)));
 const direction=list.sort===1?'升序':list.sort===-1?'降序':'未排序';
 const sort=btn('sort','页码 '+(list.sort?(list.sort===1?'↑':'↓'):icon('arrow-up-down',14)),'sortBtn',`aria-label="页码${direction}，切换排序"`);
 const filter=(id,title,items)=>select(id,title,[['','全部'+title],...items.map(t=>[t,t])],list[id]);
 const items=result.slice((list.page-1)*list.size,list.page*list.size);
 const empty=(title,hint,action)=>`<div class="emptyBox">${icon('files',30)}<b>${title}</b><span>${hint}</span>${action}</div>`;
 const emptyRows=!bank.length?empty('课程题库还没有题目','可以手工录题，或发布教材内容后查看教材原题。',''):
 empty('没有符合条件的题目','可更换关键词或清除筛选条件。',btn('reset','重置筛选','aux'));
 return `${back?returnStrip():''}<div class="sheet bank">
 <div class="bankHead"><div class="states" role="group" aria-label="按状态筛选">
 ${states.map((x,i)=>btn('state:'+i,x+'<small>'+(loaded?counts[i]:'—')+'</small>','',`aria-pressed="${list.status===i}"`)).join('')}</div>
 ${btn('queue','归属审核','aux')}</div>
 ${list.sourcePage?`<div class="sourceNote">来自教材内容 v3 · 第 ${list.sourcePage} 页${btn('clearSource','取消出处限定')}</div>`:''}
 <div class="filters"><label class="field searchBox">${icon('search',16)}<input type="search" id="word" placeholder="搜索题名或题干" aria-label="搜索题名、题干或小问" value="${esc(list.word)}"></label>
 ${filter('chapter','章节',chapters)}${filter('origin','来源',origins)}${filter('kind','题型',kinds)}
 ${select('status','题目状态',states.map((s,i)=>[i,i?s:'全部状态']),list.status)}
 ${btn('reset','重置') }${btn('new',icon('plus',16)+'手工录题','primary',loaded?'':'disabled')}</div>
 <div role="table" aria-label="课程题库">
 <div class="bankRow heading" role="row"><span role="columnheader">题目名称<span class="sortPage">${sort}</span></span><span class="type" role="columnheader">题型</span><span class="chapter" role="columnheader">所属章节</span><span class="source" role="columnheader">来源</span><span class="pageno" role="columnheader" aria-sort="${list.sort?list.sort===1?'ascending':'descending':'none'}">${sort}</span><span role="columnheader">状态</span><span role="columnheader">操作</span></div>
 ${loaded?items.map(bankRow).join(''):''}</div>
 ${mode==='loading'?`<div class="loading" role="status">正在读取课程题库…${'<i></i>'.repeat(5)}${btn('reload','查看读取结果')}</div>`:
 mode==='error'?empty('暂时无法读取课程题库','当前筛选条件已保留，请重新读取。',btn('reload','重新读取','aux')):
 result.length?pager(result.length,list.page,list.size):emptyRows}</div>`;
}
function render(focusKey){
 closeMenu();fit();
 appRoot.innerHTML=`<aside>${sidebar()}</aside><div class="space">${header()}<section class="workArea">${navPage==='课程题库'?bankView():boundary()}</section></div>`;
 pos().scrollTop=list.offset;
 pos().onscroll=e=>{if(navPage==='课程题库'&&e.target===pos()){closeMenu();list.offset=pos().scrollTop;persist();rememberRoute();}};
 if(focusKey)focusAt(focusKey);
 persist();
}
function focusAt(key,scroll=false){
 const t=Array.from(appRoot.querySelectorAll('[data-act]')).find(el=>el.offsetWidth&&el.dataset.act===key);
 if(t){t.focus({preventScroll:true});if(scroll)t.scrollIntoView({block:'nearest'});}
}
function applyFilters(key,value){
 list[key]=value;list.page=1;list.offset=0;list.selected=null;
 render();
}
