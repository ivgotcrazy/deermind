'use strict';
const $ = s => document.querySelector(s);
const iconPaths = {
  clock:'M12 2a10 10 0 1 0 .01 0M12 6v6l4 2', calc:'M5 2h14v20H5zM8 6h8M8 11h1m3 0h.1m3 0h1M8 15h1m3 0h.1m3 0h1M8 18h1m3 0h.1m3 0h1',
  redo:'M4 5v6h6M4 11a8 8 0 1 1 2 7',swap:'M3 7h17l-4-4M21 17H4l4 4',
  book:'M5 3h14v18H6a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2M4 19q0-2 2-2h13M9 3v8l3-2 3 2V3',
  history:'M3 4v6h6M3 10a9 9 0 1 1 1 7M12 7v5l4 2',
  down:'m6 9 6 6 6-6', search:'M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0m-2 5 6 6',
  camera:'M3 6h4l2-3h6l2 3h4a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1H3a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1M16 13a4 4 0 1 1-8 0 4 4 0 1 1 8 0',
  image:'M3 3h18v18H3zM3 18l6-6 4 4 3-3 5 5M17 8a2 2 0 1 1-4 0 2 2 0 1 1 4 0',
  upload:'M4 16v5h16v-5M12 16V3m-6 6 6-6 6 6', close:'M5 5l14 14M5 19 19 5',
  check:'m4 12 5 5 11-11', arrowRight:'M4 12h16m-7-7 7 7-7 7', chevronLeft:'m15 5-7 7 7 7',
  edit:'M4 16 17 3a2.8 2.8 0 0 1 4 4L8 20l-5 1zM14 6l4 4',
  crop:'M6 2v16h16M2 6h16v16', plus:'M5 12h14M12 5v14', refresh:'M4 4v6h6M4 10a8 8 0 1 1 1 7',
  test:'M9 5H6a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-3M9 3h6v4H9zM8 14l3 3 5-6',
  remove:'M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7',
  chat:'M21 11a9 8 0 0 1-9 8q-2 0-4-.8L3 21l1.5-5.5A9 8 0 1 1 21 11ZM8 11h.1M12 11h.1M16 11h.1'
};
window.nbIcon = (name, size=18) => `<svg class="ico" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${iconPaths[name]}"/></svg>`;
const icon = window.nbIcon;
document.querySelectorAll('[data-icon]').forEach(el => el.innerHTML=icon(el.dataset.icon));
const escapeText = text => String(text).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
window.nbMath = text => escapeText(text).replace(/(\d+)\/(\d+)([，。？！、；：）]?)/g,
  '<span style="white-space:nowrap"><span class="nb-frac" role="math" aria-label="$2 分之 $1"><span>$1</span><span>$2</span></span>$3</span>').replaceAll('\n','<br>');
const math = window.nbMath;
window.nbDiagram = () => `<svg class="nb-diagram" viewBox="0 0 310 105" role="img" aria-label="平均分成五格，前两格共18盆，一共多少盆">
  <g fill="#224782" font-size="15" text-anchor="middle"><text x="71" y="17">18 盆</text><text x="155" y="99">一共 ? 盆</text></g>
  <path d="M15 31v-6h112v6M15 68v7h280v-7" stroke="#486ba4" fill="none" stroke-width="1.5"/>
  <path fill="#e5efff" d="M15 36h280v27H15z"/><path fill="#5584f7" d="M15 36h112v27H15z"/>
  <path d="M15 36h280v27H15zM71 36v27m56 0V36m56 0v27m56 0V36" stroke="#3865be" fill="none" stroke-width="1.5"/></svg>`;
