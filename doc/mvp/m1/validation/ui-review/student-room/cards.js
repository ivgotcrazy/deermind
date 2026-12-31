// S18 的本地样例。这里只存分项评价记录，启用范围来自能力配置。
const dimensions = ['独立','理解','迁移','保持'];
const observed = [
  [96,94,92], [74], [76,94,68], [97,null,91],
  [89,96,97], [95,null,92], [96], ['暂无法判断'],
  [98,97,75], [94,null,93], [77], [96,92]
];
const formats = ['解答题','填空题'];
const illustrated = (text) => esc(text).replace(/(\d+)\/(\d+)/g,(_,x,y)=>f(x,y));
const sampleFor = (id,k) => k>0?aspectExamples[`${id}:${k}`]:examples[id];

function aspectRows(id,space=s){
  const record=space.abilities[id].status===3?null:observed[id];
  return enabledAspects[id].map(k=>{
    const p=record?.[k]??'未评价';
    const known=typeof p==='number';
    const state=known?Number(p<90):statusText.indexOf(p);
    const due=known&&space.due.some(d=>d.id===id&&d.k===k);
    return {k,state,due,value:known?p+'%':p};
  });
}
function retentionSummary(rows){
  const due=rows.find(r=>r.due);
  if(due)return `上次「${dimensions[due.k]}」已达标。隔了一段时间，换一道题看看还记不记得。`;
  if(rows.some(r=>r.state<=1))return '过一段时间，再做一道同样要求的新题，看看还记不记得。现在还不用复测。';
  return '有了评价结果，过一段时间再回来看，就能知道哪些内容需要复测。';
}
function aspectStrip(id,rows,selected){
  const cells=rows.map(({k,state,value,due})=>{
    const label=dimensions[k];
    const mark=state<=1?icon(state===0?'circle-check-big':'sprout',15):'';
    const spoken=label+'，'+(mark?`掌握概率 ${value}，${statusText[state]}`:value)+(due?'，待复测':'');
    const reminder=due?'<span class="due-tag">待复测</span>':'';
    const contents=`<span class="metric-label">${label}${reminder}</span><b class="color${state}">${mark}${value}</b>`;
    return action(`aspect:${id}:${k}`,contents,'metric',k===selected)
      .replace('<button',`<button aria-label="${spoken}"`);
  });
  return `<div class="metric-grid" role="group" aria-label="分项表现">${cells.join('')}</div>`;
}
function shortcuts(type,id,k=-1,due=false){
  const ops=[];
  if(k<0)ops.push(['quote','bookmark-check','引用']);
  if(k<0||k===1)ops.push(['explain','messages-square','讲一讲']);
  ops.push(['practice','pencil-line','练一练']);
  if(type===2)ops.push(['redo','rotate-ccw','重做']);
  else if(due)ops.push(['retest','rotate-ccw','复测']);
  else ops.push(['test','clipboard-check','测一测']);
  const scope=k<0?'':` · ${dimensions[k]}`;
  return `<div class="card-actions" role="group" aria-label="${type===2?'错题':names[id]}${scope}">${ops.map(([op,symbol,label])=>
    control(`askCard:${type}:${id}:${op}:${k}`,icon(symbol,18)+label,'card-action',locked())
  ).join('')}</div>`;
}
function abilityCard(id){
  const result=s.abilities[id].status;
  const selected=W.mat.openSkill===id?W.mat.aspect:-1;
  const rows=aspectRows(id);
  const due=rows.some(r=>r.k===selected&&r.due);
  const chapters=[...unit[id].chapters];
  const sources=chapters.map(t=>control(`page:${chapterPages[t][0]}`,icon('book-open',16)+sections[t],'source-page')).join('');
  const badge=`<span class="skill-status color${result}">${result===0?icon('circle-check-big',16):''}${statusText[result]}</span>`;
  return `<article class="resource skill-entry" id="skill-${id}" aria-label="${names[id]}">
    <div class="resource-head"><h4>${names[id]}</h4>${badge}</div>
    <p class="objective">${illustrated(examples[id].goal)}</p>
    <div class="source-row">${sources}</div>
    ${aspectStrip(id,rows,selected)}
    ${shortcuts(1,id,selected,due)}
  </article>`;
}
function abilityList(){
  const m=W.mat;
  const rows=chapterItems(m.chapter).filter(a=>m.status<0||s.abilities[a.id].status===m.status);
  const filters=subjectSelect(m.chapter,'chapter',['全部章节',...sections])+subjectSelect(m.status,'status',['全部状态',...statusText.slice(0,4)]);
  const empty='<p class="empty-note">没有符合条件的能力。</p>'+control('unitSkills','清除筛选');
  return `<div class="resource-filter selectrow">${filters}</div>
    <div class="panel-scroll resources" data-scroll="abilities">
      <div class="heading"><b>目标能力 · ${rows.length} 项</b>${rows.some(t=>aspectRows(t.id).some(r=>r.state<2))?'<small class="prob-label"> · 掌握概率</small>':''}${control('directory','教材目录 '+right)}</div>
      ${roomList('skills',rows,t=>abilityCard(t.id))||empty}
    </div>`;
}
function toggleAspect(id,k){
  const m=W.mat,previous=m.openSkill;
  const reset=k<0||previous===id&&m.aspect===k;
  m.openSkill=reset?-1:id;
  m.aspect=reset?-1:k;
  for(const i of new Set([previous,id])){
    const card=$('skill-'+i);
    if(!card)continue;
    const selected=i===m.openSkill?k:-1;
    const due=aspectRows(i).some(r=>r.k===selected&&r.due);
    for(const btn of card.querySelectorAll('.metric')){
      btn.setAttribute('aria-pressed',btn.dataset.do===`aspect:${i}:${selected}`);
    }
    card.querySelector('.card-actions').outerHTML=shortcuts(1,i,selected,due);
  }
  if(!reset)$('skill-'+id).querySelector('.card-actions').scrollIntoView({block:'nearest'});
}

