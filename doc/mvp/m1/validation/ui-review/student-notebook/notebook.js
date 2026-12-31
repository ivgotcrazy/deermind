// 第七批只在本地模拟收录、审核与检测记录。切换评审场景会重新建立样本。
document.body.insertAdjacentHTML('afterbegin',symbols);
const el=id=>document.getElementById(id),frame=document.querySelector('.frame');
const esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const params=new URLSearchParams(location.search),sizes={pc:[1366,768],land:[1024,768],port:[768,1024]};
const sources={all:'全部',detection:'正式检测',upload:'自己记录',both:'正式检测 · 自己记录'};
const labels={pending:'待审核',approved:'已收录',rejected:'未通过',withdrawn:'已撤回',expired:'已失效'};
const groups={
 'S39 找错题':{
  list:['我的错题本','试试搜「面粉」、切换题型和来源。双来源在全部里只算一道。'],
  later:['找回第二批的题','保留关键词和来源，回看原检测，返回详情、关闭详情，核对列表和学习室的草稿。'],
  empty:['还没有错题','试试添加错题。未作答不会作为错题出现。'],
  lastEntry:['移出最后一道题','确认移出后，检查空列表与添加入口。'],
  zero:['没有匹配的题','清除筛选再次查找。'],
  readError:['列表读取失败','重试后保留搜索词。'],
  moreError:['加载更多失败','重试追加，保留前十道和位置。']
 },
 'S40 原题与记录':{
  detail:['双来源原题','查看原检测记录，返回后打开学习室。只有原检测里能看到当时的答案。'],
  figure:['看图题 · 仅自己记录','点击配图放大，试试放大、还原和关闭。'],
  retired:['原题已停用','只能回看原题、检测历史或移出。'],
  edition:['重新收录后的题版','对照最新题面和当时检测的题面，回看不切换当前版本。'],
  detailError:['原题未加载','列表仍可使用。重试原题或选择另一题。'],
  origin:['原检测只读回看','点「返回原题」，再检查学习室的未交草稿。'],
  originError:['记录读取失败','重试只读记录或返回原题。']
 },
 'S41–44 添加与校正':window.Upload?.cases||{},
 'S45 收录进度':{
  progress:['收录进度','筛选并展开题面，试试撤回。待审核的题不在错题本内。'],
  noProgress:['暂无申请','先返回，再添加需要归属审核的题。'],
  progressError:['进度未读到','刷新重试。旧信息不能当成最后的审核结论。'],
  approved:['刷新时通过','待审核的题在刷新后才收录，点查看原题。'],
  withdraw:['撤回申请','先取消再确认。撤回不增加已见。'],
  firstApproved:['撤回时审核已通过','以查询结果为准，不能再撤回。'],
  unsure:['撤回回执未到','断网时保留未知，恢复网络后查询同一申请。']
 },
 'S46–47 讲解与练习':window.Study?.cases||{},
 'S48 移出与重收':{
  remove:['移出双来源题','取消仍保留两种来源，确认后可查原检测。'],
  single:['移出个人上传题','移出只影响本空间，不删除历史。'],
  changedSource:['移出前来源变化','原来只有正式检测，新来源到达后重新核对。'],
  gone:['已在别处移出','回到最新列表，不再重复操作。'],
  unknownRemoval:['移出回执未到','先查结果，不能直接重复移出。'],
  recollect:['以后再次答错','先移出，再用评审栏分别模拟旧反馈和新的检测错答。']
 }
};
const cases=Object.assign({},...Object.values(groups));
let scene,N,layer='',lastFocus=null,manual=false;
const button=(key,label,cls='action',extra='')=>`<button type="button" class="${cls}" data-do="${key}" ${extra}>${label}</button>`;
const pressed=b=>`aria-pressed="${!!b}"`;
function notify(text){el('spoken').textContent=text}
function setTab(name){
 el('head').hidden=false;
 el('head').innerHTML=studentNav.head(['首页','学习室','错题本','学习档案'].indexOf(name),'book');
}
function fit(){
 const {clientWidth:w,clientHeight:h}=el('viewport');
 const [width,height]=sizes[el('device').value]||[Math.max(w,740),h];
 const scale=Math.min(1,w/width,h/height);
 Object.assign(el('screen').style,{width:width*scale+'px',height:height*scale+'px'});
 Object.assign(frame.style,{width:width+'px',height:height+'px',transform:`scale(${scale})`});
 const cut=manual?Math.max(0,Math.min(height-466,width<960?340:275)):0;
 el('app').style.height=height-cut+'px';
 el('layer').style.bottom=cut+'px';
 el('keyboardDemo').hidden=!cut;el('keyboardDemo').style.height=cut+'px';
 el('keyboard').setAttribute('aria-pressed',!!cut);
 el('preview').href='?pure&scene='+scene+'&device='+el('device').value;
}
function connection(){
 el('networkLine').hidden=!N.offline;
 el('networkLine').innerHTML='暂时没有网络，已填写的内容还在。'+button('connect','重新连接','link');
 el('network').setAttribute('aria-pressed',N.offline);
 el('network').textContent=N.offline?'恢复网络':'模拟断网';
}
function switchNetwork(){
 N.offline=!N.offline;connection();
 if(N.view==='upload')Upload.draw();
 if(N.view==='study')Study.draw();
}
function showLayer(kind,html,focusKey,wide=false){
 if(!layer)lastFocus=document.activeElement;
 layer=kind;
 el('app').inert=true;
 el('layer').innerHTML=`<section class="sheet panel nb-sheet${wide?' wide':''}" role="dialog" aria-modal="true" aria-labelledby="nbTitle">${html}</section>`;
 (el('layer').querySelector('[data-do="'+focusKey+'"]')||el('layer').querySelector('button'))?.focus({preventScroll:true});
}
function closeLayer(){
 layer='';el('app').inert=false;el('layer').replaceChildren();
 if(lastFocus?.isConnected)lastFocus.focus({preventScroll:true});
 lastFocus=null;
}
function setupProgress(){
 const rows=Array.from({length:23},(_,i)=>{
  const n=i+3;
  const q={id:'review'+n,kind:'blank',type:'填空题',title:'分装 '+n+' 升果汁',stem:`有 ${n} 升果汁，每 ${f(1,2)} 升装一瓶。`,asks:['可以装满 □ 瓶。'],results:[String(n*2)],notes:[n+' ÷ 1/2 = '+2*n+'（瓶）']};
  return {id:q.id,q,status:['pending','rejected','approved','withdrawn','expired'][Math.min(i,4)],date:'12 月 '+(30-i)+' 日'};
 });
 rows[1].reason='题目超出当前学习范围，没有收录。';
 rows[1].q={id:'review4',type:'解答题',title:'圆锥的体积',stem:'圆锥的底面积是 6 平方厘米，高是 5 厘米。',asks:['它的体积是多少立方厘米？']};
 rows[2].q=N.rows.find(x=>x.id==='rope');rows[2].id='rope';rows[2].date=rows[2].q?.date||'12 月 29 日';
 rows[3].q={id:'review6',type:'填空题',title:'分一块蛋糕',stem:'一块蛋糕的 '+f(2,3)+' 平均分给两个人。',asks:['每人分到整块蛋糕的 □。']};
 return rows;
}
function isInBook(id){return N.rows.some(q=>q.id===id)}
function isPending(id){return N.reviews.some(r=>r.id===id&&r.status==='pending')}
function pendingBook(q){
 if(!isPending(q.id))N.reviews.unshift({id:q.id,q,status:'pending',date:'今天'});
 return q.id;
}
function addBook(q){
 const existing=N.rows.find(x=>x.id===q.id);
 if(existing){if(existing.source==='detection')existing.source='both'}
 else N.rows.unshift({...q,source:'upload',date:'今天',seen:true});
 return q.id;
}
function reset(key){
 closeLayer();manual=false;
 scene=Object.hasOwn(cases,key)?key:'list';
 el('scene').value=scene;el('tips').textContent=cases[scene][1]+'　切换场景或重置将恢复本地样例。';
 el('trigger').hidden=scene!=='recollect';el('trigger').textContent='旧回执';el('trigger').disabled=false;
 N={view:'book',rows:questions(),source:'all',type:'',term:'',limit:10,top:0,bodyTop:0,id:'height',detail:scene!=='list',offline:false,more:'idle',notice:'',filter:'all',shown:20,scroll:0,expanded:'',draft:'我想先算出每一份是多少。',history:[],removed:[]};
 N.reviews=setupProgress();N.session=performance.now();
 if(scene==='empty'){N.rows=[];N.reviews=[]}
 if(scene==='lastEntry')N.rows=N.rows.slice(0,1);
 if(scene==='noProgress')N.reviews=[];
 if(scene==='zero')N.term='三角形';
 if(scene==='readError'){N.error=true;N.term='面粉'}
 if(scene==='moreError'){N.more='error';N.top=99999}
 if(scene==='later'){N.limit=20;N.source='detection';N.term='÷';N.id='j8';N.top=99999}
 if(scene==='retired')N.rows[0].retired=true;
 if(scene==='edition')N.rows[0].edition=true;
 if(scene==='changedSource')N.rows[0].source='detection';
 if(scene==='single'||scene==='figure')N.id='rope';
 if(scene==='detailError')N.detailError=true;
 if(['empty','zero','readError','moreError'].includes(scene))N.detail=false;
 N.rows.filter(q=>q.source!=='upload').forEach(q=>N.history.push(q));
 N.progressError=scene==='progressError';N.originError=scene==='originError';
 setTab('错题本');fit();connection();drawBook();
 if(scene==='later')reveal();
 if(Object.hasOwn(groups['S41–44 添加与校正'],scene))startUpload(scene);
 if(Object.hasOwn(groups['S45 收录进度'],scene))showProgress();
 if(Object.hasOwn(groups['S46–47 讲解与练习'],scene))startStudy(scene);
 if(Object.hasOwn(groups['S48 移出与重收'],scene))askRemove();
 if(['withdraw','firstApproved','unsure'].includes(scene))askWithdraw(N.reviews[0]);
 if(['origin','originError'].includes(scene))viewOrigin(current());
}
function current(){return N.rows.find(x=>x.id===N.id)}
function startUpload(key){closeLayer();N.view='upload';Upload.start(key)}
function startStudy(key){closeLayer();N.view='study';Study.start(key,current())}
function goBook(id){
 closeLayer();N.view='book';setTab('错题本');
 if(id&&!isInBook(id)){
  N.id=null;N.detail=false;N.bodyTop=0;N.notice='这道题已移出错题本，学习记录和检测结果仍会保留。';
 }
 if(id&&isInBook(id)){
  if(!visible().some(q=>q.id===id))clearFilters();
  N.id=id;N.detail=true;N.bodyTop=0;N.detailError=false;
  N.limit=Math.max(N.limit,Math.ceil((visible().findIndex(q=>q.id===id)+1)/10)*10);
 }
 drawBook();if(id)reveal();
}

