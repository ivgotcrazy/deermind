'use strict';
const $ = s => document.querySelector(s);
const iconPaths = {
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
const spaces = [
  {name:'小学数学 · 分数除法',items:[
    {id:1,day:'12 月 26 日',origins:['test'],diagram:'path',stem:'小远从家骑车去公园，已经骑了全程的 3/5。\n看图，从家到公园一共多少千米？'},
    {id:2,day:'12 月 25 日',origins:['test'],stem:'一桶油取出 24 升，还剩原来的 2/5。这桶油原来有多少升？'},
    {id:3,day:'12 月 24 日',origins:['self'],stem:'聪聪的身高是 150 厘米。',parts:['聪聪的身高是妈妈身高的 15/16，妈妈的身高是多少厘米？','妈妈的身高是爸爸身高的 8/9，爸爸的身高是多少厘米？']},
    {id:4,day:'12 月 23 日',origins:['self','test'],stem:'把 4/5 米长的彩带平均分给 3 人，每人能分到多少米？'},
    {id:5,day:'12 月 22 日',origins:['self'],stem:'小明写出 5/6 ÷ 3/4 = 6/5 × 4/3 = 8/5。',parts:['小明从哪一步开始出错？说明理由。','写出正确的转化等式并算出商。']},
    {id:6,day:'12 月 21 日',origins:['test'],stem:'每个小袋可以装 3/8 千克糖果。要装完 3 千克糖果，需要多少个小袋？'}
  ]},
  {name:'小学数学 · 比的认识',items:[]}
];
// 讲解、练习按示例原题取材，题面经任意改写时不沿用原解。
const examples = [
  ['小远从家','图上的 18 千米对应蓝色的 3 段。全程分成 5 段，先想一想，每段有多长？','每段长 18 ÷ 3 = 6（千米）。全程有 5 段，所以全长是 6 × 5 = 30（千米）。也可以写成 18 ÷ 3/5 = 30（千米）。','小溪已经走了 12 千米，正好走了全程的 2/3。全程有多少千米？','12 ÷ 2/3','18 千米','12 千米对应 2 份，一份是 6 千米。全程有 3 份。'],
  ['一桶油','还剩 2/5，取出的 24 升占原来的几分之几？先把这一桶油想成 5 等份。','取出了 1 − 2/5 = 3/5。24 升对应这 3 份，一份是 8 升，原来有 24 ÷ 3/5 = 40（升）。','一条绳子用去 18 米，还剩全长的 1/4。这条绳子原来有多长？','18 ÷ 3/4','24 米','用去的 18 米占全长的 1 − 1/4 = 3/4，所以用 18 ÷ 3/4 求全长。'],
  ['聪聪','第 1 问把妈妈的身高看作整体，第 2 问把谁的身高看作整体？','妈妈的身高是 150 ÷ 15/16 = 160（厘米）。第 2 问中，爸爸的身高是整体，妈妈的身高是其中的 8/9。爸爸的身高是 160 ÷ 8/9 = 180（厘米）。','小树高 12 米，是大树高度的 3/4。大树的高度是塔高的 4/5。','12 ÷ 3/4','16 米；20 米','先用 12 ÷ 3/4 算大树的高度，再用大树的高度除以 4/5。',['大树有多高？','塔有多高？']],
  ['把 4/5','3 个人平均分一条彩带，每人分到整条彩带的几分之几？','每人分到彩带的 1/3。彩带全长 4/5 米，每人得到 4/5 × 1/3 = 4/15（米）。','把 5/6 千克面粉平均分成 4 袋，每袋有多少千克？','5/6 ÷ 4','5/24 千克','每袋是全部的 1/4，算出 5/6 × 1/4。'],
  ['小明','看第一步。除法改写成乘法时，哪个数要保持不变？','第一步就错了。被除数 5/6 要保持不变，除数 3/4 才取倒数。应写成 5/6 ÷ 3/4 = 5/6 × 4/3 = 10/9。','小雨写出 2/3 ÷ 4/5 = 3/2 × 5/4。','2/3 ÷ 4/5','第一步把被除数也取了倒数；5/6','被除数不变，除数取倒数，正确的算式是 2/3 × 5/4。',['第一步哪里出错了？','正确的商是多少？']],
  ['每个小袋','看看 3 千克里有多少个 3/8 千克。每个 3/8 千克刚好装一袋。','3 ÷ 3/8 = 8（袋）。用 8 × 3/8 = 3（千克）可以检验。','每个杯子装 2/5 升果汁。分完 2 升果汁，正好可以装满几个杯子？','2 ÷ 2/5','5 个','2 升里有 5 个 2/5 升。'],
  ['小林读了','36 页对应全书的 3/5，一份是多少页？','36 ÷ 3 = 12（页），5 份是 60 页。也可以直接列式 36 ÷ 3/5 = 60（页）。','小华读了 20 页，占全书的 2/7。全书有多少页？','20 ÷ 2/7','70 页','一份是 20 ÷ 2 = 10（页），全书有 7 份。'],
  ['看图，学校花坛','图中涂色的两格一共表示 18 盆，一格表示多少盆？','一格表示 18 ÷ 2 = 9（盆），一共有 5 格，所以有 45 盆花。','看图，学校花坛一共有多少盆花？','16 ÷ 2/5','40 盆','涂色的两份共 16 盆，每份有 8 盆，全部是 5 份。',[],true],
  ['果园里','先根据 48 棵和 3/8 求果树总数。总数减去桃树的棵数，剩下的是什么树？','果树有 48 ÷ 3/8 = 128（棵），其中梨树有 128 − 48 = 80（棵），占总数的 1 − 3/8 = 5/8。','花园有 12 株月季，占花的总数的 2/5，其余都是菊花。','12 ÷ 2/5','30 株；18 株；3/5','先算总数 12 ÷ 2/5，再求剩下的株数和分率。',['花园一共有多少株花？','有多少株菊花？','菊花占总数的几分之几？']],
  ['一辆汽车','全程分成 4 份，剩下 1 份。行驶的 72 千米对应几份？','已行驶全程的 3/4，全程是 72 ÷ 3/4 = 96（千米）。','火车行驶了 90 千米，还剩全程的 2/5。全程有多少千米？','90 ÷ 3/5','150 千米','已经行驶的 90 千米占全程的 3/5。']
];
let space = spaces[0], selected = space.items[0], source = 'all', area = 'book', nextId=7;
let toastTimer;
function notify(message) {
  clearTimeout(toastTimer);
  $('#toast').textContent = message;
  $('#toast').hidden=false;
  toastTimer = setTimeout(()=>$('#toast').hidden=true, 3600);
}
function key(q) {
  return JSON.stringify([q.stem,...(q.parts||[])].map(s=>s.trim().replace(/\s+/g,' ')).concat(q.diagram || ''));
}
const existing = q => space.items.find(i => key(i)===key(q));
function collect(questions) {
  let added = 0;
  const items = questions.map(q=>{
    let item = existing(q);
    if (!item) {
      item={...q,id:nextId++,day:'12 月 26 日',origins:['self']};
      space.items.unshift(item);
      added++;
    } else if (!item.origins.includes('self')) item.origins.push('self');
    return item;
  });
  source='all';
  $('#query').value='';
  selected=items.find(q=>q.id>=nextId-added)||items[0];
  render();
  reveal();
  notify(`新增 ${added} 道，已有 ${questions.length-added} 道。${added ? '已记入错题本。' : '同一道题只保留一份。'}`);
}
function sourcesFor(q,full=false) {
  return `<span class="sources">${q.origins.map(s=>`<span class="${s}">${icon(s==='test'?'test':'camera',15)}${sources[s]}</span>`).join('')}${full?`<time>${q.day}收录</time>`:''}</span>`;
}
function question(q) {
  let img = '';
  if (q.diagram==='path') img='<img src="route.svg" alt="从家到公园的路线分成5等份，蓝色的前3份共18千米">';
  if (q.diagram==='strip') img=window.nbDiagram();
  return `<div class="question">${math(q.stem)}${img}${q.parts?.length ? '<ol>'+q.parts.map(p=>'<li><span>'+math(p)+'</span></li>').join('')+'</ol>' : ''}</div>`;
}
function action(doName,label,svg,primary=false) {
  return `<button class="btn ${primary?'primary':''}" data-do="${doName}">${svg?icon(svg,19):''}${label}</button>`;
}
const deer='<svg class="art" aria-hidden="true"><use href="#deer"/></svg>';
function render() {
  $('#course').textContent=space.name;
  $('#intro').hidden=$('#notebook').hidden=area!=='book';
  $('#elsewhere').hidden=area==='book';
  $('nav [aria-current]')?.removeAttribute('aria-current');
  $('nav [data-do="'+area+'"]').setAttribute('aria-current','page');
  if(area!=='book') return otherPage();
  const words=$('#query').value.trim().replace(/\s/g,'');
  const matches=space.items.filter(q=>[q.stem,...(q.parts||[])].join('').replace(/\s/g,'').includes(words));
  const forSource=s=>matches.filter(i=>s==='all'||i.origins.includes(s));
  $('.tabs').innerHTML=Object.entries(sources).map(([s,label])=>
    `<button data-filter="${s}" aria-pressed="${source===s}">${label}<b>${forSource(s).length}</b></button>`).join('');
  const items=forSource(source);
  if(!items.includes(selected)) selected=items[0];
  $('#items').innerHTML=items.map(q=>`<button class="item" data-id="${q.id}" aria-pressed="${selected===q}">
    <span class="excerpt">${escapeText(q.stem+' '+(q.parts?.[0]||''))}</span>
    <span class="meta">${sourcesFor(q)}<time>${q.day}</time></span></button>`).join('');
  $('#split').classList.toggle('empty',!selected);
  showOriginal();
}
function showOriginal() {
  const q=selected, detail=$('#detail');
  detail.classList.remove('study');
  detail.scrollTop=0;
  if(!q) {
    const any=space.items.length>0;
    detail.innerHTML=`<div class="blank">${deer}<h2>${any?'没有找到这道题':'还没有收录错题'}</h2>
      <p>${any?'试试其他关键词，或看看全部错题。':'可以拍下作业里的错题。正式检测中答错的题也会收在这里。'}</p>
      ${any?action('reset','查看全部错题','refresh'):action('upload','添加第一道错题','camera',true)}</div>`;
    return;
  }
  detail.innerHTML=`<div class="tools">${sourcesFor(q,true)}
    <button class="small-link remove" data-do="remove" aria-label="移出错题本">${icon('remove',16)}移出</button></div>
    ${question(q)}
    <div class="actions">${action('teach','讲讲这道题','chat',true)}${action('practice','照这道题练一练','edit')}</div>`;
}
function reveal() {
  $('#items [aria-pressed=true]')?.scrollIntoView({block:'nearest',inline:'nearest'});
}

function popup(title,content,closable=true) {
  const dialog=$('#pop');
  dialog.innerHTML=`<div class="pop-top"><h2 id="popTitle">${title}</h2>${closable ? '<button class="small-link" aria-label="关闭" data-do="dismiss">'+icon('close',21)+'</button>':''}</div>`+content;
  if(!dialog.open) dialog.showModal();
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
const draft=new Map();
function showStudy(mode) {
  const q=selected;
  const sample=!q.edited && examples.find(e=>q.stem.startsWith(e[0]));
  if(!sample) {
    popup('已带入你核对的原题',question(q)+'<p>原型只演示示例原题的讲练。修改后的题目需要老师重新备课，不能沿用示例解答。</p><div class="foot">'+action('dismiss','返回原题')+'</div>');
    return;
  }
  const [,hint,solution,exercise,expression,answer,reason,parts=[],strip]=sample;
  const detail=$('#detail');
  detail.classList.add('study');
  detail.innerHTML=`<div class="tools"><button class="small-link" data-do="back">${icon('chevronLeft')}返回原题</button>
    <span class="meta">示例互动 · ${mode==='teach'?'原题讲解':'随堂练习'}</span></div>`;
  if(mode==='teach') {
    detail.innerHTML+=`<details open><summary>这次要讲的题</summary>${question(q)}</details>
      <div class="teacher">${deer}小鹿老师</div><p class="speech">${math(hint)}</p>
      <div id="solution" class="speech" hidden>${math(solution)}</div>
      <div class="actions">${action('step','接着讲','arrowRight',true)}${action('practice','照这道题练一练','edit')}</div>`;
  } else {
    const calc=mode==='calc';
    const prompts=calc||!parts.length?['']:parts;
    const dataKey=q.id+mode;
    const state=draft.get(dataKey)||{values:prompts.map(()=>''),done:false};
    draft.set(dataKey,state);
    const currentAnswer=calc?['18','24','16','5/24','5/6','5','70','40','30','150'][examples.indexOf(sample)]:answer;
    detail.innerHTML+=`<div class="practice-row"><h2>${calc?'只练计算':'换一道试试'}</h2>
      <button class="small-link" data-do="${calc?'practice':'calc'}">${icon('refresh',16)}${calc?'回到同类题':'我只想练计算'}</button></div>
      <div class="speech">${math(calc?'计算 '+expression+'，写出结果。':exercise)}
        ${strip&&!calc?window.nbDiagram().replaceAll('18','16'):''}</div>
      <form id="exercise">
        ${prompts.map((p,i)=>`<label>${p?'<span class="qnum">'+(i+1)+'</span>'+math(p):''}
        <textarea rows="2" aria-label="第 ${i+1} 问作答" placeholder="写下你的回答" ${state.done?'readonly':''}>${escapeText(state.values[i])}</textarea></label>`).join('')}
        <p class="support">只作练习，不计入掌握情况。原型提交后可对照示例答案。</p>
        ${state.done?'':'<button type="submit" class="btn primary">提交作答</button>'}
      </form>`;
    const form=$('#exercise');
    function feedback(){
      const miss=state.values.flatMap((a,i)=>a.trim()?[]:[i+1]);
      const answers=prompts.length>1?answer.split('；').map((v,i)=>`第 ${i+1} 问　${math(v)}`).join('<br>'):math(currentAnswer);
      form.insertAdjacentHTML('afterend',`<div class="feedback" tabindex="-1"><h2>对照答案</h2>
        ${miss.length?'<p>第 '+miss.join('、')+' 问未作答。</p>':''}
        <p class="speech">${answers}</p><p class="speech">${calc?'想一想，改写成乘法后，要把哪个数换成倒数？':math(reason)}</p>
        <div class="actions">${action('back','返回原题','chevronLeft')+action('teach','听原题讲解','chat')}</div></div>`);
      $('.feedback').scrollIntoView({block:'nearest'});
    }
    form.oninput=()=>{$('#toast').hidden=true;state.values=Array.from(form.querySelectorAll('textarea'),t=>t.value)};
    form.onsubmit=event=>{
      event.preventDefault();
      if(!state.values.some(a=>a.trim())) {
        notify('先写下你的想法，再提交吧。');
        form.querySelector('textarea').focus();
        return;
      }
      const submit=()=>{
        state.done=true;
        form.querySelector('button').remove();
        form.querySelectorAll('textarea').forEach(t=>t.readOnly=true);
        feedback();
      };
      if(state.values.some(a=>!a.trim())){
        const missing=state.values.flatMap((v,i)=>v.trim()?[]:[i+1]);
        popup('还有小问没答',`<p>第 ${missing.join('、')} 问还没有填写。要先交已写好的回答吗？</p><div class="foot">${action('dismiss','继续作答')}<button class="btn primary" id="submitAnyway">仍然提交</button></div>`,false);
        $('#submitAnyway').onclick=()=>{$('#pop').close();submit()};
      } else submit();
    };
    if(state.done) feedback();
  }
  detail.scrollTop=0;
  detail.focus({preventScroll:true});
}
$('#query').addEventListener('input',()=>{render();$('#items').scrollTop=0});
document.addEventListener('click',e=>{
  const button=e.target.closest('button');
  if(!button || button.closest('#nb-upload')) return;
  $('#toast').hidden=true;
  const {do:cmd,filter,id,spaceIndex}=button.dataset;
  if(filter){
    source=filter;
    selected=null;
    render();
    $('#items').scrollTop=0;
    $('.tabs [aria-pressed=true]').focus({preventScroll:true});
    return;
  }
  if(id) {
    selected=space.items.find(q=>q.id===Number(id));
    document.querySelectorAll('.item').forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
    showOriginal();
    return;
  }
  if(spaceIndex!==undefined) {
    $('#pop').close();
    space=spaces[Number(spaceIndex)];
    source='all'; selected=null; $('#query').value='';
    render(); $('#items').scrollTop=0;
    return;
  }
  switch(cmd){
    case 'home': case 'learning': case 'book':
      area=cmd; render(); if(area==='book') reveal(); break;
    case 'history': {
      const inBook=space.items.some(q=>q.id===1);
      popup('学习记录',space===spaces[0]?`<p>12 月 26 日　分数除法检测 · 已结束</p>
        <div class="result"><strong>1　小远骑车去公园</strong><p>回答有误 · ${inBook?'已收录到错题本':'已移出错题本'}</p></div>
        <div class="result"><strong>2　制作手工花</strong><p>没有作答 · 未收录</p></div>
        <div class="foot">${action('testItems','查看全部检测错题','arrowRight',true)}</div>`:'<p>这个学习空间还没有学习记录。</p>');break;
    }
    case 'testItems':
      $('#pop').close(); area='book'; source='test'; selected=null; $('#query').value=''; render(); reveal();break;
    case 'space':
      popup('切换学习空间',spaces.map((s,i)=>`<button class="choice" data-space-index="${i}">${icon('book')}${s.name}${space===s?icon('check'):''}</button>`).join(''));break;
    case 'person':
      popup('小禾 · 学生端交互原型','<p>本页使用演示数据，照片仅供本地预览。刷新页面可以还原示例。</p><div class="foot">'+action('dismiss','知道了',null,true)+'</div>');break;
    case 'dismiss': $('#pop').close();break;
    case 'reset': source='all'; $('#query').value=''; render();break;
    case 'upload': window.openUpload(collect,existing);break;
    case 'remove': removePrompt();break;
    case 'confirmRemove': {
      $('#pop').close();
      const next=$('#items [aria-pressed=true]').nextElementSibling || $('#items [aria-pressed=true]').previousElementSibling;
      space.items=space.items.filter(q=>q!==selected);
      selected=space.items.find(q=>q.id===Number(next?.dataset.id));
      render(); reveal(); notify('已移出错题本，学习记录和检测结果已保留。');break;
    }
    case 'teach': case 'practice': case 'calc': showStudy(cmd);break;
    case 'step':
      $('#solution').hidden=false;
      button.remove();
      $('#detail .actions').insertAdjacentHTML('afterbegin',action('back','我明白了','check',true));
      $('#detail').scrollTop=$('#detail').scrollHeight;
      break;
    case 'back': showOriginal();break;
  }
});
render();
