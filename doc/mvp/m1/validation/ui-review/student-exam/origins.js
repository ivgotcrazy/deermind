// 只呈现进入检测和返回所需的来源片段，导航沿用已确认的学生端样式。
function sourceView(){
 const room=sourceName()==='学习室',due=D.source==='due';
 const start=btn('enter',icon('clipboard-check',18)+(due?'复测':'测一测'),'action primary',D.offline);
 const checked=D.records.length>0&&D.records.every(r=>r.kind!=='stopped'&&r.kind!=='unknown');
 const updated=due&&checked&&D.records[0].kind==='answer'&&typeof dueResult==='function'&&dueResult();
 let content;
 if(room){
  const name=cards.mixed.name;
  const side=(value,sub)=>`<button type="button" data-do="pickAspect:${value}" aria-pressed="${D.selected===value}">${value}<b>${sub}</b></button>`;
  content=`<div class="line type">${icon('book-open')} 分数除法（一）</div>
  <section class="entry-ability" data-do="wholeCard"><h3>${name}</h3><p>说清楚每份占整张纸的几分之几。</p>
  <div class="entry-aspects">${side('独立','已达标 · 96%')}${side('理解','未评价')}</div>
  <div class="line">${btn('pickAspect:','整项能力','link'+(!D.selected?' selected':''))}
  ${btn('askTest',D.selected?'测一测'+D.selected:'测一测','action primary far',D.offline)}</div></section>
  <div class="line entry-teacher">${stamp('deer',38,32)}<b>小鹿老师</b></div><p>想测一测吗？你可以选一个方面，也可以让我来选。</p>
  <label for="questionDraft" class="draft-name">${D.ask?'检测请求':'你的想法'}</label>
  <textarea id="questionDraft" rows="2" placeholder="你的想法、想问的问题…">${esc(D.chat||'')}</textarea>
  ${D.ask?`<div class="actions">${btn('cancelTest','取消','link')}${btn('sendTest','发送 '+icon('arrow-up',16),'action primary',D.offline)}</div>`:''}`;
 }else if(due){
  content=`<div class="line type">${icon('clipboard-check')} ${updated?'本次复测':'复测提醒'}</div><h2>${cards.blank.name}</h2>
  ${updated?`<p>独立 · 已完成复测</p>`:`<p>独立到了复测时间。用一道题，看看还记得吗？</p>${start}`}`;
 }else content=`<div class="entry-home">${stamp('deer',86,74)}<div><div class="type">第一单元 · 分数除法</div>
  <h2>今天想测一测什么？</h2></div></div><p>选一节或几项能力，看看自己学得怎么样。准备好题单后，由你决定是否开始。</p>${start}`;
 return `${studentNav.head(room?1:0,'exam')}<div class="arrival">${offlineBar()}<main class="panel entry-box">
 ${D.closedDone?banner('检测已中断','已经提交的作答会保留。'):''}${content}
 ${D.records.length&&!D.closedDone?btn('records','查看学习记录 '+icon('chevron-right',16),'link'):''}
 </main></div>`;
}
function recordsView(){
 const submitted=D.records.filter(r=>r.kind==='answer').length;
 return `${studentNav.head(3,'exam')}<div class="arrival"><main class="panel entry-box"><div class="line type">${icon('book-open')} 学习记录</div><h2>今天</h2>
 <button class="entry-record" data-do="openRecord"><span><b>第一单元 · 分数除法${D.source==='due'?'复测':'检测'}</b>
 <small>${D.ended?'已中断':'已结束'} · 共 ${D.ids.length} 题，已提交 ${submitted} 题</small></span>
 <span class="far line">回看讲评 ${icon('chevron-right',18)}</span></button>
 ${btn('fromRecords','返回'+sourceName(),'link')}</main></div>`;
}
function fillTest(){
 D.savedChat=D.chat;D.ask=D.selected||'整项';
 D.chat='我想测一测「'+cards.mixed.name+'」'+(D.selected?'的「'+D.selected+'」方面。':'，请帮我选检测方面。');
 closeLayer(false);render();el('questionDraft').focus();
}
function originAction(cmd,arg){
 switch(cmd){
  case 'records': D.view='records';render();break;
  case 'openRecord':D.fromRecord=true;D.view='report';render();break;
  case 'fromRecords':D.fromRecord=false;backSource();break;
  case 'enter':Scope.start(['scopeLong','pending','due','subset'].includes(D.source)?D.source:'scope');break;
  case 'pickAspect':D.selected=D.selected===arg?'':arg;render();break;
  case 'askTest':
   if(D.ask){el('questionDraft').focus();return}
   if(D.chat?.trim())dialog('draft','先保留这段话吗？','发送检测请求或取消后，可以接着写原来的话。',btn('dismiss','取消','link')+btn('keepDraft','保留草稿，填写请求','action primary'),'[data-do=keepDraft]');
   else fillTest();
   break;
  case 'keepDraft':fillTest();break;
  case 'cancelTest':D.chat=D.savedChat;D.ask='';render();el('questionDraft').focus();break;
  case 'sendTest':{
   const text=D.chat.trim();
   if(!text){el('questionDraft').focus();return}
   const aspect=['理解','独立'].filter(v=>text.includes(v));
   const key=!text.includes(cards.mixed.name)||aspect.length>1||/迁移|保持/.test(text)?'scope':aspect[0]==='独立'?'independent':aspect[0]==='理解'?'target':'whole';
   D.chat=D.savedChat;D.ask='';render();Scope.start(key);break;
  }
 }
}