function mistakeList(){
  const m=W.mat;
  const search=`<input id="search" placeholder="搜索错题" aria-label="搜索错题" value="${esc(m.query)}">`;
  return `<div class="resource-filter selectrow">${search}${subjectSelect(m.kind,'kind',['全部题型',...formats])}</div>
    <div class="panel-scroll resources" data-scroll="wrongs" id="wrongResults">${wrongResults()}</div>`;
}
function wrongResults(){
  const m=W.mat;
  const matches=roomErrors().map((a,id)=>({a,id})).filter(x=>matchesWrong(x.a));
  const cards=roomList('wrongs',matches,({a,id})=>{
    const thumb=id===0?[null,.546,.67,.319,.18]:id===1?[null,.146,.741,.256,.178]:null;
    const snippet=thumb?crop({...wrongRef(id),box:thumb}):'';
    const copy=[
      '聪聪身高 150 厘米，是妈妈身高的 15/16。妈妈身高是爸爸的 8/9。妈妈和爸爸分别有多高？',
      '图中的 1/2 里有几个 1/4、几个 1/8、几个 1/16？',
      '一只长颈鹿早晨喝了 2 升水，大约是全天饮水量的 2/5。它一天大约喝多少升水？'
    ];
    return `<article id="wrong-${id}" class="resource error-entry">
      <div class="resource-head"><h4>${a.name}</h4><small>${a.type}</small></div>
      <button class="problem-preview" data-do="enlarge:${id}" aria-label="放大原题，${a.name}"><span>${illustrated(copy[id]||a.words)}</span>${snippet}</button>
      <div class="source-row">${a.page?control('page:'+a.page,icon('book-open',16)+sections[a.part]+` · 第 ${a.page} 页`,'source-page'):'<small>检测错题</small>'}
      ${control('enlarge:'+id,icon('zoom-in',16)+'看原题','link far')}</div>
      ${shortcuts(2,id)}</article>`;
  });
  return cards||'<p class="empty-note">没找到这道题，请换个词或题型。</p>'+control('clearSearch','清空条件');
}
function matchesWrong(a){
  const m=W.mat;
  return (a.name+a.words).includes(m.query.trim())&&(m.kind<0||a.type===formats[m.kind]);
}
function locateCard(r){
  const m=W.mat;
  m.tab=r.type;
  if(r.type===1){
    if(!chapterItems(m.chapter).some(t=>t.id===r.id))m.chapter=-1;
    if(m.status!==s.abilities[r.id].status)m.status=-1;
    m.openSkill=r.k>=0?r.id:-1;
    m.aspect=r.k??-1;
  }else if(!matchesWrong(roomErrors()[r.id])){
    m.kind=-1;m.query='';
  }
  const skills=r.type===1;
  const all=skills?chapterItems(m.chapter).filter(t=>m.status<0||s.abilities[t.id].status===m.status).map(t=>t.id):
    roomErrors().map((a,id)=>matchesWrong(a)?id:-1).filter(id=>id>=0);
  const range=roomRange(skills?'skills':'wrongs',all.length);
  range.shown=Math.max(range.shown,Math.ceil((all.indexOf(r.id)+1)/10)*10);
  refreshMaterial();
  const target=$((r.type===1?'skill-':'wrong-')+r.id);
  target.scrollIntoView({block:'start'});
  target.classList.add('referenced');
  target.querySelector('button')?.focus({preventScroll:true});
}
function setQuestion(ref,prompt){
  const a=currentRoom();
  if(locked())return;
  closeLayer();
  a.ref=ref;
  if(prompt)a.draft=prompt;
  if(W.panel==='full')W.panel='both';
  refreshMaterial();
  updateComposer();
  restoreFeed();
  $('message').focus({preventScroll:true});
  announce(`已引用${ref.name}`);
}
function attach(ref,prompt=''){
  const a=currentRoom();
  if(locked())return;
  const hasText=prompt&&a.draft.trim()&&prompt!==a.draft;
  const hasOtherRef=a.ref&&JSON.stringify(a.ref)!==JSON.stringify(ref);
  if(hasText||hasOtherRef){
    const message=hasText?'输入框里还有没发出去的话。你可以保留原文，只引用新材料。':'这次提问已附上「'+esc(a.ref.name)+'」。';
    a.proposed={ref,prompt};
    const use=`${hasText?control('usePrompt','使用新提问','link'):''}
      ${control('useRef',hasText?'保留文字并引用':'更换引用','action primary')}`;
    showLayer('要换成这份材料吗？',`<p>${message}</p>
      <div class="new-request"><b>${esc(ref.name)}</b>${prompt?`<p>${esc(prompt)}</p>`:''}</div>
      <div class="actions">${control('dismiss','取消','link')}${use}</div>`);
    return;
  }
  setQuestion(ref,prompt);
}
function prepareQuestion(type,id,op,k){
  const ref=type===1?skillRef(id):wrongRef(id);
  const aspect=k>=0?dimensions[k]:'';
  if(aspect){ref.k=k;ref.name+=' · '+aspect}
  const prompt={
    quote:'',
    explain:k===1?'请讲讲这背后的道理。':'请给我讲一讲。',
    practice:type===2?'想练一练，请出一道同类题。':aspect?`我想练一练「${aspect}」。`:'我想练一练。',
    test:aspect?`我想测一测，只测「${aspect}」。`:'我想测一测，请帮我选合适的方面。',
    retest:`我想复测「${aspect}」。`,
    redo:'我想重做这道错题。'
  };
  attach(ref,prompt[op]);
}
