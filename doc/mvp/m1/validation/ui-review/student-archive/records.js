// 本地学习档案。记录按实际参与日期查找，日历足迹沿用首页的打卡日期。
const recordScenes={
 recordLong:['学习记录 · 分批浏览','首批 20 条。搜索「课堂回顾」查找全部结果，选择 12 月 2 日找回末批教学。'],
 storyLong:['回顾 · 向上看更早消息','共 46 条消息，先显示最近 20 条。第一次加载失败后再试，注意原来阅读的消息是否还在原处。'],
 records:['学习记录','选 14 日和 16 日查同一条身高题，15 日仅有自由交谈。搜索「身高」并继续，输入「结束本次教学」后回顾。'],
 recordEmpty:['暂无学习记录','新空间没有足迹或记录。回到首页提问后再查看。'],
 recordError:['记录读取失败','先重读当前条件，再清除筛选。'],
 recordSlow:['正在读取记录','加载期间不显示空结果。试着切换条件。'],
 recordMore:['更多记录加载失败','向下滚动点加载更多。首次失败保留原列表，重试接着读。'],
 recordReview:['跨天教学回顾','只读查看身高题的原答和补讲。加载更早内容，返回 14 日的筛选结果。'],
 recordMissing:['原记录暂不可用','无法定位时回到原列表，原筛选保留。'],
 recordPhoto:['只有图片的回答','点图放大查看当时作答，收起后返回原记录。'],
 recordChallenge:['当天与过期挑战','继续当天挑战，切回教学再续做。上一天的挑战只能回顾。']
};
const recPeriod=202612;
const recDate=d=>d>0?recPeriod*100+d:20261130+d;
const recText=t=>Math.floor(t/100)%100+' 月 '+t%100+' 日';
function recordState(){
 return s.recordState??={month:recPeriod,date:0,word:'',type:'',state:'',count:20,closed:[]};
}
function recordLanding(){
 const r=recordState();r.more='';r.moreSeq=(r.moreSeq||0)+1;
 Object.assign(r,{month:recPeriod,date:0,word:'',type:'',state:'',count:20});
 s.reading=null;
}
function recordReset(key){
 if(!Object.hasOwn(recordScenes,key))return;
 delete s.recordState;
 recordLanding();
 s.view=3;s.archive=2;
 const r=recordState();
 r.sample=key;
 if(key==='storyLong'){
  history.pushState({reading:true},'');
  s.reading={kind:'list',id:'review',view:3,scroll:0,failOnce:true};
 }
 if(key==='recordChallenge'){
  s.challenge={type:0,state:'doing',date:s.date,value:''};
  s.old=[{type:1,state:'doing',date:s.date-1,value:'1'}];
  s.drafts.daily='3/';
 }
 if(key==='recordError'||key==='recordSlow'){
  r.type='教学';r.load=key==='recordError'?'failed':'waiting';
  if(r.load==='waiting')recAfter(r,'load',1450);
 }
 if(['recordReview','recordPhoto','recordMissing'].includes(key)){
  if(key==='recordReview'){
   r.date=recDate(14);
   r.closed.push(s.lessons.find(t=>t.id===1));
   s.lessons=s.lessons.filter(t=>t.id!==1);
   s.active=0;
  }
  history.pushState({reading:true},'');
  s.reading={kind:'list',id:key==='recordReview'?'l1':key==='recordPhoto'?'photo':'missing',view:3,scroll:0};
 }
}
function recAfter(r,field,ms,fn){
 const seq=r[field+'Seq']=(r[field+'Seq']||0)+1;
 setTimeout(()=>{
  if(r[field+'Seq']!==seq)return;
  r[field]='';fn?.();
  if(s?.recordState===r&&s.view===3&&s.archive===2&&!s.reading&&!dialog)recRefresh();
 },ms);
}
function recordFinish(id=s.active){
 const r=recordState(),t=s.lessons.find(x=>x.id===id);
 if(t){
  r.closed.push({...t,time:'14:35',date:s.date});
  s.lessons=s.lessons.filter(x=>x!==t);
 }
 const c=s.chats.find(x=>x.id===id);
 if(c)c.closed=true;
 if(s.active===id)s.active=null;
}
function recItems(){
 const r=recordState(),rows=[];
 function add(id,title,type,date,time,state='已结束',more={}){
  const days=[date,...(more.also||[])];
  rows.push({id,title,type,date,time,state,days,...more});
 }
 for(const t of [...s.lessons,...r.closed]){
  const closed=r.closed.includes(t),span=t.id===1&&s.visits.includes(14)&&s.visits.includes(16);
  add('l'+t.id,headingFor(t.id),'教学',recDate(t.date),t.time,closed?'已结束':s.active===t.id?'进行中':'待继续',
   {resume:closed?null:t.id,also:span?[recDate(14),recDate(16)]:[],extra:roots[t.id][1]+(span?'妈妈 整体 补讲':''),lesson:t.id});
 }
 for(const c of [s.challenge,...s.old].filter(c=>c&&c.state!=='new')){
  const open=c.state==='doing'&&c.date===s.date;
  const state=open?(s.active==='daily'?'进行中':'待继续'):c.state==='done'?'已完成':c.state==='pending'?'待确认':'已过期';
  add('d'+c.date,c.type?'分数的倒数':'分数除以整数','每日挑战',recDate(c.date),'11:20',state,{resume:open?'daily':null,challenge:c});
 }
 s.chats.filter(c=>c.thread.length).forEach((c,i)=>{
  const live=c.teaching&&!c.closed||s.active===c.id&&!c.closed;
  add('c'+c.id,c.topic||c.thread[0][0],c.teaching?'教学':'自由交谈',recDate(c.date),'14:'+String(40+i).padStart(2,'0'),
    live?(s.active===c.id?'进行中':'待继续'):'已结束',{resume:live?c.id:null,chat:c,extra:c.thread.flat().join(' ')});
 });
 s.assessments.forEach((a,i)=>add('a'+i,a.scope,'检测',recDate(a.date),'15:00',a.stopped?'已中断':'已完成',{test:a}));
 if(s.key==='past')add('hello','和小鹿老师聊足球','自由交谈',recDate(3),'17:15');
 if(s.visits.includes(14)&&s.visits.includes(16)){
  add('hello','和小鹿老师聊足球','自由交谈',recDate(15),'17:15','已结束',{extra:'喜欢踢球'});
  add('nov','第一次和小鹿老师打招呼','自由交谈',20261130,'18:22');
  add('ribbon','把彩带平均分成 3 段','检测',recDate(13),'16:50','已完成');
  add('stop','分数除法单元检测','检测',recDate(13),'14:20','已中断');
  add('photo','画图表示分数的平均分','教学',recDate(11),'17:05');
  add('earlier','根据身高求整体','教学',recDate(10),'10:20');
 }
 for(const d of s.visits){
  const date=recDate(d);
  if(rows.some(t=>t.type!=='自由交谈'&&t.days.includes(date)))continue;
  const i=d%Math.min(6,s.abilities.length);
  add('prior'+d,s.abilities[i].name,'教学',date,'16:30','已结束',{example:s.abilities[i].i});
 }
 if(['recordMore','recordLong','storyLong'].includes(r.sample)){
  const thread=examples.slice(0,23).map(q=>['怎样才能做到「'+q.title+'」？',q.teach]);
  add('review','回顾分数除法的几种方法','教学',recDate(18),'09:10','已结束',{chat:{thread},extra:thread.flat().join(' ')});
  s.visits.filter(d=>d<18).forEach((d,n)=>{
   for(let k=0;k<3;k++){
    const example=(n*3+k)%30;
    add('revision'+d+'-'+k,examples[example].title+' · 课堂回顾','教学',recDate(d),'1'+(6-k)+':05','已结束',{example});
   }
  });
 }
 return rows.sort((a,b)=>b.date-a.date||b.time.localeCompare(a.time));
}
function recCalendar(r){
 const year=Math.floor(r.month/100),month=r.month%100;
 const offset=(new Date(year,month-1,1).getDay()+6)%7,days=new Date(year,month,0).getDate();
 const cells=Array.from({length:days},(_,i)=>{
  const d=i+1,id=r.month*100+d,marked=r.month===recPeriod&&s.visits.includes(d);
  if(id>recDate(s.date))return ' <span class="quiet">'+d+'</span>';
  return action('rec:day:'+id,d+'<span class="sr"> 日，'+(marked?'已打卡':'未打卡')+'</span>',marked?'has-mark':'',r.date===id);
 });
 return `<section class="panel rec-calendar" aria-label="学习日历">
 <div class="line">${btn('rec:month:-1',icon('chevron-left')+'<span class="sr">上个月</span>','link')}<h4>${year} 年 ${month} 月</h4>
 <button type="button" class="link" data-do="rec:month:1" ${r.month===recPeriod?'disabled':''}>${icon('chevron-right')}<span class="sr">下个月</span></button></div>
 <div class="days-grid">${[...'一二三四五六日'].map(w=>'<small>'+w+'</small>').join('')}${'<i></i>'.repeat(offset)}${cells.join('')}</div>
 <div class="legend">学习足迹 · 累计 ${s.visits.length} 天</div>
 <small>没有打卡的日期，也能查看当天的记录。</small></section>`;
}
function recFiltered(r){
 return recItems().filter(t=>(!r.date||t.days.includes(r.date))&&(!r.type||t.type===r.type)&&(!r.state||t.state===r.state)&&[t.title,t.type,t.extra].join(' ').includes(r.word.trim()));
}
function recList(r){
 if(r.load==='waiting')return '<div class="rec-blank" role="status">正在读取学习记录…</div>';
 if(r.load==='failed')return '<div class="rec-blank" role="alert">没有读到学习记录。'+btn('rec:retry','重新读取')+'</div>';
 const rows=recFiltered(r),active=!!(r.date||r.type||r.state||r.word);
 if(!rows.length)return `<div class="rec-blank">${stamp('story',78,66)}
 <h4>${active?'没有符合条件的记录':'还没有学习记录'}</h4>${active?'<p>可以换个条件，或点上方的「清除筛选」。</p>':'<p>有了第一次学习，就可以在这里回顾。</p>'}</div>`;
 const glyphs={教学:'book-open',检测:'clipboard-check',自由交谈:'messages-square',每日挑战:'flag'};
 const items=rows.slice(0,r.count).map(t=>btn('rec:open:'+t.id,
  `<i>${icon(glyphs[t.type],20)}</i><span><b>${esc(t.title)}</b>
  <small>${t.type} · ${t.state}　最近 ${recText(t.date)} ${t.time}</small></span>
  <span class="far link">${t.resume!=null?'继续':'回顾'}${right}</span>`,'record')).join('');
 const more=listFooter({shown:Math.min(rows.length,r.count),total:rows.length,step:20,more:'rec:more',top:'rec:top',state:r.more==='waiting'?'busy':r.more==='failed'?'error':'idle'});
 return `<div class="rec-num" role="status">共 ${rows.length} 条</div>${items}${more}`;
}
function recordView(){
 const r=recordState();
 const select=(field,title,items)=>`<select aria-label="${title}" data-rec="${field}">${['',...items].map(k=>`<option value="${k}" ${k===r[field]?'selected':''}>${k||'全部'+title}</option>`).join('')}</select>`;
 return `<div class="history rec-layout">${recCalendar(r)}
 <section class="panel history-list">
 <div class="line"><h4>${r.date?recText(r.date):'全部日期'}</h4><div class="far">${btn('rec:clear','清除筛选','link')}</div></div>
 <div class="recordfilters"><input type="search" id="recSearch" maxlength="100" aria-label="搜索学习记录" placeholder="搜索学习记录" value="${esc(r.word)}">
 ${select('type','类型',['教学','检测','自由交谈','每日挑战'])}${select('state','状态',['进行中','待继续','已结束','已完成','已过期','已中断','待确认'])}</div>
 <div id="recList">${recList(r)}</div></section></div>`;
}

