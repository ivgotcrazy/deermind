const phases=['分清平均分的对象','用分数单位解释平均分','换一道题试一试'];
const normalTitle=`分数除以整数 · ${keep(f(4,5)+' ÷ 2')} 的算理`;
const currentRoom=()=>W.rooms[W.active];
const locked=()=>currentRoom().closed||!!currentRoom().pending||['uncertain','waiting'].includes(currentRoom().card?.stage);
const solutionRef=()=>bookRef(5,spots[5][0]);
function teacherNote(text,ref=null){return {type:'teacher',text,ref}}
function createRoom(key){
 const a={key,title:normalTitle,draft:'',ref:null,step:2,phase:1,turns:[],pending:null,closed:false,anchor:null,card:null};
 if(key==='teach')a.turns.push({type:'explain',ref:bookRef(2,spots[2][1])});
 if(key==='height'||key==='challenge'){
   a.title=key==='height'?'由聪聪的身高求爸爸的身高':'每日挑战 · 分数除以整数';
   addCard(a,key);
   if(key==='challenge')a.challenge=a.card;
 }
 if(key==='free'){
   a.title='和小鹿老师聊一聊';
   a.turns=[teacherNote('你好！想学什么，或者哪道题让你有点困惑？可以直接问我，也可以从旁边的材料里选一处。')];
 }
 if(key==='child'){
   a.title='补充讲解 · 求 4 的倒数';
   a.turns=[teacherNote(`两个数相乘等于 1，它们就互为倒数。<p>想一想，4 乘多少等于 1？</p><div class="worked">${keep('4 × '+f(1,4)+' = 1')}</div><p>所以 4 的倒数是 ${f(1,4)}。想回到刚才的问题吗？</p>`)];
 }
 if(key==='proof'){
   a.title='为什么能乘除数的倒数';
   a.turns=[teacherNote(`设商是 □。根据乘除互逆，<p>${keep('□ × '+f(3,4)+' = '+f(2,5))}</p>要让左边只剩 □，等式两边都乘 ${f(4,3)}。<div class="worked">${keep('□ × '+f(3,4)+' × '+f(4,3))} ${keep('= '+f(2,5)+' × '+f(4,3))} ${keep('= '+f(8,15))}</div><p>左边两个分数相乘正好等于 1。你能说说，为什么要在等式两边同时乘吗？</p>`,solutionRef())];
 }
 return a;
}
function addCard(a,type){
 const height=type==='height';
 a.card={type,turn:a.turns.length,answers:height?['160','160 ÷ 8/9']:['',''],stage:'open',choice:null,solution:false};
 const lead={height:'两问可以分开写，最后一起提交。',single:'换个情境，你来试一试。',mixed:'先判断，再说说你的理由。',challenge:'今天只练一道题，看看你还记得吗？',material:''}[type];
 a.turns.push({...teacherNote(lead),item:a.card});
}
function diagram(a){
 const d=a.step;
 const rows=[
   ['把整张纸平均分成 5 份',`每格占整张纸的 ${f(1,5)}。`],
   ['涂出其中的 4 格',`4 个 ${f(1,5)} 就是整张纸的 ${f(4,5)}。`],
   ['把涂色部分平均分成 2 份',`每份有 2 格，占整张纸的 ${f(2,5)}。`]
 ];
 return `<div class="stepbox"><div class="line"><h4>${rows[d][0]}</h4><div class="far stepper">${svgBtn('prior','chevron-left','上一步图示',d===0)}<span>${d+1} / 3</span>${svgBtn('after','chevron-right','下一步图示',d===2)}</div></div>
 <div class="blocks" role="img" aria-label="${rows[d][0]}">${Array.from({length:5},(_,i)=>`<i class="${!d||i===4?'':d===2&&i>=2?'striped':'painted'}"></i>`).join('')}</div><div>${rows[d][1]}</div></div>`;
}
function written(i,caption,hint,value,readOnly,mathInFooter=false){
 return `<div class="part" ${readOnly?'':'data-anchor="answer-'+i+'"'}>${readOnly?caption:`<label for="answer${i}">${caption}</label>`}
 ${readOnly?`<div class="original-answer">${value?'你的回答　'+esc(value):'未作答'}</div>`:`<textarea rows="1" id="answer${i}" data-answer="${i}" placeholder="${hint}">${esc(value)}</textarea>${mathInFooter?'':control('math:answer'+i,icon('calculator')+'数学符号')}`}</div>`;
}
function solutionText(c){
 const height=c.type==='height',mixed=c.type==='mixed',challenge=c.type==='challenge';
 return c.type==='material'?illustrated(c.content.answer):height?`先求妈妈的身高，150 ÷ ${f(15,16)} ＝ 160（厘米）。再求爸爸的身高，160 ÷ ${f(8,9)} ＝ 180（厘米）。`:
 mixed?`除以 2 是乘 ${f(1,2)}，不能直接乘 2。`:`把 ${challenge?6:4} 个 ${challenge?f(1,7):f(1,5)} 平均分成 2 份，每份有 ${challenge?3:2} 个，所以结果是 ${challenge?f(3,7):f(2,5)+' 米'}。`;
}
function reviewText(c,i){
 const height=c.type==='height',mixed=c.type==='mixed',challenge=c.type==='challenge';
 const expected=height?['160','180']:mixed?['错误']:challenge?['3/7']:['2/5'];
 const feedback=c.type==='material'?'看看参考解法，和你想的一样吗？':expected.map((v,i)=>{
   const response=mixed?['正确','错误'][c.choice]||'':c.answers[i].trim().replace(/\s/g,'');
   return `<div>${height||mixed?'第 '+(i+1)+' 问　':''}${!response?'这问留空了。':response===v?'答对了。':'和参考答案对照一下。'}参考答案是 ${v}${height?' 厘米':!mixed&&!challenge?' 米':''}。</div>`;
 }).join('')+(mixed?`<div>第 2 问　${c.answers[1].trim()?'看看你的理由有没有说明除以 2 和乘二分之一的关系。':'还没有写理由。'}</div>`:'');
 return `<div class="review-result">${challenge?'<b>今日挑战已完成 ✓</b>':''}${feedback}
 ${control('solution:'+i,c.solution?'收起解法':'查看解法')}${c.solution?`<div class="review-solution">${solutionText(c)}</div>`:''}</div>`;
}
function submissionStatus(c){
 return c.stage==='waiting'?info('作答已提交，正在等讲评','已保留这份原答，不用再交。','finishCard','查看讲评进度',true):
 c.stage==='uncertain'?info('还不确定有没有交上','保留原答，先查这次提交的结果。','checkCard','核对提交结果'):
 '';
}
function practiceTitle(c){
 return c.type==='material'?c.content.title:c.type==='height'?'聪聪一家人的身高':c.type==='mixed'?'小明算对了吗？':c.type==='challenge'?'把一张纸平均分':'把彩带平均分';
}
function taskCard(a,c){
 const ended=a.closed||c!==a.card||c.stage!=='open',height=c.type==='height',mixed=c.type==='mixed',challenge=c.type==='challenge';
 const custom=c.type==='material';
 const stem=custom?materialPractice(c):height?`聪聪身高 150 厘米，是妈妈身高的 ${f(15,16)}。妈妈的身高是爸爸身高的 ${f(8,9)}。`:
 mixed?`小明写出了这个算式。<div class="worked">${f(4,5)} ÷ 2 ＝ ${f(4,5)} × 2</div>`:
 challenge?`把一张纸的 ${f(6,7)} 平均分成 2 份。`:`把 ${f(4,5)} 米长的彩带平均分成 2 段。`;
 const inputs=custom?written(0,'你的回答','写下你的答案或思路',c.answers[0],ended,true):height?['妈妈的身高是多少厘米？','爸爸的身高是多少厘米？'].map((q,i)=>written(i,`第 ${i+1} 问　${q}`,'填写厘米数',c.answers[i],ended)).join(''):
 mixed?`<div class="part" ${ended?'':'data-anchor="answer-0"'}>第 1 问　请选择你的判断。
${ended?`<div class="original-answer">${c.choice===null?'未作答':'你的选择　'+['正确','错误'][c.choice]}</div>`:`<div class="line">${['正确','错误'].map((label,i)=>action('choice:'+i,(c.choice===i?icon('check'):'')+label,'chip',c.choice===i)).join('')}</div>`}</div>`+written(1,'第 2 问　为什么？','说说你的理由',c.answers[1],ended):
 written(0,challenge?'每份占整张纸的几分之几？':'每段长多少米？','用 a/b 的形式写分数',c.answers[0],ended,true);
 const foot=c.stage==='done'?'<small>已提交 · 已保留你的作答</small>':
 ended?'<small>这道题只可回看</small>':`<div class="line">${height||mixed?'<small>整题一次提交</small>':control('math:answer0',icon('calculator')+'数学符号')}${control('submit','提交作答','action primary far',!hasAnswer(c)||!!a.pending||offlineNow)}</div>`;
 return `<section class="embedded"><b>${challenge?'每日挑战':'随堂练习'} · 只练习，不计入能力评价</b><h3>${practiceTitle(c)}</h3>${height&&c.original===0?crop(wrongRef(0)):''}<div>${stem}</div>${inputs}${foot}</section>`;
}
const hasAnswer=c=>c.choice!==null||c.answers.some(x=>x.trim());
function pendingNote(p){
 const rules={
  uncertain:['还不确定有没有送到','问题和引用都留在这里。先核对原消息。','核对发送结果'],
  unavailable:['暂时查不到结果','网络不稳定，这条消息不用再发。','再查一次'],
  unsent:['已确认没有送到','可以重新发送原来的问题和引用。','重新发送原消息'],
  saved:['老师已收到','老师的回复还没送达，无需重新发送。','查看回复进度'],
  paused:['问题已保存，回复中断了','可以从原问题继续，不需要重写。','继续处理'],
  slow:['老师还在准备回复','可以先查阅材料，回复会留在这里。','查看回复进度'],
  sending:['正在发送问题','正在确认接收结果。','']
 };
 const [title,line,b]=rules[p.status];
 return info(title,line,'check',b,['sending','saved','slow'].includes(p.status));
}
function messageView(t,i,a){
 const reference=t.review?control('original:'+t.review.turn,'回看「'+esc(practiceTitle(t.review))+'」','link citation'):t.ref?control('locate:'+i,refIcon(t.ref)+'查看'+esc(t.ref.name),'link citation'):'';
 const id=`data-anchor="turn-${i}"`;
 if(t.type==='ask')return `<div ${id} class="mine-row"><div class="minebody">${reference}${esc(t.text)}</div>${stamp('avatar',36)}</div>${a.pending?.at===i?pendingNote(a.pending):''}`;
 if(t.type==='notice')return `<div ${id} class="interval">${t.text}</div>`;
 const name=`<span class="teachername">${stamp('deer',45,35)}小鹿老师</span>`;
 const body=t.item&&!t.text?'':`<div class="prose">${t.type==='explain'?`<b>先看被分的是什么</b>
 <p>${f(4,5)} 是 4 个 ${f(1,5)}。把这 4 个小格平均分成 2 份，每份有几个小格？</p>
 ${diagram(a)}
 <p>${keep(f(4,5)+' ÷ 2 ＝ '+f(2,5))}。你能说说，为什么空白的那一格不参与平均分吗？</p>`:t.review?reviewText(t.review,i):t.text}
 ${t.plan?confirmation(a,t,i):''}
 ${t.suggest&&!locked()?`<div class="line">${control('accept','好，开始学习','action')}${control('decline','先聊一聊')}</div>`:''}</div>`;
 return `<article class="tutor${t.item?' practice-turn':t.review?' feedback-turn':''}" ${id}>
 <div class="byline">${name}<small>10:${String(20+Math.min(i,39)).padStart(2,'0')}</small>${reference}</div>
 ${body}${t.item?taskCard(a,t.item):''}</article>`;
}
function transcript(){
 const a=currentRoom();
 const range=roomRange('chat',a.turns.length);
 return roomFooter('chat',range)+a.turns.slice(range.start).map((t,i)=>messageView(t,i+range.start,a)).join('')+(a.card?submissionStatus(a.card):'')+(a.offer&&!locked()?`<div class="line proposal">${control('child','先讲讲倒数','action')}${control('skipChild','继续当前内容')}</div>`:'');
}
function lessonTitle(){
  const a=currentRoom();
  const open=W.panel==='hidden'?control('open',icon('columns-2')+'材料','action'):'';
  return `${open}<h3>${a.title}</h3>${a.closed?'<small>只读</small>':''}`;
}
function composer(){
  const a=currentRoom();
  if(a.closed)return `<div class="line read-only">${challengeAccepted(a)?'挑战已完成。想再练，可以从学习记录回到之前的学习。':'本次学习已结束，可以回看。'}${control('history','查看学习记录','link far')}</div>`;
  const frozen=locked();
  const choices=contextualReplies(a).slice(0,3);
  const prompts=choices.length?`<div class="prompts" ${a.draft.trim()?'hidden':''}>${choices.map((v,i)=>control('quick:'+i,v,'action')).join('')}</div>`:'';
  return `${prompts}
 <div class="composebox">${a.ref?`<div class="refline">${control('attached',refIcon(a.ref)+esc(a.ref.name),'link citation')}${control('remove','移除引用','link far',frozen)}</div>`:''}
 <textarea id="message" aria-label="给小鹿老师的消息" rows="1" placeholder="${frozen?'先确认上一条的处理结果…':'你的想法，或想问的问题…'}" ${frozen?'readonly':''}>${esc(a.draft)}</textarea>
 <div class="line">${control('math:message',icon('calculator')+'数学符号','link',frozen)}${control('send','发送'+icon('arrow-up',18),'action primary far',frozen||offlineNow||!a.draft.trim())}</div></div>`;
}
function resolveMessage(a){
 const t=a.turns[a.pending.at];
 const space=workspaces.find(w=>Object.values(w.rooms).includes(a));
 a.pending=null;
 const reply=(txt,r,replies)=>a.turns.push({...teacherNote(txt,r),replies});
 if(handleConversation(a,t.text,reply))return;
 const ref=t.ref;
 if(ref?.type===1||ref?.type===2){
   replyToCard(a,t,reply,space);
   return;
 }
 const previous=a.turns.at(-2);
 if(!ref&&previous?.ref?.type>0&&/练一练|同类题|重做原题/.test(t.text)){
   replyToCard(a,{...t,ref:previous.ref},reply,space);
   return;
 }

 if(a.key==='free'&&/学|讲解|试一试|练一练/.test(t.text))a.turns.push({...teacherNote('要从分数除以整数的意义开始吗？'),suggest:true});
 else if(/试一试|练一练/.test(t.text)){
   if(a.card?.stage==='open'||a.key==='challenge')reply('先看看上面这道题吧。');
   else if(space.caseName==='noTask')reply('这次没能准备好合适的练习。我们可以先一起看看刚才的例子。',bookRef(2,spots[2][1]));
   else addCard(a,'single');
 }
 else if(ref?.table)reply('涂色部分有 4 格，每个人分到 2 格，每份是整张纸的五分之二。',ref);
 else if(ref)reply(ref.page===2?'这里把 4 个小格分成两份，每份有 2 格。仍然用整张纸作整体。':ref.page===5?'等式两边同时乘同一个数，等式依然成立。':'看一下你圈出的已知条件。你想从哪一步开始？',ref);
 else if(a.key==='child'&&/明白|返回/.test(t.text)){a.closed=true;reply('好，我们接着看刚才的例题。')}
 else if(/还有疑问|倒数/.test(t.text)&&a.key==='teach'){reply('要先回顾一下什么是倒数吗？讲完就回到这里。');a.offer=true}
 else if(/换一种/.test(t.text))reply(`还可以从「取一半」来想。把 ${f(4,5)} 平均分成 2 份，取其中一份，相当于求它的 ${f(1,2)}。<p>${keep(f(4,5)+' × '+f(1,2)+' ＝ '+f(2,5))}</p>`,bookRef(2,spots[2][0]));
 else if(/明白了/.test(t.text)&&a.key==='teach'){
   if(a.phase<2&&!a.card){a.phase=2;addCard(a,'single')}
   else reply('好的。还有想问的地方吗？');
 }else if(a.key==='height')reply('妈妈的身高是爸爸身高的九分之八。第二问里，谁的身高是整体？',bookRef(8,spots[8][0]));
 else if(a.key==='challenge')reply('先想一想，6 个七分之一可以怎样平均分成 2 份？');
 else if(a.key==='free')reply('你想问哪道题、哪个步骤呢？可以把它引用过来。');
 else if(a.key==='proof'||/同时乘|等式|法则/.test(t.text))reply('想让等号左边只剩下商，就要把乘在商上面的分数变成 1。等号两边都要做同样的运算。',solutionRef());
 else if(a.card?.type==='mixed')reply('平均分成两份，得到的一份会比原来多吗？');
 else reply('想一想，我们平均分的是涂色的 4 格，还是整张纸的 5 格？',bookRef(2,spots[2][1]));
}
function updateResult(a){
 resolveMessage(a);
 if(a===currentRoom()&&W.view===1){
   if(a.closed&&a.key==='child'){returnToParent();return}
   updateFeed(false,true);announce('小鹿老师已回复');
 }else a.unread=true;
}
function animateReply(a){
 const request=a.pending;
 setTimeout(()=>{
   if(request!==a.pending||!workspaces.some(w=>Object.values(w.rooms).includes(a)))return;
   if(offlineNow){request.status='uncertain';if(a===currentRoom()&&W.view===1)updateFeed();return}
   updateResult(a);
 },540);
}
function sendToTeacher(){
 const a=currentRoom();
 if(locked()||!a.draft.trim()||offlineNow)return;
 a.turns.push({type:'ask',text:a.draft,ref:a.ref});
 a.draft='';a.ref=null;
 a.pending={at:a.turns.length-1,status:a.nextStatus||'sending'};a.nextStatus=null;
 updateFeed(true);
 if(a.pending.status==='sending')animateReply(a);
}
function checkMessage(){
 const a=currentRoom(),p=a.pending;
 if(!p||offlineNow)return;
 if(p.status==='uncertain'&&W.caseName==='lost')p.status='unavailable';
 else if(p.status==='uncertain')p.status='saved';
 else if(p.status==='unavailable')p.status='unsent';
 else if(p.status==='saved')p.status='paused';
 else{p.status='sending';animateReply(a)}
 updateFeed();
}
function submitAnswer(bypass=false){
 const c=currentRoom().card;
 if(!c||!hasAnswer(c)||c.stage!=='open'||offlineNow||locked())return;
 const missing=c.type==='mixed'?[c.choice===null,!c.answers[1].trim()]:c.type==='height'?c.answers.map(t=>!t.trim()):[];
 if(!bypass&&missing.some(Boolean)){
  const i=missing.indexOf(true);
  showLayer(`第 ${i+1} 问还没回答`,`<p>现在提交，这一问会保留为空。要先补上吗？</p><div class="actions">${control('anyway','仍然提交')}${control('fill:'+i,'返回补答','action primary')}</div>`,'','fill:'+i);
  return;
 }
 closeLayer();c.stage=W.caseName==='answerLost'?'uncertain':'waiting';updateFeed(true);
 if(c.stage==='waiting'){
   const a=currentRoom();
   setTimeout(()=>completePractice(a,c),740);
 }
}
function completePractice(a,c){
 if(c!==a.card||c.stage!=='waiting'||offlineNow)return;
 c.stage='done';
 if(c===a.challenge)a.closed=true;
 a.turns.push({...teacherNote(''),review:c});
 if(a===currentRoom()&&W.view===1){updateFeed(false,true);announce('小鹿老师发来了讲评')}
 else if(W.rooms.challenge===a&&W.view!==1)renderApp();
 else a.unread=true;
}
function returnToParent(){
 closeLayer();
 const parent=W.rooms[W.parent||'teach'];W.rooms.child.closed=true;
 parent.turns.push({type:'notice',text:'补充讲解结束 · 回到刚才的学习'});parent.offer=false;
 openRoom(W.parent||'teach',false);
}
function lessonAction(cmd,arg,n,el){
 const a=currentRoom();
 switch(cmd){
 case 'locate':locate(a.turns[n].ref);break;
 case 'prior':case 'after':
   a.step+=cmd==='after'?1:-1;
   document.querySelector('.stepbox').outerHTML=diagram(a);
   document.querySelector(`.stepbox [data-do="${cmd}"]:enabled`)?.focus({preventScroll:true});break;
 case 'attached':locate(a.ref);break;
 case 'remove':a.ref=null;updateComposer();restoreFeed();$('message').focus();break;
 case 'quick':
   if(!a.draft.trim()&&!locked()){a.draft=el.textContent;const input=$('message');input.value=a.draft;input.focus();edit(input);restoreFeed()}
   break;
 case 'send':sendToTeacher();break;
 case 'check':checkMessage();break;
 case 'child':
   if(!locked()){a.offer=false;a.changed=true;W.parent=W.active;W.rooms.child=createRoom('child');openRoom('child')}
   break;
 case 'skipChild':a.offer=false;updateFeed();break;
 case 'accept':case 'decline':
   a.turns.forEach(m=>m.suggest=false);
   if(cmd==='accept'){
     const old=W.rooms.teach;
     if(old.closed){W.rooms['past'+W.started.length]=old;W.started=W.started.map(k=>k==='teach'?'past'+W.started.length:k);W.rooms.teach=createRoom('teach')}
     openRoom('teach');
   }else{a.turns.push(teacherNote('好的，你可以接着说。'));updateFeed(true)}break;
 case 'choice':
   a.card.choice=n;
   el.parentElement.querySelectorAll('button').forEach((b,i)=>{b.setAttribute('aria-pressed',i===n);b.innerHTML=(i===n?icon('check'):'')+['正确','错误'][i]});
   syncInputs();break;
 case 'submit':submitAnswer();break;
 case 'anyway':submitAnswer(true);break;
 case 'fill':closeLayer();document.querySelector(n===0&&a.card.type==='mixed'?'[data-do="choice:0"]':'#answer'+n)?.focus();break;
 case 'original':$('feed').querySelector(`[data-anchor="turn-${n}"]`)?.scrollIntoView({block:'start'});break;
 case 'solution':{
   const c=a.turns[n].review;
   c.solution=!c.solution;updateFeed();
   const button=document.querySelector(`[data-do="solution:${n}"]`);
   button.focus({preventScroll:true});
   button.closest('.review-result').scrollIntoView({block:'nearest'});break;
 }
 case 'checkCard':if(!offlineNow){a.card.stage='waiting';updateFeed()}break;
 case 'finishCard':completePractice(a,a.card);break;
 case 'latest':$('feed').scrollTop=$('feed').scrollHeight;$('latest').hidden=true;break;
 case 'math':openMath(arg);break;
 case 'symbol':insertMath(arg);break;
 default:materialAction(cmd,n);
 }
}
