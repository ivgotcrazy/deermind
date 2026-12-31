document.body.insertAdjacentHTML('afterbegin',symbols+illustrations);
const sizes={pc:[1366,768],land:[1024,768],port:[768,1024]};
const board=document.querySelector('.frame');
const pure=params.has('pure')||params.has('capture');
$('bench').hidden=pure;
$('scene').innerHTML=Object.entries(scenes).map(([id,v])=>`<option value="${id}">${v[0]}</option>`).join('');
$('device').value=Object.hasOwn(sizes,params.get('device'))?params.get('device'):'fit';
function fit(){
 const {clientWidth:w,clientHeight:h}=$('viewport');
 const [width,height]=sizes[$('device').value]||[Math.max(w,740),h];
 const scale=Math.min(1,w/width,h/height);
 Object.assign($('screen').style,{width:width*scale+'px',height:height*scale+'px'});
 Object.assign(board.style,{width:width+'px',height:height+'px',transform:`scale(${scale})`});
 $('app').querySelectorAll('textarea').forEach(grow);
 const el=board.querySelector('textarea:focus,input:focus');
 if(el)reveal(el);
}
new ResizeObserver(fit).observe($('viewport'));
function reset(key){
 scene=key;spaceId=0;day=18;offlineNow=false;
 $('scene').value=scene;
 storeys=[example(scene),example('fresh',true),example('all',2)];s=storeys[0];
 $('tips').innerText=scenes[key][1]+'　下游页面仅演示首页相关路径。使用本地模拟数据，刷新或换样例会重置。';
 $('preview').href='?pure&scene='+key;
 dismiss();notice('');paint();fit();
}
function notice(label){
 clearTimeout(toastTimer);$('notice').textContent=label;
 toastTimer=setTimeout(()=>$('notice').textContent='',2400);
}
function dismiss(){
 $('layer').replaceChildren();$('app').inert=false;dialog='';
 if(opener?.isConnected)opener.focus({preventScroll:true});
 opener=null;
}
function show(title,content,style=''){
 if(!dialog)opener=document.activeElement;
 dialog=title;
 $('layer').innerHTML=`<section class="panel sheet ${style}" role="dialog" aria-modal="true" aria-labelledby="caption">
 <div class="line sheet-head"><h3 id="caption">${esc(title)}</h3>${btn('dismiss','关闭','link')}</div>${content}</section>`;
 $('app').inert=true;$('layer').querySelector('button').focus({preventScroll:true});
}
function reveal(el){
 const area=el.closest('.ask,.answerbox')||el;
 area.scrollIntoView({block:'nearest',inline:'nearest'});
}
function grow(el){
 if(el.tagName!=='TEXTAREA')return;
 el.style.height='auto';el.style.height=el.scrollHeight+'px';
}
function paint(top=false,focus=''){
 const old=$('app').querySelector('main')?.scrollTop||0;
 const scroll=s.positions[s.view]||0;
 const face=header(s.view).replace('第一单元 · </span>分数除法',spaces[spaceId].replace(' · ',' · </span>'));
 const content=s.exam?paperView():[homeView,roomView,mistakesView,archiveView][s.view]();
 const outage=offlineNow?`<div class="outage" role="status">连接中断，输入的内容还在。${btn('online','重新连接','link')}</div>`:'';
 $('app').innerHTML=`${s.exam?'':face}${outage}<main class="home-scroll" tabindex="-1">${content}</main>`;
 $('network').setAttribute('aria-pressed',offlineNow);
 $('network').textContent=offlineNow?'恢复连接':'模拟断网';
 $('day').disabled=day>=28||!!s.exam;
 $('app').querySelectorAll('textarea').forEach(grow);
 const main=$('app').querySelector('main');
 main.scrollTop=top?scroll:old;
 const messages=main.querySelector('.messages');
 if(messages)messages.scrollTop=messages.scrollHeight;
 if(focus){
   const el=main.querySelector(`[data-do="${focus}"]`);
   el?.focus({preventScroll:true});if(el)reveal(el);
 }
 else if(top)main.focus({preventScroll:true});
}
function move(view,resetScroll=false){
 s.positions[s.view]=$('app').querySelector('main')?.scrollTop||0;
 if(resetScroll)s.positions[view]=0;
 dismiss();
 if(view===0&&s.view!==0){
   if(s.completed){s.greeting='done';s.completed=false}
   else if(s.greeting==='fresh'&&s.visits.length)s.greeting='firstDay';
   else if(!['fresh','later','past','growth'].includes(s.greeting))s.greeting='back';
 }
 s.view=view;paint(true);
}
function archiveAt(tab,filter=0){
 s.archive=tab;s.filter=filter;s.showDay=0;s.homeLimit=20;move(3,true);
}
function roomAt(id){
 s.active=id;s.book=false;move(1,true);
}
function keepLesson(id){
 const t=s.lessons.find(item=>item.id===id);
 if(!t)return;
 s.lessons=[{id,date:s.date,time:'14:30'},...s.lessons.filter(item=>item!==t)];
}
function showAbility(id){
 const a=s.abilities.find(x=>x.i===id);
 const due=s.due.find(x=>x.id===id);
 show(a.name,`<div class="line"><b class="color${a.status}">${statusText[a.status]}</b></div>
 <p>${a.status===3?'这里还没有评价依据。你可以先看看教材，也可以直接测一测。':a.status===2?'已有一些作答，暂时还不足以判断。':'根据已经收到的作答记录，更新你在这个空间的掌握情况。'}</p>
 <div class="actions">${btn('book','看教材')}${due?btn('specific:'+id,'去复测','action primary'):btn('test','测一测','action primary')}</div>`);
}
function showReward(i,k){
 const [name,n,unit]=trophy()[i];
 show(name+' · '+k+' '+unit,`${stamp('medal',80,80)}<p>${['在这个学习空间累计学习','重新做对过的不同错题达到','达到过要求的不同能力累计有'][i]} ${k} ${unit}${i===0?'，不需要连续学习':''}。</p><b>${n>=k?'已获得 · '+earnedAt(i,k):'已积累 '+n+' '+unit}</b>`);
}
function commitDaily(c){
 c.state='done';checkIn(c.date);s.completed=c.date===s.date;
}
function oldRecord(date){
 const c=[s.challenge,...s.old].find(x=>x?.date===date);
 if(c===s.challenge){roomAt('daily');return}
 show(clockLabel(date)+'的挑战 · 回看',challengeView(c));
}
function nextDay(){
 if(s.exam||day>=28)return;
 day++;
 dismiss();
 for(const local of storeys){
   local.date=day;local.previous=null;local.completed=false;local.greeting='later';
   const c=local.challenge;
   if(c?.state==='doing')c.value=local.drafts.daily||'';
   if(c&&c.state!=='new')local.old.unshift(c);
   local.challenge=c?{state:'new',value:'',type:1-c.type,date:day}:null;
   if(local.active==='daily')local.active=null;
   local.drafts.daily='';local.view=0;local.positions={};local.showDay=0;
 }
 paint(true);notice(`12 月 ${day} 日 · 已切到次日`);
}
function offlineGuard(){
 if(!offlineNow)return false;
 notice('还没有连接，请先重新连接。');return true;
}
function sendHome(){
 const question=s.drafts.home.trim();
 if(!question||offlineGuard())return;
 if(!s.asked&&['sendfail','unknown'].includes(s.key)){
   s.error=s.key;s.asked=true;paint(false,'retry');return;
 }
 const id='chat'+s.chats.length;
 s.chats.push({id,date:s.date,thread:[[question,answerFor(question,null)]]});
 s.drafts.home='';s.error='';roomAt(id);
}
function answerFor(question,id){
 if(/你好|嗨|早安/.test(question))return '你好呀！今天想聊些什么？';
 if(id===1){checkIn();return '第 2 问里，妈妈的身高是爸爸身高的九分之八。把爸爸的身高看成整体，想想已知部分怎样求整体。'}
 if(question.includes('为什么')&&question.includes('倒数')){checkIn();return '比如除以四分之三，先问里面有几个四分之一，再把每 3 个四分之一合成一份。先乘 4 再除以 3，就相当于乘三分之四。'}
 if(/分数|平均分|倒数/.test(question)){
   checkIn();return question.includes('倒数')?'两个数的乘积是 1，它们就互为倒数。比如 4 和四分之一。':'我们用分纸来想。把一张纸的五分之四平均分成两份，每份就是整张纸的五分之二。';
 }
 return '你说的是哪道题、哪一步呢？可以把题目告诉我。';
}
function checkTestRange(plan){
 if(plan&&s.abilities.some(a=>a.i===plan.id)&&(!plan.review||dueAspect(plan.id,plan.k)))return true;
 s.plan=null;
 dismiss();paint();
 notice('检测范围有变化，请重新查看当前目标。');
 return false;
}
// 仅识别本地样题的明确回执。无法核对的文字不判错，也不移除提醒。
function demoReviewScore(test){
 const clean=value=>value.replace(/[\s。]/g,'');
 const answer=clean(test.answer);
 if(answer===clean(test.expected))return 98;
 const last=answer.split(/[=＝]/).at(-1).replace(/[（(]?[兆米][）)]?$/,'');
 const expected=test.id===4&&test.k===0?'8/15':test.id===8&&test.k===2?(test.question?'40':'20'):null;
 if(!expected||!/^\d+(?:\/\d+)?$/.test(last))return null;
 return last===expected?98:72;
}
function setPlan(id,scope){
 s.plan={id,scope};confirmPlan();
}
function confirmPlan(){
 const a=s.plan;
 if(!checkTestRange(a))return;
 show(a.review?'确认复测题单':'确认检测题单',`<h3>${esc(a.scope)}</h3><p>1 道题 · 结果计入能力评价。开始后，先完成或结束检测，再做其他事。</p>
 <div class="actions">${btn('abandon','放弃题单','link')}${btn('start','开始检测','action primary')}</div>`);
}
function requestTest(id){
 if(offlineGuard())return;
 if(s.latest?.review)return notice('复测已提交，请先查看更新。');
 if(s.plan){
   show('还有一份题单待确认',`<h3>${esc(s.plan.scope)}</h3><p>还没有开始检测。放弃原题单后，才能准备另一份。</p><div class="actions">${btn('discard:'+(id??''),'放弃原题单')}${btn('retrieve','找回题单','action primary')}</div>`);return;
 }
 if(id!=null){
  const d=dueAspect(id);
  if(!d)return checkTestRange(null);
  s.plan={id,k:d.k,review:true,scope:titleOf(id)+' · '+['独立','理解','迁移'][d.k]};
  return confirmPlan();
 }
 show('想测什么？',`<p>选个范围，准备好题单后，由你决定什么时候开始。</p>${btn('scope:unit',icon('book-open')+'按章节选'+right,'entry')}${btn('scope:ability',icon('target')+'按能力选'+right,'entry')}${btn('scope:say',icon('messages-square')+'自己说'+right,'entry')}`);
}
function pickRange(type){
 const available=spaceId===1?[0]:[0,4,8];
 if(type==='say'){
   show('自己说',`<input id="range" aria-label="想检测的内容" placeholder="例如，求整体或平均分">${btn('match','查找范围','action primary')}<div id="matches" role="status"></div>`);
 }else show(type==='unit'?'选一节':'选一项能力',available.map((id,i)=>btn('pick:'+id,(type==='unit'?sections[i]:titleOf(id))+right,'entry')).join(''));
}
function finishTest(stopped,skipped=false){
 if(!s.exam||offlineGuard()||(!stopped&&!skipped&&!s.drafts.exam?.trim()))return;
 const a=s.exam;
 a.stopped=stopped;a.skipped=skipped;a.date=s.date;
 if(!stopped&&!skipped){
   a.answer=s.drafts.exam;a.expected=a.expected||({0:'2/5',4:'8/15',8:'20'})[a.id];
   checkIn();s.stale=true;
   s.latest=a;
 }
 s.assessments.push(a);s.exam=null;s.drafts.exam='';
 move(a.fromDetail?3:0,true);report(s.assessments.length-1);
}
function report(i){
 const a=s.assessments[i];
 show(a.stopped?'检测已中断':a.skipped?'已跳过本题':'检测已完成',`<h3>${esc(a.scope)}</h3>${a.stopped||a.skipped?'<p>没有提交作答，不计入评价。</p>':`<p>你的回答　${esc(a.answer)}</p><p>参考答案　${esc(a.expected)}${a.id===8&&!a.question?' 米':''}</p><small>作答已收到，能力状态请在学习概况中查看。</small>`}${btn('dismiss','知道了','action primary')}`);
}
function respond(code){
 const [cmd,arg,c]=code.split(':'),n=Number(arg);
 switch(cmd){
 case 'dismiss':dismiss();break;
 case 'nav':move(n);break;
 case 'popover':
   if(arg==='space')show('我的学习空间',spaces.map((t,i)=>btn('switch:'+i,t+(spaceId===i?icon('check'):right),'entry')).join(''));
   else show('我的账号',`<div class="line">${stamp('avatar',48)}<h3>小禾</h3></div><p>${spaces[spaceId]}</p>${btn('popover:space','切换学习空间 '+right,'entry')}`);
   break;
 case 'switch':
   dismiss();if(spaceId===n)break;
   spaceId=n;s=storeys[n];s.view=0;paint(true);break;
 case 'daysRetry':if(!offlineGuard()){s.noDays=false;s.greeting='back';paint()}break;
 case 'retryStats':if(!offlineGuard()){s.failed=false;paint();notice('学习概况已更新')}break;
 case 'update':
   if(offlineGuard())break;
   if(s.latest){
     const latest=s.latest,a=s.abilities.find(t=>t.i===latest.id);
     if(!a||latest.review&&!dueAspect(latest.id,latest.k))return notice('评价范围已变化，请重新核对。');
     if(latest.review){
      if(demoReviewScore(latest)==null){
       s.stale=false;s.latest=null;paint();notice('暂时无法判断，保留上次评价。');break;
      }
      s.due=s.due.filter(t=>t.id!==latest.id||t.k!==latest.k);
     }
     else if(a.status===3)a.status=2;
     s.latest=null;
   }
   else if(s.stale&&s.abilities[12])s.abilities[12].status=0;
   s.stale=false;paint();notice('已更新学习概况');break;
 case 'stat':archiveAt(n===4?1:0,n);break;
 case 'tab':archiveAt(n);break;
 case 'allLessons':archiveAt(2);break;
 case 'goal':archiveAt(1);break;
 case 'filter':s.filter=n;s.homeLimit=20;paint(false,code);break;
 case 'showStart':
   $('app').querySelector('main').scrollTop=0;
   $('app').querySelector('.filters button')?.focus({preventScroll:true});break;
 case 'showNext':{
   const before=s.homeLimit||20;
   s.homeLimit=before+20;paint();
   $('app').querySelectorAll('.entries button')[before]?.focus();break;
 }
 case 'ability':showAbility(n);break;
 case 'trophy':archiveAt(3);break;
 case 'reward':showReward(n,+c);break;
 case 'calendar':archiveAt(2);break;
 case 'on':s.showDay=s.showDay===n?0:n;paint(false,code);break;
 case 'read':show('讲解回顾 · 把分数平均分给几个人',askDeer('把纸的五分之四平均分给两个人，每人分得整张纸的五分之二。'));break;
 case 'hello':show('和小鹿老师打招呼','<div class="mine">你好呀！</div>'+askDeer('你好，很高兴见到你！'));break;
 case 'expand':s.unfold=!s.unfold;paint(false,'expand');if(s.unfold)document.querySelector('.also').scrollIntoView({block:'nearest'});break;
 case 'resume':s.unfold=false;roomAt(n);break;
 case 'chat':roomAt(s.chats[n].id);break;
 case 'ribbon':show('把彩带平均分成 3 段',`<p>一条 ${f(4,5)} 米长的彩带，平均分成 3 段，每段长多少米？</p>${feedback('重做正确，每段长 4/15 米。')}`);break;
 case 'answer':
   if(offlineGuard())break;
   checkIn();s.exercise[s.active]=true;keepLesson(s.active);paint();break;
 case 'ask':case 'retry':sendHome();break;
 case 'speak':{
   const key='msg'+arg,q=s.drafts[key]?.trim();
   if(!q||offlineGuard())break;
   if(s.active==null){const id='chat'+s.chats.length;s.chats.push({id,date:s.date,thread:[[q,answerFor(q,null)]]});s.drafts[key]='';roomAt(id);break}
   const dest=s.chats.find(t=>t.id===arg)?.thread||(s[arg+'Thread']??=[]);
   dest.push([q,answerFor(q,s.active)]);s.drafts[key]='';keepLesson(s.active);paint();
   const area=document.querySelector('.messages');area.scrollTop=area.scrollHeight;break;
 }
 case 'book':s.book=true;move(1,true);break;
 case 'noBook':s.book=false;paint();break;
 case 'zoom':show('第 2 页 · 分数除法（一）',`<img src="${document.querySelector('.bookimage img').src}" alt="分数除法第一节教材原页">`,'bookzoom');break;
 case 'daily':
   if(s.challenge.state==='new'){if(offlineGuard())break;s.challenge.state='doing'}
   roomAt('daily');break;
 case 'submitDaily':
   if(offlineGuard()||!s.drafts.daily?.trim()||s.challenge.state!=='doing')break;
   s.challenge.value=s.drafts.daily;commitDaily(s.challenge);paint();break;
 case 'receipt':{
   if(offlineGuard())break;
   const item=[s.challenge,...s.old].find(x=>x?.date===n);commitDaily(item);dismiss();paint();if(item!==s.challenge)oldRecord(n);break;
 }
 case 'record':oldRecord(n);break;
 case 'defer':if(!offlineGuard()){s.deferred=s.date;paint();notice('今天不再提醒，仍可从能力详情复测。')}break;
 case 'test':requestTest();break;
 case 'retest':if(dueNow())requestTest(dueNow().id);break;
 case 'specific':requestTest(n);break;
 case 'retrieve':confirmPlan();break;
 case 'discard':s.plan=null;requestTest(arg?n:null);break;
 case 'abandon':s.plan=null;dismiss();notice('已放弃题单');break;
 case 'scope':pickRange(arg);break;
 case 'match':{
   const q=$('range').value.trim();
   const ids=(spaceId===1?[0]:[0,4,8]).filter(id=>q&&(titleOf(id).includes(q)||q.includes(({0:'平均分',4:'倒数',8:'整体'})[id])));
   $('matches').innerHTML=ids.map(id=>btn('pick:'+id,titleOf(id)+right,'entry')).join('')||'暂时没找到，可以换个说法。';break;
 }
 case 'pick':if(!offlineGuard())setPlan(n,titleOf(n));break;
 case 'start':
   if(offlineGuard()||!checkTestRange(s.plan))break;
   s.exam=s.plan;s.plan=null;s.drafts.exam='';dismiss();paint();break;
 case 'examHelp':show('检测中有疑问','<p>现在可以继续作答，也可以跳过这道题。交卷后再看讲评。</p>'+btn('dismiss','继续答题','action primary'));break;
 case 'skip':show('要跳过本题吗？','<p>跳过后不能返回作答，这次不会更新能力评价。</p><div class="actions">'+btn('skipNow','确认跳过')+btn('dismiss','继续答题','action primary')+'</div>');break;
 case 'skipNow':finishTest(false,true);break;
 case 'stop':show('要中断这次检测吗？',`<p>尚未提交的回答不会参与评价。结束后不能继续这次检测。</p><div class="actions">${btn('stopNow','确认中断')}${btn('dismiss','继续答题','action primary')}</div>`);break;
 case 'stopNow':finishTest(true);break;
 case 'submitTest':finishTest(false);break;
 case 'report':report(n);break;
 case 'online':offlineNow=false;paint();notice('已重新连接');break;
 }
}
board.addEventListener('click',e=>{
 const b=e.target.closest('[data-do]');
 if(b&&!b.disabled)respond(b.dataset.do);
});
board.addEventListener('focusin',e=>{
 if(e.target.matches('textarea,input[data-key]'))reveal(e.target);
});
board.addEventListener('input',e=>{
 const el=e.target;
 if(!el.dataset.key)return;
 s.drafts[el.dataset.key]=el.value;grow(el);reveal(el);
 el.nextElementSibling.disabled=!el.value.trim();
 if(el.dataset.key==='home'&&s.error==='sendfail'){
   s.error='';el.closest('.ask').querySelector('.waiting')?.remove();
 }
});
document.addEventListener('keydown',e=>{
 if(e.isComposing||e.keyCode===229)return;
 if(dialog&&e.key==='Escape'){e.preventDefault();dismiss();return}
 if(dialog&&e.key==='Tab'){
   const items=[...$('layer').querySelectorAll('button:not(:disabled),input')];
   if(e.shiftKey&&e.target===items[0]||!e.shiftKey&&e.target===items.at(-1)){e.preventDefault();items[e.shiftKey?items.length-1:0].focus()}
 }
 if(e.target.matches('[role=button]')&&['Enter',' '].includes(e.key)){e.preventDefault();e.target.click()}
 if(e.target.matches('textarea')&&e.key==='Enter'&&!e.shiftKey){e.preventDefault();e.target.nextElementSibling.click()}
});
$('device').onchange=fit;
$('scene').onchange=()=>reset($('scene').value);
$('reset').onclick=()=>reset(scene);
$('day').onclick=nextDay;
$('network').onclick=()=>{offlineNow=!offlineNow;paint()};
$('help').onclick=()=>{$('tips').hidden=!$('tips').hidden;$('help').setAttribute('aria-expanded',!$('tips').hidden)};
reset(Object.hasOwn(scenes,params.get('scene'))?params.get('scene'):'all');
