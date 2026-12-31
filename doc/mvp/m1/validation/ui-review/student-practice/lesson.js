const phases=['分清平均分的对象','用分数单位解释平均分','换一道题试一试'];
const normalTitle=`分数除以整数 · ${keep(f(4,5)+' ÷ 2')} 的算理`;
const currentRoom=()=>W.rooms[W.active];
const locked=()=>currentRoom().closed||!!currentRoom().pending||practiceBusy(currentRoom().card);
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
   a.title='补充讲解 · 求 2 的倒数';
   a.turns=[teacherNote(`两个数相乘等于 1，它们就互为倒数。<p>想一想，2 乘多少等于 1？</p><div class="worked">${keep('2 × '+f(1,2)+' = 1')}</div><p>所以 2 的倒数是 ${f(1,2)}。想回到刚才的问题吗？</p>`)];
 }
 if(key==='proof'){
   a.title='为什么能乘除数的倒数';
   a.turns=[teacherNote(`设商是 □。根据乘除互逆，<p>${keep('□ × '+f(3,4)+' = '+f(2,5))}</p>要让左边只剩 □，等式两边都乘 ${f(4,3)}。<div class="worked">${keep('□ × '+f(3,4)+' × '+f(4,3))} ${keep('= '+f(2,5)+' × '+f(4,3))} ${keep('= '+f(8,15))}</div><p>左边两个分数相乘正好等于 1。你能说说，为什么要在等式两边同时乘吗？</p>`,solutionRef())];
 }
 return a;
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
function messageView(t,i,a){
 const reference=t.review?control('original:'+t.review.turn,'回看「'+esc(practiceTitle(t.review))+'」','link citation'):t.ref?control('locate:'+i,refIcon(t.ref)+'查看'+esc(t.ref.name),'link citation'):'';
 const id=`data-anchor="turn-${i}"`;
 if(t.type==='ask')return `<div ${id} class="mine-row"><div class="minebody">${reference}${esc(t.text)}</div>${stamp('avatar',36)}</div>${a.pending?.at===i?pendingNote(a.pending):''}`;
 if(t.history)return `<details ${id} class="supplement-log"><summary>${icon('chevron-down',18)} 回看补讲 · 求 2 的倒数</summary>${t.history.map(m=>`<p><b>${m.type==='ask'?'我':'小鹿老师'}</b>　${m.type==='ask'?esc(m.text):m.text}</p>`).join('')}</details>`;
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
 return roomFooter('chat',range)+a.turns.slice(range.start).map((t,i)=>messageView(t,i+range.start,a)).join('')+(a.card?submissionStatus(a.card):'')+(a.offer&&!locked()?`<div class="line proposal">${control('child','先讲讲倒数','action',offlineNow)}${control('skipChild','继续当前内容','action',offlineNow)}</div>`:'');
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
  return `${recoveryHint(a)}${prompts}
 <div class="composebox">${a.ref?`<div class="refline">${control('attached',refIcon(a.ref)+esc(a.ref.name),'link citation')}${control('remove','移除引用','link far',frozen)}</div>`:''}
 <textarea id="message" aria-label="给小鹿老师的消息" rows="1" placeholder="${frozen?'先确认上一条的处理结果…':'你的想法，或想问的问题…'}" ${frozen?'readonly':''}>${esc(a.draft)}</textarea>
 <div class="line">${control('math:message',icon('calculator')+'数学符号','link',frozen)}${control('send','发送'+icon('arrow-up',18),'action primary far',frozen||offlineNow||!a.draft.trim())}</div></div>`;
}
function resolveMessage(a){
 const t=a.turns[a.pending.at];
 const space=workspaces.find(w=>Object.values(w.rooms).includes(a));
 a.pending=null;
 const reply=(txt,r,replies)=>a.turns.push({...teacherNote(txt,r),replies});
 if(space.adopted){reply(t.ref?.answer||'可以告诉我，哪一步让你有点困惑？我们一起想一想。',t.ref||null,[]);return}
 if(practiceReply(a,t,reply,space))return;
 if(studyReply(a,t,reply,space))return;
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
 else if(ref)reply(pageReply(ref),ref);
 else if(a.key==='height')reply('妈妈的身高是爸爸身高的九分之八。第二问里，谁的身高是整体？',bookRef(8,spots[8][0]));
 else if(a.key==='challenge')reply('先想一想，6 个七分之一可以怎样平均分成 2 份？');
 else if(a.key==='free')reply('你想问哪道题、哪个步骤呢？可以把它引用过来。');
 else if(a.key==='proof'||/同时乘|等式|法则/.test(t.text))reply('想让等号左边只剩下商，就要把乘在商上面的分数变成 1。等号两边都要做同样的运算。',solutionRef());
 else if(a.card?.kind==='mixed')reply('平均分成两份，得到的一份会比原来多吗？');
 else reply('想一想，我们平均分的是涂色的 4 格，还是整张纸的 5 格？',bookRef(2,spots[2][1]));
}
function updateResult(a){
 const space=workspaces.find(w=>Object.values(w.rooms).includes(a));
 if(!space||!a.pending)return;
 resolveMessage(a);
 const c=a.card;
 if(c?.content&&c.def===heightDef)c.def={title:c.content.title,type:'解答题',stem:'',parts:[writtenPart('work','',illustrated(c.content.answer))]};
 if(finishTransition(space,a))return;
 if(a===currentRoom()&&W.view===1){
   updateFeed(false,true);announce('小鹿老师已回复');
 }else a.unread=true;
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
 case 'accept':case 'decline':
   a.turns.forEach(m=>m.suggest=false);
   if(cmd==='accept'){
     const old=W.rooms.teach;
     if(old.closed){W.rooms['past'+W.started.length]=old;W.started=W.started.map(k=>k==='teach'?'past'+W.started.length:k);W.rooms.teach=createRoom('teach')}
     openRoom('teach');
   }else{a.turns.push(teacherNote('好的，你可以接着说。'));updateFeed(true)}break;
 case 'original':$('feed').querySelector(`[data-anchor="turn-${n}"]`)?.scrollIntoView({block:'start'});break;
 case 'solution':{
   const c=a.turns[n].review;
   c.solution=!c.solution;updateFeed();
   const button=document.querySelector(`[data-do="solution:${n}"]`);
   button.focus({preventScroll:true});
   button.closest('.review-result').scrollIntoView({block:'nearest'});break;
 }
 case 'latest':$('feed').scrollTop=$('feed').scrollHeight;$('latest').hidden=true;break;
 case 'math':openMath(arg);break;
 case 'symbol':insertMath(arg);break;
 default:materialAction(cmd,n);
 }
}
