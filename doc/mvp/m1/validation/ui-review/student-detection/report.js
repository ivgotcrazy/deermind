// 只展示样例回执。客观题可比对本页答案，开放作答不在浏览器里冒充教师判分。
function verdict(record,q){
 const {answer,id,kind}=record;
 if(kind==='skip')return '已跳过';
 if(kind==='unserved')return '系统未测';
 if(kind==='stopped')return '未提交';
 if(kind==='unknown')return '待核对';
 const keys=partKeys(q);
 if(!keys.some(k=>filled(answer,k)))return '未作答';
 if(record.waiting)return '等待反馈';
 const v=answer.values;
 if(record.blurred&&q.key==='m3')return '证据不足';
 const compare=k=>JSON.stringify(v[k])===JSON.stringify(sampleAnswers[id][k]);
 if(keys.every(compare)&&!keys.some(k=>covered(answer,k)))return '回答正确';
 if(q.options&&!q.reason)return '再想一想';
 if(q.reason&&v.v==='0'&&!covered(answer,'v'))return '再想一想';
 if(q.before&&keys.every(k=>/^\d+$/.test(v[k]))){
  return keys.every(k=>Number(v[k])===Number(sampleAnswers[id][k]))?'回答正确':'再想一想';
 }
 if(!keys.every(k=>filled(answer,k)))return '证据不足';
 return '待老师查看';
}
function overallResult(r){
 const states=cards[r.id].qs.map(q=>verdict(r,q));
 if(states.every(x=>x===states[0]))return states[0];
 return [...new Set(states)].join(' · ');
}
function answerFeedback(record,q){
 const v=verdict(record,q);
 let copy='';
 if(v==='未作答')copy='没有收到这一问的作答，不当成答错。';
 else if(v==='等待反馈')copy='已经收到。讲评准备好后会更新在这一问。';
 else if(v==='证据不足')copy=record.blurred?'照片中的算式看不清，还不能判断。':q.fraction?'分子和分母还没填完整。':'还缺少判断或理由，暂时无法判断。';
 else if(v==='待老师查看')copy='已保留你的作答。样板只展示示例讲评，不自动判断这份作答。';
 else copy=q.note;
 const color=v==='回答正确'?'good':v==='再想一想'?'warm':'info';
 return banner(v,copy,'','',color);
}
function reportView(){
 const received=D.records.filter(r=>r.kind==='answer').length;
 const waiting=D.records.some(r=>r.waiting);
 const groups=D.records.map((r,i)=>{
  const status=overallResult(r);
  const state=status==='回答正确'?'good':status.includes('再想一想')?'warm':'info';
  return `<button data-do="review:${i}" class="result-row">
  <b>${i+1}</b><div>${cards[r.id].title}<small>${cards[r.id].type} · ${D.aspect[r.id]}</small></div>
  <span class="tag ${state}">${status}</span>${icon('chevron-right')}</button>`;
 }).join('');
 const message=waiting?banner('有作答还在等讲评','已经收到的作答不需要再交。',D.delay?'resumeFeedback':'progress',D.delay?'继续讲评':'查看进度','info'):
 D.updating?banner('本次评价还没完成','讲评已经更新，可以先看逐题反馈。','progress','查看进度','info'):'';
 const hasMistake=D.records.some(r=>overallResult(r).includes('再想一想'));
 return `<div class="report-scroll"><main class="report panel">
 <div class="line report-top">${icon('clipboard-check',24)}<h2>${D.ended?'检测已中断':'检测结束了'}</h2>${btn('return',D.fromMistake?'返回原题':'返回'+sourceName(),'link far')}</div>
 <p>共 ${D.ids.length} 题，已提交 ${received} 题。${D.ended?'未交的题不能再补答。':!received?'本次没有可评价的作答。':'可以逐题查看自己的作答。'}</p>
 ${message}${hasMistake?'<p class="saved-mistake">'+icon('notebook-pen',18)+'有明确错答的题已收进错题本。</p>':''}
 <h3>逐题回看</h3>${groups}
 ${D.records.length<D.ids.length?`<p>还有 ${D.ids.length-D.records.length} 道题未开始。</p>`:''}
 </main></div>`;
}
function reviewView(){
 const r=D.records[D.review],c=cards[r.id],display=r.kind==='answer';
 const info={skip:'这道题已跳过，不计为答错。',unserved:'系统没有提供这道题，未进行评价。',stopped:'中断前没有提交这道题。',unknown:'未确认收到原答，请稍后到学习记录核对。'};
 const questions=display?c.qs.map((q,i)=>question(q,i,r.answer,true,r.id,answerFeedback(r,q))).join(''):
 banner(overallResult(r),info[r.kind],'','','info')+c.qs.map(q=>`<p class="omission">${q.text}</p>`).join('');
 const title=`第 ${D.review+1} 题，共 ${D.ids.length} 题`;
 const buttons=D.fromMistake?btn('return','返回原题','link far'):btn('report','返回讲评','link far');
 const stem=r.kind==='unserved'?'<section><h3>系统未测</h3><p>没有可回看的原题。</p></section>':material(r.id,r.answer,true);
 return `<div class="exam review">${examHeader('检测讲评',title,buttons)}
 ${offlineBar()}<main class="panel exam-body">${stem}<article><div class="line"><h3>${display?'原答与讲评':'本题记录'}</h3>
 ${r.waiting?btn('progress','查看进度','link far',D.offline):''}</div>
 <div class="answers">${questions}</div></article></main>
 <footer class="exam-foot"><div class="line">${btn('ability','查看对应能力','link')}
 ${D.fromMistake?'':(btn('previous','上一题','action far',!D.review)+btn('following','下一题','action',D.review===D.records.length-1))}
 ${!D.fromMistake&&r.kind!=='unserved'?btn('explain','讲讲第 '+(D.review+1)+' 题','action primary',D.offline):''}
 </div></footer></div>`;
}
function handleReport(cmd,arg){
 if(cmd==='review'||cmd==='following'||cmd==='previous'){
  D.review=cmd==='review'?Number(arg):D.review+(cmd==='following'?1:-1);
  D.view='review';render();return;
 }
 if(cmd==='progress'||cmd==='resumeFeedback'){
  if(D.offline)return;
  const pending=D.records.some(r=>r.waiting);
  D.records.forEach(r=>r.waiting=false);D.updating=pending;D.delay=false;
  repaint();speak(pending?'讲评已更新，能力评价仍在处理。':'评价状态已更新。');return;
 }
 if(cmd==='report'){
  D.view='report';render();$one(`[data-do="review:${D.review}"]`)?.focus();return;
 }
 const r=D.records[D.review];
 if(cmd==='ability'){
  const tip=D.updating||r.waiting?'本次评价还没完成。':r.kind==='answer'?'本次作答可在这道题的讲评中查看。':'本题没有形成新的评价。';
  dialog('ability','对应能力',`<h4>${cards[r.id].name}</h4><p>检测方面 · ${D.aspect[r.id]}</p><p>${tip}单次作答不能代表这项能力的整体掌握情况。</p>`,btn('dismiss','返回本题','action primary'));
 }
 if(cmd==='explain'){
  dialog('explain','小鹿老师',`<h4>第 ${D.review+1} 题 · ${cards[r.id].title}</h4><p>${cards[r.id].qs.map((q,i)=>`${cards[r.id].qs.length>1?'第 '+(i+1)+' 问　':''}${q.note}`).join('<br><br>')}</p>`,btn('dismiss','返回本题','action primary'));
 }
}
