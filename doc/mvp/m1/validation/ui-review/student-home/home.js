const $=id=>document.getElementById(id);
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const params=new URLSearchParams(location.search);
const scenes={
 all:['日常学习 · 三项引导','点学习室回到身高题第 2 问。再回首页，点继续学习进入第 2 次补讲。试试「还有 2 个」和四组统计。'],
 fresh:['首次进入 · 新空间','从学习目标查看能学什么，或直接提问。只读教材不点亮学习日。'],
 lesson:['已听讲 · 尚未评价','本空间有学习足迹，尚无有效评价。试试学习日历和唯一的续学入口。'],
 sparse:['仅评 2 项 · 不足 7 天','比较 2 项已评价与 28 项未评价的分量。零值状态可进空筛选。'],
 full:['全部已评 · 无引导','目标中的能力都有了评价。查看无待办事项时的自主学习入口。'],
 done:['仅今日挑战 · 已完成','答错也算完成，且不更新能力。进入学习记录看原题。'],
 pending:['挑战已交 · 等待回执','先回挑战查看提交状态，或先切次日，再从学习记录核对昨日的回执和打卡。'],
 support:['遇到困难 · 暂无挑战','两次尝试仍有困惑，小鹿老师温和回应。今天没有合适的挑战，其余两项引导独立保留。'],
 past:['久别回来 · 问候','不催补、不推断退步。点击学习天数，看没有点亮但有闲聊记录的一天。'],
 long:['长名称 · 同主题复测','三项引导共存。切换平板竖屏，查看长标题、同一主题的续学与复测。'],
 plan:['已有待确认的题单','从复测或测一测进入，找回原题单或放弃，只有点开始检测才开测。'],
 stale:['评价更新中 · 保留旧值','旧结果继续可查。查看更新后再对照明细。'],
 failed:['概况加载失败','可继续学习或提问。重试仅刷新概况，不把失败写成未评价。'],
 growth:['成长数据暂缺','寄语和学习入口仍可用，累计天数和成就不能当成零。'],
 sendfail:['提问发送失败','输入问题发送，检查草稿保留和原位重试。'],
 unknown:['提问结果未知','发送后只能确认状态，查到已送达的消息只出现一次。']
};
const spaces=['第一单元 · 分数除法','基础练习 · 分数除以整数','拓展练习 · 分数除法'];
const roots=[
 ['分数除法的意义','求 4 的倒数','10:20'],
 ['根据身高求整体','第 2 问 · 爸爸的身高','09:45'],
 ['用乘倒数法计算分数除法','把除法改写成乘法','16:30']
];
const btn=(id,s,cls='action')=>action(id,s,cls);
const next=icon('arrow-right',17),right=icon('chevron-right',17);
const labels=['已评价','已达标','待加强','暂无法判断','未评价'];
const tabs=['掌握情况','学习目标','学习记录','我的成就'];
const titleOf=i=>goalRows[i][0];
const clockLabel=d=>d===s.date?'今天':d===s.date-1?'昨天':`12 月 ${d} 日`;
let s,storeys,spaceId=0,offlineNow=false,day=18,scene,dialog='',opener,toastTimer;
function example(key,short=false){
 const empty=key==='fresh',little=key==='sparse',heard=key==='lesson',done=key==='done',long=key==='long',late=key==='pending';
 const dated=key==='past'?6:late?day-1:day;
 const ids=goalRows.map((_,i)=>i).filter(i=>short===2?i<12:!short||[0,1,2,3,12,13,14,15,16].includes(i));
 const abilities=ids.map(i=>({i,name:titleOf(i),status:empty||heard||short===2&&i>=9?3:little?(i<2?i:3):i<12?skills[i][2]:key==='full'?i%3:3}));
 const visits=empty?[]:heard?[day]:little?[day-1,day]:Array.from({length:12},(_,i)=>dated-Math.floor(i*1.38)).filter(n=>n>0);
 if(visits.length>4)visits[3]=dated-3;
 const lessons=(empty||done||key==='full'?[]:heard?[0]:little?[1]:long?[2,0,1]:[0,1,2])
  .map((id,index)=>({id,date:dated-(index===2?1:0),time:roots[index][2]}));
 const challenge=empty||heard||little||['full','past','support'].includes(key)?null:
   {date:day,state:done?'done':late?'pending':'new',value:done?'3/5':late?'3/7':'',type:0};
 return {key,date:day,firstDate:dated,abilities,visits,lessons,challenge,old:[],view:0,archive:0,filter:0,selected:0,
   previous:short||empty||heard||little||key==='full'?null:[10,5,4,1],unfold:false,active:done||late?'daily':lessons.find(x=>x.id===1)?1:lessons[0]?.id??null,
   due:!empty&&!heard&&!little&&!done&&key!=='full'?[{id:4,k:0,last:dated-10},{id:8,k:2,last:dated-7}].filter(d=>ids.includes(d.id)):[],
   drafts:{home:'',lesson1:empty?'':'160 ÷ 8/9'},chats:[],exercise:{},assessments:[],book:false,
   plan:key==='plan'?{id:0,scope:titleOf(0)}:null,exam:null,error:'',stale:key==='stale',failed:key==='failed',
   noDays:key==='growth',greeting:key,asked:false,completed:false,showDay:0,positions:{}};
}
function counts(){
 const a=s.abilities.filter(x=>x.status!==3);
 return [a.length,...[0,1,2].map(k=>a.filter(x=>x.status===k).length)];
}
function checkIn(date=s.date){
 if(!s.visits.includes(date))s.visits.unshift(date);
}
function greeting(){
 const copy={support:'这一步有点绕，我们慢慢拆开看。',firstDay:'你留下了第一天的学习足迹！',fresh:'你好，我是小鹿老师！',lesson:'今天，我们一起学了平均分。',sparse:'你试着用画图来分一分了。',past:'好久不见！我们慢慢来。',long:'你把除法改写成乘法，还找到了算错的那一步！',done:'今天的挑战完成啦！',full:'你把这道错题重新做对了！',pending:'你好，今天想学点什么？',back:'欢迎回来，今天也一起学吧！',later:'早上好，今天想学什么？',growth:'你好，今天想从哪里开始？'};
 return copy[s.greeting]||'那道分彩带的题，这次你做对了！';
}
function trophy(){
 const n=counts()[1],days=s.visits.length;
 const earned=s.key==='fresh'||s.key==='lesson'||!n||s.key==='sparse'?0:1;
 return [['学习足迹',days,'天',[1,5,10,30]],['错题攻克',earned,'道',[1,3,5,10]],['本领达标',n,'项',[1,3,5,10].filter(v=>v<=s.abilities.length)]];
}
function hero(){
 const welcome=s.greeting==='fresh',none=!s.visits.length;
 const awardsNow=trophy();
 const recent=awardsNow[awardsNow[1][1]?1:0];
 const warm=['support','past','pending','back','growth','later'].includes(s.greeting);
 return `<section class="growth ${welcome?'fresh':''}" aria-label="成长感知">${garden}
 <div class="teacher">${teacher(welcome,!welcome&&!warm)}</div>
 <div class="hello"><h2>${greeting()}</h2>${welcome?'<div>哪里不明白，随时都可以问我。</div>':''}
 ${s.noDays?btn('daysRetry','学习足迹暂时没连上，重新查看 '+icon('rotate-ccw'),'link'):
 `<div class="dayline">${btn('calendar',`${icon('footprints',21)}累计学习 <b>${s.visits.length}</b> 天 ${right}`,'days')}
 ${s.visits.includes(s.date)?`<span class="lit">${icon('circle-check-big',18)}今日已打卡</span>`:none?'':`<span class="quiet">${icon('circle-dashed')}今日未打卡</span>`}</div>`}</div>
 ${none||s.noDays?'':btn('trophy',`${stamp('medal',76,80)}<span><b>${recent[0]} · ${recent[3].filter(x=>x<=recent[1]).at(-1)} ${recent[2]}</b><span class="link">全部成就 ${right}</span></span>`,'achievement')}
 </section>`;
}
function summaryCard(){
 const nums=counts(),unknown=s.abilities.length-nums[0];
 const heading=`<div class="line"><h3>学习概况</h3><span class="summary">${spaces[spaceId].split(' · ')[1]} · 共 ${s.abilities.length} 项能力</span>${s.previous&&!s.failed?'<small class="far">与 7 天前相比</small>':''}</div>`;
 if(s.failed)return `<section class="overview panel">${heading}<div class="empty">${stamp('story',80,66)}<div>暂时没能加载能力状态，其他内容可以照常用。${btn('retryStats',icon('rotate-ccw')+'重新加载','link')}</div></div></section>`;
 const cols=nums.map((n,i)=>{
   const gap=n-s.previous?.[i];
   const trend=s.previous?`<small>${!gap?'持平':(gap>0?'+':'−')+Math.abs(gap)}</small>`:'';
   return btn('stat:'+i,`<span class="label">${icon(['chart-no-axes-column','circle-check-big','sprout','circle-dashed'][i],20)}${labels[i]}</span>
      <span class="count"><b>${n}</b> 项 ${trend}</span>`,'column s'+i);
 }).join('');
 return `<section class="overview panel">${heading}${s.stale?`<div class="line waiting">评价还在更新，先看上次的结果。${btn('update','查看更新','link')}</div>`:''}
 ${!nums[0]?`<div class="empty">${stamp('story',88,76)}<div><h3>这里还没有评价记录</h3>${btn('goal','看看能学什么 '+next,'link')}</div></div>`:
 `<div class="stats">${cols}</div>${unknown?`<div class="more">另有 ${unknown} 项还没在这里评过 ${btn('stat:4','看看有哪些 '+right,'link')}</div>`:''}`}</section>`;
}
function headingFor(id){
 return s.key==='long'&&id===2?'用乘倒数法计算分数除法，找出转化时容易出错的地方':roots[id][0];
}
function lessonTime(t){return clockLabel(t.date)+' '+t.time}
function dueAspect(id,k){
 return s.due.filter(t=>(id===undefined||t.id===id)&&(k===undefined||t.k===k)&&
  [0,1,2].includes(t.k)&&s.abilities.some(a=>a.i===t.id&&a.status<2)).sort((a,b)=>a.last-b.last)[0];
}
function dueNow(){return s.deferred===s.date?null:dueAspect()}
function guidance(){
 const items=[],first=s.lessons[0],c=s.challenge,retest=s.latest?.review?dueAspect(s.latest.id,s.latest.k):dueNow();
 if(first)items.push([0,'接着学','story',headingFor(first.id),`上次学到「${roots[first.id][1]}」`,lessonTime(first),
  btn('resume:'+first.id,'继续学习 '+next,'action primary')+(s.lessons.length>1?`<button class="link" data-do="expand" aria-expanded="${s.unfold}">${s.unfold?'收起':'还有 '+(s.lessons.length-1)+' 个'}${icon(s.unfold?'chevron-up':'chevron-down',17)}</button>`:'')]);
 if(c)items.push([1,'每日挑战','flag-art',c.type?'分数的倒数':'分数除以整数',c.state==='done'?'今天这一题，你已经试过啦。':c.state==='pending'?'已交出，正在确认是否收到。':'还记得怎么算吗？',
  '1 道题 · 只练习，不计入能力评价',c.state==='done'?`<b class="finished">今日挑战已完成 ${icon('check',20)}</b>`:btn('daily',({new:'开始挑战',doing:'继续挑战',pending:'查看进度'})[c.state]+' '+next)]);
 if(retest){
  const reasons=['上次你能独立算出来，隔了几天，再试一道吗？','上次你讲清了道理，还记得为什么吗？','上次的迁移题你做对了，再换个场景试试？'];
  const pending=s.latest?.review;
  items.push([2,'复测提醒','date-art',titleOf(retest.id),pending?'刚才的复测已提交，正在更新评价。':reasons[retest.k],'1 道题 · 结果计入能力评价',
   pending?'<span>请在学习概况中查看更新。</span>':btn('retest','去复测 '+next)+btn('defer','明天再说','later')]);
 }
 if(!items.length)return '';
 const panel=items.map(([i,type,ill,name,line,note,controls])=>`<section class="panel guide g${i}"><div class="ill">${stamp(ill,78,62)}</div>
 <div class="kind">${type}</div><h3>${name}</h3><div class="inv">${line}</div><small>${note}</small><div class="actions">${controls}</div></section>`).join('');
 const more=s.unfold&&first?s.lessons.slice(1,3).map(t=>`<div><b>${headingFor(t.id)}</b>${btn('resume:'+t.id,'继续学习 '+right,'link')}<span>${roots[t.id][1]} · ${lessonTime(t)}</span></div>`).join(''):'';
 return `<div class="guides ${['','solo','partial','trio'][items.length]}">${panel}</div>${more?`<section class="also panel" aria-label="其他可继续的学习">${more}${s.lessons.length>3?btn('allLessons','查看全部教学记录 '+right,'link'):''}</section>`:''}`;
}
function compose(key,hint,submit){
 const locked=key==='home'&&s.error==='unknown';
 return `<section class="ask panel"><div class="line"><textarea rows="1" aria-label="${hint}" placeholder="${hint}" data-key="${key}" ${locked?'readonly':''}>${esc(s.drafts[key]||'')}</textarea>
 <button type="button" aria-label="发送问题" data-do="${submit}" class="send" ${locked||!s.drafts[key]?.trim()?'disabled':''}>${icon('arrow-up',22)}</button></div>
 ${key==='home'?`<div class="tools">${btn('book',icon('book-open')+'看教材')}${btn('test',icon('clipboard-check')+'测一测')}</div>
 ${s.error?`<div class="line waiting" role="status">${locked?'还不确定是否送达，先查一下。':'没能发出去，问题还在。'}${btn('retry',locked?'查看发送状态':'重新发送','link')}</div>`:''}`:''}</section>`;
}
function homeView(){
 return `<div class="home-body">${hero()}${summaryCard()}${guidance()}${compose('home','今天想学什么？或者有什么问题想问小鹿老师？','ask')}</div>`;
}

