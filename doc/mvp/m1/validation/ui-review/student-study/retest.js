// S23 / F20 本地评审。时钟、设备和评价结果只在当前样板内演示。
const retestCases={
 retest:['复测 · 两项到期','独立上次评过是 10 天前，另一项迁移是 7 天前。首页只提醒前者。22 时点「明天再说」，再用评审栏模拟换设备和次日早晨。'],
 rtCard:['复测 · 从迁移卡片发起','整体已达标。选「迁移」点「复测」，检查预填，发送后核对范围。改选「理解」仍为测一测。'],
 rtArchive:['复测 · 从掌握情况发起','查看「用乘倒数法计算分数除法」的能力详情，选择复测独立。完成后再看这项能力。'],
 rtNone:['复测 · 暂未到期','没有主动提醒，切到学习室也没有弹窗。能力卡仍可正常测一测。'],
 rtLast:['复测 · 只有一项到期','答对或答错后，对照讲评和掌握情况。只更新独立。中断、跳过都不算答错，可以重新约题。'],
 rtShift:['复测 · 次日不再到期','22 时暂缓，模拟换设备和次日 8 时。期间在另一台设备完成了这一项，次日不再显示。'],
 rtNoPaper:['复测 · 暂未找到题','点去复测，重试原范围。未找到合适的题时不换测其他方面。'],
 rtExisting:['复测 · 已有待确认题单','点去复测，先处理已经准备好的迁移题单。可以用原题单开测，或放弃原题单后再选。'],
 rtExpired:['复测 · 确认前已变化','去复测后，另一台设备刚完成了这项。确认前重新核对，不用过期题单开测。']
};
function setupRetest(w,key){
 if(!Object.hasOwn(retestCases,key))return;
 clearTimeout(toastTimer);$('notice').textContent='';
 const h=w.home,first={id:4,k:0,last:h.date-10},second={id:8,k:2,last:h.date-7};
 h.due=key==='rtNone'?[]:key==='rtCard'?[second]:['retest','rtExisting','rtArchive'].includes(key)?[second,first]:[first];
 h.retestValues={'4:0':h.due.includes(first)?observed[4][0]:95,'8:2':h.due.includes(second)?observed[8][2]:92};
 w.retest={clock:0,screen:'',serial:0,plan:key==='rtExisting'?second:null};
 w.view=key==='rtCard'?1:key==='rtArchive'?3:0;
 w.started=['teach','challenge'];w.arch=1;
 Object.assign(w.mat,{tab:1,chapter:key==='rtCard'?2:1});
}
function retestTools(){
 const r=W?.retest;
 if(!r||r.screen||W.view!==0||W.assessment)return '';
 const label=['22:00 · 换设备','22:10 · 到次日','次日 08:00'][r.clock];
 return control('rtClock',label,'',r.clock===2);
}
function rtGuide(kind,art,heading,text,note,actions,id){
 return `<section class="panel guide g${id}"><div class="ill">${stamp(art,78,62)}</div><div class="kind">${kind}</div>
 <h3>${heading}</h3><div class="inv">${text}</div><small>${note}</small><div class="actions">${actions}</div></section>`;
}
function renderRetestHome(){
 const d=dueNow(),r=W.retest,a=W.rooms.challenge,done=challengeAccepted(a),c=W.rooms.teach;
 const items=[];
 if(!c.closed)items.push(rtGuide('接着学','story','分数除以整数的意义','上次学到「'+phases[c.phase]+'」',(r.clock===2?'昨天':'今天')+' 10:20',control('resume:teach','继续学习 '+next,'action primary'),0));
 if(r.clock!==2)items.push(rtGuide('每日挑战','flag-art','分数除以整数',done?'今天这一题，你已经试过啦。':'还记得怎么算吗？','1 道题 · 只练习，不计入能力评价',
   done?'<b class="finished">今日挑战已完成 '+icon('check')+'</b>':control('resume:challenge',(a.card?.answers[0]?'继续':'开始')+'挑战 '+next,'action'),1));
 if(d)items.push(rtGuide('复测提醒','date-art',names[d.id],d.k===0?'上次你能独立算出来，隔了几天，再试一道吗？':'上次的迁移题你做对了，再换个场景试试？','1 道题 · 结果计入能力评价',
   control('rtGo','去复测 '+next,'action',offlineNow)+control('rtDefer','明天再说','later',offlineNow),2));
 return `<div class="home-body">${hero()}${summaryCard()}
 ${items.length?'<div class="guides '+['','solo','partial','trio'][items.length]+'">'+items.join('')+'</div>':''}
 <section class="panel ask"><div class="line"><textarea id="homeMessage" aria-label="首页提问" rows="1" placeholder="今天想学什么？或者有什么问题想问小鹿老师？">${esc(W.homeInput)}</textarea>
 ${control('askHome',icon('arrow-up')+'<span class="sr">发送</span>','send',offlineNow||!W.homeInput.trim())}</div>
 <div class="tools">${control('openBook',icon('book-open')+'看教材','action')}${control('testEntry',icon('clipboard-check')+'测一测','action')}</div></section></div>`;
}
function rtNotice(msg){
 clearTimeout(toastTimer);$('notice').textContent=msg;
 toastTimer=setTimeout(()=>$('notice').textContent='',2300);
}
const rtMatch=(a,b)=>a&&b&&a.id===b.id&&a.k===b.k&&a.last===b.last;
function retestComposer(a,t,reply,space){
 if(!space?.retest||t.ref?.type!==1||!/复测/.test(t.text)||/不.*复测/.test(t.text))return false;
 const k=dimensions.findIndex(label=>t.text.includes(label));
 const d=space.home.due.find(v=>v.id===t.ref.id&&v.k===(k<0?t.ref.k:k));
 if(!d){reply('这个方面现在不用复测，你仍然可以选「测一测」。',t.ref,[]);return true}
 const r=space.retest;
 const existing=r.plan&&!rtMatch(r.plan,d);
 const plan=r.plan||d;
 r.plan=plan;
 const lead=existing?'还有一份题单没确认。先看看原来的范围。':'这次复测只看「'+dimensions[d.k]+'」。准备好再开始。';
 const card={...teacherNote(lead),plan:{id:plan.id,parts:[plan.k],retest:true,source:plan},replies:[]};
 a.turns.push(card);
 return true;
}
function rtPrepare(d){
 const r=W.retest;
 if(!d||offlineNow||r.screen)return;
 const existing=r.plan&&!rtMatch(r.plan,d);
 const p=r.plan||d;
 r.plan=p;
 const missing=W.caseName==='rtNoPaper'&&!r.retried;
 const label=missing?'这次没有准备好合适的题。可以重试，范围不会改变。':existing?'先处理这份题单。放弃后可重新选择想测的方面。':'做完或结束检测后，可以继续其他学习。';
 showLayer(missing?'暂时没找到合适的题':existing?'还有一份题单没确认':'确认复测题单',`<h3>${names[p.id]}</h3>
 <div class="check-row"><b>复测 · ${dimensions[p.k]}</b><span>${sampleFor(p.id,p.k).goal}</span></div>
 <p>1 道题 · 结果计入能力评价</p><p>${label}</p>
 <div class="actions">${control('rtCancel',existing?'放弃原题单':'先不测')}${control(missing?'rtRetry':'rtStart',missing?'重试原范围':'开始复测','action primary')}</div>`);
}
function rtQuestion(p,seq){
 const alt=seq%2===0;
 if(p.k===2){
  const loaded=alt?12:15;
  return {stem:'下载进度条一共有 8 个等长的小格，其中 3 格已亮，表示下载了 '+loaded+' 兆。',prompt:'哪种方法能算出整个文件有多少兆？',options:[
   loaded+' × 3/8',loaded+' ÷ 3/8',loaded+' ÷ 5/8'],correct:1,
   why:'亮起的 3 格占整个文件的 3/8。用已下载的大小除以 3/8，整个文件有 '+(loaded/3*8)+' 兆。'};
 }
 if(seq%3===0)return {stem:'5/8 ÷ 5/6',prompt:'把除法改写成乘法并化简。哪一行是对的？',options:['5/8 × 6/5 ＝ 3/4','5/8 × 5/6 ＝ 25/48','8/5 × 6/5 ＝ 48/25'],correct:0,
   why:'被除数不变。5/6 的倒数是 6/5，所以 5/8 × 6/5 ＝ 3/4。'};
 return alt?{stem:'4/7 ÷ 2/3',prompt:'把除法改写成乘法并化简。哪一行是对的？',options:['4/7 × 2/3 ＝ 8/21','7/4 × 3/2 ＝ 21/8','4/7 × 3/2 ＝ 6/7'],correct:2,
   why:'被除数不变。2/3 的倒数是 3/2，所以 4/7 × 3/2 ＝ 6/7。'}:
  {stem:'3/5 ÷ 3/4',prompt:'把除法改写成乘法并化简。哪一行是对的？',options:['3/5 × 4/3 ＝ 4/5','3/5 × 3/4 ＝ 9/20','5/3 × 4/3 ＝ 20/9'],correct:0,
   why:'被除数不变。3/4 的倒数是 4/3，所以 3/5 × 4/3 ＝ 4/5。'};
}
function rtStart(turn){
 const r=W.retest,p=r.plan;
 if(!p||offlineNow||r.screen)return;
 if(W.caseName==='rtExpired'){s.due=[];s.retestValues['4:0']=98}
 if(!s.due.some(d=>rtMatch(p,d))){
  if(turn)turn.plan.result='这项已不需要复测。';
  r.plan=null;closeLayer();renderApp();
  showLayer('这项已不需要复测','<p>学习记录刚刚有了更新。这次没有开测。</p>'+control('dismiss','知道了','action'));
  return;
 }
 saveLocation();closeLayer();manualKeys=false;
 r.serial++;r.turn=turn;r.screen='answer';r.question=rtQuestion(p,r.serial);r.answer=-1;
 renderApp();
}
function renderRetestPage(){
 const r=W.retest,p=r.plan,q=r.question,finished=r.screen==='report',skip=r.answer<0;
 const ok=q.correct===r.answer;
 const answer=skip?'已跳过':illustrated(q.options[r.answer]);
 const choices=q.options.map((v,i)=>`<label class="rt-option"><input type="radio" name="rtChoice" value="${i}" ${r.answer===i?'checked':''}><span>${illustrated(v)}</span></label>`).join('');
 const result=skip?'本题已跳过，没有提交作答。':'你的选择'+(ok?'正确。':'需要再想想。');
 const controls=checkControls(skip,true,true);
 $('app').innerHTML=`<div class="exam rt-exam">
 <div class="exam-head"><div class="line">${icon('clipboard-check',24)}<h3>${finished?'复测讲评':'学习检测'}</h3><i class="divider"></i><span>复测 · ${dimensions[p.k]}　1 / 1</span>
 ${finished?'':control('rtStop','结束检测','link far',offlineNow)}</div></div>
 <main class="panel exam-body"><section><h3>${names[p.id]}</h3><p>${illustrated(q.stem)}</p></section>
 <article><div class="line"><h3>${finished?'作答和讲评':'我的作答'}</h3><small id="rtCount" class="far">${finished?'':'已填写 '+(+!skip)+' / 1 项'}</small></div>
 <div class="answers"><p>${q.prompt}　<small>单选</small></p>
 ${finished?`<p class="rt-chosen">我的作答　${answer}</p><h4 class="${ok?'color0':'color1'}">${result}</h4><p>${illustrated(q.why)}</p>
 <p class="rt-note">${skip?'本次没有更新能力评价。':'本次只更新了「'+dimensions[p.k]+'」的评价。'}</p>`:
 `<div role="radiogroup" aria-label="单选作答">${choices}</div>`}</div></article></main>
 <footer class="exam-foot"><div class="line">${finished?control('rtBack','返回原处')+control('rtHome','回首页','action far')+control('rtDetails','查看掌握情况','action primary'):controls}</div></footer></div>`;
 $('app').querySelector('.answers').onchange=finished?null:e=>{
  if(e.target.name!=='rtChoice')return;
  r.answer=+e.target.value;$('rtCount').textContent='已填写 1 / 1 项';
  const submit=board.querySelector('[data-do=rtFinish]');if(submit)submit.disabled=false;
 };
 fitBoard();
}
function rtComplete(mode){
 const r=W.retest,p=r.plan;
 if(!p||offlineNow||r.screen!=='answer')return;
 closeLayer();
 if(mode==='submit'){
  if(r.answer<0)return;
  const success=r.answer===r.question.correct;
  s.retestValues[p.id+':'+p.k]=success?98:72;
  const values=enabledAspects[p.id].map(k=>s.retestValues[p.id+':'+k]??observed[p.id][k]);
  s.abilities[p.id].status=Number(values.reduce((sum,v)=>sum+v,0)<90*values.length);
  s.due=s.due.filter(d=>!rtMatch(d,p));checkIn();
 }else r.answer=-1;
 if(r.turn)r.turn.plan.result=mode==='stop'?'本次复测已中断。':mode==='skip'?'已跳过，没有更新评价。':'复测已完成。';
 if(mode==='stop'){
  rtLeave('rtBack');rtNotice('这次检测已中断。需要时可以重新复测。');
 }else{r.screen='report';renderApp()}
}
function rtLeave(cmd){
 const r=W.retest,id=r.plan.id;
 r.plan=null;r.screen='';r.turn=null;
 if(cmd==='rtHome')W.view=0;
 if(cmd==='rtDetails'){W.view=3;W.arch=1;s.filter=0;W.otherScroll[3]=0}
 renderApp();
 if(cmd==='rtDetails')rtAbility(id);
}
function rtAbility(id){
 const d=s.due.find(x=>x.id===id);
 showLayer(names[id],abilityInfo(id)+(d?control('rtDetail:'+id,'复测「'+dimensions[d.k]+'」','action primary',offlineNow):''),'side');
}
function retestAction(cmd,arg,extra,el){
 const r=W.retest;
 if(!r)return false;
 clearTimeout(toastTimer);$('notice').textContent='';
 const t=currentRoom().turns[+arg];
 if(['beginCheck','cancelCheck'].includes(cmd)&&t?.plan?.source){
   if(cmd==='cancelCheck'){if(rtMatch(r.plan,t.plan.source))r.plan=null;return false}
   if(!rtMatch(r.plan,t.plan.source)){t.plan.result='这份题单已失效，请重新发起。';updateFeed();return true}
   rtStart(t);return true;
 }
 switch(cmd){
 case 'rtClock':
  if(r.clock>=2||r.screen)return true;
  r.clock++;closeLayer();
  if(r.clock===1){
   // 另一设备按空间重新取得暂缓日期，页面是否显示仍由 dueNow() 按当日判断。
   W.home=s={...s,due:s.due.map(d=>({...d})),deferred:r.deferredDay};
  }
  if(r.clock===2){
   s.date++;s.greeting='later';
   if(W.caseName==='rtShift'){s.due=[];s.retestValues['4:0']=98}
  }
  renderApp();rtNotice(r.clock===1?'已换到另一台设备，仍在同一学习空间。':'已到次日早晨，按最新情况查看。');break;
 case 'rtGo':rtPrepare(dueNow());break;
 case 'rtDetail':rtPrepare(s.due.find(x=>x.id===+arg));break;
 case 'rtRetry':r.retried=true;rtPrepare(r.plan);break;
 case 'rtCancel':r.plan=null;closeLayer();break;
 case 'rtStart':rtStart();break;
 case 'rtDefer':
  if(!offlineNow&&dueNow()){saveLocation();s.deferred=r.deferredDay=s.date;renderApp();rtNotice('今天不再提醒。你仍可从能力卡片主动复测。')}break;
 case 'rtHelp':case 'rtStop':case 'rtSkip':checkDialog(cmd);break;
 case 'rtConfirmStop':rtComplete('stop');break;
 case 'rtConfirmSkip':rtComplete('skip');break;
 case 'rtFinish':rtComplete('submit');break;
 case 'rtBack':case 'rtHome':case 'rtDetails':rtLeave(cmd);break;
 case 'ability':rtAbility(+arg);break;
 default:return false;
 }
 return true;
}