const sources = {all:'全部',test:'正式检测',self:'自己记录'};
const initial=notebookSamples.initial;
const typeNames={single:'选择题',many:'选择题',judge:'判断题',blank:'填空题',mixed:'解答题',free:'解答题'};
const typeName=q=>typeNames[q.kind||'free'];
const kindLabel=q=>({single:'选择题 · 单选',many:'选择题 · 多选',mixed:'解答题 · 选择并说明'})[q.kind]||typeName(q);
const textOf=q=>[q.stem,...(q.parts||[]),...(q.opts||[])].join(' ');
const key=q=>JSON.stringify([q.kind||'free',q.stem,q.parts||[],q.opts||[],q.diagram||'',q.picture||'']);
const sampleOf=q=>notebookSamples.pairs.find(s=>key(s.card)===key(q));
const deer='<svg class="art" aria-hidden="true"><use href="#deer"/></svg>';
const newSpace=name=>({name,items:[],requests:[],seen:new Set(),records:[],drafts:new Map()});
const spaces=[newSpace('小学数学 · 分数除法'),newSpace('分数除法 · 自主练习')];
let space=spaces[0], source='all', area='book', nextId=1, toastTimer;
const bank = new Map();
function courseCard(q) {
  const id=key(q);
  if(!bank.has(id)) bank.set(id,{q,ready:false,retired:false});
  return bank.get(id);
}
function record(q,origins,day='12 月 26 日') {
  const card=courseCard(q);
  space.seen.add(key(q));
  return {id:nextId++,card,origins,day};
}
space.items=initial.map((q,i)=>{
  const origins=i===7?['self','test']:[[1,3,5,8].includes(i)?'self':'test'];
  const item=record(q,origins,`12 月 ${26-Math.floor(i/2)} 日`);
  item.card.ready=origins.includes('test');
  return item;
});
let selected=space.items[0];
const existing=q=>space.items.find(i=>key(i.card.q)===key(q));
const waiting=q=>space.requests.some(r=>r.status==='pending'&&key(r.q)===key(q));
function resetFilters() {
  source='all';
  $('#query').value=$('#kind').value='';
}
function collect(questions,approved=false) {
  const stats={added:0,existing:0,pending:0};
  let first;
  for(const q of questions) {
    if(q.scope==='out'||bank.get(key(q))?.retired)continue;
    if(q.scope==='pending'&&!approved&&!bank.has(key(q))){
      if(!waiting(q)) {
        space.requests.unshift({id:nextId++,q,status:'pending'});
        stats.pending++;
      }
      continue;
    }
    let item=existing(q);
    if(item){
      if(!item.origins.includes('self')) item.origins.push('self');
      stats.existing++;
    } else {
      item=record(q,['self']);
      space.items.unshift(item);
      stats.added++;
    }
    first ||= item;
  }
  if(first) {
    selected=stats.added?space.items[0]:first;
    resetFilters();
  }
  render();
  reveal();
  return stats;
}
function sourcesFor(item,full=false) {
  return `<span class="sources">${item.origins.map(s=>`<span class="${s}">${icon(s==='test'?'test':'camera',15)}${sources[s]}</span>`).join('')}${full?`<time>${item.day}收录</time>`:''}</span>`;
}
function illustration(q){
  if(q.diagram==='path')return '<img class="route" src="../mistake-notebook-v0.1/route.svg" alt="从家到公园分成 5 等份，前 3 份共 18 千米">';
  if(q.diagram==='strip')return window.nbDiagram();
  if(q.diagram==='strip-alt')return window.nbDiagram().replaceAll('18','16');
  if(q.diagram==='strip-km')return window.nbDiagram().replaceAll('18','12').replace('两格','三格').replaceAll('盆','千米').replace('M15 31v-6h112','M15 31v-6h168').replace('M15 36h112','M15 36h168').replace('x="71"','x="99"');
  if(q.picture)return `<img class="scene" alt="" src="../question-types-v0.1/art/${q.picture}.svg">`;
  return '';
}
function question(q) {
  const parts=q.parts?.length?'<ol>'+q.parts.map(p=>'<li><span>'+math(p)+'</span></li>').join('')+'</ol>':'';
  const options=q.opts?.length?`<div class="answers ${q.kind}">${q.opts.map((v,i)=>`<div><b>${String.fromCharCode(i+65)}</b>${math(v)}</div>`).join('')}</div>`:'';
  const stem=math(q.stem).replaceAll('＿','<span class="empty-slot" aria-label="填空"></span>');
  return `<div class="question"><div class="scene-row"><div>${stem}</div>${q.picture?illustration(q):''}</div>${q.diagram?illustration(q):''}${parts}${options}</div>`;
}
function action(name,label,svg,primary=false) {
  return `<button class="btn ${primary?'primary':''}" data-do="${name}">${svg?icon(svg,19):''}${label}</button>`;
}
function notify(message) {
  clearTimeout(toastTimer);
  $('#toast').textContent = message;
  $('#toast').hidden=false;
  toastTimer = setTimeout(()=>$('#toast').hidden=true, 3600);
}
function render(){
  $('#course').textContent=space.name;
  $('#intro').hidden=$('#notebook').hidden=area!=='book';
  $('#session').hidden=area!=='session';
  $('#elsewhere').hidden=area==='book'||area==='session';
  $('nav [aria-current]')?.removeAttribute('aria-current');
  $(`nav [data-do="${area==='session'?'book':area}"]`).setAttribute('aria-current','page');
  if(area==='session')return;
  $('#session').replaceChildren();
  if(area!=='book')return otherPage();
  const pending=space.requests.filter(r=>r.status==='pending').length;
  $('#badge').textContent=pending||'';
  const words=$('#query').value.trim().replace(/\s/g,'');
  const kind=$('#kind').value;
  const matches=space.items.filter(({card:{q}})=>(!kind||typeName(q)===kind)&&textOf(q).replace(/\s/g,'').includes(words));
  const forSource=s=>matches.filter(i=>s==='all'||i.origins.includes(s));
  $('.tabs').innerHTML=Object.entries(sources).map(([s,label])=>
    `<button data-filter="${s}" aria-pressed="${source===s}">${label}<b>${forSource(s).length}</b></button>`).join('');
  const items=forSource(source);
  if(!items.includes(selected))selected=items[0];
  $('#items').innerHTML=items.map(item=>{
    const q=item.card.q;
    return `<button class="item" data-id="${item.id}" aria-pressed="${selected===item}">
      <span class="excerpt">${escapeText(q.stem+' '+(q.parts?.[0]||''))}</span>
      <span class="meta">${sourcesFor(item)}<time>${item.day}</time></span></button>`;
  }).join('');
  $('#split').classList.toggle('empty',!selected);
  showOriginal();
}
function showOriginal(){
  const detail=$('#detail');
  detail.scrollTop=0;
  if(!selected){
    const any=space.items.length>0;
    detail.innerHTML=`<div class="blank">${deer}<h2>${any?'没有找到这样的题':'还没有收录错题'}</h2>
      <p>${any?'试试其他关键词，或看看全部错题。':'可以拍下作业里的错题。正式检测中答错的题也会收在这里。'}</p>
      ${any?action('reset','查看全部错题','refresh'):action('upload','添加第一道错题','camera',true)}</div>`;
    return;
  }
  const {q,retired}=selected.card;
  detail.innerHTML=`<div class="tools"><div class="byline"><span class="type">${kindLabel(q)}</span>${sourcesFor(selected,true)}</div>
    <button class="small-link remove" data-do="remove" aria-label="移出错题本">${icon('remove',16)}移出</button></div>
    ${question(q)}
    ${retired?'<p class="unavailable">这道题已经停用，只能回看。可以从左边选一道别的题。</p>':
    `<div class="actions">${action('teach','讲讲这道题','chat',true)}${action('redo','重做原题','redo')}${action('practice','照这道题练一练','edit')}</div>`}`;
}
function reveal(){
  $('#items [aria-pressed=true]')?.scrollIntoView({block:'nearest',inline:'nearest'});
}
function popup(title,content,closable=true) {
  const dialog=$('#pop');
  dialog.innerHTML=`<div class="pop-top"><h2 id="popTitle">${title}</h2>${closable ? '<button class="small-link" aria-label="关闭" data-do="dismiss">'+icon('close',21)+'</button>':''}</div>`+content;
  if(!dialog.open) dialog.showModal();
  dialog.scrollTop=0;
}
function removePrompt(){
  popup('移出这道题？',`<p>${selected.origins.length>1?'这道题有两个来源，会一起移出。':''}以后小鹿老师不会再根据这条错题推荐练习。学习记录和检测结果会保留。</p>
  <div class="foot">${action('dismiss','取消')}<button data-do="confirmRemove" class="btn danger">确认移出</button></div>`,false);
}
function otherPage(){
  const home=area==='home';
  $('#elsewhere').innerHTML=`<h1>${home?'小禾，今天想学什么？':'我的学习'}</h1>
  <p>${space.name} · ${home?'首页':'学习目标'}入口示意</p>
  <h2>${home?'回顾错题':'看看最近的学习'}</h2>
  <p>${space.items.length?`错题本里有 ${space.items.length} 道题，想从哪道开始？`:'还没有错题。拍下作业里想请老师讲的题吧。'}</p>
  <div class="actions">${action('book','打开错题本','book',true)}${action('history','学习记录','history')}</div>`;
}
function progress() {
  const requests=space.requests;
  const content=requests.map(r=>{
    const pending=r.status==='pending',approved=r.status==='approved',inBook=existing(r.q);
    const status=pending?'待审核':approved?'已通过':r.status==='withdrawn'?'已撤回':'未通过';
    const why=pending?'老师正在确认这道题是否属于本课程。通过后会自动收录。':
      approved?(inBook?'这道题已记入你的错题本。':'已从错题本移出。'):
      r.status==='withdrawn'?'你已撤回这次申请。':'这道题不在本课程的学习范围内。';
    return `<article class="request" data-request="${r.id}">
      <div class="tools"><strong class="${r.status}">${status}</strong>
      ${pending?'<button class="small-link" data-do="withdraw">撤回申请</button>':approved&&inBook?'<button class="small-link" data-do="openItem">查看原题</button>':''}</div>
      ${question(r.q)}<p>${why}</p>
      <details class="sim"><summary>原型演示 · ${pending?'模拟审核结果':'查看记录变化'}</summary>
      <p>当前空间已见记录　${space.seen.has(key(r.q))?'已计入':'未计入'}</p>
      ${pending?`<div class="actions">${action('approve','模拟通过','check')}${action('reject','模拟未通过','close')}</div>`:''}</details></article>`;
  }).join('');
  popup('收录进度',requests.length?content:`<div class="blank">${deer}<h2>暂时没有待审核的题</h2><p>有些题需要老师先确认是否属于这门课。你可以在这里看结果或撤回申请。</p></div>
    <div class="foot">${action('upload','添加错题','camera',true)}</div>`);
}
function reviewRequest(cmd,req){
  if(!req)return;
  if(cmd==='openItem'){
    selected=existing(req.q);
    $('#pop').close();
    resetFilters();render();reveal();
    return;
  }
  if(req.status!=='pending')return;
  if(cmd==='withdraw'){
    popup('撤回这道题的申请？',question(req.q)+`<div class="foot">${action('progress','先不撤回')}${action('confirmWithdraw','确认撤回',null,true)}</div>`,false);
    $('#pop').querySelector('.foot').dataset.request=req.id;
    return;
  }
  req.status=cmd==='approve'?'approved':cmd==='reject'?'rejected':'withdrawn';
  if(cmd==='approve') collect([req.q],true);
  else render();
  progress();
}
function historyPanel(){
  const info=space.records.map(rec=>`<div class="result"><strong>${rec.mode==='redo'?'重做原题':'随堂练习'}</strong><p>${math(rec.stem)}</p><p>已提交 · 不计入掌握情况</p></div>`).join('');
  const test=space===spaces[0]?`<p>12 月 26 日　分数除法检测 · 已结束</p>
    <div class="result"><strong>1　小远骑车去公园</strong><p>回答有误 · ${existing(initial[0])?.origins.includes('test')?'已收录到错题本':'已移出错题本'}</p></div>
    <div class="result"><strong>2　制作手工花</strong><p>没有作答 · 未收录</p></div>
    <div class="foot">${action('testItems','查看全部检测错题','arrowRight',true)}</div>`:'';
  popup('学习记录',info+test||'<p>这个学习空间还没有学习记录。</p>');
}
function go(page){
  area=page; render();
  window.scrollTo(0,0);
  if(area==='book')reveal();
}
function person(){
  const card=area==='book'&&selected?.card;
  popup('小禾 · 原型演示',`<p>示例数据只保留在当前页面，刷新可还原。照片仅在本机预览。</p>
    <details class="sim" open><summary>演示特殊情况</summary>
    <p>可以在「收录进度」里模拟老师的审核结果。</p>
    <div class="actions">${action('demoPending','加入待审示例','clock')}
    ${card?action('demoRetire',card.retired?'恢复原题':'模拟原题停用','book'):''}
    ${card&&!card.retired?action('demoFail','模拟无法重做','redo'):''}</div></details>`);
}
function changeFilter(){
  selected=null; render(); $('#items').scrollTop=0;
}
$('#query').addEventListener('input',changeFilter);
$('#kind').addEventListener('change',changeFilter);
document.addEventListener('click',e=>{
  const button=e.target.closest('button');
  if(!button||button.closest('#nb-upload'))return;
  $('#toast').hidden=true;
  const {do:cmd,filter,id,spaceIndex}=button.dataset;
  if(filter){
    source=filter;changeFilter();
    $('.tabs [aria-pressed=true]').focus({preventScroll:true});
    return;
  }
  if(id){
    selected=space.items.find(q=>q.id===Number(id));
    document.querySelectorAll('.item').forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
    showOriginal();return;
  }
  if(spaceIndex!==undefined){
    $('#pop').close();space=spaces[Number(spaceIndex)];
    resetFilters();selected=null;go('book');$('#items').scrollTop=0;
    return;
  }
  const requestId=button.closest('[data-request]')?.dataset.request;
  if(requestId)return reviewRequest(cmd,space.requests.find(r=>r.id===Number(requestId)));
  switch(cmd){
    case 'home': case 'learning': case 'book': go(cmd); break;
    case 'history':historyPanel();break;
    case 'testItems':
      $('#pop').close();resetFilters();source='test';selected=null;go('book');break;
    case 'space':
      popup('切换学习空间',spaces.map((s,i)=>`<button class="choice" data-space-index="${i}">${icon('book')}${s.name}${space===s?icon('check'):''}</button>`).join(''));break;
    case 'person':person();break;
    case 'demoPending':{
      $('#pop').close();resetFilters();go('book');
      const q=nbSheets[1][4];
      if(!waiting(q)){
        if(!bank.has(key(q)))collect([q]);
        else if(!space.requests.length){
          const pending={...q,stem:'地图上 2/5 厘米表示实际距离 10 千米。图上 1 厘米表示多少千米？'};
          collect([pending]);
        }
      }
      progress();break;
    }
    case 'demoRetire':
      $('#pop').close();selected.card.retired=!selected.card.retired;showOriginal();break;
    case 'demoFail':
      $('#pop').close();studyUnavailable();break;
    case 'dismiss':$('#pop').close();break;
    case 'reset':resetFilters();changeFilter();break;
    case 'progress':progress();break;
    case 'upload':
      $('#pop').close();
      window.openUpload(collect,existing,waiting,space.name,q=>{
        const card=bank.get(key(q));
        return card?.retired?'retired':card?'in':q.scope;
      });
      break;
    case 'remove':removePrompt();break;
    case 'confirmRemove': {
      $('#pop').close();
      const next=$('#items [aria-pressed=true]').nextElementSibling||$('#items [aria-pressed=true]').previousElementSibling;
      space.items=space.items.filter(q=>q!==selected);
      for(const rows of Object.values(space.drafts.get(selected.id)||{})) {
        for(const row of rows||[])row.photos.forEach(pic=>URL.revokeObjectURL(pic.src));
      }
      space.drafts.delete(selected.id);
      selected=space.items.find(q=>q.id===Number(next?.dataset.id));
      render();reveal();notify('已移出错题本，学习记录和检测结果已保留。');break;
    }
    case 'back':go('book');break;
    case 'teach':case 'redo':case 'practice':case 'calc':$('#pop').close();startStudy(cmd);break;
  }
});
render();
