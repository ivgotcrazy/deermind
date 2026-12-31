// 演示用第一单元对话，问题与回应可用「走查提示」中的说法复现。
const studyCases={
 progress:['S20 · 问进度，换一种方法','试试「我们学到哪里了？」「我没明白」「明白了，继续」。只有发出回复才会推进。'],
 noPlan:['S20 · 自由交谈没有教学计划','直接发送预填的问题。小鹿不会假定你已学到某一步。'],
 changedPlan:['S20 · 临时调整安排','看看为什么改用取一半的方法。再问「下一步学什么」，或者说「我还有疑问」。'],
 waiting:['S20 · 等你反馈','可改写「我还有疑问」，试试「还没明白，先别结束」。保留问题，等你决定下一步。'],
 supplement:['S21 · 插入补讲','先讲讲倒数，或继续当前内容。补讲中可以追问，再发送「明白了，返回」。'],
 child:['S21 · 补讲中离开','去首页或档案找刚才的分数除法，继续后回到补讲。发「返回」查看原提问草稿。'],
 paused:['S21 · 暂时离开','从首页接着学，或打开学习室继续原来的问题。也可用自己的话说「结束这次学习」。'],
 topic:['S21 · 换到身高问题','发送预填请求，再通过「学习档案 › 学习记录」找到原内容。两边分别保留草稿。'],
 height:['S21 · 作答中临时提问','第二问写到一半，先问「我们学到哪了」。回到原题继续写，不会提交答案。'],
 multiline:['S19 · 长文字和算式','用 Shift + Enter 换行，插入符号。试试模拟键盘或横竖屏切换，再发给老师。']
};
const halfStep='用取一半解释平均分';
const stepName=a=>a.changed&&a.phase===1?halfStep:phases[a.phase];
const askNext=['我还有疑问','明白了，继续'];
const offerText='要先看看怎样求 2 的倒数吗？看完我们再回来讨论怎样把除法改成乘法。';
function setupStudy(w,key){
 const a=w.rooms[w.active],ask=text=>({type:'ask',text});
 if(key==='progress'||key==='changedPlan'){
   if(key==='changedPlan'){
     a.changed=true;
     a.turns.push(ask('能不能换一种方法？'),teacherNote('好，先不数小格了。我们改用取一半的方法来想。'));
   }
   a.turns.push(ask('我们学到哪里了？'),{...teacherNote(describeStep(a)),replies:key==='progress'?['换一种方法',...askNext]:askNext});
 }
 if(key==='noPlan'){w.active='free';w.started=['free'];w.panel='hidden';w.rooms.free.draft='我们学到哪里了？'}
 if(key==='waiting'){
   a.turns.push(ask('我算出每人分到 2/5 张纸。'),{...teacherNote('每人拿到两格，正好是整张纸的五分之二。关于为什么只分涂色部分，还有哪里不清楚吗？'),replies:askNext});
 }
 if(key==='supplement'||key==='child'){
   const parent=w.rooms.teach;
   parent.changed=true;parent.offer=key==='supplement';
   parent.turns.push(ask('把除以 2 写成乘法的时候，倒数怎么找？'),teacherNote(offerText));
   w.started=['teach','height'];
   if(key==='child'){w.parent='teach';parent.turns.push(ask('先讲讲倒数'))}
 }
 if(key==='paused'){
   a.resting=true;a.turns.push(ask('我先休息一下。'),{...teacherNote('好，等你回来，我们再看这张纸怎么分。'),replies:['接着学']});w.view=0;
 }
 if(key==='topic'){a.draft='我想换个话题，学身高问题。';w.started=['teach'];w.rooms.height.card.answers=['','']}
 if(key==='multiline'){
   a.draft='我想这样算，先把除法换成乘法。\n4/5 ÷ 2 ＝ 4/5 × 1/2 ＝ 2/5\n为什么求一半，就是乘二分之一？';
   a.ref=bookRef(2,w.mat.box);
 }
}
function describeStep(a){
 if(a.key==='free')return '我们还在聊想学什么。你可以直接问我，也可以从教材里选一道题。';
 if(a.key==='child')return '我们先看怎样求 2 的倒数。等你觉得清楚了，就回去接着看原来的问题。';
 if(a.card?.stage==='open')return '我们在做「'+esc(practiceTitle(a.card))+'」。你可以接着写，等写好后一起提交。';
 if(a.card?.stage==='done')return '刚才的练习已经交了。可以看一看老师的讲评，有疑问就问我。';
 if(a.key==='proof')return '我们正在看等式两边为什么能同时乘同一个数。接下来再从等式中找出计算法则。';
 return '我们已经分清了要分的是涂色的部分。<p>现在正学<b>「'+stepName(a)+'」</b>。'+(a.changed?'先想想，把涂色部分平分给两个人，每个人拿到它的几分之几？':'想想每个人能分到几个五分之一。')+'</p>等你觉得清楚了，我们再换一道题试试。';
}
function studyReply(a,t,reply,space){
 const text=t.text.trim(),previous=a.turns.at(-2);
 if(previous?.suggest)previous.suggest=false;
 const offer=a.offer;
 a.offer=false;
 if(/不想结束|先别结束|不要结束|不结束/.test(text)){
   reply('好，我们留在这里。你想再看看哪一步？',null,[]);
 }else if(/学到哪|学习进度|下一步学|学了什么/.test(text)){
   reply(describeStep(a),null,a.key==='free'?['我想学分数除法']:a.key==='child'?['还有疑问','明白了，返回']:a.key==='teach'&&!a.card?askNext:[]);
 }else if(/今天先|稍后再|先休息|暂停|先学到这|下次再/.test(text)){
   reply('好，先休息一下。等你回来，我们接着这里学。',null,['接着学']);a.resting=true;
 }else if(/结束这次|结束学习|不学了|到此结束/.test(text)){
   reply(a.key==='child'?'好，先结束补讲，回到刚才的问题。':'好的，今天就学到这里。以后还可以回来看这次的内容。');a.closed=true;
 }else if(a.resting&&/继续|接着/.test(text)){
   a.resting=false;reply('好，我们接着看。'+describeStep(a));
 }else if(a.key==='child'){
   if(/没明白|不明白|没懂|不懂|还有疑问|不返回|还不/.test(text)){
     reply('把 1 平均分成 2 份，每份是二分之一。2 个二分之一正好合成 1，所以它和 2 互为倒数。这样看清楚了吗？',null,['我还有疑问','明白了，返回']);
   }else if(/返回|回去|明白了|懂了|没有疑问/.test(text)){
     reply('好，我们回到刚才的问题。');a.closed=true;
   }else return false;
 }else if(a.key==='teach'&&!t.ref&&/身高/.test(text)&&/换|想学|先学/.test(text)){
   a.resting=true;reply('好，先看身高问题。想接着学分纸时，可以从学习记录回来。');a.nextRoom='height';
 }else if(a.key==='teach'&&!t.ref&&/换一?种|换个方法/.test(text)){
   a.changed=true;reply(`我们换个角度。把 ${f(4,5)} 张纸平均分给两个人，每个人就拿到涂色部分的一半。<div class="worked">${keep(f(4,5)+' × '+f(1,2)+' ＝ '+f(2,5))}</div>这和刚才数小格的结果一样。还有哪里不清楚吗？`,bookRef(2,spots[2][0]),askNext);
 }else if(offer&&/继续当前|不用|暂时不|先不/.test(text)){
   reply('好，回到分纸的问题。你能指出哪一部分是涂色部分的一半吗？',null,askNext);
 }else if(offer&&/好|愿意|先讲|可以/.test(text)){
   a.nextRoom='child';
 }else if(a.key==='teach'&&!t.ref&&/倒数/.test(text)){
   a.offer=true;reply(offerText);
 }else if(a.key==='teach'&&!t.ref&&!a.card&&/没明白|没懂|不明白|不懂|还有疑问|不清楚/.test(text)){
   reply(a.changed?'“一半”指涂色部分的一半。先圈出涂色的四格，再圈出其中两格。现在还有疑问吗？':'先把手指放在涂色的四格上。两个人分这四格，每个分到两格。空白那一格没有拿来分。还有哪里想问？',bookRef(2,spots[2][1]),['换一种方法','明白了，继续']);
 }else if(a.key==='teach'&&!t.ref&&!a.card&&/明白了|懂了|没有疑问|没问题了/.test(text)){
   a.phase=2;addCard(a,'single');
 }else return false;
 return true;
}
function finishTransition(space,a){
 if(a.key==='child'&&a.closed){
   const parent=space.rooms[space.parent];
   parent.turns.push({type:'notice',text:'回到刚才的问题',history:a.turns});
   parent.turns.push({...teacherNote('刚才说到把除法写成乘法。现在试着想想，除以 2 可以改成乘几？'),replies:['继续刚才的例题','我还有疑问']});
   parent.anchor=null;
   space.active=space.parent;space.parent=null;
 }else if(a.nextRoom){
   const target=a.nextRoom;delete a.nextRoom;
   if(target==='child'){
     space.parent=space.active;space.rooms.child=createRoom('child');
   }else{
     if(space.rooms[target].closed){
       const old='past'+space.started.length;
       space.rooms[old]=space.rooms[target];space.started=space.started.map(k=>k===target?old:k);
       space.rooms[target]=createRoom(target);space.rooms[target].card.answers=['',''];
     }
     space.started=[target,...space.started.filter(k=>k!==target)];
   }
   space.active=target;
 }else return false;
 if(space===W&&W.view===1){renderApp();announce(currentRoom().title)}
 else space.rooms[space.active].unread=true;
 return true;
}
function studyAction(cmd,arg,extra,el){
 
 if(cmd!=='child'&&cmd!=='skipChild')return false;
 const a=currentRoom();
 if(!a.offer||locked()||offlineNow)return true;
 if(a.draft.trim()||a.ref){
   if(cmd==='child'){a.offer=false;a.turns.push({type:'ask',text:el.textContent});a.nextRoom='child';finishTransition(W,a)}
   else{a.offer=false;a.turns.push(teacherNote('好，我们接着看原来的问题。'));updateFeed(true)}
 }else{a.draft=el.textContent;sendToTeacher()}
 return true;
}
