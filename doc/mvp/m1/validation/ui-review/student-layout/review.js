const $=id=>document.getElementById(id);
const all=(sel,scope=document)=>Array.from(scope.querySelectorAll(sel));
const params=new URLSearchParams(location.search),capture=params.has('capture');
const settings=[
 ['首页','DeerMind','第 385 版','比较四区的顺序，再切换到新空间或只有一张引导卡的状态。','历史截图评过 1 项。建议稿默认用 12 项示例，可切到同样的 1 项统计。'],
 ['学习室','Study','第 383 版','试试切换材料、收起左栏、放大教材，或拖动中间的分隔线。','同一页教材和算理。讲解略作顺句，试填草稿不会发给老师。'],
 ['错题本','Book','12 月 27 日','点题目看原题。竖屏从原题返回列表，横屏同时对照列表和题面。','沿用同三道题和选中的第 5 题，方格图按原图重绘。原检测只读。'],
 ['掌握情况','Mastery','第 385 版','点统计项筛选，打开能力详情再关闭。可以切换到学习记录。','原图有 1 项未达标。建议稿提供 1 项布局样本和 12 项分布示例，不推算学生成绩。'],
 ['学习记录','History','第 385 版','点 22 日筛选，再点一次取消。月历选中框与学习足迹分别表达。','节选 12 月 22 日六条可见记录。月历标记是示例，不代表原账号的实际打卡。'],
 ['正式检测','Test','第 399 版','向下滚动到第三问。点模拟键盘后，检查能否同时读题和填写。','同一道三小问题。结束检测可演示取消，作答仅保留在当前评审页。']
];
const sizes=[[1366,768],[1024,768],[768,1024]];
function asset(id){
 if(window.photos)return window.photos[id];
 const path='../../../../../../output/playwright/';
 if(id==='book')return path+'m1-student-foundations/005.jpg';
 if(id.startsWith('Book'))return path+'qt-handoff/notebook-stage234/inspect-book-'+id.slice(4)+'-1798318722799.png';
 if(id.startsWith('Test'))return path+'question-types-live/qt-detect1-r399-fixedQuestion-'+id.slice(4)+'.png';
 return path+(id.match(/Mastery|History/)?'m1-student-layout/':'m1-student-foundations/')+id+'.png';
}
const num=(s,n,max)=>params.has(s)&&Number.isInteger(+params.get(s))&&+params.get(s)>=0&&+params.get(s)<=max?+params.get(s):n;
const autoDevice=()=>innerWidth>=1190?0:innerWidth>=960?1:2;
let manual=params.has('device')||capture;
const device=sizes[num('device',autoDevice(),2)];
let scene=num('scene',2,5),d=sizes.indexOf(device),mode=num('mode',1,2),zoom=false;
const custom=capture&&params.has('w')?[+params.get('w'),+params.get('h')]:null;
const dims=()=>custom||sizes[d];
const initial=()=>({
 homeMode:0,more:false,archive:scene===4?2:1,fromHome:false,material:0,mini:-1,panel:'both',ratio:42,
 source:0,pick:0,showBook:true,kind:0,search:'',detail:null,original:false,view:0,filter:'all',unrated:false,
 month:new Date(2026,11,1),date:0,recordType:0,keyword:'',pending:false,interrupt:false,conditions:false,
 keyboard:false,focus:'',drafts:{},scroll:{}
});
let st=initial(),recentTrigger='';
const homeNames=['三项引导','首次来访','讲过未评','挑战已完成','已评 1 项'];
function opts(){
 if(!mode)return '';
 if(!scene)return homeNames.map((name,i)=>action('home:'+i,name,'',i===st.homeMode)).join('')+action('kb','模拟键盘','',st.keyboard);
 if(scene===1)return ['both','hidden','full'].map((s,i)=>action('panel:'+s,['对照','只看讲解','只看材料'][i],'',st.panel===s&&!st.keyboard)).join('')+action('kb',icon('calculator',15)+'模拟键盘','',st.keyboard);
 if(scene===2)return action('pick:0','方格图','',st.showBook&&st.pick===0)+action('pick:2','检测错题','',st.showBook&&st.pick===2)+(dims()[0]<960?action('list','回列表','',!st.showBook):'');
 if(scene===3)return [0,4].map((s,i)=>action('home:'+s,['已评 12 项','已评 1 项'][i],'',st.homeMode===s)).join('');
 if(scene===4)return action('day:22','12 月 22 日','',st.date===22)+action('pending','仅待继续','',st.pending);
 return action('jump:0','第 1 问')+action('jump:2','第 3 问')+action('kb',icon('calculator',15)+'模拟键盘','',st.keyboard);
}
function setControls(){
 $('scenes').innerHTML=settings.map(([n],i)=>action('scene:'+i,n,'',i===scene)).join('');
 $('sizes').innerHTML=['电脑','平板横屏','平板竖屏'].map((s,i)=>action('size:'+i,icon(i?'tablet':'monitor',16)+s,'',i===d)).join('');
 $('modes').innerHTML=['调整前','调整后','并排'].map((s,i)=>action('mode:'+i,s,'',i===mode)).join('');
 $('variants').innerHTML=opts();$('variants').hidden=!mode;
 $('help').textContent=mode?settings[scene][3]:'历史验收画面，切到调整后可操作布局。';
 $('reason').textContent=['四个一级入口常驻','一边读教材，一边与老师交流','原题与操作在同一处','上面看分布，下面查能力','左侧找日期，右侧看记录','作答时只保留检测'][scene];
 $('fact').textContent=settings[scene][4];
}
function fit(){
 const [w,h]=dims(),pair=mode===2;
 const box=$('stage');
 const scale=zoom||capture?1:Math.min(1,getComputedStyle(box).flexDirection==='row'&&pair?(box.clientWidth-16)/(2*w):box.clientWidth/w,Math.max(484,innerHeight-document.querySelector('.control').offsetHeight-56)/h);
 all('.screen').forEach(el=>{
  el.style.width=w*scale+'px';el.style.height=h*scale+'px';
  el.firstElementChild.style.transform='scale('+scale+')';
 });
 all('.scale').forEach(el=>el.textContent=w+' × '+h+' · '+Math.round(100*scale)+'%');
 $('zoom').textContent=zoom?'适应窗口':'原尺寸';
 $('zoom').setAttribute('aria-pressed',String(zoom));
}
function navDest(){
 if(scene<3)return scene;
 if(scene<5)return 3;
 return 4;
}
function changePage(n){
 scene=n;st.keyboard=false;st.conditions=false;st.detail=null;st.interrupt=false;st.popover=null;st.original=false;st.fromHome=false;
}
function showArchive(tab,origin=false){
 changePage(tab===2?4:3);st.archive=tab;st.fromHome=origin;
}
function preview(){
 const content=[homepage,classroom,notebook,archive,testing][navDest()]();
 return `<div class="workspace ${st.keyboard?'typing':''}">${content}</div>
 ${st.keyboard?`<div class="kb"><div>${icon('calculator')} 模拟屏幕键盘　${action('kb','收起键盘','action')}</div><div class="keys">${[...'1234567890'].map(n=>`<i>${n}</i>`).join('')}</div></div>`:''}
 ${st.detail!==null||st.interrupt||st.popover?overlay():''}`;
}
function remember(){
 for(const el of all('[data-scroll]')) {
  // 临时放大面板可能把滚动距离压到原锚点之前。只有位置实际变化才覆盖旧锚点。
  if(!el.clientHeight||Number(el.dataset.restored)===el.scrollTop)continue;
  const y=el.scrollTop, r=el.getBoundingClientRect(), scale=r.height/el.offsetHeight;
  const anchors=all('.item,.matrix-row,.record,.mini-item,.diagram,.lesson h4,.pick,.guide,details,.qbody>*,.situation',el);
  const i=anchors.findIndex(x=>x.getBoundingClientRect().bottom>r.top+2);
  st.scroll[el.dataset.scroll]={y,i,delta:i<0?0:(anchors[i].getBoundingClientRect().top-r.top)/scale,edge:y>1&&y+el.clientHeight>=el.scrollHeight-1};
 }
}
function restore(){
 for(const el of all('[data-scroll]')){
  const m=st.scroll[el.dataset.scroll];
  if(!m||!el.clientHeight)continue;
  const r=el.getBoundingClientRect(),scale=r.height/el.offsetHeight;
  const anchors=all('.item,.matrix-row,.record,.mini-item,.diagram,.lesson h4,.pick,.guide,details,.qbody>*,.situation',el);
  el.scrollTop=m.edge?el.scrollHeight:m.y===0?0:anchors[m.i]?(anchors[m.i].getBoundingClientRect().top-r.top)/scale-m.delta:m.y;
  el.dataset.restored=el.scrollTop;
 }
}
function activeDraft(name){
 const field=document.querySelector('[data-draft="'+name+'"]');
 if(!field)return;
 field.focus({preventScroll:true});
 if(name==='home'){const area=field.closest('.home-scroll');area.scrollTop=area.scrollHeight}
 const top=field.closest('.item');
 if(top){
  const box=field.closest('.answers'),ratio=box.getBoundingClientRect().height/box.offsetHeight;
  box.scrollTop+=(top.getBoundingClientRect().top-box.getBoundingClientRect().top)/ratio;
  if(field.getBoundingClientRect().bottom>box.getBoundingClientRect().bottom)box.scrollTop+=((field.getBoundingClientRect().bottom-box.getBoundingClientRect().bottom)/ratio)+6;
 }
}
function render(focus=''){
 setControls();
 const [w,h]=dims(),[label,id,version]=settings[scene];
 $('stage').innerHTML=(mode===2?[0,1]:[mode]).map(n=>`<figure>
 <figcaption><b>${n?'调整后':'调整前'}</b> ${label} · ${n?'布局样例':version+'实测'}<span class="scale"></span></figcaption>
 <div class="screen"><div class="frame" style="width:${w}px;height:${h}px">${n?preview():`<img class="before" src="${asset(id+w)}" alt="${label}历史验收截图">`}</div></div></figure>`).join('');
 for(const el of all('[data-draft]'))el.value=st.drafts[el.dataset.draft]||'';
 if($('q'))$('q').value=st.search;
 if($('keyword'))$('keyword').value=st.keyword;
 if(st.chapterOpen)all('.goals details').forEach((e,j)=>e.open=st.chapterOpen.includes(j));
 fit();restore();
 const popup=document.querySelector('.veil');
 if(popup){
  document.querySelector('.workspace').inert=true;
  popup.querySelector('button').focus({preventScroll:true});
 }else if(focus==='draft')activeDraft(st.focus);
 else if(focus){
   const target=document.querySelector(focus);
   target?.focus({preventScroll:true});
   if(target?.tagName==='INPUT')target.setSelectionRange(target.value.length,target.value.length);
 }
}
function filterBooks(){
 const next=mistakes.findIndex((_,i)=>matchesBook(i));
 st.pick=next;st.showBook=false;st.original=false;delete st.scroll.queue;
}
function handle(key,trigger){
 const [op,arg]=key.split(':'),n=Number(arg);
 const inBar=trigger?.closest('.control');
 const focusKey=inBar?'#'+trigger.parentElement.id+' [data-do="'+key+'"]':'.workspace [data-do="'+key+'"]';
 let focus=focusKey;
 remember();
 const oldFocus=st.focus;
 switch(op){
 case 'scene':changePage(n);if(n===3||n===4)st.archive=n===4?2:1;break;
 case 'size':if(trigger)manual=true;d=n;if(st.keyboard)focus='draft';break;
 case 'mode':mode=n;break;
 case 'nav':changePage(n===3&&st.archive===2?4:n);break;
 case 'backhome':changePage(0);break;
 case 'panel':st.panel=arg;st.keyboard=false;break;
 case 'material':st.material=n;break;
 case 'mini':st.mini=n;delete st.scroll['mini-2'];break;
 case 'openbook':changePage(1);st.material=0;st.panel='full';break;
 case 'more':st.more=!st.more;break;
 case 'home':st.homeMode=n;st.fromHome=false;st.more=false;st.view=0;st.filter='all';st.unrated=false;st.detail=null;delete st.scroll.home;delete st.scroll.archives1;break;
 case 'archive':showArchive(n,!scene);if(n===0)st.unrated=false;break;
 case 'unrated':showArchive(0,true);st.unrated=true;st.chapterOpen=null;delete st.scroll.archives0;break;
 case 'unratedToggle':st.unrated=!st.unrated;st.chapterOpen=null;delete st.scroll.archives0;break;
 case 'summary':showArchive(1,true);st.view=0;st.filter=n?'0.'+n:'all';delete st.scroll.archives1;break;
 case 'source':st.source=n;filterBooks();break;
 case 'clearbook':st.source=0;st.search='';st.kind=0;filterBooks();break;
 case 'pick':
  if(inBar){st.source=0;st.search='';st.kind=0}
  st.pick=n;st.showBook=true;st.original=false;
  if(dims()[0]<960)focus='.back-list';
  break;
 case 'list':st.showBook=false;st.original=false;focus='.pick[aria-pressed=true]';break;
 case 'original':st.original=!st.original;break;
 case 'view':st.view=n;st.filter='all';delete st.scroll.archives1;break;
 case 'filter':st.filter=arg;delete st.scroll.archives1;break;
 case 'day':if(inBar)st.month=new Date(2026,11,1);st.date=st.date===n?0:n;delete st.scroll.archives2;break;
 case 'month':st.month.setMonth(st.month.getMonth()+n);st.date=0;break;
 case 'pending':st.pending=!st.pending;break;
 case 'clearhistory':st.date=0;st.recordType=0;st.keyword='';st.pending=false;break;
 case 'detail':recentTrigger=focusKey;st.detail=n;break;
 case 'popover':recentTrigger=focusKey;st.popover=arg;break;
 case 'interrupt':recentTrigger=focusKey;st.interrupt=true;break;
 case 'close':st.popover=null;st.detail=null;st.interrupt=false;focus=recentTrigger;break;
 case 'jump':st.focus='q'+n;focus='draft';st.conditions=false;break;
 case 'kb':
   st.keyboard=!st.keyboard;st.conditions=false;st.focus=!scene?'home':scene===1?'class':(/^q[012]$/.test(oldFocus)?oldFocus:'q1');
   if(st.keyboard)focus='draft';
   break;
 case 'conditions':st.conditions=!st.conditions;break;
 }
 render(focus);
}
document.addEventListener('click',e=>{
 const trigger=e.target.closest('[data-do]');
 if(trigger)handle(trigger.dataset.do,trigger);
});
document.addEventListener('keydown',e=>{
 if(e.key==='Escape'){
  if(st.detail!==null||st.interrupt||st.popover)handle('close');
  else if(st.keyboard)handle('kb');
  else if(st.original)handle('original');
  else if(scene===2&&st.showBook&&dims()[0]<960)handle('list');
  else if(scene===1&&st.panel==='full')handle('panel:both');
 }else if(e.key==='Tab'&&e.target.closest('.veil')){
  e.preventDefault();document.querySelector('.veil button').focus();
 }else if(e.target.matches('[role="button"]')&&['Enter',' '].includes(e.key)){
  e.preventDefault();e.target.click();
 }else if(e.target.matches('.divider-bar')&&['ArrowRight','ArrowLeft'].includes(e.key)){
  e.preventDefault();setRatio(st.ratio+(e.key==='ArrowRight'?1:-1));
 }
});
function setRatio(x){
 st.ratio=Math.max(38,Math.min(47,Math.round(x)));
 document.querySelector('.learning').style.setProperty('--ratio',st.ratio+'%');
 document.querySelector('.divider-bar').setAttribute('aria-valuenow',st.ratio);
}
document.addEventListener('pointerdown',e=>{
 const el=e.target.closest('.divider-bar');
 if(!el)return;
 e.preventDefault();
 el.setPointerCapture(e.pointerId);
 const r=el.parentElement.getBoundingClientRect();
 el.onpointermove=ev=>{if(el.hasPointerCapture(ev.pointerId))setRatio((ev.clientX-r.left)/r.width*100)};
});
document.addEventListener('focusin',e=>{if(e.target.dataset.draft)st.focus=e.target.dataset.draft});
document.addEventListener('toggle',e=>{
 if(e.target.closest?.('.goals'))st.chapterOpen=all('.goals details').flatMap((x,i)=>x.open?[i]:[]);
},true);
document.addEventListener('compositionend',e=>{
 if(e.target.matches('#q,#keyword'))e.target.dispatchEvent(new Event('input',{bubbles:true}));
});
document.addEventListener('input',e=>{
 const el=e.target;
 if(el.dataset.draft){
  st.drafts[el.dataset.draft]=el.value;
  if(scene===5)document.querySelector('.exam article>.line .far').textContent='已填写 '+[0,1,2].filter(i=>st.drafts['q'+i]?.trim()).length+' / 3 项';
 }else if(['kind','q','keyword','recordType'].includes(el.id)&&!e.isComposing){
   remember();
   if(el.id==='kind'||el.id==='q'){st.kind=+$('kind').value;st.search=$('q').value;filterBooks()}
   else{st.keyword=$('keyword').value;st.recordType=+$('recordType').value}
   render('#'+el.id);
 }
});
document.body.classList.toggle('capture',capture);
document.body.insertAdjacentHTML('afterbegin',symbols+illustrations);
$('zoom').onclick=()=>{zoom=!zoom;fit()};
$('reset').onclick=()=>{st=initial();render()};
window.addEventListener('resize',()=>{if(!manual&&autoDevice()!==d)handle('size:'+autoDevice());else fit()});
render();
