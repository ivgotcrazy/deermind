// 可重复走查的本地回执，分别模拟消息是否送达、老师的回复进度。只处理同一份原消息。
const recoveryCases={
 reconnect:['S22 · 发送时断线','发送已有问题，第一次重连失败。再次重连后等系统核对，查看回复进度。'],
 received:['S22 · 送达后回复中断','先核对发送结果，再查看回复进度。继续原来的回复，不用重发问题。'],
 lost:['S22 · 核对超时与原消息重发','第一次核对超时。再查一次，确认未送达而且可以重试后，再重新发送原消息。'],
 lateReceipt:['S22 · 重发前查到已收','核对后可以重发。点击时会再确认，这次查到了迟到的回执。看原消息是否重复。'],
 delayed:['S22 · 迟到的回复','点查看回复进度，往上翻看早先的消息。回复到达时留在原处，可点查看新回复。'],
 offline:['S22 · 断网时继续写','改写问题，再点重新连接。联网后文字和教材引用都还在，等你自己点发送。'],
 sendFailed:['S22 · 明确未发出','这条问题没有发出，保留原文和引用。可以先修改，再点发送。'],
 noCache:['S22 · 本页无法暂存','输入框可继续写。点发送后核对这条消息，不假定刷新后一定能恢复。']
};
function setupRecovery(w,key){
 const a=w.rooms[w.active];
 if(key==='received')a.pending.receipts=['saved','paused'];
 if(key==='lost')a.pending.receipts=['unavailable','unsent'];
 if(key==='lateReceipt'){
   a.turns.push({type:'ask',text:'为什么要把这一步写成乘法？',ref:bookRef(5,spots[5][0])});
   a.pending={at:a.turns.length-1,status:'uncertain',receipts:['unsent','saved']};
 }
 if(['reconnect','sendFailed','noCache'].includes(key)){
   a.draft='为什么只分涂色的部分？';a.ref=bookRef(2,w.mat.box);
   a.localOnly=key==='noCache';a.failed=key==='sendFailed';
   if(key!=='sendFailed')a.nextStatus=key==='reconnect'?'disconnect':'uncertain';
 }
}
function recoveryHint(a){
 if(!a.failed&&!a.localOnly)return '';
 const title=a.failed?'问题没有发出':'暂时不能保存输入';
 const text=a.failed?'可以接着修改，再发一次。':'刷新后内容可能丢失，请先留在本页。';
 return `<div role="status" class="recover-tip">${icon('lightbulb',20)}<div><b>${title}</b>${text}</div></div>`;
}
const messageStates={
 uncertain:['还不确定有没有送到','原消息已保留，先查一查。','核对发送结果'],
 unavailable:['暂时查不到结果','核对超时了，先别重复发送。','再查一次'],
 unsent:['已确认没有送到','可以重新发送原来的问题和引用。','重新发送原消息'],
 paused:['问题已保存，回复中断了','可以从原问题继续，不用重写。','继续处理'],
 saved:['老师已收到','回复还没到，不用再发。','查看回复进度'],
 slow:['老师还在准备回复','你可以先看看教材。','查看回复进度'],
 checking:['正在核对发送结果','原来的问题和引用都在。'],
 progress:['正在查看回复进度','可以先看看前面的内容。'],
 resuming:['正在继续处理','老师已收到原来的问题。'],
 retrying:['正在确认能否重发','如果老师已经收到，就不会再发。'],
 sending:['正在发送问题','正在确认接收结果。']
};
function pendingNote(p){
 const [title,line,label]=messageStates[p.status];
 const calm=!label||['saved','slow'].includes(p.status);
 return `<section class="callout delivery${calm?' blue':''}" role="status">
  <div><h4>${icon(calm?'clock-3':'lightbulb',20)}${title}</h4><div>${line}</div></div>
  ${label?control('check',label,'action',offlineNow):''}</section>`;
}
function animateReply(a,delay=420){
 const p=a.pending;
 const space=workspaces.find(w=>Object.values(w.rooms).includes(a));
 setTimeout(()=>{
   if(a.pending!==p||offlineNow||!space||!workspaces.includes(space))return;
   const status=p.receipts?.shift();
   if(!status&&p.status==='retrying'){
     p.status='sending';
     if(a===currentRoom()&&W.view===1)updateFeed();
     animateReply(a);return;
   }
   if(!status){updateResult(a);return}
   p.status=status;
   if(a===currentRoom()&&W.view===1){
     updateFeed();
     if(p.focus)document.querySelector('[data-do=check]')?.focus({preventScroll:true});
   }
 },delay);
}
function sendToTeacher(){
 const a=currentRoom();
 if(locked()||!a.draft.trim()||offlineNow)return;
 a.turns.push({type:'ask',text:a.draft,ref:a.ref});
 a.draft='';a.ref=null;a.failed=false;
 const stage=a.nextStatus;
 a.nextStatus=null;
 a.pending={at:a.turns.length-1,status:stage==='uncertain'?'uncertain':'sending'};
 if(stage==='uncertain'||stage==='disconnect')a.pending.receipts=['saved'];
 updateFeed(true);
 if(stage==='disconnect'){changeNetwork();return}
 if(a.pending.status==='sending')animateReply(a);
}
function checkMessage(automatic=false){
 const a=currentRoom(),p=a.pending;
 if(!p||offlineNow)return;
 const cmd={uncertain:'checking',unavailable:'checking',unsent:'retrying',saved:'progress',slow:'progress',paused:'resuming'}[p.status];
 if(!cmd)return;
 p.status=cmd;p.focus=!automatic;
 updateFeed();
 animateReply(a,W.caseName==='delayed'?2500:420);
}


