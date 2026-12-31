// S38 只读回看。客观项对照样例，开放作答只有预设原答带配套讲评。
const omissions={
 skip:['已跳过','这道题已跳过，不能补答，也不会算作答错。'],
 unserved:['系统未测','系统没能提供这道题。没有可回看的原题，也不记错。'],
 stopped:['中断未测','中断前没有提交这道题。草稿未交，不能续答。'],
 unknown:['待核对','未确认收到原答，请稍后到学习记录核对。']
};
function verdict(r,q){
 const {answer,id,kind}=r;
 if(kind!=='answer')return omissions[kind][0];
 const keys=partKeys(q),v=answer.values;
 if(!keys.some(k=>filled(answer,k)))return '未作答';
 if(r.waiting===true||r.waiting===q.key)return '等待反馈';
 if(r.blurred&&q.key==='m3')return '证据不足';
 if(q.reason&&v.v==='0')return '回答有误';
 if(!keys.every(k=>filled(answer,k)))return '证据不足';
 if(keys.some(k=>covered(answer,k)))return '待老师查看';
 const expected=sampleAnswers[id];
 if(keys.every(k=>JSON.stringify(v[k])===JSON.stringify(expected[k])))return '回答正确';
 if(q.options&&!q.reason)return '回答有误';
 if(q.before&&keys.every(k=>/^\d+$/.test(v[k]))){
  return keys.every(k=>Number(v[k])===Number(expected[k]))?'回答正确':'回答有误';
 }
 return '待老师查看';
}
const outcomes=r=>cards[r.id].qs.map(q=>verdict(r,q));
const resultTone=v=>v==='回答正确'?'good':v==='回答有误'?'warm':'info';
const reportMath=text=>esc(text).replace(/(\d+)\/(\d+)/g,(_,a,b)=>f(a,b));
function answerFeedback(r,q){
 const v=verdict(r,q),a=r.answer;
 let copy=reportMath(q.note);
 if(v==='未作答')copy='交题时这里留空了，不算答错。';
 if(v==='等待反馈')copy='原答已收到。讲评会补在这里，不用再交。';
 if(v==='待老师查看')copy='原答已保留，还需要老师核对。';
 if(v==='证据不足'){
  if(r.blurred)copy='照片中的算式看不清，还不能判断。';
  else if(q.fraction)copy='还缺'+(filled(a,'num')?'分母':'分子')+'，暂时不能判断这个分数。';
  else if(!filled(a,'v'))copy='还缺少判断，暂时不能判断整问。';
  else copy=(a.values.v==='1'?'你的判断是对的。':'')+'还没说明理由，暂时不能判断整问。';
 }
 if(q.reason&&v==='回答有误'){
  copy='你同意了小禾的说法。'+copy+(!filled(a,'why')?'这次没有写理由。':'');
 }
 return banner(v,copy,'','',resultTone(v));
}

