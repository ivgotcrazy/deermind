// 第二批只扩展评审样板。每次选择场景都在当前浏览器页内重建合成数据。
const batchBase={respond,paint,roomView,move,roomAt,trophy,answerFor,enter,finishTest,showReward,confirmPlan,paperView,oldRecord,checkIn};
const badgeScenes={
 celebrate:['第一枚学习足迹','新空间第一次收到问题讲解时点亮足迹。回看徽章不会重复庆祝。'],
 prizes:['我的成就 · 已获得与下一档','点彩色和灰色徽章看条件与日期。切换到另一个学习空间后再看。'],
 shortGoal:['9 项能力 · 隐藏 10 项档','目标只有 9 项。切到 v2 对照 12 项能力的门槛和获得记录。'],
 earned:['曾经达标 · 徽章保留','有 10 项曾经达标，当前 8 项达标。点本领达标 10 项徽章核实日期。'],
 noPrize:['尚无徽章','不显示获得日期，只有各类第一枚提示进度。'],
 prizeError:['成就读取失败','可以单独重试，不改变其他页签的统计。']
};
const returnScenes={
 homeLong:['接着学 · 多次未完教学','展开另外的教学，首页最多显示三条。去学习记录查看所有教学，再回首页。'],
 notebookLong:['错题本 · 26 道题','加载两次后打开最后一题，返回再搜「余」或「8/11」。可切换来源和题型。'],
 notebookMore:['错题本 · 加载更多失败','第一次追加失败，可在原处重试。筛选或离开后不覆盖新的列表。'],
 strengthen:['整体待加强 · 3 项','点开同一能力，从详情返回原列表。转到按评价方面，核对迁移待加强 2 项。'],
 homeStale:['本次评价未完成 · 首页','保留上次状态，首页与档案显示一致。重新检查不需要再交一份作答。'],
 draft:['首页提问与第 2 问','首页保留未发送的问题，点学习室查看身高题第二问。经错题本切回，追问「为什么」，再回首页发送。'],
 askAgain:['自由交谈 · 了解进度','点「先不用」拒绝讲解，或点讲解后输入「学到哪一步了？」。在教学中输入「结束本次教学」可回顾。'],
 yesterday:['昨日挑战 · 仅回看','昨天的挑战留有未提交作答。去学习记录回看，今天可以开始新挑战。'],
 weakNet:['离线 · 保留原提问','保留输入，重新连接后由学生自己发送。'],
 original:['从原题看检测记录','查看当时的作答，点「返回原题」仍回到同一道题。']
};
const batchGroups={'首页与引导 · S01':scenes,'跨页与恢复 · S06':returnScenes,'目标与掌握 · S07–09':typeof masteryScenes==='undefined'?{}:masteryScenes,'记录与回顾 · S10–11':typeof recordScenes==='undefined'?{}:recordScenes,'我的成就':badgeScenes};
const presets=Object.assign({},...Object.values(batchGroups));
let batchKey;
function loadBatch(key){
 if(history.state?.reading)history.replaceState(null,'');
 if(!Object.hasOwn(presets,key))key='all';
 batchKey=key;
 loadCase('home');
 const kind=Object.hasOwn(scenes,key)?key:['recordEmpty','noPrize','celebrate'].includes(key)?'fresh':key==='notYet'?'lesson':'all';
 const short=key==='shortGoal';
 ui.goals[0].n=short?12:30;
 storeys[0]=spaceExample(ui.goals[0],kind);
 s=storeys[0];
 if(key==='past'){s.visits=[6,5,4,2,1];s.due=[{id:4,k:0,last:1},{id:8,k:2,last:2}]}
 if(key==='celebrate')s.drafts.home='为什么除以分数要乘倒数？';
 if(key==='strengthen'){s.view=3;masteryLanding(0,2)}
 if(key==='homeStale'){masteryReset('maStale');s.view=0}
 if(s.visits.length===12&&s.firstDate===18)s.visits=[18,17,16,14,13,11,10,8,7,5,4,2];
 if(short)enter(1);
 if(key==='yesterday')s.old=[{date:17,type:1,state:'doing',value:'3/4'}];
 if(key==='draft'||key==='weakNet')s.drafts.home='为什么除以一个分数要乘它的倒数？';
 offlineNow=key==='weakNet';
 if(key==='askAgain'){
  s.active='chat0';s.view=1;
  s.chats.push({id:s.active,date:day,thread:[['我想了解分数除法。','想和我一起看看，为什么除以一个分数可以改成乘它的倒数吗？']],offer:true});
 }
 if(key==='notebookLong'||key==='notebookMore'){
  s.view=2;bookModel().failOnce=key==='notebookMore';
 }
 if(key==='homeLong'){
  for(const [topic,q,a] of [
    ['用图说明分数除法','一张纸的五分之四要平均分成三份。','可以先把每个五分之一再分成三份，试试重新涂色。'],
    ['判断商和被除数的大小','为什么除完反而变大？','想一想，2 里面有几个 1/2？'],
    ['比较两种解法','求整体能用方程吗？','可以。你打算用哪个字母表示整体？']
  ])s.chats.push({id:'chat'+s.chats.length,date:s.date,topic,teaching:true,thread:[[q,a]]});
  s.active=s.chats.at(-1).id;
 }
 if(key==='original'){s.view=2;s.original=true}
 if(key==='earned')s.ever=10;
 if(key!=='celebrate'&&Object.hasOwn(badgeScenes,key)){s.view=3;s.archive=3;s.awardError=key==='prizeError'}
 if(typeof masteryScenes!=='undefined'&&Object.hasOwn(masteryScenes,key)){s.view=3;masteryReset(key)}
 if(typeof recordScenes!=='undefined'&&Object.hasOwn(recordScenes,key))recordReset(key);
 $('scene').value=key;
 $('tips').textContent=presets[key][1]+'　仅供本地评审。切换场景或刷新会重置示例。';
 $('preview').href='?pure&scene='+key;
 $('day').hidden=false;
 paint(true);
 if(['ability','maBusy','maMiss'].includes(key))masteryDetail(4);
 fit();
}
// 从详情新开的讲解也属于普通教学。将其并入续学卡，不改变课程定义。
const initialGuidance=guidance;
guidance=()=>{
 const extra=s.chats.filter(c=>c.teaching&&!c.closed).reverse();
 if(!extra.length)return initialGuidance();
 const ids=extra.map((c,i)=>({id:roots.length+i,date:c.date,time:'14:40'}));
 const saved=s.lessons;
 roots.push(...extra.map(c=>[c.topic,'老师的讲解','14:40']));
 s.lessons=[...ids,...saved];
 try{
  const result=node(initialGuidance());
  ids.forEach((t,i)=>{
   const b=result.querySelector('[data-do="resume:'+t.id+'"]');
   if(b)b.dataset.do='resumeChat:'+extra[i].id;
  });
  return result.innerHTML;
 }finally{s.lessons=saved;roots.length-=extra.length}
};
const statBase=summaryCard;
summaryCard=()=>{
 if(!s.ma?.incomplete||!s.stale)return statBase();
 const wrap=node(statBase()),pending=wrap.querySelector('.waiting');
 if(pending)pending.innerHTML='本次评价未完成，当前显示上次结果。'+btn('ma:check','重新检查','link');
 return wrap.innerHTML;
};
const knownDate=earnedAt;
earnedAt=(i,k)=>{
 if(k>trophy()[i][1])return '';
 const award=s.awardDates??={};
 return award[i+'-'+k]??=knownDate(i,k);
};
checkIn=(date=s.date)=>{
 const n=s.visits.length;
 batchBase.checkIn(date);
 if(s.visits.length<=n||![1,5,10,30].includes(s.visits.length))return;
 const label='你已累计学习 '+s.visits.length+' 天，获得了学习足迹徽章！';
 notice(label);
 $('notice').innerHTML='<span class="arc-win">'+stamp('medal',40,42)+label+'</span>';
};
const readScroll=()=>$('app').querySelector('main')?.scrollTop||0;
function rememberReading(){
 if(!s||s.view!==1)return;
 const msg=$('app').querySelector('.messages'),page=$('app').querySelector('.paperbox');
 if(msg)(s.msgScroll??={})[s.active]=msg.scrollHeight-msg.clientHeight-msg.scrollTop<3?-1:msg.scrollTop;
 if(page)s.bookScroll=page.scrollTop;
}
move=(view,reset=false)=>{
 rememberReading();
 if(s.reading&&view!==3){
  s.reading=null;
  if(history.state?.reading)history.replaceState(null,'');
 }
 batchBase.move(view,reset);
};
paint=(...args)=>{
 batchBase.paint(...args);
 if(!s||!activeSpace())return;
 const main=$('app').querySelector('main');
 if(s.view===2&&s.bookList&&!s.exam)nbRestore();
 if(s.view===1&&!s.exam){
  const top=s.msgScroll?.[s.active],msg=main.querySelector('.messages'),page=main.querySelector('.paperbox');
  if(msg&&top>=0)msg.scrollTop=top;
  if(page&&s.bookScroll)page.scrollTop=s.bookScroll;
 }
};
function goArchive(tab,filter=0,specified=true){
 if(s.view===3)(s.tabScroll??={})[s.archive]=readScroll();
 s.archive=tab;s.reading=null;
 if(specified){
  s.filter=filter;
  if(tab<=1)masteryLanding(tab,filter);
  if(tab===2)recordLanding();
 }
 move(3,true);
 if(!specified)$('app').querySelector('main').scrollTop=s.tabScroll?.[tab]||0;
}
archiveAt=goArchive;
archiveView=()=>{
 if(s.reading)return recordReviewView();
 const nav=tabs.map((t,i)=>action('tab:'+i,t,'archive-tab',s.archive===i)).join('');
 const content=s.archive<=1?masteryView():s.archive===2?recordView():wallView();
 return `<div class="destination shelf"><div class="archive-top"><h2>学习档案</h2><div class="arc-tabs" role="group" aria-label="学习档案内容">${nav}</div>${btn('nav:0','返回首页 '+right,'link far')}</div>${content}</div>`;
};
trophy=()=>{
 const tr=batchBase.trophy();
 s.ever=Math.max(s.ever||0,tr[2][1]);tr[2][1]=s.ever;
 return tr;
};
function wallView(){
 if(s.awardError||s.noDays)return `<section class="surface panel award-error">${stamp('story',98,74)}<h3>暂时没能读到成就</h3><p>以前获得的徽章还在，稍后可以再试。</p>${primary('tryBadges','重新加载')}</section>`;
 return `<section class="surface panel awards">${medals()}</section>`;
}
showReward=(i,k)=>{
 const [name,n,unit,steps]=trophy()[i],earned=n>=k;
 const condition=['在这里累计学习 '+k+' 天，不需要连续打卡。','重新做对 '+k+' 道不同的错题。重复做对同一道只算一次。','这里曾有 '+k+' 项不同的能力达标。以后需要再练，徽章也会保留。'][i];
 openDialog('prize',name+' · '+k+' '+unit,`<div class="award-info ${earned?'':'muted'}"><span class="badge-img">${stamp('medal',92,94)}${icon(['footprints','check-check','sprout'][i],24)}</span><b>${earned?'已获得 · '+earnedAt(i,k):'未获得'}</b><p>${condition}</p>${!earned&&steps.find(x=>x>n)===k?'<div class="quiet">已有 '+n+' '+unit+'，还差 '+(k-n)+' '+unit+'</div>':''}</div>`);
};
function studyMath(line){
 return esc(line).replace(/(\d+)\/(\d+)/g,(_,a,b)=>f(+a,+b));
}
function studySource(){
 const p=s.sourcePage??2;
 return window.photos?.[p]||`../../../../../../.tmp/bnu-books-nov27/6a/${String(p+3).padStart(3,'0')}.jpg`;
}
textbook=()=>`<section class="panel material"><div class="line"><h3>教材</h3><span class="quiet">第 ${s.sourcePage||2} 页</span>${btn('noBook','收起教材','link far')}</div><div class="paperbox">${btn('zoom',`<img src="${studySource()}" alt="放大教材第 ${s.sourcePage||2} 页">`,'bookimage')}</div></section>`;
function fromDetail(){
 return btn('backDetail',icon('chevron-left',17)+'返回能力详情','link');
}
function maDepart(kind,id,k=-1){
 if(offlineNow&&['test','teach'].includes(kind))return notice('请先重新连接。');
 const name=examples[id].title;
 const aspect=k<0?'':' · '+['独立','理解','迁移'][k];
 if(kind==='proof')return recordOpen('evidence',id,k);
 if(kind==='test'){
  if(s.latest?.review)return notice('复测已提交，请先查看更新。');
  if(s.plan){s.deferredTest={id,k};return requestTest(id)}
  s.plan={id,k,scope:name+aspect,fromDetail:true,review:!!dueAspect(id,k)};confirmPlan();return;
 }
 s.originAbility=id;
 if(kind==='book'){
  s.book=true;s.sourcePage=[2,4,7,9][k]||2;move(1,true);return;
 }
 const lesson=aspectExamples[id+':'+k]||examples[id];
 const thread={id:'chat'+s.chats.length,date:s.date,teaching:true,topic:name+aspect,thread:[['请讲一讲「'+name+aspect+'」。',lesson.teach]]};
 s.chats.push(thread);checkIn();roomAt(thread.id);s.originAbility=id;paint();
}
function recordReturn(kind,id,k){
 if(kind==='evidence')masteryDetail(id);
 if(kind==='mistake'){s.original=true;paint()}
}
mistakesView=()=>{
 if(s.bookList)return longNotebook();
 const has=trophy()[1][1];
 return `<div class="destination"><div class="line"><h2>错题本</h2>${btn('nav:1','返回学习室 '+right,'link far')}</div>
 <section class="surface panel">${!has?'<p>这里还没有错题。</p>':s.original?`<div class="line">${btn('backList',icon('chevron-left')+'错题列表','link')}<span class="far color0">已重做</span></div><h3>把彩带平均分成 3 段</h3><p>一条 ${f(4,5)} 米长的彩带，平均分成 3 段，每段长多少米？</p>${feedback('重做正确，每段长 4/15 米。')}${btn('originalReview','查看当时的检测 '+right,'link')}`:btn('ribbon','把彩带平均分成 3 段 <span class="far color0">已重做</span>'+right,'entry')}</section></div>`;
};