// 连接属于本页。断线后保留已知事实，作废在路上的界面回调。
function recoveryBanner(){
 if(!offlineNow)return '';
 const {connecting,failedOnce}=workspaces[0];
 const title=connecting?'正在重新连接…':failedOnce?'还没连上。可以先看已打开的内容。':
 currentRoom().pending?'网络断开了。连上后再核对原消息。':'网络断开了。可以继续写，连上后再发。';
 return `<div class="outage" role="status">${icon('rotate-ccw',19)}${title}
 ${connecting?'':control('online',failedOnce?'再连一次':'重新连接')}</div>`;
}
function changeNetwork(){
 const first=workspaces[0];
 if(first.connecting)return;
 saveLocation();
 if(dialog)closeLayer();
 if(!offlineNow){
   offlineNow=true;
   for(const space of workspaces)for(const a of Object.values(space.rooms)){
     const p=a.pending;
     if(!p)continue;
     const stage={sending:'uncertain',checking:'uncertain',progress:'saved',resuming:'saved',retrying:'uncertain'};
     if(stage[p.status])a.pending={...p,status:stage[p.status]};
   }
   renderApp();return;
 }
 first.connecting=true;
 renderApp();
 setTimeout(()=>{
   if(first!==workspaces[0])return;
   saveLocation();first.connecting=false;
   if(first.caseName==='reconnect'&&!first.failedOnce){
     first.failedOnce=true;renderApp();return;
   }
   first.failedOnce=false;offlineNow=false;
   renderApp();
   if(W.view===1&&['uncertain','unavailable'].includes(currentRoom().pending?.status))checkMessage(true);
 },450);
}
function recoveryTools(){return ''}
function recoveryAction(cmd,arg,extra,el){
 if(cmd==='check'){checkMessage();return true}
 if(cmd==='online'){changeNetwork();return true}
 if(cmd==='backToMessage'){closeLayer();visit(1);restoreFeed(true);return true}
 if(currentRoom().pending&&(['askHome','testEntry','rtGo','rtStart','rtDetail','beginCheck'].includes(cmd)||(cmd==='resume'&&arg!==W.active))){
   showLayer('先看看上一条问题','<p>小鹿老师的回复还没到。可以先查一下原来的问题。</p><div class="actions">'+control('dismiss','留在这里')+control('backToMessage','查看原消息','action primary')+'</div>');
   return true;
 }
 return false;
}