function recRefresh(reset=false){
 const r=recordState();
 if(reset){
  r.count=20;r.more='';r.moreSeq=(r.moreSeq||0)+1;
 }
 if($('recList'))$('recList').innerHTML=recList(r);
}
board.addEventListener('input',e=>{
 if(e.target.id!=='recSearch'||e.isComposing)return;
 recordState().word=e.target.value;
 recRefresh(true);
});
board.addEventListener('compositionend',e=>{
 if(e.target.id==='recSearch'){recordState().word=e.target.value;recRefresh(true)}
});
board.addEventListener('change',e=>{
 if(!e.target.dataset.rec)return;
 recordState()[e.target.dataset.rec]=e.target.value;
 recRefresh(true);
});

function recPicture(){
 return `<svg class="rec-photo" role="img" aria-label="图中五格，前四格涂色，每人分到两格，占整张纸的五分之二" viewBox="0 0 480 190">
  <rect width="480" height="190" fill="#fffcf3"/>
  ${[28,60,92,124,156].map(y=>`<path d="M0 ${y}H480" stroke="#cde1fa"/>`).join('')}
  <g transform="translate(33 26) rotate(-1 210 55)" stroke="#405570" stroke-width="2">
  ${Array.from({length:5},(_,i)=>`<rect x="${i*80}" width="80" height="62" rx="2" fill="${['#96c5ff','#96c5ff','#a4e1bf','#a4e1bf','transparent'][i]}"/>`).join('')}
  <path d="M1 74v8h159v-8m1 0v8h159v-8" fill="none"/>
  <text x="20" y="124" fill="#35527a" stroke="none" font-size="24" font-family="KaiTi,serif">每人分到 2 格，是整张纸的 2/5。</text></g></svg>`;
}
function recThread(lines){
 return lines.map(([q,a])=>`<div class="mine">${esc(q)}</div>${askDeer(studyMath(a))}`).join('');
}
function recHistory(lines,read){
 const shown=read.shown??20;
 if(lines.length<=10)return recThread(lines);
 const start=Math.max(0,lines.length-shown/2);
 const rows=lines.slice(start).map((pair,i)=>`<div data-turn="${start+i}">${recThread([pair])}</div>`).join('');
 return listFooter({shown:Math.min(shown,2*lines.length),total:2*lines.length,step:20,more:'rec:history',top:'rec:latest',state:read.state,history:true})+rows;
}
function recPrepend(){
 const read=s.reading;
 if(read.state==='busy')return;
 read.state='busy';paint();
 setTimeout(()=>{
  if(s?.reading!==read)return;
  const main=$('app').querySelector('main');
  const anchor=main.querySelector('[data-turn]');
  if(!anchor)return;
  const top=anchor.offsetTop;
  read.state=read.failOnce||offlineNow?'error':'idle';
  read.failOnce=false;
  if(read.state==='idle')read.shown=(read.shown??20)+20;
  paint();
  const panel=$('app').querySelector('main');
  if(read.state==='error'){
   panel.querySelector('.dm-next')?.focus({preventScroll:true});return;
  }
  const same=panel.querySelector('[data-turn="'+anchor.dataset.turn+'"]');
  panel.scrollTop+=same.offsetTop-top;
  panel.focus({preventScroll:true});
 },400);
}
function recAnswer(q,reply,result){
 return `<section class="rec-question"><b>当时的题目</b><div class="prose">${previewMath(esc(q))}</div>
 <b>当时的作答</b><div class="prose">${previewMath(esc(reply))}</div></section>${askDeer(previewMath(esc(result)))}`;
}
function recStory(t,read){
 if(t.id==='l1'&&t.also?.length){
  const previous=read.full?`<h4>12 月 14 日 · 认识整体</h4>${askDeer('聪聪的身高是妈妈身高的 '+f(15,16)+'，妈妈的身高就是这里的整体。')}
  <h4>补讲 · 分率对应哪个量</h4>${recThread([['为什么不能把聪聪当成整体？','题目说的是妈妈身高的几分之几。先找到分率对应的整体，再算出这个整体有多大。']])}`:
  btn('rec:earlier',icon('arrow-up')+'查看更早内容','link');
  return previous+'<h4 id="recStop" tabindex="-1">12 月 16 日 · 随堂练习</h4>'+
   recAnswer('聪聪身高 150 厘米，是妈妈身高的 15/16。妈妈身高是多少厘米？','150 ÷ 15/16 = 160（厘米）','算对了，妈妈的身高是 160 厘米。')+
   '<h4>'+recText(t.date)+' · 接着练习</h4>'+askDeer('妈妈身高是爸爸身高的 '+f(8,9)+'。爸爸身高是多少厘米？')+
   (s.exercise[1]?`<div class="mine">${esc(s.drafts.lesson1)}</div>`:'<small>这一问没有提交作答。</small>')+recThread(s.lesson1Thread||[]);
 }
 if(t.id==='photo')return askDeer('把一张纸的 '+f(4,5)+' 平均分给两个人。画图说说你是怎么分的。')+
  `<button type="button" class="rec-shot" aria-label="放大当时的作答图片" data-do="rec:photo">${recPicture()}${icon('zoom-in')}</button>`+askDeer('看得出来，你把涂色的 4 格分给两个人，每人分到 2 格。');
 if(t.id==='hello')return recThread([['我喜欢踢球！','真好！你喜欢踢哪个位置？']]);
 if(t.id==='nov')return recThread([['你好呀！','你好，很高兴见到你！']]);
 if(t.id==='ribbon')return recAnswer('一条 4/5 米长的彩带平均分成 3 段，每段长多少米？','4/5 × 3 = 12/5（米）','每段应该比原来短。把整条彩带平均分成 3 段，应该用除法。4/5 ÷ 3 = 4/15（米）。');
 if(t.id==='earlier')return askDeer('小明身高 120 厘米，是哥哥身高的 '+f(4,5)+'。算出哥哥的身高。')+recThread([['150 厘米。','对，120 除以五分之四得到 150。']]);
 if(t.chat)return recHistory(t.chat.thread,read);
 if(t.challenge)return challengeView(t.challenge);
 if(t.state==='已中断')return '<p>这次检测已中断，没有提交作答。</p>';
 if(t.test){
  const a=t.test;
  if(a.skipped)return '<p>已跳过本题，没有提交作答，不计入能力评价。</p>';
  const q=testExample(a)?.question||(a.id===4?'2/5 ÷ 3/4 等于多少？':a.id===8?'一段绳子的 3/5 长 12 米，这段绳子长多少米？':'把一张纸的 4/5 平均分给 2 人，每人分得整张纸的几分之几？');
  return recAnswer(a.question||q,a.answer,'参考答案是 '+a.expected+(!a.question&&a.id===8?' 米':'')+'。');
 }
 if(t.lesson!=null){
  const id=t.lesson;
  const q=id===0?'4 的倒数是多少？':id===1?'妈妈身高是 160 厘米，是爸爸身高的 8/9。爸爸身高是多少厘米？':'2/5 ÷ 3/4 等于多少？';
  return askDeer(previewMath(q))+(s.exercise[id]?`<div class="mine">${esc(s.drafts['lesson'+id])}</div>`:'<small>没有提交作答。</small>')+recThread(s['lesson'+id+'Thread']||[]);
 }
 return askDeer(previewMath(esc(examples[t.example].teach)));
}
function recordReviewView(){
 const read=s.reading;
 let t=recItems().find(x=>x.id===read.id),body='';
 if(read.kind==='mistake')t=recItems().find(x=>x.id==='ribbon')||{id:'ribbon',type:'检测',title:'把彩带平均分成 3 段',state:'已完成'};
 if(read.kind==='evidence'){
  const a=evidenceFor(read.id,read.aspect);
  if(a){
   t={title:a.title,type:a.aspect,state:a.state};
   body=`<h4>${esc(a.date)} · 评价依据</h4>${recAnswer(a.question,a.answer,a.feedback)}`;
  }
 }
 const label={mistake:'返回原题',evidence:'返回能力详情',list:'返回学习记录'}[read.kind];
 return `<div class="destination rec-review">
 <div class="line">${btn('rec:back',icon('chevron-left')+label,'link')}<small class="far">学习回顾 · 只读</small></div>
 <article class="panel surface">${t?`<h2>${esc(t.title)}</h2><p class="rec-caption">${esc([t.type,t.state].filter(Boolean).join(' · '))}${t.date?'　'+recText(t.date)+' '+t.time:''}</p>
 ${body||recStory(t,read)}`:'<h2>原记录暂时无法查看</h2><p>可以先返回，稍后再试。</p>'}</article></div>`;
}
function recordOpen(kind,id,aspect=-1){
 const scroll=$('app').querySelector('main')?.scrollTop||0;
 dismiss();
 s.reading={kind,id,aspect,scroll,view:s.view};
 if(!history.state?.reading)history.pushState({reading:true},'');
 s.view=3;paint();
 const main=$('app').querySelector('main');
 main.scrollTop=0;main.focus({preventScroll:true});
}
function handleRecord(code,fromHistory=false){
 const [,what,arg]=code.split(':');
 const r=recordState();
 if(what==='back'){
  if(!s.reading)return;
  const {kind,id,view,scroll,aspect}=s.reading;
  s.reading=null;s.view=view;
  if(!fromHistory&&history.state?.reading){
   if(kind==='evidence')history.replaceState({dialog:true},'');
   else history.back();
  }
  paint();
  $('app').querySelector('main').scrollTop=scroll;
  if(kind==='list'){
   const opener=$('app').querySelector(`[data-do="rec:open:${id}"]`)||$('recSearch');
   opener?.focus({preventScroll:true});
  }else recordReturn(kind,id,aspect);
  return;
 }
 if(what==='top'||what==='latest'){
  const main=$('app').querySelector('main');
  main.scrollTop=what==='top'?0:main.scrollHeight;main.focus({preventScroll:true});return;
 }
 if(what==='history')return recPrepend();
 if(what==='earlier'){
  s.reading.full=true;paint(false);
  const main=$('app').querySelector('main');
  main.scrollTop=0;main.focus({preventScroll:true});return;
 }
 if(what==='photo'){openDialog('recPhoto','当时的作答',recPicture(),'rec-zoom');return}
 if(what==='open'){
  const row=recItems().find(item=>item.id===arg);
  if(row?.resume!=null){if(!offlineGuard())roomAt(row.resume)}
  else recordOpen('list',arg);
  return;
 }
 if(what==='more'||what==='retry'){
  if(what==='retry'&&offlineGuard())return;
  const field=what==='retry'?'load':'more';
  if(r[field]==='waiting')return;
  r[field]='waiting';
  const firstHidden=recFiltered(r)[r.count]?.id;
  recAfter(r,field,450,()=>{
   const showing=s?.recordState===r&&s.view===3&&s.archive===2&&!s.reading&&!dialog;
   const wasRetry=r.sample==='recordMore'&&!r.moreFailed;
   if(field==='more'){
    if(wasRetry||offlineNow){r.more='failed';r.moreFailed=true}
    else r.count+=20;
   }
   if(showing)requestAnimationFrame(()=>{
    const target=$('recList')?.querySelector(`[data-do="rec:${r.more==='failed'?'more':'open:'+firstHidden}"]`)||$('recList')?.querySelector('button');
    target?.focus({preventScroll:true});target?.scrollIntoView({block:'nearest'});
   });
  });
  recRefresh();return;
 }
 if(what==='clear'){recordLanding();paint(false,'rec:clear');return}
 if(what==='day')r.date=r.date===+arg?0:+arg;
 if(what==='month'){
  const d=new Date(Math.floor(r.month/100),r.month%100-1+Number(arg),1);
  r.month=d.getFullYear()*100+d.getMonth()+1;r.date=0;
 }
 recRefresh(true);
 paint(false,what==='month'&&r.month===recPeriod?'rec:month:-1':code);
}