function clearFilters(){Object.assign(N,{term:'',type:'',source:'all',limit:10,top:0,more:'idle',detail:false,detailError:false})}
function searchable(q){
 const div=document.createElement('div');div.innerHTML=[q.title,q.stem,...q.asks,...(q.options||[]).flat()].join(' ');
 div.querySelectorAll('.frac').forEach(e=>e.replaceWith(e.getAttribute('aria-label')||e.textContent));
 return div.textContent.replace(/\s/g,'').toLowerCase();
}
function visible(source=N.source){
 const term=N.term.replace(/\s/g,'').toLowerCase();
 return N.rows.filter(q=>(source==='all'||q.source===source||q.source==='both')&&(!N.type||q.type===N.type)&&(!term||searchable(q).includes(term)));
}
function reveal(){
 const queue=el('bookQueue');
 if(queue?.clientHeight){queue.querySelector('[aria-pressed=true]')?.scrollIntoView({block:'nearest'});N.top=queue.scrollTop}
}
function plainState(title,subtitle,action=''){
 return `<div class="nb-empty">${stamp('deer',100,75)}<h3>${title}</h3><p>${subtitle}</p>${action}</div>`;
}
function questionMarkup(q,zoom=false){
 return `<div class="nb-text"><h3>${esc(q.title)}</h3><p>${q.stem}</p>
 ${q.figure?(zoom?button('zoom',q.figure+'<small>'+icon('zoom-in',18)+'放大配图</small>','nb-figure'):'<div class="nb-figure">'+q.figure+'</div>'):''}
 ${q.asks.map((a,i)=>`<div class="nb-ask">${q.asks.length>1?'<span class="num">'+(i+1)+'</span>':''}<div>${a}${(q.options?.[i]||[]).map((item,j)=>'<p class="nb-opt">'+String.fromCharCode(65+j)+'． '+item+'</p>').join('')}</div></div>`).join('')}</div>`;
}
function listCard(q){
 return button('pick:'+q.id,`<span class="rowmeta">${icon(q.source==='upload'?'notebook-pen':'clipboard-check',17)}${sources[q.source]}<small>${q.type}</small></span>
 <b>${esc(q.title)}</b><span class="desc">${q.stem}</span>${q.retired?'<small>已停用</small>':''}`,'pick',pressed(q.id===N.id));
}
function bookDetail(q){
 const back=button('list',icon('chevron-left',17)+'错题列表','back-list');
 if(!q)return '';
 if(N.detailError)return back+plainState('暂时没能打开这道题','可以重试，也可以先看其他题。',button('retryQ','重新读取'));
 return `<div class="line qhead">${back}<b>${q.type}</b><span>${sources[q.source]}</span><small>${q.date}收录</small>${button('remove','移出','link far')}</div>
 <article class="qbody" id="readQ" tabindex="0" aria-label="错题原题">
 ${q.edition?'<p class="nb-message">已按你最近的收录更新。原检测仍保留当时的题目。</p>':''}
 ${q.retired?'<p class="nb-alert">这道题已停用，可以回看或移出。</p>':''}
 ${questionMarkup(q,true)}
 ${q.source==='upload'?'':button('origin',icon('clock-3')+'查看原检测记录'+icon('chevron-right',16),'link nb-origin')}
 </article>
 ${q.retired?'':`<div class="qfoot">${button('explain',icon('messages-square')+'讲讲这道题','action primary')}${button('redo',icon('rotate-ccw')+'重做原题')}${button('similar',icon('pencil-line')+'照题练')}</div>`}`;
}
function drawBook(){
 const pending=N.reviews.filter(r=>r.status==='pending').length,rows=visible(),only=rows.slice(0,N.limit);
 // 移出后保留列表位置，等待学生主动选题。
 if(N.id!==null&&!only.some(q=>q.id===N.id))N.id=only[0]?.id;
 const q=current();
 const search=`<div class="searchline"><input id="find" type="search" maxlength="100" placeholder="搜索题目" aria-label="搜索题目" value="${esc(N.term)}">
 <select id="kind" aria-label="按题型筛选">${['','填空题','选择题','判断题','解答题'].map(t=>`<option value="${t}" ${N.type===t?'selected':''}>${t||'全部题型'}</option>`).join('')}</select></div>
 <div class="subnav">${['all','detection','upload'].map(k=>button('filter:'+k,sources[k]+(N.error?'':' '+visible(k).length),'',pressed(N.source===k))).join('')}</div>`;
 let content;
 if(N.error)content=plainState('暂时没能读到错题','你的筛选条件还在。',button('retryList','重试'));
 else if(!N.rows.length)content=plainState('还没有收录错题','正式检测中答错的题会收在这里。你也可以拍照添加。');
 else if(!only.length)content=plainState('没有找到符合条件的题','试试更短的关键词，或清除筛选。',button('clear','清除筛选'));
 else content=`<div class="queue" id="bookQueue" tabindex="0" aria-label="错题列表">${only.map(listCard).join('')}${listFooter({shown:only.length,total:rows.length,unit:'道',step:10,more:'more',top:'top',state:N.more})}</div>`;
 el('body').innerHTML=`<main class="note-wrap"><div class="note-head line"><h2>我的错题本</h2>${button('progress',icon('clock-3')+'收录进度'+(!N.progressError&&pending?' · '+pending+' 待审核':''),'link far')}${button('photo',icon('camera')+'添加错题','action primary')}</div>
 ${N.notice?`<div class="nb-notice line" role="status">${esc(N.notice)}${button('dismiss','知道了','link far')}</div>`:''}
 <div class="notebook${N.detail&&q&&!N.error?' chosen':''}${!only.length||N.error?' solo':''}">
 <section class="panel qlist">${N.rows.length?search:''}${content}</section>
 ${only.length&&!N.error?'<section class="panel qdetail">'+(q?bookDetail(q):plainState('从左侧选择一道题','选好后就能查看原题、听讲解或重做。'))+'</section>':''}
 </div></main>`;
 for(const [id,key] of [['bookQueue','top'],['readQ','bodyTop']]){
  const node=el(id);if(!node)continue;
  node.scrollTop=N[key];node.onscroll=()=>{if(node.isConnected&&node.clientHeight)N[key]=node.scrollTop};
 }
 if(el('kind'))el('kind').onchange=e=>filter('type',e.target.value);
 if(el('find'))el('find').oninput=e=>{
  if(e.isComposing)return;
  const pos=e.target.selectionStart;filter('term',e.target.value);
  el('find').focus({preventScroll:true});el('find').setSelectionRange(pos,pos);
 };
}
function filter(k,v){
 Object.assign(N,{[k]:v,limit:10,top:0,more:'idle',id:undefined,detail:false,bodyTop:0,detailError:false,notice:''});
 drawBook();notify('找到 '+visible().length+' 道题');
}
// 原检测沿用检测讲评的头部、分问原答和反馈。只演示与该题有关的记录。
const abilityNames={height:'已知部分量和分率求整体',milk:'根据每份量判断有几份',select:'找出相等的分数除法算式',judge:'比较商与被除数的大小',blank:'根据每份量判断有几份'};
const showMath=text=>esc(text).replace(/(\d+)\/(\d+)/g,(_,a,b)=>f(a,b));
function viewOrigin(q){
 if(N.view!=='origin'){
  N.original=q;
  history.pushState({note:N.session,origin:q.id},'');
 }
 N.view='origin';el('head').hidden=true;
 const old=q.edition?{...q,stem:q.stem.replace('150 厘米','150 cm')}:q;
 const answers={
  height:['150 × 15/16 = 140.625（厘米）',''],milk:['6 × 3/4 = 4.5（盒）','1.5 升'],
  select:[q.results[0]==='A'?'B':'A'],judge:[q.results[0]==='正确'?'错误':'正确'],blank:['1']
 }[q.kind];
 const head=`<div class="exam-head"><div class="line">${icon('clipboard-check',24)}<h3>原检测</h3><i class="divider"></i><span>分数除法 · 正式检测</span>${button('returnOrigin','返回原题','link far')}</div></div>`;
 const parts=old.asks.map((ask,i)=>{
  const answer=answers[i],status=!answer?'未作答':i?'回答正确':'回答有误';
  const options=old.kind==='judge'?['正确','错误']:old.options?.[i];
  const original=options?options.map((opt,j)=>{
   const code=String.fromCharCode(65+j),label=old.kind==='judge'?opt:code;
   return `<div class="nb-choice${answer===label?' chosen':''}">${answer===label?'我的选择　':''}${old.kind==='judge'?opt:code+'．'+opt}</div>`;
  }).join(''):answer?'<div class="echo">'+showMath(answer)+'</div>':'';
  return `<div class="item" tabindex="-1" id="original-${i}"><div class="prompt"><b>${i+1}</b><p>${ask}</p></div>${original}
   <div class="banner ${!answer?'info':i?'good':'warm'}"><b>${status}</b><div>${answer?showMath(old.notes[i]):'交题时这里留空了，不算答错。'}</div></div></div>`;
 }).join('');
 const jumps=old.asks.length>1?old.asks.map((_,i)=>button('jump:'+i,'第 '+(i+1)+' 问','link')).join(''):'';
 const content=N.originError?plainState('原记录暂时打不开','返回原题不影响当前练习。',button('retryOrigin','重试')):`
 <main class="panel exam-body"><section tabindex="0"><span class="type">${old.type}</span><h3>${esc(old.title)}</h3><p>${old.stem}</p>
 ${old.edition||old.retired?'<p class="banner warm">当时的题目 · 此版已停用</p>':''}</section>
 <article><div class="line"><h3>原答与讲评</h3><div class="line far">${jumps}</div></div>
 <div class="answers" aria-label="本题记录" tabindex="0">${parts}</div></article></main>
 <footer class="exam-foot"><div class="line">${abilityNames[q.kind]?button('ability','查看对应能力','link'):''}</div></footer>`;
 el('body').innerHTML=`<div class="exam review nb-review-page">${head}${content}</div>`;
 el('body').querySelector('[data-do=returnOrigin]').focus({preventScroll:true});
}
function openAbility(){
 showLayer('ability',`<h3 id="nbTitle">掌握情况</h3><small>第一单元 · 分数除法</small><h3>${abilityNames[N.original.kind]}</h3>
 <p class="nb-message">本题 · 独立</p><p>这份记录只保留了当时的作答和讲评。请到学习档案查看最新的掌握情况。</p>
 <div class="nb-actions">${button('close','关闭','action primary')}</div>`,'close');
}
window.addEventListener('popstate',e=>{
 const state=e.state;
 if(state?.note===N.session&&state.origin===N.original?.id&&N.original&&isInBook(state.origin)){
  if(N.view==='book'&&N.id===state.origin){N.view='origin';viewOrigin(N.original)}
  if(N.view!=='origin')return;
  if(state.ability)openAbility();else closeLayer();
 }else if(N.view==='origin'){
  goBook();
  el('body').querySelector('[data-do=origin]')?.focus({preventScroll:true});
 }
});
function currentDraft(){
 if(window.Study?.resume?.())return;
 N.view='draft';setTab('学习室');
 el('body').innerHTML=`<main class="nb-history"><div class="line"><h2>学习室</h2>${button('returnBook','返回错题本','link far')}</div>
 <section class="panel"><b class="line">${stamp('deer',58,44)} 小鹿老师</b><div class="nb-draft"><small>随堂练习 · 继续刚才的作答</small><p>一张纸的 ${f(4,5)} 平均分成 2 份。</p>
 <p>1　每份占整张纸的几分之几？</p><p>${f(2,5)}</p>
 <label for="draft">2　你是怎么想的？</label><textarea id="draft" rows="4">${esc(N.draft)}</textarea></div></section></main>`;
 el('draft').oninput=e=>N.draft=e.target.value;
}