// 复测与第四批用相同的两组示例快照。未知、仅漏答、未提交不更新。
function dueResult(){
 const r=D.records[0];
 if(D.source!=='due'||r?.id!=='blank'||r.kind!=='answer'||r.waiting||r.evaluating)return '';
 const states=outcomes(r);
 if(states.includes('回答有误'))return 'incorrect';
 return states.every(v=>v==='回答正确')?'correct':'';
}
function progressButton(r){
 const paused=D.delay&&r.waiting==='m1';
 if(paused&&D.fromRecord)return '';
 return btn(paused?'resumeFeedback':'progress',paused?'继续讲评':'查看进度','link',D.offline);
}
function reportProgress(){
 const waiting=D.records.filter(r=>r.waiting);
 const r=waiting[0]||D.records.find(r=>r.evaluating);
 if(!r)return '';
 const pending=waiting.map(row=>D.records.indexOf(row)+1).join('、');
 const title=D.delay?'第 1 题的讲评暂停了':waiting.length?'第 '+pending+' 题还在等讲评':'本次评价还没完成';
 const info=waiting.length?'原答已收到，不用再交。':'可以先看逐题讲评，稍后再查能力评价。';
 return `<div class="banner info"><div><b>${title}</b><div>${info}</div></div>${progressButton(r)}</div>`;
}
function resultTags(states,unit){
 const mixed=new Set(states).size>1;
 return (mixed?states:states.slice(0,1)).map((v,i)=>{
  const text=mixed?'第 '+(i+1)+' '+unit+v.replace('回答',''):v;
  return `<span class="tag ${resultTone(v)}">${text}</span>`;
 }).join('');
}
function reportView(){
 const count=kind=>D.records.filter(r=>r.kind===kind).length;
 const received=count('answer'),skip=count('skip'),unserved=count('unserved');
 const missing=D.ids.length-D.records.length;
 const stopped=count('stopped')+missing;
 const counts=[`共 ${D.ids.length} 题`,`已提交 ${received} 题`];
 if(skip)counts.push('跳过 '+skip+' 题');
 if(unserved)counts.push('系统未测 '+unserved+' 题');
 if(stopped)counts.push('中断未测 '+stopped+' 题');
 if(count('unknown'))counts.push('待核对 '+count('unknown')+' 题');
 const receipts=[];
 const rows=D.records.map((r,i)=>{
  const c=cards[r.id],states=outcomes(r);
  if(states.includes('回答有误')&&['added','existing'].includes(r.receipt)){
   const text=r.receipt==='added'?'已收进错题本':'已在错题本中';
   receipts.push(`<div class="saved-mistake">${icon('notebook-pen',18)}第 ${i+1} 题${text}。${btn('savedQuestion:'+i,'查看原题','link')}</div>`);
  }
  const unshown=r.kind==='unserved';
  return `<button data-do="review:${i}" class="result-row">
   <b><span class="sr">第</span>${i+1}<span class="sr">题</span></b>
   <span>${unshown?c.name:c.title}<small>${unshown?'未出题':c.type} · ${D.aspect[r.id]}</small></span>
   <span class="result-tags">${resultTags(states,c.qs[0].before?'空':'问')}</span>${icon('chevron-right')}</button>`;
 }).join('');
 const due=D.source==='due';
 const end=due?'复测':'检测';
 const result=dueResult();
 const note=!received&&!count('unknown')?'本次没有可评价的作答。':due&&result?'本次只更新了「独立」的评价。':D.ended?'已交的作答保留，没交的不能补答。':'';
 const saved=receipts.join('');
 const select=D.records.find(r=>r.id==='select'&&r.answer.values.s==='0'&&outcomes(r)[1]==='回答正确');
 const tip=select?`<div class="report-tip">${stamp('deer',42,36)}<span>第 ${D.records.indexOf(select)+1} 题的多选答对了。再看第一问，改成乘法时，该把哪个数换成倒数？</span></div>`:'';
 const back='返回'+(D.fromRecord?'学习记录':sourceName());
 return `${offlineBar()}<div class="report-scroll"><main class="report panel">
 <div class="line report-top">${icon('clipboard-check',24)}<h2>${end}讲评</h2>
 <span class="tag info">${D.fromRecord?'回看 · ':''}${D.ended?'已中断':'已结束'}</span>
 ${btn('return',back,'link far')}</div>
 <p class="tally">${counts.join('，')}。${note}</p>
 ${tip}${reportProgress()}${saved}
 <div class="line report-nav"><h3>逐题回看</h3>
 ${due?btn('ability:0','查看掌握情况','link far'):''}
 ${D.fromRecord?'':btn('records','查看学习记录',due?'link':'link far')}</div>
 ${rows}${missing?`<p>第 ${D.records.length+1}${missing>1?' 至 '+D.ids.length:''} 题未开始。</p>`:''}
 </main></div>`;
}

