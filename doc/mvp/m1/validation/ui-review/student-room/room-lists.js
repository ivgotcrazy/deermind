// 本地样板的长列表仍沿用分数除法的题目、解法和能力编号。
const addedErrors=examples.slice(0,24).map((x,i)=>{
 const amount=i+2,object=['米丝带','升果汁','小时','千克谷物','米布','升牛奶','米彩带','米木板','千克蜂蜜','升油','千克面粉','块饼'][(i-1)/2];
 return i%2===0?{name:x.title,type:'解答题',words:x.question,hint:x.answer,answer:x.answer,
    similar:aspectExamples[i+':2']||aspectExamples[i+':1']||{question:examples[i].teach+' 请根据这段讲解概括方法。',answer:x.goal}}
  :{name:['平分一段丝带','分装果汁','平均分配时间','分装谷物','平分一块布','平分一瓶牛奶','剪一段彩带','平分一块木板','分装蜂蜜','平分一罐油','平分一袋面粉','平分一块饼'][(i-1)/2],
    type:'填空题',words:`把 ${amount}/${amount+2} ${object}平均分成 ${amount} 份，每份是（　）。`,
    hint:`把 ${amount}/${amount+2} 看成 ${amount} 个 1/${amount+2}，每份正好有一个这样的分数单位。`,
    answer:`每份是 1/${amount+2}。`,similar:{question:`把 ${amount}/${amount+4} 平均分成 ${amount} 份，每份是多少？`,answer:`1/${amount+4}`}};
});
const longErrors=wrongItems.concat(addedErrors);
const roomErrors=()=>W.caseName==='wrongLong'?longErrors:wrongItems;
function earlierExamples(){
 return examples.slice(0,22).flatMap((e,i)=>[
   {type:'ask',text:e.question,ref:skillRef(i)},
   teacherNote(illustrated(e.answer))
 ]);
}
function roomRange(key,total){
 const m=W.mat,chat=key==='chat',cards=key==='skills'||key==='wrongs';
 const signature=key==='skills'?[m.chapter,m.status]:key==='wrongs'?[m.query,m.kind]:key==='goals'?[W.goal,s.filter]:[];
 const holder=chat?currentRoom():W;
 const ranges=holder.ranges??={};
 const basis=JSON.stringify(signature);
 if(ranges[key]?.basis!==basis){
   const step=cards?10:20;
   ranges[key]={basis,step,shown:step,state:'idle',start:chat?Math.max(total-step,0):0};
 }
 const page=ranges[key];page.total=total;
 return page;
}
function roomFooter(key,page){
 const {shown,total,step,state,start}=page;
 const history=key==='chat';
 return listFooter({shown:history?total-start:Math.min(shown,total),total,step,state,history,
   unit:key==='wrongs'||key==='booklet'?'道':key==='past'?'条':'项',more:'roomMore:'+key,top:'roomTop:'+key});
}
function roomList(key,rows,make){
 const page=roomRange(key,rows.length);
 return rows.slice(0,page.shown).map(make).join('')+roomFooter(key,page);
}
function roomListArea(key){
 return key==='chat'?$('feed'):key==='skills'?document.querySelector('[data-scroll=abilities]'):key==='wrongs'?$('wrongResults'):document.querySelector('#app .home-scroll');
}
function roomTop(key){
 const box=roomListArea(key);
 box.scrollTop=key==='chat'?box.scrollHeight:0;
 if(key==='chat')$('message')?.focus({preventScroll:true});
 else (box.querySelector('button')||box).focus({preventScroll:true});
}
function loadRoomRange(key){
 const chat=key==='chat',owner=chat?currentRoom():W;
 const p=owner.ranges[key],box=roomListArea(key);
 if(p.state==='busy')return;
 const wasOffline=offlineNow;
 p.state='busy';
 const footer=box.querySelector('.dm-pager');
 footer.outerHTML=roomFooter(key,p);
 if(chat)rememberFeed();
 const old=chat?p.start:p.shown;
 setTimeout(()=>{
   if(owner.ranges[key]!==p)return;
   if(wasOffline||offlineNow)p.state='error';
   else{
     if(chat)p.start=Math.max(0,p.start-p.step);
     else p.shown=Math.min(p.total,p.shown+p.step);
     p.state='idle';
   }
   if((chat?currentRoom():W)!==owner)return;
   const area=roomListArea(key);
   if(!area?.querySelector('[data-do="roomMore:'+key+'"]'))return;
   if(chat){rememberFeed();updateFeed()}
   else if(key==='skills'||key==='wrongs'){
     W.mat.positions[key==='skills'?'abilities':'wrongs']=area.scrollTop;
     refreshMaterial();
   }else{saveLocation();renderApp()}
   const next=roomListArea(key);
   const error=p.state==='error';
   if(error&&!chat)next.querySelector('.dm-pager')?.scrollIntoView({block:'nearest'});
   const newly=error?next.querySelector('.dm-next'):chat?next.querySelector('[data-anchor="turn-'+(old-1)+'"]'):
     next.querySelectorAll('.resource,.entry')[old];
   if(newly&&(document.activeElement===document.body||document.activeElement===area)){
     if(!error)newly.tabIndex=-1;
     newly.focus({preventScroll:true});
   }
   announce(error?'未能加载，原有内容还在。请重试。':chat?'已载入更早的消息。':'已显示 '+p.shown+' 项，共 '+p.total+' 项。');
 },300);
}