function navigation(name){
 if(N.view==='upload')return Upload.leave();
 if(N.view==='study'&&name!=='学习室')return Study.leave();
 if(N.view==='origin'&&name==='错题本')return goBook();
 if(name==='错题本')return goBook();
 if(name==='学习室')return currentDraft();
 window.open(studentNav.page('archive',name==='首页'?'all':'mastery'),'_blank','noopener');
}
el('scene').innerHTML=Object.entries(groups).map(([title,items])=>`<optgroup label="${title}">${Object.entries(items).map(([key,[label]])=>`<option value="${key}">${label}</option>`).join('')}</optgroup>`).join('');
el('scene').onchange=e=>reset(e.target.value);
el('reset').onclick=()=>reset(scene);
el('help').onclick=()=>{el('tips').hidden=!el('tips').hidden;el('help').setAttribute('aria-expanded',!el('tips').hidden);fit()};
el('keyboard').onclick=el('fold').onclick=()=>{manual=!manual;fit()};
el('network').onclick=switchNetwork;
el('device').onchange=fit;
window.addEventListener('resize',fit);
if(sizes[params.get('device')])el('device').value=params.get('device');
el('bench').hidden=params.has('pure');
reset(params.get('scene')||'list');


function showProgress(){
 const batch=N.view==='upload';
 const r=batch?N.reviews.filter(x=>Upload.inBatch(x.id)):N.reviews,shown=r.filter(x=>N.filter==='all'||x.status===N.filter);
 const old=el('reviews')?.scrollTop??N.scroll;
 const tabs=Object.entries({all:'全部',...labels}).map(([k,v])=>button('reviewFilter:'+k,v,'',pressed(N.filter===k))).join('');
 const review=r=>{
  const q=r.q,b=N.expanded===r.id;
  const text={approved:isInBook(q.id)?'已通过审核，可以在错题本里查看。':'这次申请已通过。题目后来已移出。',rejected:esc(r.reason?.trim()||'这次申请未通过。'),expired:'原申请已失效。需要时可以重新拍照。',withdrawn:'这次申请已取消，没有新增错题。',pending:'老师还在确认这道题是否属于当前学习范围。'}[r.status];
  return `<article class="nb-review">
   <div class="line"><span class="nb-status ${r.status}">${labels[r.status]}</span><small>${esc(r.date)}</small></div>
   ${button('expand:'+r.id,'<b>'+esc(q.title)+'</b>'+icon(b?'chevron-down':'chevron-right'),'nb-expand','aria-expanded="'+b+'"')}
   ${b?questionMarkup(q):''}
   <div class="nb-row"><p>${text}</p>${r.status==='pending'?button('withdraw:'+r.id,'撤回申请','link'):!batch&&r.status==='approved'&&isInBook(q.id)?button('see:'+r.id,'查看原题','link'):''}</div>
  </article>`;
 };
 const rows=shown.length?shown.slice(0,N.shown).map(review).join('')+listFooter({shown:Math.min(shown.length,N.shown),total:shown.length,more:'moreReviews',top:'reviewTop',state:N.reviewMore}):plainState(r.length?'这里还没有申请':'还没有提交过审核','需要确认学习范围的题，可以在这里查看进度。');
 showLayer('progress',`<div class="line"><h3 id="nbTitle">${batch?'本次收录进度':'收录进度'}</h3>${button('refresh',icon('rotate-ccw')+'刷新','link far')}${button('close','关闭','link')}</div>
 ${N.progressError||batch?'':'<div class="subnav">'+tabs+'</div>'}
 ${N.msg?'<p role="status" class="nb-message">'+esc(N.msg)+'</p>':''}
 <div id="reviews" tabindex="0">${N.progressError?plainState('暂时无法确认进度','联网后请刷新，先不用重新提交。',button('refresh','重新读取')):rows}</div>`,'close',true);
 const area=el('reviews');area.scrollTop=old;area.onscroll=()=>{if(area.isConnected)N.scroll=area.scrollTop};
}
function askWithdraw(r,unknown=false){
 N.pending=r;
 showLayer('withdraw',`<h3 id="nbTitle">${unknown?'还不能确认是否已撤回':'撤回这次申请？'}</h3>
 <b>${esc(r.q.title)}</b><p>${unknown?(N.offline?'暂时没有网络，恢复后请核对原申请。':'先查询这次申请的结果，不用重新撤回。'):'撤回后，这道题不会通过本次申请收录。'}</p>
 <div class="nb-actions">${unknown?button('probe','查询进度','action primary'):button('confirmWithdraw','确认撤回','action nb-danger')+button('progress','先不撤回','action primary')}</div>`,unknown?'probe':'progress');
}
function approve(r){
 if(r.status!=='pending')return;
 r.status='approved';N.filter='all';addBook(r.q);N.expanded=r.id;N.msg='已通过审核，题目已收录。';
}
function withdraw(probe){
 const r=N.pending;
 if(N.offline||(!probe&&scene==='unsure')){N.unresolved=true;return askWithdraw(r,true)}
 N.unresolved=false;
 if(scene==='firstApproved'){approve(r);N.msg='老师已先通过审核。题目已收录，无需再撤回。'}
 else if(r.status==='pending'){
  r.status='withdrawn';N.msg='申请已撤回。';
  if(r.id==='u6'&&typeof rememberSample==='function')rememberSample('已撤回');
 }
 N.filter='all';N.scroll=0;
 if(N.view==='upload')Upload.withdrawn(r.id);else drawBook();
 showProgress();
}
function askRemove(unknown=false){
 const q=current();N.removalId=q.id;
 showLayer('remove',`<h3 id="nbTitle">${unknown?'还不能确认是否移出':'移出这道题？'}</h3><b>${esc(q.title)}</b>
 ${unknown?'<p>'+(N.offline?'暂时没有网络。恢复后请查询移出结果。':'请先查询结果，避免再次移出。')+'</p>':`<p>${q.source==='both'?'这道题来自正式检测和自己记录，两个来源会一起移出。':''}移出后，小鹿老师不再根据这条错题推荐练习。学习记录和检测结果都会保留。</p>`}
 <div class="nb-actions">${unknown?button('probeRemove','查询结果','action primary'):button('confirmRemove','确认移出','action nb-danger')+button('close','取消','action primary')}</div>`,unknown?'probeRemove':'close');
}
function removeEntry(probe){
 const q=current();if(!q||q.id!==N.removalId)return;
 if(N.offline||(!probe&&scene==='unknownRemoval')){N.unresolved=true;return askRemove(true)}
 N.unresolved=false;closeLayer();
 if(scene==='changedSource'&&q.source==='detection'){
  q.source='both';N.notice='这道题新增了「自己记录」来源。请核对后再决定是否移出。';return drawBook();
 }
 N.removed.push(q);N.rows=N.rows.filter(x=>x.id!==q.id);
 N.id=null;N.detail=false;N.bodyTop=0;
 N.notice=scene==='gone'?'这道题已在别处移出。列表已更新。':'已移出错题本。原有学习记录和检测结果已保留。';
 drawBook();notify(N.notice);
}
function laterReceipt(){
 const q=N.removed[0];
 if(!q){N.notice='请先确认移出，再试旧回执和新的检测。'}
 else if(!N.replayed){N.replayed=true;N.notice='收到原检测的同一份反馈，没有重复收录。';el('trigger').textContent='新错答'}
 else if(!isInBook(q.id)){
  N.rows.unshift({...q,source:'detection',date:'今天'});N.notice='在新的正式检测中再次答错，已按本次检测重新收录。';el('trigger').disabled=true;
  return goBook(q.id);
 }
 drawBook();
}
function zoom(large=false){
 showLayer('zoom',`<div class="line"><h3 id="nbTitle">原题配图</h3>${button('scale',large?'还原':'放大','link far')}${button('close','关闭','link')}</div>
 <div class="nb-zoom${large?' big':''}" tabindex="0">${current().figure}</div>`,'close',true);
}
function loadMore(reviews){
 const state=N,field=reviews?'reviewMore':'more';
 if(N[field]==='busy')return;
 N[field]='busy';
 const paint=reviews?showProgress:drawBook;
 paint();
 setTimeout(()=>{
  if(state!==N||N[field]!=='busy')return;
  N[field]=N.offline?'error':'idle';
  if(!N.offline)N[reviews?'shown':'limit']+=reviews?20:10;
  if(N.view==='book'&&(reviews?layer==='progress':true))paint();
 },380);
}
function handle(key){
 const [cmd,id]=key.split(':');
 if(N.view==='book'){
  if(el('bookQueue')?.clientHeight)N.top=el('bookQueue').scrollTop;
  if(el('readQ')?.clientHeight)N.bodyTop=el('readQ').scrollTop;
  if(el('reviews'))N.scroll=el('reviews').scrollTop;
 }
 if(cmd==='connect')return switchNetwork();
 if(layer==='account'&&['close','dismiss'].includes(cmd))return closeLayer();
 if((cmd==='switch'&&id!=='0'||cmd==='leave')&&N.view==='upload'){
  return showLayer('account','<h3 id="nbTitle">还有题目正在添加</h3><p>请先完成或取消添加，再切换空间或退出登录。</p>'+button('close','返回添加错题','action primary'),'close');
 }
 if(cmd==='switch'){
  closeLayer();
  if(id!=='0')location.assign(studentNav.page('entry','few'));
  return;
 }
 if(studentNav.actions(cmd,id,(title,content,style)=>{
  showLayer('account','<div class="sheet-head line"><h3 id="nbTitle">'+title+'</h3>'+button('close','关闭','link far')+'</div>'+content,style==='nav-confirm'?'dismiss':'close');
  el('layer').firstChild.classList.add(style);
 }))return;
 if(cmd==='nav')return navigation(id);
 if((N.view==='upload'&&!['progress','withdraw'].includes(layer))||N.view==='study')return;
 switch(cmd){
  case 'close':if(layer==='ability')history.back();else closeLayer();break;
  case 'filter':filter('source',id);break;
  case 'clear':clearFilters();drawBook();break;
  case 'pick':N.id=id;N.detail=true;N.detailError=N.offline;N.bodyTop=0;N.notice='';drawBook();break;
  case 'list':N.detail=false;drawBook();requestAnimationFrame(reveal);break;
  case 'retryList':N.error=N.offline;drawBook();break;
  case 'retryQ':N.detailError=N.offline;drawBook();break;
  case 'top':el('bookQueue').scrollTop=0;break;
  case 'more':loadMore(false);break;
  case 'photo':startUpload('photo');break;
  case 'zoom':zoom();break;
  case 'scale':zoom(!el('layer').querySelector('.big'));break;
  case 'origin':N.originError=N.offline;viewOrigin(current());break;
  case 'returnOrigin':history.back();break;
  case 'returnBook':goBook();break;
  case 'jump':el('original-'+id).focus({preventScroll:true});el('original-'+id).scrollIntoView({block:'start'});break;
  case 'ability':history.pushState({...history.state,ability:true},'');openAbility();break;
  case 'retryOrigin':N.originError=N.offline;viewOrigin(N.original);break;
  case 'explain':case 'redo':case 'similar':startStudy(cmd);break;
  case 'dismiss':N.notice='';drawBook();break;
  case 'progress':N.msg='';showProgress();break;
  case 'refresh':
   N.progressError=N.offline;N.msg=N.offline?'':'刚刚已刷新。';
   if(!N.offline&&scene==='approved')approve(N.reviews[0]);
   if(N.view==='book')drawBook();
   showProgress();break;
  case 'reviewFilter':N.filter=id;N.msg='';N.shown=20;N.scroll=0;N.expanded='';el('reviews').scrollTop=0;showProgress();break;
  case 'moreReviews':loadMore(true);break;
  case 'reviewTop':el('reviews').scrollTop=0;break;
  case 'expand':N.expanded=N.expanded===id?'':id;showProgress();break;
  case 'see':goBook(id);break;
  case 'withdraw':askWithdraw(N.reviews.find(r=>r.id===id));break;
  case 'confirmWithdraw':withdraw(false);break;
  case 'probe':withdraw(true);break;
  case 'remove':askRemove();break;
  case 'confirmRemove':removeEntry(false);break;
  case 'probeRemove':removeEntry(true);break;
 }
}
frame.addEventListener('click',e=>{
 const b=e.target.closest('[data-do]');if(b&&!b.disabled)handle(b.dataset.do);
});
document.addEventListener('keydown',e=>{
 if(e.key==='Tab'&&layer){
  const list=[...el('layer').querySelectorAll('button:not(:disabled),[tabindex="0"]')];
  const first=list[0],last=list.at(-1);
  if(e.shiftKey&&e.target===first){last.focus();e.preventDefault()}
  if(!e.shiftKey&&e.target===last){first.focus();e.preventDefault()}
 }
 if(e.key==='Escape'&&layer&&!N.unresolved){e.preventDefault();layer==='withdraw'?showProgress():handle('close')}
 if(['Enter',' '].includes(e.key)&&e.target.closest('#head [data-do]')){e.preventDefault();e.target.closest('[data-do]').dispatchEvent(new MouseEvent('click',{bubbles:true}))}
});
el('trigger').onclick=()=>{if(N.view==='book'&&!layer)laterReceipt()};