function reviewView(){
 const r=D.records[D.review],c=cards[r.id],display=r.kind==='answer';
 const title=`第 ${D.review+1} 题，共 ${D.ids.length} 题 · ${D.aspect[r.id]}`;
 const label=D.fromMistake?'原检测':D.source==='due'?'复测讲评':'检测讲评';
 const back=D.fromMistake?btn('return','返回原题','link far'):btn('report','返回讲评','link far');
 const stem=r.kind==='unserved'?`<section><span class="type">本题能力</span><h3>${c.name}</h3></section>`:material(r.id,r.answer,true);
 const message=display?'':banner(...omissions[r.kind],'','','info');
 const body=r.kind==='unserved'?'':c.qs.map((q,i)=>{
  if(display)return question(q,i,r.answer,true,r.id,answerFeedback(r,q));
  const choices=q.options?options(q,r.answer,true):q.before?blank(q,r.answer,true):'';
  return `<div class="item"><p>${q.text}</p>${choices}</div>`;
 }).join('');
 const jump=display&&c.qs.length>1?c.qs.map((q,i)=>btn('review:q'+i,'第 '+(i+1)+(q.before?' 空':' 问'),'link')).join(''):'';
 const ask=display&&!D.fromMistake&&!D.fromRecord;
 const browse=!D.fromMistake&&D.records.length>1;
 return `<div class="exam review">${examHeader(label,title,back)}
 ${offlineBar()}<main class="panel exam-body">${stem}<article>
 <div class="line"><h3>${display?'原答与讲评':'本题记录'}</h3>
 <div class="line far review-jump">${jump}${r.waiting||r.evaluating?progressButton(r):''}</div></div>
 <div class="answers" aria-label="本题记录" tabindex="0">${message}${r.evaluating?banner('本次评价还没完成','讲评已经更新，可以先核对原答。','','','info'):''}${body}</div></article></main>
 <footer class="exam-foot"><div class="line">${btn('ability',D.source==='due'?'查看掌握情况':'查看对应能力','link')}
 ${browse?(btn('previous','上一题','action far',!D.review)+btn('following','下一题','action',D.review===D.records.length-1)):''}
 ${ask?btn('explain','讲讲第 '+(D.review+1)+' 题','action primary'+(browse?'':' far'),D.offline):''}
 </div></footer></div>`;
}

