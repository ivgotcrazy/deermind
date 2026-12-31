document.body.insertAdjacentHTML('afterbegin',symbols+illustrations);
const board=document.querySelector('.frame');
const devices={pc:[1366,768],land:[1024,768],port:[768,1024]};
const roomCases={
 learn:['对照讲解 · 分纸','在图示里前后翻步。尝试框选、翻页、拖动分隔线，再向小鹿提问。'],
 blank:['新空间 · 自由交谈','打开材料，或点「我想学分数除法」再发送。可接受或拒绝新教学。'],
 scroll:['长对话 · 回到断点','向上滚动到早先的讲解，再切换宽度、材料和菜单，检查阅读位置。'],
 daily:['每日挑战 · 继续练习','从本题去查错题，再点学习室。保留作答，提交后不计能力评价。'],
 chatLong:['长对话 · 查看更早的消息','滚到顶部，查看更早的消息。原消息位置不变，继续往上可读更早的内容。'],
 draft:['草稿 · 引用选区','附着的引用随问题保留。翻页、收起材料后再发送，点消息可回到原选区。'],
 keep:['错题本 · 已有草稿','输入框里写了一半。尝试讲一讲，保留原文并引用，再翻看教材后发送。'],
 practice:['随堂练习 · 小鹿老师发题','上滑看自己的练习请求，下滑查看后续提问。提交后，原题保留你的作答，老师另发讲评。'],
 cite:['教师引用 · 不打断阅读','点「查看回复进度」。老师给出第 5 页引用，点击前不切走你正在看的错题。'],
 proof:['长算式 · 法则推导','放大原页，核对推导。试试点击教师的教材引用。'],
 skillsLong:['长列表 · 30 项能力','先选第 2 节或未评价，再到列表末尾加载。返回卡片时保留筛选和已读范围。'],
 wrongLong:['长列表 · 27 道错题','搜索「科普书」或选题型。试试断网时加载下一批，恢复连接后原地重试。'],
 closed:['已结束 · 只读回看','回看历史和教材。不能向已结束的教学发送消息。'],
 ...studyCases,
 ...recoveryCases,
 ...retestCases
};
let W,workspaces,mathTarget,manualKeys=false,editing=null;
const vertical=()=>board.clientWidth<960;
const info=(title,text,id,label,blue=false)=>`<section class="callout ${blue?'blue':''}" role="status"><div><h4>${title}</h4><div>${text}</div></div>${label?control(id,label,'action',offlineNow):''}</section>`;
function announce(text){$('spoken').textContent=text}
function makeWorkspace(key){
 const b=key==='blank';
 const rooms=Object.fromEntries(['teach','height','challenge','free','proof','child'].map(k=>[k,createRoom(k)]));
 const mat={tab:0,page:2,box:spots[2][1],fit:true,zoom:1,drawing:false,bad:key==='pageError',center:[.45,.509],positions:{},chapter:0,status:-1,query:'',aspect:-1,openSkill:-1,kind:-1,screen:'page'};
 const active=({blank:'free',proof:'proof',child:'child',height:'height',answerLost:'height',daily:'challenge'})[key]||'teach';
 const a=rooms[active];
 if(key==='skillsLong'){mat.tab=1;mat.chapter=-1}
 if(key==='wrongLong')mat.tab=2;
 if(key==='chatLong'){
   a.turns.unshift(...earlierExamples());
   a.anchor={key:'turn-25',dy:92,bottom:false};
 }
 if(key==='directoryLong')mat.expanded=[true,false,false,false];
 if(key==='directory'||key==='directoryLong'){
   Object.assign(mat,{screen:'directory',page:3,box:spots[3][0],center:[.52,.49]});
   a.anchor={key:'turn-0',dy:6,bottom:false};
 }
 if(key==='proof'){mat.page=5;mat.box=spots[5][0]}
 if(['height','answerLost'].includes(key)){mat.page=8;mat.box=spots[8][0];mat.center=[.48,.748]}
 if(['skills','due','unclear','empty'].includes(key))mat.tab=1;
 if(key==='targeted'||key==='noTest'){mat.tab=1;mat.chapter=2}
 if(key==='due'||key==='unclear')mat.chapter=1;
 if(key==='unclear')mat.status=2;
 if(key==='unrated'){mat.tab=1;mat.chapter=-1;mat.status=3}
 if(key==='practice'){
   mat.tab=1;mat.chapter=1;mat.openSkill=4;mat.aspect=0;
   a.title=names[4];
   const request={type:'ask',text:'我想练一练「独立」。',ref:{...skillRef(4),k:0,name:names[4]+' · 独立'}};
   a.turns=[request];
   replyToCard(a,request);
   a.turns.push({type:'ask',text:'写完算式，还需要说明理由吗？'},{...teacherNote('写出改写后的乘法算式，再算出最简结果就可以了。'),replies:[]});
   a.anchor={key:'turn-1',dy:10,bottom:false};
 }
 if(key==='natural')a.draft='我们学到哪里了？';
 if(['cite','wrong','keep'].includes(key))mat.tab=2;
 if(key==='keep')a.draft='这里为什么不能直接乘？';
 if(['draft','offline'].includes(key)){a.draft='我还没看懂这里为什么';a.ref=bookRef(2,mat.box)}
 if(key==='adopted')mat.screen='adopted';
 if(key==='child'){rooms.teach.draft='这个方法还可以用在';rooms.teach.changed=true}
 if(key==='mixed')addCard(a,'mixed');
 if(key==='mixed'||key==='daily'||key==='height'||key==='answerLost')a.anchor={key:'turn-'+(a.turns.length-1),dy:10,bottom:false};
 if(key==='closed')a.closed=true;
 if(key==='noTask')a.draft='我想试一试';
 if(key==='scroll'||key==='delayed'){
   a.turns.unshift(...[
    ['分数除法和整数除法有什么联系？','都可以表示平均分，关键是看把什么分给几个人。'],
    ['能举个例子吗？','把 4 张纸平均分给 2 个人，每人有 2 张。如果只有一张纸的一部分，又怎么分呢？'],
    ['是不是要画图？','可以先画一张纸来帮忙。把它分成五个相等的小格，每格就是一个五分之一。'],
    ['我涂了四格。','先看涂色部分。这 4 个小格是我们要平均分的量。'],
    ['那最后一格呢？','留白的部分并没有拿来分。我们仍然用整张纸作整体。']
   ].flatMap(([q,r])=>[{type:'ask',text:q},teacherNote(r)]));
 }
 if(['cite','received','lost','delayed'].includes(key)){
   a.turns.push({type:'ask',text:'等式两边为什么可以同时乘？',ref:bookRef(5,spots[5][0])});
   a.pending={at:a.turns.length-1,status:['cite','delayed'].includes(key)?'slow':'uncertain'};
 }
 const home=example(b||key==='empty'?'fresh':'all');
 // 复测按具体方面安排。迁移场景用相同概率展示尚未到期的情况。
 const dueAspects=['targeted','noTest'].includes(key)?{4:0}:{4:0,8:2};
 home.due=home.due.filter(d=>Object.hasOwn(dueAspects,d.id)).map(d=>({...d,k:dueAspects[d.id]}));
 const w={caseName:key,rooms,active,mat,panel:b||key==='delayed'?'hidden':'both',ratio:42,view:1,arch:0,goal:-1,started:b?['free']:[...new Set([active,'teach','height'])],home,homeInput:'',otherScroll:{},notebook:-1};
 setupReading(w,key);
 setupSkills(w,key);
 setupExcerpt(w,key);
 setupStudy(w,key);
 setupRecovery(w,key);
 setupRetest(w,key);
 return w;
}
function resetRoom(key){
 closeLayer();spaceId=0;manualKeys=false;offlineNow=key==='offline';scene=key;
 workspaces=[makeWorkspace(key),makeWorkspace('blank')];W=workspaces[0];s=W.home;
 $('scene').value=key;$('preview').href='?pure&scene='+key;$('tips').textContent=roomCases[key][1]+'　仅为本地样板，切换样例重置进度。';
 fitBoard();renderApp();
 if(W.entryAbility!=null)skillDrawer(W.entryAbility);
}
function fitBoard(){
 const {clientWidth:w,clientHeight:h}=$('viewport');
 const [width,height]=devices[$('device').value]||[Math.max(w,740),h];
 const factor=Math.min(1,w/width,h/height);
 Object.assign($('screen').style,{width:width*factor+'px',height:height*factor+'px'});
 Object.assign(board.style,{width:width+'px',height:height+'px',transform:`scale(${factor})`});
 const keyboard=manualKeys||height<530||(width<960&&height<710&&!!board.querySelector('textarea:focus,input:focus'));
 const searching=keyboard&&W.view===1&&W.panel!=='hidden'&&editing?.isConnected&&editing.id==='search';
 board.classList.toggle('search-keys',!!searching);
 board.classList.toggle('keys-up',keyboard&&W.view===1&&!searching);
 const cut=manualKeys&&W.view===1?Math.min(width>=960?300:340,height-390):0;
 $('app').style.height=`calc(100% - ${Math.max(0,cut)}px)`;
 $('keyboardDemo').hidden=cut<=0;$('keyboard').setAttribute('aria-pressed',manualKeys);
 if($('feed')){
   const fit=document.querySelector('.pagefoot .fit');
   if(fit&&W.mat.fit)fit.innerText=vertical()&&!W.mat.forceFit&&W.panel!=='full'?'100%':'整页';
   sizePaper();restoreFeed();revealInput()}
}
function rememberFeed(){
 const flow=$('feed');if(!flow||!flow.clientHeight)return;
 const top=flow.getBoundingClientRect().top,scale=board.getBoundingClientRect().width/board.clientWidth;
 const first=[...flow.querySelectorAll('[data-anchor]')].find(n=>n.getBoundingClientRect().bottom>top+6);
 const focused=flow.querySelector(':focus')?.closest('.part');const node=focused||first;
 if(node)currentRoom().anchor={key:node.dataset.anchor,dy:(node.getBoundingClientRect().top-top)/scale,bottom:flow.scrollHeight-flow.scrollTop-flow.clientHeight<5&&!focused};
}
function restoreFeed(force=false){
 const flow=$('feed');if(!flow||!flow.clientHeight)return;
 const pos=currentRoom().anchor;
 const anchor=pos&&flow.querySelector(`[data-anchor="${pos.key}"]`);
 if(!force&&!pos&&currentRoom().turns.length===1&&currentRoom().turns[0].type==='explain')flow.scrollTop=0;
 else if(force||!pos||pos.bottom)flow.scrollTop=flow.scrollHeight;
 else if(anchor){
   const scale=board.getBoundingClientRect().width/board.clientWidth;
   flow.scrollTop+=(anchor.getBoundingClientRect().top-flow.getBoundingClientRect().top)/scale-pos.dy;
 }
 if(force)rememberFeed();
}
function saveLocation(){
 if(W.view===1){rememberFeed();savePaper()}
 else W.otherScroll[W.view]=$('app').querySelector('main')?.scrollTop||0;
}
function openRoom(key,save=true){
 if(save)saveLocation();
 if(!W.rooms[key])return;
 W.started=[key,...W.started.filter(x=>x!==key)];W.active=W.parent===key?'child':key;W.view=1;
 closeLayer();renderApp();
}
function visit(view){
 saveLocation();closeLayer();W.view=view;renderApp();
 const main=$('app').querySelector('main');main?.focus({preventScroll:true});
}
const spaceNames=()=>workspaces.map((w,i)=>i?'分数练习 · 个人空间':'第一单元 · 分数除法');
function topBar(){
 return studentNav.head(W.view,'room',spaceNames()[spaceId]);
}
function renderApp(){
 $('extras').innerHTML=recoveryTools()+retestTools();
 if(W.retest?.screen){renderRetestPage();return}
 $('network').textContent=offlineNow?'恢复连接':'模拟断网';$('network').setAttribute('aria-pressed',offlineNow);
 if(W.assessment){showPaper();return}
 const studyShell=`<main id="studio" tabindex="-1"><section id="materials" aria-label="学习材料" class="panel"></section>
 <div id="divider" role="separator" aria-label="调整材料宽度" aria-orientation="vertical" tabindex="0" aria-valuemin="38" aria-valuemax="47"></div>
 <section id="coach" class="panel" aria-label="跟小鹿老师学习">
 <div id="subject"></div><div id="feed" tabindex="0" aria-label="学习对话"></div>
 <button id="latest" class="action" data-do="latest" hidden>查看新回复 ${icon('chevron-down')}</button><div id="editor"></div></section></main>`;
 $('app').innerHTML=topBar()+recoveryBanner()+
  (W.view===1?studyShell:`<main tabindex="-1" class="home-scroll">${neighbor()}</main>`);
 if(W.view===1){
   const a=currentRoom();refreshMaterial();updateFeed(false,!!a.unread);a.unread=false;fitBoard();
   $('feed').onscroll=({currentTarget:el})=>{
     if(!el.isConnected)return;
     rememberFeed();
     if(el.scrollHeight-el.clientHeight-el.scrollTop<10)$('latest').hidden=true;
   };
 }else{
   fitBoard();document.querySelector('#app main').scrollTop=W.otherScroll[W.view]||0;
 }
}
function refreshMaterial(){
 if(!$('studio'))return;
 const m=W.mat,studio=$('studio');
 const oldScroll=$('materials').querySelector('[data-scroll]');
 if(oldScroll?.clientHeight&&oldScroll.dataset.scroll==='directory')m.positions.directory=oldScroll.scrollTop;
 const focus=document.activeElement.closest?.('#materials [data-do]')?.dataset.do;
 studio.dataset.mode=W.panel;
 studio.style.setProperty('--ratio',W.ratio+'%');$('divider').setAttribute('aria-valuenow',W.ratio);
 $('materials').innerHTML=materials();
 const scroll=$('materials').querySelector('[data-scroll]');
 if(scroll){scroll.scrollTop=m.positions[scroll.dataset.scroll]||0;scroll.onscroll=()=>{if(scroll.isConnected&&scroll.clientHeight)m.positions[scroll.dataset.scroll]=scroll.scrollTop}}
 sizePaper();
 const rail=$('materials').querySelector('.paperrail');
 if(rail){
   rail.addEventListener('scroll',()=>{if(rail.isConnected)savePaper()});
   rail.addEventListener('pointerdown',pageDrag);
   rail.querySelector('img').onerror=()=>{if(rail.isConnected){m.bad=true;refreshMaterial()}};

   if(m.drawing)rail.addEventListener('touchstart',e=>{if(m.drawing)e.preventDefault()},{passive:false});
 }
 $('subject').innerHTML=lessonTitle();restoreFeed();
 if(focus)$('materials').querySelector(`[data-do="${focus}"]`)?.focus({preventScroll:true});
}
function resizeText(input){
 input.style.height='auto'; input.style.height=(input.scrollHeight+2)+'px';
}
function revealInput(){
 const focused=board.querySelector('#feed textarea:focus,.panel-scroll input:focus');
 if(focused)focused.scrollIntoView({block:'nearest'});
}
function updateComposer(){
 if(!$('editor'))return;
 $('editor').innerHTML=composer();
 if($('message'))resizeText($('message'));
}
function updateFeed(bottom=false,arrival=false){
 if(!$('feed'))return;
 const a=currentRoom(),wasReading=a.anchor&&!a.anchor.bottom;
 const active=document.activeElement,focus=active.closest('#feed,#editor')?active:null;
 const range=focus?.tagName==='TEXTAREA'?[focus.selectionStart,focus.selectionEnd]:null;
 $('subject').innerHTML=lessonTitle();$('feed').innerHTML=transcript();updateComposer();
 if(range&&focus.id&&$(focus.id)){
   $(focus.id).focus({preventScroll:true});$(focus.id).setSelectionRange(...range);
 }
 $('feed').querySelectorAll('textarea').forEach(resizeText);
 if(arrival&&!wasReading&&a.turns.at(-1)?.item){
   a.anchor={key:'turn-'+(a.turns.length-1),dy:10,bottom:false};
 }
 restoreFeed(bottom);
 $('latest').hidden=!arrival||bottom||!wasReading||!!a.pending;
 document.querySelectorAll('#materials [data-do^=cite],#materials [data-do^=askCard]').forEach(b=>b.disabled=locked()||W.mat.drawing);
}
function syncInputs(){
 const a=currentRoom(),blocked=locked();
 const send=document.querySelector('#editor [data-do=send]');
 if(send)send.disabled=offlineNow||blocked||!a.draft.trim();
 const prompts=board.querySelector('#editor .prompts');
 if(prompts)prompts.hidden=!!a.draft.trim()||blocked;
 const submit=document.querySelector('#feed [data-do=submit]');
 if(submit)submit.disabled=offlineNow||!!a.pending||!hasAnswer(a.card);
}
function edit(el){
 if(el.id==='search'){W.mat.query=el.value;W.mat.positions.wrongs=0;$('wrongResults').innerHTML=wrongResults();$('wrongResults').scrollTop=0;return}
 if(el.id==='paperAnswer'){
   W.assessment.answers[W.assessment.index]=el.value;
   $('paperCount').textContent='已填写 '+Number(!!el.value.trim())+' / 1 项';
   const submit=document.querySelector('[data-do=commitCheck]');
   if(submit)submit.disabled=!el.value.trim()||offlineNow;
   return;
 }
 if(el.id==='homeMessage'){W.homeInput=el.value;document.querySelector('[data-do=askHome]').disabled=!el.value.trim()||offlineNow;return}
 if(el.tagName!=='TEXTAREA')return;
 if(el.id==='message')currentRoom().draft=el.value;
 else if(el.hasAttribute('data-answer'))currentRoom().card.answers[+el.dataset.answer]=el.value;
 resizeText(el);syncInputs();revealInput();
}
function closeLayer(){
 $('layer').innerHTML='';$('app').inert=false;
 if(opener?.isConnected)opener.focus({preventScroll:true});
 opener=null;dialog='';
}
function showLayer(title,content,style='',focus='dismiss'){
 if(!dialog)opener=document.activeElement;
 dialog=title;
 $('app').inert=true;
 $('layer').innerHTML=`<section class="panel sheet ${style}" role="dialog" aria-modal="true" aria-labelledby="layerTitle">
 <div class="sheet-head line"><h4 id="layerTitle">${esc(title)}</h4>${control('dismiss','关闭','link far')}</div>${content}</section>`;
 ($('layer').querySelector(`[data-do="${focus}"]`)||$('layer').querySelector('button')).focus({preventScroll:true});
}
function openMath(id){
 const target=$(id);
 mathTarget={id,start:target.selectionStart,end:target.selectionEnd};
 showLayer('插入数学符号',`<div class="pagegrid math">${['＋','−','×','÷','＝','/','（','）','□','＜','＞','？'].map(v=>control('symbol:'+v,v,'action')).join('')}</div>`);
}
function insertMath(value){
 closeLayer();const t=$(mathTarget.id);if(!t||t.readOnly)return;
 t.setRangeText(value,mathTarget.start,mathTarget.end,'end');t.focus();edit(t);
}
// 仅用于核对学习室的来源、返回位置与同一份目标能力。
function neighbor(){
 if(W.view===0&&W.retest)return renderRetestHome();
 if(W.view===0){
   const ongoing=W.started.filter(k=>!['child','free'].includes(W.rooms[k].key)&&!W.rooms[k].closed);
   const available=[ongoing.find(k=>k!=='challenge'),W.started.includes('challenge')&&(!W.rooms.challenge.closed||challengeAccepted(W.rooms.challenge))?'challenge':null].filter(Boolean);
   return `<div class="home-body">${hero()}${summaryCard()}${available.length?`<div class="guides ${available.length===1?'solo':'partial'}">${available.map(k=>{
   const a=W.rooms[k],daily=k==='challenge';
   return `<div class="panel guide g0"><div class="ill">${stamp(daily?'flag-art':'story',72,62)}</div><div class="kind">${daily?'每日挑战':'接着学'}</div><h3>${a.title}</h3><small>${daily?'1 道题 · 只练习，不计入能力评价':'上次学到「'+(k==='height'?'爸爸的身高':k==='teach'?stepName(a):'等式的性质')+'」 · 今天 10:20'}</small><div class="actions">${daily&&challengeAccepted(a)?'今日挑战已完成 ✓':control('resume:'+k,(daily?'继续挑战':'继续学习')+next,'action')}</div></div>`;
   }).join('')}</div>`:''}
    <section class="panel ask"><div class="line"><textarea id="homeMessage" aria-label="首页提问" rows="1" placeholder="今天想学什么？或者有什么问题想问小鹿老师？">${esc(W.homeInput)}</textarea>${control('askHome',icon('arrow-up')+'<span class="sr">发送</span>','send',offlineNow||!W.homeInput.trim())}</div><div class="tools">${control('openBook',icon('book-open')+'看教材','action')}${control('testEntry',icon('clipboard-check')+'测一测','action')}</div></section></div>`;
 }
 if(W.adopted&&W.view>=2)return `<div class="destination"><section class="panel surface"><h2>${W.view===2?'错题本':'学习档案'}</h2><p>这个空间里暂时还没有${W.view===2?'错题':'学习记录'}。</p>${control('nav:1','回到学习室','action')}</section></div>`;
 if(W.view===2)return `<div class="destination"><div class="heading"><h2>错题本</h2>${control('nav:1','返回学习室 '+right)}</div>
 <section class="surface panel">${W.notebook===-1?roomList('booklet',roomErrors(),(a,i)=>control('inspect:'+i,a.name+right,'entry')):control('inspect:-1','返回错题列表')+crop(wrongRef(W.notebook))}</section></div>`;
 const controls=['学习目标','掌握情况','学习记录','我的成就'].map((v,i)=>action('archive:'+i,v,'chip',W.arch===i)).join('');
 const tab=W.arch===0?`<div class="line filters">${[-1,0,1,2,3].map(i=>action('group:'+i,(i<0?'第一单元':sections[i])+' · '+chapterItems(i).length,'chip',i===W.goal)).join('')}</div>
 ${roomList('goals',chapterItems(W.goal).filter(t=>s.filter!==4||s.abilities[t.id].status===3),t=>control('ability:'+t.id,names[t.id]+right,'entry'))}`:
 W.arch===1?filters():W.arch===2?roomList('past',[...new Set(W.started)],k=>{const a=W.rooms[k];return control('resume:'+k,`<span>${a.title}<small>${challengeAccepted(a)?'已完成 · 回看':a.closed?'回看':a.unread?'有新回复':k==='challenge'?'查看今日挑战':'回到上次的位置'}</small></span>${right}`,'entry')})||'<p>这里还没有学习记录。</p>':medals();
 return `<div class="destination"><div class="heading"><h2>学习档案</h2>${control('nav:1','返回学习室 '+right)}</div><section class="surface panel"><div class="tabline">${controls}</div>${tab}</section></div>`;
}
function dispatch(code,el){
 const [cmd,arg,extra]=code.split(':'),n=Number(arg);
 if(recoveryAction(cmd,arg,extra,el))return;
 if(retestAction(cmd,arg,extra,el))return;
 if(studyAction(cmd,arg,extra,el))return;
 if(excerptAction(cmd,arg,extra,el))return;
 if(skillAction(cmd,arg,extra,el))return;
 if(readingAction(cmd,arg,extra,el))return;
 switch(cmd){
 case 'spotLink':jumpPage(n,spots[n][+extra]);break;
 case 'toggleSpots':{
   const m=W.mat;
   m.expanded[n]=!m.expanded[n];
   el.setAttribute('aria-expanded',m.expanded[n]);
   el.nextElementSibling.hidden=!m.expanded[n];
   break;
 }
 case 'roomMore':loadRoomRange(arg);break;
 case 'roomTop':roomTop(arg);break;
 case 'aspect':toggleAspect(n,+extra);break;
 case 'askCard':{
   const [,type,id,op,k]=code.split(':');
   prepareQuestion(+type,+id,op,+k);break;
 }
 case 'useRef':case 'usePrompt':{
   const proposed=currentRoom().proposed;
   setQuestion(proposed.ref,cmd==='usePrompt'?proposed.prompt:'');
   break;
 }
 case 'cancelCheck':currentRoom().turns[n].plan.result='已取消。需要时可以再测。';updateFeed();break;
 case 'retryCheck':{
   const p=currentRoom().turns[n].plan;
   if(!offlineNow&&p.missing){p.missing=false;updateFeed(true)}
   break;
 }
 case 'reviewCheck':reviewCheck(n);break;
 case 'beginCheck':beginCheck(n);break;
 case 'commitCheck':advanceCheck(false);break;
 case 'checkHelp':case 'skipCheck':case 'interrupt':checkDialog(cmd);break;
 case 'skipNow':advanceCheck(true);break;
 case 'stopNow':finishCheck('本次检测已中断。');break;
 case 'dismiss':closeLayer();break;
 case 'nav':visit(n);break;
 case 'popover':case 'leave':case 'exitNow':
   studentNav.actions(cmd,arg,(title,body,style)=>{
    showLayer(title,body,style);
    if(style==='nav-confirm')$('layer').querySelector('.primary').focus();
   },spaceNames(),spaceId,Object.values(W.rooms).some(r=>r.pending||['uncertain','unknown','unavailable','querying','sending'].includes(r.card?.stage)));break;
 case 'switch':
   if(n===spaceId){closeLayer();break}
   saveLocation();closeLayer();spaceId=n;W=workspaces[n];W.view=0;s=W.home;manualKeys=false;renderApp();break;
 case 'resume':openRoom(arg);break;
 case 'inspect':if(n>=0)saveLocation();W.notebook=n;renderApp();break;
 case 'goal':case 'group':case 'calendar':case 'trophy':case 'history':case 'archive':case 'stat':case 'filter':
    W.arch=({calendar:2,trophy:3,history:2,archive:n,stat:n===4?0:1,filter:1})[cmd]??0;
    s.filter=['stat','filter'].includes(cmd)?n:0;W.goal=cmd==='group'?n:-1;visit(3);$('app').querySelector('main').scrollTop=0;break;
 case 'reward':{
   const [name,num,unit]=trophy()[n];showLayer(name,`<p>${extra} ${unit} · ${num>=+extra?'已获得':'未获得'}</p>`);break;
 }
 case 'askHome':{
   const a=createRoom('free');a.draft=W.homeInput;W.homeInput='';
   const id='talk'+W.started.length;W.rooms[id]=a;openRoom(id);sendToTeacher();break;
 }
 case 'openBook':W.panel='both';W.mat.tab=0;W.mat.screen=W.adopted?'adopted':'page';visit(1);break;
 case 'testEntry':showLayer('选择检测范围',`<p>可以按章节、能力或自己的描述选择范围。完整的检测流程在检测样板中单独体验。</p>${control('dismiss','返回首页','action')}`);break;
 default:lessonAction(cmd,arg,n,el);
 }
}
function adjust(v){
 W.ratio=Math.max(38,Math.min(47,Math.round(v)));
 $('studio').style.setProperty('--ratio',W.ratio+'%');$('divider').setAttribute('aria-valuenow',W.ratio);sizePaper();restoreFeed();
}
board.addEventListener('pointerdown',e=>{
 if(e.target.id!=='divider')return;
 const b=$('studio').getBoundingClientRect(),divider=e.target;
 divider.setPointerCapture(e.pointerId);divider.onpointermove=ev=>adjust((ev.clientX-b.x)/b.width*100);
 divider.onpointerup=divider.onpointercancel=()=>{divider.onpointermove=null};
});
board.addEventListener('click',e=>{
 const b=e.target.closest('[data-do]');
 if(b){if(!b.disabled)dispatch(b.dataset.do,b);return}
 if(W.mat.openSkill>=0&&e.target.closest('.skill-entry'))toggleAspect(W.mat.openSkill,-1);
});
board.addEventListener('change',e=>{
 const f=e.target.dataset.filter;if(!f)return;W.mat[f]=+e.target.value;W.mat.positions[W.mat.tab===1?'abilities':'wrongs']=0;W.mat.openSkill=-1;W.mat.aspect=-1;refreshMaterial();board.querySelector(`[data-filter="${f}"]`)?.focus({preventScroll:true});
});
board.addEventListener('focusin',e=>{
 if(e.target.matches('textarea,input'))editing=e.target;
});
board.addEventListener('input',e=>edit(e.target));
board.addEventListener('keydown',e=>{
 const el=e.target;
 if(e.isComposing||e.keyCode===229)return;
 if(dialog){
   if(e.key==='Escape'){e.preventDefault();closeLayer();return}
   if(e.key==='Tab'){
     const list=[...$('layer').querySelectorAll('button:enabled,input,select')];
     if(e.shiftKey&&el===list[0]||!e.shiftKey&&el===list.at(-1)){e.preventDefault();list[e.shiftKey?list.length-1:0].focus()}
   }
 }
 if(el.id==='divider'&&['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();adjust(W.ratio+(e.key==='ArrowLeft'?-1:1))}
 if(el.matches('[role=button]')&&['Enter',' '].includes(e.key)){e.preventDefault();el.click()}
 if(el.id==='message'&&e.key==='Enter'&&!e.shiftKey&&!e.isComposing&&e.keyCode!==229){e.preventDefault();sendToTeacher()}
});
$('keyboard').onclick=$('finishKeyboard').onclick=()=>{
 manualKeys=!manualKeys;
 fitBoard();
 if(editing?.isConnected&&editing.offsetHeight){
   editing.focus({preventScroll:true});revealInput();
 }
};
$('network').onclick=()=>changeNetwork();
$('extras').onclick=e=>{const b=e.target.closest('[data-do]');if(b&&!b.disabled)dispatch(b.dataset.do,b)};
$('bench').hidden=params.has('pure')||params.has('capture');
$('device').value=Object.hasOwn(devices,params.get('device'))?params.get('device'):'fit';
$('device').onchange=()=>{rememberFeed();fitBoard()};
$('scene').innerHTML=Object.entries(roomCases).map(([id,v])=>`<option value="${id}">${v[0]}</option>`).join('');
$('scene').onchange=()=>resetRoom($('scene').value);
$('reset').onclick=()=>resetRoom(scene);
$('help').onclick=()=>{$('tips').hidden=!$('tips').hidden;$('help').setAttribute('aria-expanded',!$('tips').hidden)};
resetRoom(Object.hasOwn(roomCases,params.get('scene'))?params.get('scene'):'learn');
new ResizeObserver(fitBoard).observe($('viewport'));