function filters(){
 const goal=s.archive===1;
 const list=s.abilities.filter(x=>goal?s.filter!==4||x.status===3:s.filter===0?x.status!==3:x.status===s.filter-1);
 const limit=s.homeLimit||20;
 const footer=listFooter({shown:Math.min(limit,list.length),total:list.length,unit:'项',more:'showNext',top:'showStart'});
 const chips=(goal?[0,4]:[0,1,2,3]).map(i=>action('filter:'+i,goal&&!i?'全部能力':labels[i],'chip',s.filter===i)).join('');
 return `<div class="line filters">${chips}<span class="far">共 ${list.length} 项</span></div>
 <div class="entries">${list.slice(0,limit).map(a=>btn('ability:'+a.i,`<span>${a.name}</span><b class="far color${a.status}">${statusText[a.status]}</b>${right}`,'entry')).join('')||'<div class="empty">这里暂时没有符合条件的能力。</div>'}</div>${footer}`;
}
function earnedAt(i,k){
 const [,n]=trophy()[i];
 if(k>n)return '';
 const dates=s.visits.slice().sort((a,b)=>a-b);
 const dayIndex=i===0?k-1:i===1?dates.indexOf(s.firstDate):Math.min(k-1,dates.length-1);
 return `12 月 ${dates[dayIndex]} 日`;
}
function medals(){
 return `<div class="reward-grid">${trophy().map(([name,n,unit,steps],i)=>{
 const nextStep=steps.find(k=>k>n);
 return `<section><h3>${name}</h3>${steps.map(k=>{
 const unlocked=n>=k;
 return btn(`reward:${i}:${k}`,`<span class="badge-img">${stamp('medal',62,64)}${icon(['footprints','check-check','sprout'][i],20)}</span>
 <b>${k} ${unit}</b><small>${unlocked?'已获得 · '+earnedAt(i,k):'未获得 · 累计 '+k+' '+unit}</small>
 ${k===nextStep?`<small>已有 ${n} ${unit}，还差 ${k-n} ${unit}</small>`:''}`,'prize'+(unlocked?'':' muted'));
 }).join('')}</section>`}).join('')}</div>`;
}
function diary(){
 const log=[];
 const add=(date,label,id,desc)=>log.push({date,label,id,desc});
 for(const c of [s.challenge,...s.old].filter(Boolean)){
   if(c.state!=='new')add(c.date,'每日挑战 · '+(c.type?'分数的倒数':'分数除以整数'),'record:'+c.date,c.state==='pending'?'确认提交状态':c.state==='done'?'已完成':c.date===s.date?'继续挑战':'只读');
 }
 s.chats.forEach((a,i)=>add(a.date,a.thread[0][0],'chat:'+i,'自由交谈'));
 s.assessments.forEach((a,i)=>add(a.date,a.scope,'report:'+i,a.stopped?'已中断':'已完成'));
 for(const t of s.lessons)add(t.date,headingFor(t.id),'resume:'+t.id,roots[t.id][1]);
 if(s.lessons.length>1){
   add(s.firstDate-2,headingFor(0),'resume:0',roots[0][1]);
   add(s.firstDate-4,'和小鹿老师打招呼','hello','自由交谈');
 }
 for(const d of s.visits)if(!log.some(x=>x.date===d&&x.id!=='hello'))add(d,'把分数平均分给几个人','read:'+d,'已结束');
 const unique=new Set();
 const items=log.sort((a,b)=>b.date-a.date).filter(t=>{
   if((s.showDay&&s.showDay!==t.date)||unique.has(t.id))return false;
   unique.add(t.id);return true;
 });
 return `<div class="ledger"><section><h3>12 月 · 累计学习 ${s.visits.length} 天</h3>
 <div class="month">${Array.from('一二三四五六日',w=>`<small>${w}</small>`).join('')}<span></span>
 ${Array.from({length:31},(_,i)=>{
   const d=i+1,active=s.visits.includes(d);
   return d>s.date?`<span class="quiet">${d}</span>`:action('on:'+d,`${d}<span class="sr">${active?'已打卡':'未打卡'}</span>`,'mark'+(active?' marked':''),s.showDay===d);
 }).join('')}</div><small>绿色圆点表示当天已打卡，其他日期也可以查看。</small></section>
 <section><div class="line"><h3>${s.showDay?`12 月 ${s.showDay} 日`:'全部记录'}</h3>${s.showDay?btn('on:0','清除日期','link far'):''}</div>
 ${items.map(t=>btn(t.id,`<span>${esc(t.label)}<small>${clockLabel(t.date)} · ${t.desc}</small></span>${right}`,'entry')).join('')||'<p>这里还没有学习记录。</p>'}</section></div>`;
}
function archiveView(){
 const nav=tabs.map((t,i)=>action('tab:'+i,t,'chip',s.archive===i)).join('');
 return `<div class="destination"><div class="line"><h2>学习档案</h2>${btn('nav:0','返回首页 '+right,'link far')}</div>
 <div class="panel surface"><div class="tabline">${nav}</div>
 ${s.archive<=1?filters():s.archive===2?diary():medals()}</div></div>`;
}
function answerInput(key,label,send){
 const test=key==='exam';
 return `<div class="answerbox"><input type="text" data-key="${key}" autocomplete="off" placeholder="${label}" aria-label="${label}" value="${esc(s.drafts[key]||'')}"><button class="action primary" data-do="${send}" ${s.drafts[key]?.trim()?'':'disabled'}>${test?'提交并结束':'提交作答'}</button></div>
 ${test?'<div class="line">'+btn('examHelp','我有疑问','link')+btn('skip','跳过本题','action far')+'</div>':''}`;
}
function feedback(msg){return `<p class="answer-feedback" role="status">${msg}</p>`}
function askDeer(text){
 return `<div class="speech"><div class="line">${stamp('deer',46,36)}<b>小鹿老师</b></div><div class="prose">${text}</div></div>`;
}
function challengeView(c){
 const expected=c.type?'4/3':'3/7';
 const answered=c.state==='done';
 const help=c.type?'分子和分母交换位置，就得到它的倒数。':'把 6 个七分之一平均分成 2 份，每份有 3 个七分之一。';
 return `<div class="question"><b>每日挑战 · 只练习，不计入能力评价</b>
 <div class="prose">${c.type?`写出 ${f(3,4)} 的倒数。`:`把一张纸的 ${f(6,7)} 平均分成 2 份，每份占整张纸的几分之几？`}</div>
 ${c.state==='doing'&&c.date===s.date?answerInput('daily','用 a/b 的形式写分数','submitDaily'):
 `<p>${answered?'你的回答':'保留的作答'}　${esc(c.value||'未作答')}</p>
 ${c.state==='pending'?`<div class="waiting">还在确认是否收到作答。${btn('receipt:'+c.date,'查看提交状态','link')}</div>`:
 answered?feedback(`挑战已完成 ✓　${c.value.replace(/\s/g,'')===expected?'算对了！':'一起看看。'}${help} 答案是 ${expected}。`):'<p>这是之前的挑战，可以回看。</p>'}`}</div>`;
}
function textbook(){
 return `<section class="panel material"><div class="line"><h3>教材</h3><span class="quiet">分数除法（一） · 第 2 页</span>${btn('noBook','收起教材','link far')}</div>
 <div class="paperbox">${btn('zoom',`<img src="${window.photos?.book||'../../../../../../output/playwright/m1-student-foundations/005.jpg'}" alt="放大阅读分数除法第一节原页">`,'bookimage')}</div></section>`;
}
function roomView(){
 const id=s.active;
 let heading='学习室',body='',key='room';
 if(id==='daily'&&s.challenge){
   heading='每日挑战';body=challengeView(s.challenge);
 }else if(typeof id==='number'){
   heading=headingFor(id);
   const q=[
     [`求 4 的倒数`,`两个数相乘等于 1，它们就互为倒数。想一想，4 乘几等于 1？`,'1/4','4 乘四分之一等于 1。'],
     ['第 2 问 · 爸爸的身高',`聪聪的身高是 150 厘米，是妈妈身高的 ${f(15,16)}。妈妈的身高是爸爸身高的 ${f(8,9)}。<p>第 1 问　妈妈身高 160 厘米，算对了。</p>第 2 问　爸爸的身高是多少厘米？`,'180','160 ÷ 8/9 = 180（厘米）。'],
     ['把除法改写成乘法',`试着算一算，${f(2,5)} ÷ ${f(3,4)} 的结果是多少？`,'8/15','把除法改成乘 4/3，结果是 8/15。']
   ][id];
   key='lesson'+id;
   body=askDeer(id===0?'刚才我们看了分数的倒数，接着看整数。':'我们从上次学到的地方继续。')+
   `<div class="question"><b>${q[0]}</b><div class="prose">${q[1]}</div>${s.exercise[id]?feedback(`你的回答　${esc(s.drafts[key])}。${q[3]}`):answerInput(key,id===1?'填入身高（厘米）':'用 a/b 的形式写分数','answer')}</div>`;
 }else if(typeof id==='string'&&id.startsWith('chat')){
   key=id;heading='和小鹿老师聊一聊';
 }else body=askDeer('你好！今天有什么想问的？');
 const thread=s.chats.find(t=>t.id===key)?.thread||s[key+'Thread']||[];
 body+=thread.map(([q,a])=>`<div class="mine">${esc(q)}</div>${askDeer(a)}`).join('');
 return `<div class="room${s.book?' with-book':''}">${s.book?textbook():''}<section class="panel conversation">
 <div class="line"><h3>${heading}</h3>${!s.book?btn('book',icon('book-open')+'看教材','link far'):''}</div>
 <div class="messages">${body}</div>${id!=='daily'?compose('msg'+key,'有什么想问的？','speak:'+key):btn('nav:0','返回首页','link')}</section></div>`;
}
function mistakesView(){
 return `<div class="destination"><div class="line"><h2>错题本</h2>${btn('nav:1','返回学习室 '+right,'link far')}</div><div class="surface panel">${trophy()[1][1]?`<h3>分数除法（一）</h3>${btn('ribbon','把彩带平均分成 3 段 <span class="far color0">已重做</span>'+right,'entry')}`:'这里还没有错题。'}</div></div>`;
}
function paperView(){
 const a=s.exam,problem=a.id===4?`${f(2,5)} ÷ ${f(3,4)} ＝ ?`:
 a.id===8?`一段绳子的 ${f(3,5)} 长 12 米，这段绳子长多少米？`:
 `把一张纸的 ${f(4,5)} 平均分给 2 人，每人分得整张纸的几分之几？`;
 return `<div class="destination"><section class="panel surface"><div class="line"><h2>正式检测</h2><span>1 / 1</span>${btn('stop','结束检测','link far')}</div>
 <h3>${esc(a.scope)}</h3><div class="prose">${problem}</div>${answerInput('exam',a.id===8?'填入长度（米）':'用 a/b 的形式写分数','submitTest')}</section></div>`;
}