// 从讲评查看档案中与本题相关的能力和依据。只有配套示例展示掌握概率。
function reportAbility(i){
 const r=D.records[i],id=r.id,aspect=D.aspect[id],states=outcomes(r);
 const goals={
  milk:'从生活情境中找出数量关系，列出分数除法算式并写清单位。',
  select:'保持被除数不变，用乘倒数法改写算式，判断哪些算式结果相等。',
  judge:'看除数与 1 的大小关系，比较商和正的被除数。',
  blank:'把除以非零数改写成乘它的倒数，算出结果并化简。',
  mixed:'说清平分了哪一部分，以及每份占整张纸的几分之几。'
 };
 const result=dueResult();
 let note='一次作答只能说明这道题的表现。',values=[];
 if(r.kind!=='answer')note=omissions[r.kind][1];
 else if(r.waiting||r.evaluating)note='本次评价还没完成。原答已收到，不需要重做。';
 else if(states.includes('待老师查看'))note='还有作答需要老师核对。';
 else if(states.includes('证据不足')||states.includes('未作答'))note='还有内容无法判断。只凭漏答或看不清的照片，不能说你没掌握。';
 if(D.source==='due'){
  const score={correct:98,incorrect:72}[result];
  values=[score||89,96,97];
  note=(score?'本次只更新了「独立」的评价。':'这次没有更新评价，「独立」仍待复测。');
 }else if(['report','delayed','mistake'].includes(scene)&&!r.waiting&&!r.evaluating){
  if(id==='select'&&r.answer.values.s==='0')values=[74];
  if(id==='mixed'&&states[0]==='回答正确')values=['未评价',94];
 }
 const probability=values.length?`<div class="line ability-title"><h4>掌握概率</h4>${values.length===3?'<span class="far">综合掌握度 '+Math.round(values.reduce((a,b)=>a+b,0)/3)+'%</span>':''}</div>
 <div class="report-levels">${values.map((v,k)=>`<div><b>${['独立','理解','迁移'][k]}</b>
 ${typeof v==='number'?`<strong>${v}%</strong><span>${v>=90?'已达标':'待加强'}</span>`:'<span>未评价</span>'}</div>`).join('')}</div>
 <div class="line retention">${icon('clock-3',18)}保持 · ${D.source==='due'&&!result?'建议复测「独立」':'暂时不用复测'}</div>
 <small>掌握概率根据作答和间隔时间估算。</small>`:'';
 dialog('ability','掌握情况',`<small>第一单元 · 分数除法</small>
 <h4>${cards[id].name}</h4><p>${goals[id]}</p>
 <div class="banner info"><div><b>第 ${i+1} 题 · ${aspect}</b><div>${note}</div></div></div>${probability}`,
 btn('dismiss',D.view==='review'?'返回本题':'返回讲评','action primary'));
}
function explainReview(r){
 const c=cards[r.id];
 const methods={
  milk:['想一想，8 盒正好装完吗？用乘法验算，8 × 3/4 ＝ 6（升）。','把每分钟的量乘 15，正好得到 3/5。','把空气中的速度看成一份，求这一份有多大。'],
  select:['先圈出除号后面的数。再看看 B，它只把这个数换成了倒数。','A 是直接改写。C 虽然写法不同，算出的结果也一样。'],
  judge:['先想每段不到 1 米，6 米能剪出超过 6 段吗？','这次每段超过 1 米，同样的彩带就剪不到 6 段了。'],
  blank:['两个数相乘等于 1，它们互为倒数。','改成乘法后是 0 × 7/2，结果还是 0。','2 可以看成 2/1，倒数就是 1/2。'],
  mixed:['把 4 个蓝格从中间分开。左边 2 格，右边 2 格。再数数整张纸，包括白色的那一格。']
 };
 const steps=c.qs.map((q,i)=>`<div class="review-step">
 ${c.qs.length>1?`<b>第 ${i+1}${q.before?' 空':' 问'}</b>`:''}
 <p>${reportMath(methods[r.id][i])}${reportMath(q.note)}</p></div>`).join('');
 dialog('explain','小鹿老师',`<h4>第 ${D.review+1} 题 · ${c.title}</h4>${steps}`,btn('dismiss','返回本题','action primary'));
}
function reportUpdate(cmd){
 if(D.offline)return;
 const rows=D.view==='report'?D.records:[D.records[D.review]];
 const pending=rows.filter(r=>r.waiting);
 if(cmd==='resumeFeedback'){
  if(!D.delay||D.fromRecord)return;
  D.delay=false;
 }else if(D.delay&&pending.some(r=>r.waiting==='m1'))return;
 // 迟到的讲评只补原问，能力结果须另查。模拟回执不重交任何作答。
 if(pending.length){
  const r=pending[0];
  r.waiting=false;r.evaluating=true;
 }else rows.forEach(r=>r.evaluating=false);
 D.updating=D.records.some(r=>r.evaluating);
 repaint();
 const action=$one('[data-do=progress]')||$one(D.view==='review'?'[data-do=ability]':'[data-do=return]');
 action?.focus({preventScroll:true});
 speak(pending.length?'第 '+(D.records.indexOf(pending[0])+1)+' 题讲评已更新，能力评价仍在处理。':'能力评价已更新。');
}
function handleReport(cmd,arg){
 if(cmd==='review'&&arg.startsWith('q')){
  const i=Number(arg.slice(1));
  const item=$one(`.answers [data-part="${i}"]`);
  item.tabIndex=-1;item.focus({preventScroll:true});item.scrollIntoView({block:'start'});
  document.querySelectorAll('.situation')[i]?.scrollIntoView({block:'nearest'});
  return;
 }
 if(cmd==='review'||cmd==='following'||cmd==='previous'){
  if(D.fromMistake)return;
  if(cmd==='review')D.reportScroll=$one('.report-scroll').scrollTop;
  D.review=cmd==='review'?Number(arg):D.review+(cmd==='following'?1:-1);
  D.view='review';render();
  const heading=$one('.exam-head h3');heading.tabIndex=-1;heading.focus();
  speak('第 '+(D.review+1)+' 题，'+cards[D.records[D.review].id].name);return;
 }
 if(cmd==='progress'||cmd==='resumeFeedback'){reportUpdate(cmd);return}
 if(cmd==='report'){
  D.view='report';render();
  $one('.report-scroll').scrollTop=D.reportScroll||0;
  $one(`[data-do="review:${D.review}"]`)?.focus();return;
 }
 if(cmd==='ability')reportAbility(Number(arg??D.review));
 if(cmd==='explain'&&!D.fromMistake&&!D.fromRecord&&!D.offline)explainReview(D.records[D.review]);
}
