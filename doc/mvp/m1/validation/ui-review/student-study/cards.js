// 只在本批补充目标外和资料异常。原来的 30 项目标范围保持不变。
const skillCases={
 skillLater:['S16 · 从后批能力返回','先追加 8 项未评价能力，选最后一张卡上的一个方面。点出处，再从原页返回，检查所选方面、章节和原位置。'],
 skillOutside:['S15 · 目标外能力','这一项来自教材，可以引用、讲解和练习，不参与检测。试试切到全部状态，再核对 30 项目标能力。'],
 skillOld:['S16 · 上次学的是另一种方法','当前方法还没有评价。核对卡片没有借用上次的概率，也没有给出到期复测。'],
 skillEstimate:['S16 · 有的方面还没评过','只在实际评价过的方面显示掌握概率。迁移没有作答依据，仍可点选练习或检测。'],
 skillMissing:['S15 · 暂缺一项能力要求','点出处先看教材，其他能力仍然可用。回来后单独重试这张卡，核对范围不变。'],
 skillError:['S16 · 评价读取失败','筛选条件不丢失，不能当成没评过。断网时重试，重新连接后再试一次。'],
 skillListError:['S15 · 能力列表读取失败','查看目录仍然可用。重试后回到第二节的能力，保留提问草稿。'],
 skillEmpty:['S15 · 筛选无匹配','本节没有暂无法判断的能力。清除筛选，检查恢复为全单元能力。']
};
const extraSkill={
 id:30,title:'指出总量、份数和每份量',goal:'说明分纸时，哪些数分别表示总量、份数和每份量。',
 teach:'把 4/5 张纸平分给 2 人，总量是 4/5 张，份数是 2，每份是 2/5 张。',
 question:'将 6/7 米彩带平均分成 3 段，请说出总量、份数和每份量。',answer:'总量是 6/7 米，分成了 3 份，每份是 2/7 米。'
};
function setupSkills(w,key){
 if(!Object.hasOwn(skillCases,key))return;
 const m=w.mat;
 Object.assign(m,{tab:1,chapter:1});
 if(key==='skillLater')Object.assign(m,{chapter:-1,status:3});
 if(key==='skillOutside')Object.assign(m,{chapter:0,status:4});
 if(key==='skillEmpty')Object.assign(m,{chapter:0,status:2});
 if(key==='skillEstimate'){m.chapter=0;w.home.hideEstimate=0}
 if(key==='skillOld'){
   w.home.abilities[4].status=3;
   w.home.due=w.home.due.filter(d=>d.id!==4);
   w.home.previous=null;
 }
 if(key==='skillMissing')m.skillIssue='detail';
 if(key==='skillError')Object.assign(m,{skillIssue:'results',status:0});
 if(key==='skillListError'){
   m.skillIssue='list';
   w.rooms[w.active].draft='乘倒数为什么能得到原来的商？';
 }
}
function skillAction(cmd,arg,extra){
 if(cmd==='skillSource'){openSource(+arg,+extra);return true}
 if(cmd!=='retrySkills')return false;
 const w=W,m=W.mat;
 if(m.retrying)return true;
 m.retrying=true;
 refreshMaterial();
 setTimeout(()=>{
   m.retrying=false;
   if(!offlineNow)delete m.skillIssue;
   if(W!==w||W.view!==1||m.tab!==1)return;
   refreshMaterial();
   announce(offlineNow?'网络还没连上，请连接后再试。':'能力资料已更新。');
   if(document.activeElement===document.body){
     document.querySelector('#materials [data-do=retrySkills],#materials .skill-entry button,#materials [data-filter=chapter]')?.focus({preventScroll:true});
   }
 },350);
 return true;
}
function retrySkills(){
 const m=W.mat;
 return control('retrySkills',m.retrying?'加载中…':'重新加载','link',m.retrying);
}
const dimensions = ['独立','理解','迁移','保持'];
const observed = [
  [96,94,92], [74], [76,94,68], [97,null,91],
  [89,96,97], [95,null,92], [96], ['暂无法判断'],
  [98,97,75], [94,null,93], [77], [96,92]
];
const formats = ['解答题','填空题'];
const illustrated = (text) => esc(text).replace(/(\d+)\/(\d+)/g,(_,x,y)=>f(x,y));
const sampleFor = (id,k) => id===extraSkill.id?extraSkill:k>0?aspectExamples[`${id}:${k}`]:examples[id];