// 只演示本批从档案进出的学习片段。入口与返回依赖当前空间，题卡和提问分开保存。
const activeThread=()=>s.chats.find(t=>t.id===s.active);
roomAt=id=>{
 s.originAbility=null;
 if(s.msgScroll)delete s.msgScroll[id];
 batchBase.roomAt(id);
};
roomView=()=>{
 const x=node(batchBase.roomView()),chat=activeThread();
 const heading=x.querySelector('.conversation>.line'),messages=x.querySelector('.messages');
 if(chat?.topic)heading.querySelector('h3').textContent=chat.topic;
 if(s.originAbility!=null)heading.insertAdjacentHTML('afterbegin',fromDetail());
 if(chat){
  const lines=messages.querySelectorAll('.speech .prose');
  chat.thread.forEach((t,i)=>{if(lines[i])lines[i].innerHTML=studyMath(t[1])});
  if(chat.offer)messages.insertAdjacentHTML('beforeend',`<div class="lesson-choice">${btn('acceptIdea','讲一讲','action primary')}${btn('declineIdea','先不用')}</div>`);
 }
 if(s.active===1){
  const work=messages.querySelector('.question');
  if(work){
   const note=messages.querySelector('.speech');
   if(note)note.appendChild(work);
  }
 }
 return x.innerHTML;
};
answerFor=(q,id)=>{
 if(/进度|学到哪|哪一步/.test(q)){
  if(typeof id==='number')return '我们正在学「'+headingFor(id)+'」，刚到「'+roots[id][1]+'」。你还有什么疑问吗？';
  return activeThread()?.teaching?'我们正在学「'+activeThread().topic+'」，刚刚看过一个例子。想再看一遍，还是自己试一试？':'我们还没有定下新的学习安排。你想从哪里开始？';
 }
 if(id===1){checkIn();return '妈妈的身高是爸爸身高的九分之八。我们知道妈妈身高是 160 厘米，想一想，怎样求出爸爸的身高？'}
 return batchBase.answerFor(q,id);
};
function talk(code){
 const raw=code.slice(6),q=s.drafts['msg'+raw]?.trim();
 if(!q||offlineGuard())return;
 const thread=activeThread();
 if(thread?.offer&&/^(先不用|不用了?|不需要|暂时不用)[。！!]*$/.test(q)){s.drafts['msg'+raw]='';return extraAnswer(false)}
 if(thread?.offer&&/^(讲一讲|好|可以|好的)[。！!]*$/.test(q)){s.drafts['msg'+raw]='';return extraAnswer(true)}
 if(thread)thread.offer=false;
 if((typeof s.active==='number'||thread?.teaching)&&/^(结束(本次)?(学习|教学)|今天先到这[里吧]*|不学了)[。！!]*$/.test(q)){
  if(thread){thread.closed=true;thread.thread.push([q,'好，今天先学到这里。']);s.active=null}
  else recordFinish(s.active);
  delete s.drafts['msg'+raw];s.originAbility=null;
  move(3);notice('这次学习已结束，可以在学习记录里回顾。');return;
 }
 if(s.msgScroll)delete s.msgScroll[s.active];
 batchBase.respond(code);
}
function saveOffer(){
 const t=activeThread();
 if(t&&/讲|学|方法/.test(t.thread[0][0])){t.offer=true;paint()}
}
function extraAnswer(yes){
 const t=activeThread();
 if(!t?.offer)return;
 t.offer=false;
 if(yes){
  t.teaching=true;t.topic='乘倒数法的道理';
  t.thread.push(['讲一讲',aspectExamples['4:1'].teach]);checkIn();
 }else t.thread.push(['先不用','好，有问题随时问我。']);
 paint();
}
function testExample(plan){
 if(!plan?.fromDetail&&!plan?.review)return null;
 if(plan.review&&plan.id===4&&plan.k===0)return {question:'2/5 ÷ 3/4 等于多少？',answer:'8/15'};
 return aspectExamples[plan.id+':'+plan.k]||examples[plan.id];
}
paperView=()=>{
 const q=testExample(s.exam);
 if(!q)return batchBase.paperView();
 return `<div class="destination"><section class="panel surface"><div class="line"><h2>正式检测</h2><span>1 / 1</span>${btn('stop','结束检测','link far')}</div>
 <h3>${esc(s.exam.scope)}</h3><div class="prose">${studyMath(q.question)}</div>${answerInput('exam','写下你的答案或思路','submitTest')}</section></div>`;
};
finishTest=(stopped,skipped=false)=>{
 const a=s.exam,q=testExample(a);
 if(q)Object.assign(a,{question:q.question,expected:q.answer});
 batchBase.finishTest(stopped,skipped);
};
function visitPage(n){
 if(n===3&&s.reading&&s.view!==3)s.reading=null;
 if(s.view===3&&s.archive===2&&!s.reading)s.tabScroll={...s.tabScroll,2:readScroll()};
 move(n);
}
respond=code=>{
 const [cmd,arg]=code.split(':');
 if(ui.wait)return;
 if(!activeSpace())return batchBase.respond(code);
 if(cmd==='nb')return nbAction(code);
 if(cmd==='allLessons'){
  recordLanding();recordState().type='教学';goArchive(2,0,false);
  $('app').querySelector('main').scrollTop=0;return;
 }
 if(cmd==='ma')return handleMastery(code);
 if(cmd==='rec')return handleRecord(code);
 if(cmd==='nav')return visitPage(+arg);
 if(cmd==='update'&&s.latest?.review)return updateRetest();
 if(cmd==='update'&&s.latest?.fromDetail){
  if(offlineGuard())return;
  s.stale=false;s.latest=null;paint();notice('已核对，本次样例沿用上次评价。');return;
 }
 if(cmd==='resumeChat'){s.unfold=false;roomAt(arg);return}
 if(cmd==='tab')return goArchive(+arg,0,false);
 if(cmd==='tryBadges'){
  if(offlineGuard())return;
  s.noDays=s.awardError=false;paint();return;
 }
 if(['discard','retrieve','abandon'].includes(cmd)&&s.deferredTest){
  const req=s.deferredTest;s.deferredTest=null;
  if(cmd==='discard'){s.plan=null;return maDepart('test',req.id,req.k)}
 }
 if(cmd==='ribbon'||cmd==='backList'){s.original=cmd==='ribbon';paint();return}
 if(cmd==='originalReview')return recordOpen('mistake',0);
 if(cmd==='book'){s.sourcePage=2;s.bookScroll=0}
 if(cmd==='zoom')return show('教材 · 第 '+(s.sourcePage||2)+' 页',`<img src="${studySource()}" alt="教材原页">`,'bookzoom');
 if(cmd==='backDetail'){
  const id=s.originAbility;s.originAbility=null;
  move(3);masteryDetail(id);return;
 }
 if(cmd==='acceptIdea'||cmd==='declineIdea'){if(!offlineGuard())extraAnswer(cmd==='acceptIdea');return}
 if(cmd==='speak')return talk(code);
 if(cmd==='test'||cmd==='retest')s.deferredTest=null;
 if(cmd==='ask'||cmd==='retry'){
  if(offlineGuard()||cmd==='ask'&&s.error==='unknown')return;
  const prev=s.chats.length;
  batchBase.respond(code);
  if(s.chats.length>prev)saveOffer();return;
 }
 if(cmd==='reward')return showReward(+arg,Number(code.split(':')[2]));
 batchBase.respond(code);
};
window.addEventListener('popstate',()=>{
 if(s?.reading&&!ui.modal&&!dialog&&!history.state?.reading)handleRecord('rec:back',true);
});
board.addEventListener('click',e=>{
 const b=e.target.closest('[data-do]');
 if(b&&!b.disabled&&b.closest('#app'))b.focus({preventScroll:true});
},true);
$('scene').innerHTML=Object.entries(batchGroups).map(([name,items])=>`<optgroup label="${name}">${Object.entries(items).map(([id,entry])=>`<option value="${id}">${entry[0]}</option>`).join('')}</optgroup>`).join('');
$('scene').onchange=()=>loadBatch($('scene').value);
$('reset').onclick=()=>loadBatch(batchKey);
$('day').onclick=()=>{
 if(!activeSpace())return;
 s.reading=null;
 // 稀疏的合成空间列表只推进已经存在的空间。
 const prior=storeys;
 storeys=storeys.filter(Boolean);
 try{nextDay()}finally{storeys=prior}
};
loadBatch(params.get('scene')||'all');
if(params.has('signedOut'))signOff();
