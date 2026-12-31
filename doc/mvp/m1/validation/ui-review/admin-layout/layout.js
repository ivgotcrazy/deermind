(() => {
// 本地评审专用。原图为阶段 1 走查留档，所有操作仅影响本页。
const archive = '../../../../../../output/playwright/m1-ui1/';
const paper = '../../../../../../.tmp/bnu-books-nov27/6a/005.jpg';
const pages = {
  parse:{title:'教材解析',desk:'27-parse',code:'A19',course:true,
    cue:'试试「专注核对」和原页缩放。平板竖屏可在教材原页与内容树之间切换。',
    note:'标题移入顶栏，留下版本、发布状态和核对工具。桌面与横屏双栏对照，竖屏一次读一栏。切换时保留书页、缩放比例、阅读位置和所选节点。本例只展示书页 2 与第一节的可见节点。'},
  goal:{title:'学习目标',desk:'30-goal',code:'A60',
    cue:'已发布目标共 30 项任务，样例节选 4 项。点击顶栏「学习目标」返回列表，再点击「第一单元 · 分数除法」进入。',
    note:'三步导航与底部操作在同一块工作区，内容较长时中间滚动。已发布目标只能回看。列表有 30 项任务，样例只转录原图中完整可见的前 4 项，不展示未留档的检查结果。'},
  targets:{title:'学习目标列表',desk:'10-target',code:'A56',group:'goal',
    cue:'点击「第一单元 · 分数除法」，查看同一个目标的检查与发布页面。',
    note:'列表、筛选、分页沿用基础视觉方案。顶栏显示模块名。学习目标可以从全局菜单查找，进入详情后仅顶栏增加一级。'},
  space:{title:'学习空间',desk:'33-spacegoal',wide:'34-narrow',code:'A65',
    cue:'任务证据按原图节选。点击顶栏「学习空间」，搜索「测试学生」后再进入，检查返回位置。',
    note:'用一条路径交代学生及目标，将教材与版本放在页签上方。目标结论「待确认」和处理进度「本次评价已完成」分别呈现，日期和依据就近标明。仅展示留档可见的任务与证据。'},
  spaces:{title:'学习空间列表',desk:'16-spaces',code:'A63',group:'space',
    cue:'可搜索「测试学生」，点击该学生进入空间，再从顶栏返回检查原查找条件。',
    note:'保留六条原始列表记录。账号和版本帮助区分同名对象，窄屏把教材与目标放在同一列。支持在本地筛选，以及进入截图对应的测试学生详情。'},
  bank:{title:'课程题库',desk:'08-bank',tall:'18-bank-port',code:'A45',course:true,group:'audit',
    cue:'点击右上角「归属审核」打开队列。关闭后焦点返回这里，保留题库位置。',
    note:'单一列表以正文滚动。题库显示原始统计和前七题。归属审核是课程题库内的局部任务，打开时侧栏与路径不变。'},
  audit:{title:'课程归属审核',desk:'09-queue',code:'A54',course:true,
    cue:'按 Esc 或点击关闭，检查焦点回到「归属审核」。原留档为待审核 0 条。',
    note:'在课程题库上方查看申请，浮层内交代课程、筛选范围和审核后果。显示空队列，不推断其他状态的申请数量。审核归属与核验题目质量是两个业务步骤。'}
};
const sizes={desk:[1366,768],wide:[1024,768],tall:[768,1024]};
const $=id=>document.getElementById(id);
const compact=()=>device!=='desk';
const selectedCourse='小学数学 · 分数除法';
const title='第一单元 · 分数除法';
const raw=new URLSearchParams(location.search).has('raw');
let screen,device,mode,full=false,marked=false,collapsed=false,focusMode=false,part='page',ratio=100,selected=0;
let query='',pageTop=0,bankTop=0,spaceTop=0;
const shot=name=>archive+name+'.png';
const clicker=(action,html,cls='',attr='')=>`<button type="button" data-act="${action}" class="${cls}" ${attr}>${html}</button>`;
const go=(to,label,cls='link')=>clicker('go-'+to,label,cls);
const group=()=>pages[screen].group||screen;
const pager=n=>`<div class="pager">共 ${n} 条<div class="field">10 条/页${icon('chevron-down',14)}</div><span class="muted">${icon('chevron-left',16)}</span><b>1</b><span class="muted">${icon('chevron-right',16)}</span>前往<span class="field">1</span>页</div>`;

function menu(){
  const active={goal:'学习目标',space:'学习空间',parse:'教材解析',audit:'课程题库'}[group()];
  const draw=items=>items.map(([glyph,name])=>{
    const dest={'学习目标':'targets','学习空间':'spaces','教材解析':'parse','课程题库':'bank'}[name];
    const body=icon(glyph)+name;
    const cls='item'+(name===active?' active':'');
    return dest?clicker('go-'+dest,body,cls,name===active?'aria-current="page"':''):`<div class="${cls}">${body}</div>`;
  }).join('');
  return `<div class="brand">${brand}DeerMind</div>
    ${pages[screen].course?`<div class="course">${icon('book-marked',19)}${selectedCourse}</div>${draw(courseItems)}<hr>`:''}${draw(globalItems)}`;
}
function top(){
  const trail=pages[screen].course?['领域管理','小学数学',selectedCourse,screen==='parse'?'教材解析':'课程题库']
    :screen==='goal'?[go('targets','学习目标'),title]
    :screen==='space'?[go('spaces','学习空间'),'测试学生 · '+title]
    :[group()==='goal'?'学习目标':'学习空间'];
  return `<div class="top znav">
    ${clicker('menu',icon(compact()||collapsed?'panel-left':'panel-left-close'), 'toggleNav',`aria-label="${compact()||collapsed?'打开导航':'收起导航'}" aria-expanded="${!compact()&&!collapsed}"`)}
    <div class="path" aria-label="当前位置">${trail.map(x=>`<span>${x}</span>`).join(icon('chevron-right',14))}</div>
    <div class="admin">${icon('user-round',17)}管理员</div></div>`;
}

const treeRows=[
  [0,'全书','教材目录'],[1,'单元','第一单元 分数除法'],[2,'节','分数除法（一）','第 2–3 页'],
  [3,'例题','把 4/5 张纸平均分成 2 份'],[3,'例题','把 4/5 张纸平均分成 3 份'],
  [3,'练习','算一算并补说分数除以整数'],[3,'栏目','练一练','4 题'],
  [2,'节','分数除法（二）','第 4–6 页'],[2,'节','分数除法（三）','第 7–8 页'],[2,'节','整理与复习','第 9–10 页']
];
function tree(){
  return treeRows.map(([indent,label,name,info],n)=>{
    const body=`${n<3?icon('chevron-down',14):n>5?icon('chevron-right',14):'<i></i>'}<small>${label}</small>
      <span>${name}</span><em>${info||(n>2?icon('chevron-right',14):'')}</em>`;
    const cls=`branch depth${indent} ${n===selected?'picked':''}`;
    return n<6?clicker('node-'+n,body,cls,`aria-pressed="${n===selected}"`):`<div class="${cls}">${body}</div>`;
  }).join('');
}
function parsePage(){
  return `<div class="parseBar ztool">
    <div class="edition">${field('教材内容 v1')}${tag('已发布','positive')}</div>
    ${clicker('focus',icon('panels-top-left',16)+(focusMode?'退出专注':'专注核对'),'aux',`aria-pressed="${focusMode}"`)}
  </div>
  <div class="flip ztool">${clicker('page','教材原页','','aria-pressed="'+(part==='page')+'"')}${clicker('tree','内容树 · 80','','aria-pressed="'+(part==='tree')+'"')}</div>
  <div class="panes zbody" data-part="${part}">
    <div class="sheet scan">
      <div class="panelTop"><b>教材原页</b><div class="scaleCtrl">${clicker('minus','−','','aria-label="缩小原页"')}${clicker('reset',ratio+'%','','aria-label="恢复比例"')}${clicker('plus','+','','aria-label="放大原页"')}</div></div>
      <div class="pageBar zlocal"><span>${icon('chevron-left')}</span>${field('书页 2 · 第一单元.pdf')}<span>${icon('chevron-right')}</span></div>
      <div class="paperScroll" tabindex="0" aria-label="教材原页滚动区"><img class="paper" alt="分数除法（一），书页 2" style="width:${ratio}%" src="${paper}"></div>
    </div>
    <div class="sheet outline">
      <div class="panelTop"><b>内容树</b><small>80 个节点</small><span class="link">只看待核对</span><span>显示已核对记录</span></div>
      <div class="treeBody">${tree()}</div><div class="nodeFoot">${treeRows[selected].slice(1,3).join(' · ')}</div>
    </div>
  </div>`;
}
const facts=[
  ['为生活情境选择分数除法算式并计算','独立、迁移'],
  ['仿照智慧老人的方法说明 4÷2=4×1/2','独立'],
  ['判断除数变化时商与被除数的大小关系','独立'],
  ['把分数除以整数转化为乘整数的倒数并归纳规律','独立']
];
function goalPage(){
  return `<div class="sheet wizard">
    <div class="steps ztool">${['选择课程','达标要求','检查与发布'].map((label,n)=>`<div><span>${n+1}</span>${label}</div>`).join('')}</div>
    <div class="wizardScroll zbody" tabindex="0" aria-label="目标内容">
      <div class="titleRow"><h1>${title}</h1>${tag('已发布','positive')}<small>目标 v1 · 只读</small></div>
      <div class="infoRow"><span>课程<strong>${selectedCourse}</strong></span><span>领域模型<strong>v1</strong></span></div>
      <h2>学生怎样算达标</h2>
      <div class="checks"><div><span>任务</span><span>达标要求</span></div>
        ${facts.map(([name,items])=>`<div><b>${name}</b><span>${items}</span></div>`).join('')}</div>
    </div>
    <div class="stepActions zlocal"><span>第 3 步，共 3 步</span><span class="aux">上一步</span>${go('targets','返回目标列表','aux')}</div>
  </div>`;
}
const students=[
  ['题型验收学生','qt-3e4aade892274d','暂无学习记录'],
  ['测试学生','e02-review-student','2026/12/27 08:55'],
  ['错题本验收学生','m1-nb-54db32661e8abbf8','2026/12/27 05:25'],
  ['题型验收学生','qt-f9db899cbf994b','暂无学习记录'],
  ['题型验收学生','qt-fd295719f80646','暂无学习记录'],
  ['题型验收学生','qt-ebbf520197ae44','暂无学习记录']
];
function studentRows(){
  const found=students.filter(s=>[...s.slice(0,2),title].join(' ').includes(query));
  return `<div class="studentRow heading"><span>学生</span><span>教材</span><span>学习目标</span><span>最近学习</span></div>`+
    found.map(([name,id,time])=>`<div class="studentRow"><div>${name==='测试学生'?go('space',name):`<span class="link">${name}</span>`}<small>${id}</small></div>
      <span>${title}</span><div><small class="miniLabel">教材与目标</small>${title}<small>课程 v1 · 目标 v1</small></div><span>${time}</span></div>`).join('')+
    (found.length?'':`<div class="noRows">没有匹配的学习空间 ${clicker('clear','清空搜索','link')}</div>`)+pager(found.length);
}
function spaceList(){
  return `<div class="sheet">
    <form id="findStudent" class="finder ztool"><label for="query">查找空间</label><div class="field">${icon('search',16)}<input type="search" id="query" placeholder="学生姓名、账号、空间名称、教材或目标"></div><button type="submit" class="primary">搜索</button></form>
    <div id="studentRows" class="zbody">${studentRows()}</div></div>`;
}
function spacePage(){
  return `<div class="spaceLine ztool"><span>教材<strong>第一单元 分数除法</strong></span><span>课程 v1</span><span>目标 v1</span></div>
  <div class="sheet studentDetail">
    <div class="spaceTabs ztool"><span>教材</span><b>学习目标</b><span>空间事件</span></div>
    <div class="summaryBlock zbody">
      <div class="statusLine"><div><small>当前目标结果</small><h1>待确认</h1></div>
        <div>${tag('本次评价已完成','positive')}<small>已沿用该空间创建时选用的要求 · 2026/12/27 08:50</small></div>
        <span class="aux">刷新结果</span></div>
      <div class="evidenceHead zlocal"><h2>任务证据</h2><span class="link">按知识查看</span></div>
      <div class="calc">计算于 2026/12/27 10:27 · 领域模型 b690f2b5-ecfe-5da5-85be-3196f57042a1</div>
      <div class="factTitle"><b>${facts[0][0]}</b><span>未测</span></div>
      ${['独立','迁移'].map(a=>`<div class="factLine"><b>${a}</b>${tag('未测','neutral')}<span>暂无有效证据</span></div>`).join('')}
      <div class="factTitle"><b>${facts[1][0]}</b><span>未测</span></div>
    </div>
  </div>`;
}
function queue(){
  return `<div class="veil"><section class="sheet popup zlocal" role="dialog" aria-modal="true" aria-label="课程归属审核">
    <div class="popupTitle"><h1>课程归属审核</h1>${clicker('dismiss',icon('x'),'','aria-label="关闭归属审核"')}</div>
    <div class="courseLine">${icon('book-marked',16)}${selectedCourse}</div>
    <div class="queueTools ztool">${field('待审核')}<span>审核通过后收录，题目质量仍需单独核验。</span><span class="aux">刷新</span></div>
    <div class="zbody"><div class="queueHead heading"><span>题目</span><span>提交时间</span><span>状态</span><span>说明</span><span>操作</span></div>
    <div class="noRows">${icon('list-checks',26)}没有符合条件的申请</div></div>${pager(0)}
  </section></div>`;
}

function workspace(){
  const body=screen==='parse'?parsePage():screen==='goal'?goalPage():screen==='targets'?targetPage().replace(`<b class="link">${title}</b>`,go('goal',title))
    :screen==='space'?spacePage():screen==='spaces'?spaceList():bankPage().replace('<span class="aux">归属审核</span>',clicker('audit','归属审核','aux'));
  const cls=['sample','layout',device,compact()?'tablet':'',collapsed?'closed':'',focusMode?'focused':''].join(' ');
  const [w,h]=sizes[device];
  return `<div id="frame" class="${cls}" style="width:${w}px;height:${h}px">
    <div class="appShell" ${screen==='audit'?'inert':''}>
      <aside class="znav">${menu()}</aside><div class="space">${top()}<div class="workArea ${screen}">${body}</div></div>
    </div>${screen==='audit'?queue():''}</div>`;
}
function fit(){
  if(raw)return;
  const stage=$('stage'), [w,h]=sizes[device];
  const pair=mode==='compare' && getComputedStyle(stage).flexDirection==='row';
  const width=pair?(stage.clientWidth-parseFloat(getComputedStyle(stage).columnGap))/2:stage.clientWidth;
  const scale=full?1:Math.min(1,width/w);
  stage.style.justifyContent=full&&width<w?'flex-start':'center';
  for(const box of stage.querySelectorAll('.board')){
    box.style.width=w*scale+'px';
    box.style.height=h*scale+'px';
    const frame=box.querySelector('#frame');
    if(frame)frame.style.transform=`scale(${scale})`;
  }
  $('scale').textContent=Math.round(scale*100)+'%';
  $('zoom').textContent=full?'适应宽度':'原尺寸';
  $('zoom').disabled=!full&&width>=w;
  $('zoom').setAttribute('aria-pressed',String(full));
}
function zones(){
  const show=marked&&mode!=='before';
  $('legend').hidden=!show;
  $('zones').disabled=mode==='before';
  $('zones').setAttribute('aria-pressed',String(show));
  $('stage').classList.toggle('zones',show);
}
function render(){
  const data=pages[screen],source=data[device];
  const stage=$('stage');
  $('device').value=device;
  document.querySelectorAll('[data-scene]').forEach(el=>el.setAttribute('aria-pressed',String(el.dataset.scene===group())));
  document.querySelectorAll('[data-mode]').forEach(el=>{
    el.setAttribute('aria-pressed',String(el.dataset.mode===mode));
    el.disabled=!source&&el.dataset.mode!=='after';
  });
  const caption={before:'阶段 1 原始截图',after:'建议稿 · 可试用布局操作',compare:'原图与建议稿 · 同一比例'};
  $('message').textContent=`${data.code} ${data.title}　${source?caption[mode]:'本尺寸无原图，仅展示建议稿'}`;
  $('exampleTitle').textContent=data.title;
  $('detail').textContent=data.note;
  $('takeaway').textContent=mode==='before'?'这是历史走查原图。选择「调整后」即可体验布局操作。':data.cue;
  stage.classList.toggle('comparing',mode==='compare');
  stage.innerHTML=(mode==='compare'?['before','after']:[mode]).map(side=>`
    <figure class="view" aria-label="${data.title} · ${caption[side]}">
      ${mode==='compare'?`<figcaption>${side==='before'?'调整前 · 原始截图':'调整后 · 布局样例'}</figcaption>`:''}
      <div class="board">${side==='before'?`<img class="archive" src="${shot(source)}" alt="${data.title}原图">`:workspace()}</div>
    </figure>`).join('');
  stage.scrollLeft=0;
  zones();fit();
  if($('query'))$('query').value=query;
  const original=stage.querySelector('.paper');
  if(original&&!original.complete)original.addEventListener('load',()=>{
    original.parentElement.scrollTop=pageTop;
  },{once:true});
  for(const [selector,y] of [['.paperScroll',pageTop],['.workArea.bank,.workArea.audit',bankTop],['.workArea.spaces',spaceTop]]){
    const box=stage.querySelector(selector);
    if(box)box.scrollTop=y;
  }
  if(screen==='audit'&&mode!=='before')focusOn('[data-act=dismiss]');
}
function remember(){
  pageTop=document.querySelector('.paperScroll')?.scrollTop??pageTop;
  bankTop=document.querySelector('.workArea.bank,.workArea.audit')?.scrollTop??bankTop;
  spaceTop=document.querySelector('.workArea.spaces')?.scrollTop??spaceTop;
}
function focusOn(selector){
  document.querySelector(selector)?.focus({preventScroll:true});
}
function change(to,d=device,m=mode,rememberHistory=true){
  remember();
  if(!Object.hasOwn(pages,to))to='parse';
  if(!Object.hasOwn(sizes,d))d='desk';
  if(!pages[to][d]||!['before','after','compare'].includes(m))m='after';
  if(screen!==to)focusMode=false;
  if(device!==d||mode!==m)full=false;
  const prev=screen;
  screen=to;device=d;mode=m;
  // 每次打开一个完整场景，浏览器后退可回到同一版视图。
  const hash='#'+[screen,device,mode].join('/');
  if(rememberHistory&&location.hash!==hash)history.pushState(null,'',hash);
  render();
  if(prev!==screen){
    if(screen==='bank'&&prev==='audit')focusOn('[data-act=audit]');
    if(screen==='targets'&&prev==='goal')focusOn('.targetRow [data-act=go-goal]');
    if(screen==='spaces'&&prev==='space')focusOn('.studentRow [data-act=go-space]');
  }
}
function fromUrl(){
  const [p,d,m]=location.hash.slice(1).split('/');
  change(p,d,m,false);
}
function toggleNav(){
  const frame=$('frame');
  if(!compact()){
    collapsed=!collapsed;
    frame.classList.toggle('closed',collapsed);
    const toggle=frame.querySelector('.toggleNav');
    toggle.innerHTML=icon(collapsed?'panel-left':'panel-left-close');
    toggle.setAttribute('aria-expanded',String(!collapsed));
    toggle.setAttribute('aria-label',collapsed?'打开导航':'收起导航');
    return;
  }
  if($('navSheet')){
    $('navSheet').remove();
    frame.querySelector('.appShell').inert=false;
    frame.querySelector('.toggleNav').setAttribute('aria-expanded','false');
    focusOn('.toggleNav');
  }else{
    frame.querySelector('.appShell').inert=true;
    frame.querySelector('.toggleNav').setAttribute('aria-expanded','true');
    frame.insertAdjacentHTML('beforeend',`<div id="navSheet" class="veil" data-act="menu"><section role="dialog" aria-modal="true" aria-label="管理导航" class="znav">${clicker('menu',icon('x'),'closeNav','aria-label="关闭导航"')}${menu()}</section></div>`);
    focusOn('.closeNav');
  }
}
function doAction(a){
  const frame=$('frame');
  if(a.startsWith('go-'))return change(a.slice(3));
  if(a==='menu')return toggleNav();
  if(a==='audit'||a==='dismiss')return change(a==='audit'?'audit':'bank');
  if(a==='clear'){
    query=''; $('query').value=''; $('studentRows').innerHTML=studentRows();focusOn('#query');
  }
  if(a==='focus'){
    focusMode=!focusMode;
    frame.classList.toggle('focused',focusMode);
    const btn=frame.querySelector('[data-act=focus]');
    btn.innerHTML=icon('panels-top-left',16)+(focusMode?'退出专注':'专注核对');
    btn.setAttribute('aria-pressed',String(focusMode));
  }
  if(a==='page'||a==='tree'){
    part=a;
    frame.querySelector('.panes').dataset.part=a;
    frame.querySelectorAll('.flip button').forEach(btn=>btn.setAttribute('aria-pressed',String(btn.dataset.act===a)));
  }
  if(a.startsWith('node-')){
    selected=Number(a.slice(5));
    frame.querySelectorAll('.branch[data-act]').forEach(btn=>{
      btn.classList.toggle('picked',btn.dataset.act===a);
      btn.setAttribute('aria-pressed',String(btn.dataset.act===a));
    });
    frame.querySelector('.nodeFoot').textContent=treeRows[selected].slice(1,3).join(' · ');
    pageTop=selected>=4?frame.querySelector('.paper').offsetHeight*.56:0;
    frame.querySelector('.paperScroll').scrollTop=pageTop;
  }
  if(['minus','reset','plus'].includes(a)){
    ratio=a==='reset'?100:Math.max(50,Math.min(250,ratio+(a==='plus'?25:-25)));
    frame.querySelector('.paper').style.width=ratio+'%';
    frame.querySelector('[data-act=reset]').textContent=ratio+'%';
  }
}
document.addEventListener('click',e=>{
  const b=e.target.closest('button[data-act]');
  if(b)doAction(b.dataset.act);
  else if(e.target.id==='navSheet')toggleNav();
  else if(e.target.closest('[data-scene]'))change(e.target.closest('[data-scene]').dataset.scene);
  else if(e.target.closest('[data-mode]'))change(screen,device,e.target.closest('[data-mode]').dataset.mode);
});
document.addEventListener('submit',e=>{
  if(e.target.id!=='findStudent')return;
  e.preventDefault(); query=$('query').value.trim();
  $('studentRows').innerHTML=studentRows();
});
document.addEventListener('keydown',e=>{
  if($('note').open||mode==='before')return;
  if(e.key==='Escape'){
    if($('navSheet'))toggleNav();
    else if(screen==='audit')change('bank');
    else if(focusMode)doAction('focus');
  }
  const overlay=document.querySelector('#frame [role=dialog]');
  if(e.key==='Tab'&&overlay?.contains(document.activeElement)){
    const buttons=overlay.querySelectorAll('button');
    const edge=e.shiftKey?buttons[0]:buttons[buttons.length-1];
    if(edge===document.activeElement){
      e.preventDefault();
      (e.shiftKey?buttons[buttons.length-1]:buttons[0]).focus({preventScroll:true});
    }
  }
});
document.addEventListener('error',e=>{
  if(e.target instanceof HTMLImageElement)e.target.outerHTML='<div class="missing">本地留档缺失。请打开内含原图的单文件版。</div>';
},true);
$('zoom').onclick=()=>{full=!full;fit()};
$('zones').onclick=()=>{marked=!marked;zones()};
$('device').onchange=e=>change(screen,e.target.value);
$('close').innerHTML=icon('x');
$('open').onclick=()=>$('note').showModal();
$('close').onclick=()=>$('note').close();
$('note').onclick=e=>{if(e.clientX<$('note').getBoundingClientRect().left&&e.detail)$('note').close()};
window.addEventListener('popstate',fromUrl);
window.addEventListener('resize',fit);
if(raw)document.body.className='bare';
fromUrl();
})();