function aspectRows(id,space=s){
  if(id===extraSkill.id)return [];
  const record=space.abilities[id].status===3?null:observed[id];
  return enabledAspects[id].map(k=>{
    const p=space.hideEstimate===id&&k===2?'未评价':space.retestValues?.[id+':'+k]??record?.[k]??'未评价';
    const known=typeof p==='number';
    const state=known?Number(p<90):statusText.indexOf(p);
    const due=known&&space.due.some(d=>d.id===id&&d.k===k);
    return {k,state,due,value:known?p+'%':p};
  });
}
function retentionSummary(rows){
  const due=rows.find(r=>r.due);
  if(due)return `「${dimensions[due.k]}」到了复测时间。换一道题，看看还记不记得。`;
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
  else if(id!==extraSkill.id)ops.push(['test','clipboard-check','测一测']);
  const scope=k<0?'':` · ${dimensions[k]}`;
  return `<div class="card-actions" role="group" aria-label="${type===2?'错题':id===extraSkill.id?extraSkill.title:names[id]}${scope}">${ops.map(([op,symbol,label])=>
    control(`askCard:${type}:${id}:${op}:${k}`,icon(symbol,18)+label,'card-action',locked())
  ).join('')}</div>`;
}
// 能力编号在本样板内固定。按章节关联单独定位出处，同一项结果共用。
function abilityCard(id){
  const m=W.mat,extra=id===extraSkill.id,partial=m.skillIssue==='detail'&&id===4;
  const item=extra?extraSkill:examples[id];
  const result=extra||partial?null:s.abilities[id].status;
  const selected=m.openSkill===id?m.aspect:-1;
  const rows=partial?[]:aspectRows(id);
  const due=rows.some(r=>r.k===selected&&r.due);
  const chapters=extra?[0]:[...unit[id].chapters].filter(chapterLinked);
  const sources=chapters.map(k=>{
    const first=chapterPages[k][0];
    const page=id===11?(k===1?6:10):id===29?6:first;
    return control('skillSource:'+id+':'+page,icon('book-open',16)+sections[k]+' · 第 '+page+' 页','source-page');
  }).join('');
  const name=extra?item.title:names[id];
  const label=extra?'目标外':partial?'资料未齐':statusText[result];
  const badge=`<span class="skill-status color${result??3}">${result===0?icon('circle-check-big',16):''}${label}</span>`;
  let note='';
  if(extra)note='<p class="skill-note">可以讲解和练习。这一项不计入当前目标，也不做检测。</p>';
  if(W.caseName==='skillOld'&&id===4)note='<p class="skill-note">上次用的是另一种方法。这一项还没有评价。</p>';
  if(W.caseName==='skillEstimate'&&id===0)note='<p class="skill-note">迁移还没有作答记录。掌握概率根据以往的作答和间隔时间估算。</p>';
  return `<article class="resource skill-entry" id="skill-${id}" aria-label="${name}">
    <div class="resource-head"><h4>${name}</h4>${badge}</div>
    ${partial?'':'<p class="objective">'+illustrated(item.goal)+'</p>'}
    <div class="source-row">${sources}</div>
    ${partial?'<div class="skill-note alert" role="status">没能读到这项能力的要求，可以先看教材。'+retrySkills()+'</div>':
     note+(rows.length?aspectStrip(id,rows,selected):'')+shortcuts(1,id,selected,due)}
  </article>`;
}
function skillMatches(){
 const m=W.mat;
 const rows=chapterItems(m.chapter).filter(a=>m.status<0||s.abilities[a.id].status===m.status);
 if(W.caseName==='skillOutside'&&m.chapter<=0&&(m.status===-1||m.status===4))rows.push(extraSkill);
 return rows;
}
function abilityList(){
  const m=W.mat;
  const states=['全部状态',...statusText.slice(0,4)];
  if(W.caseName==='skillOutside')states.push('目标外');
  const filters=subjectSelect(m.chapter,'chapter',['全部章节',...sections])+subjectSelect(m.status,'status',states);
  const directoryLink=control('directory','教材目录 '+right);
  const problem=m.skillIssue==='list'||m.skillIssue==='results';
  let content;
  if(problem){
    const title=m.skillIssue==='list'?'没能读到能力列表':'没能读到能力评价';
    const hint=offlineNow?'网络还没连上，重新连接后再试。':'筛选条件已保留。可以先看教材，稍后再试。';
    content=`<div class="skill-notice" role="status"><b>${title}</b><p>${hint}</p><div class="line">${retrySkills()}${directoryLink}</div></div>`;
  }else{
    const rows=skillMatches();
    const requested=rows.filter(t=>t!==extraSkill);
    const count=rows.length===requested.length?'目标能力 · '+rows.length+' 项':m.status===4?'目标外 · 1 项':'目标 '+requested.length+' 项 · 目标外 1 项';
    const showLabel=requested.some(t=>aspectRows(t.id).some(r=>r.state<2));
    const empty='<p class="empty-note">没有符合条件的能力。</p>'+control('unitSkills','清除筛选');
    content=`<div class="heading"><b>${count}</b>${showLabel?'<small class="prob-label"> · 掌握概率</small>':''}${directoryLink}</div>
      ${roomList('skills',rows,t=>abilityCard(t.id))||empty}`;
  }
  return `<div class="resource-filter selectrow">${filters}</div>
    <div class="panel-scroll resources" data-scroll="abilities">${content}</div>`;
}

function toggleAspect(id,k){
  const m=W.mat,previous=m.openSkill;
  const reset=k<0||previous===id&&m.aspect===k;
  m.openSkill=reset?-1:id;
  m.aspect=reset?-1:k;
  for(const i of new Set([previous,id])){
    const card=$('skill-'+i);
    if(!card?.querySelector('.card-actions'))continue;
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
    if(r.id===extraSkill.id){m.chapter=0;m.status=4}
    else{
      if(!chapterItems(m.chapter).some(t=>t.id===r.id))m.chapter=-1;
      if(m.status!==s.abilities[r.id].status)m.status=-1;
    }
    m.openSkill=r.k>=0?r.id:-1;
    m.aspect=r.k??-1;
  }else if(!matchesWrong(roomErrors()[r.id])){
    m.kind=-1;m.query='';
  }
  const skills=r.type===1;
  const all=skills?skillMatches().map(t=>t.id):
    roomErrors().map((a,id)=>matchesWrong(a)?id:-1).filter(id=>id>=0);
  const range=roomRange(skills?'skills':'wrongs',all.length);
  range.shown=Math.max(range.shown,Math.ceil((all.indexOf(r.id)+1)/10)*10);
  refreshMaterial();
  const target=$((r.type===1?'skill-':'wrong-')+r.id);
  if(!target)return;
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
  const ref=type===1?(id===extraSkill.id?{type:1,id,name:extraSkill.title}:skillRef(id)):wrongRef(id);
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
