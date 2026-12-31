// 只有「对照两个真实标签页」在本地窗口间传递占用状态。消息不包含作答。
let ownerKey='';
const watchPrefix='deermind-exam-preview:';
const attempt=()=>location.hash.slice(1).match(/^round-\d+$/)?.[0];
function notifyWindow(state){
 try{localStorage.setItem(watchPrefix+ownerKey,state)}catch{}
}
function originalState(){
 try{return localStorage.getItem(watchPrefix+attempt())}catch{return null}
}
function releaseOwner(){
 if(ownerKey)notifyWindow('closed');
 ownerKey='';
 if(attempt())history.replaceState(history.state,'',location.href.split('#')[0]);
}
function syncWindow(){
 const tool=el('openWindow');
 tool.hidden=scene!=='window'||D.observer||!['paper','reload'].includes(D.view);
 if(scene!=='window'||D.observer)return;
 if(!tool.hidden){
  if(!ownerKey){
   ownerKey=attempt()||'round-'+Date.now();
   history.replaceState(history.state,'','#'+ownerKey);
  }
  notifyWindow(['sending','checking','unknown'].includes(D.phase)?'busy':'active');
 }else if(ownerKey){
  notifyWindow('ended');ownerKey='';
 }
}
function observeOriginal(){
 config('window');
 D={ids:[],at:0,view:'other',source:'home',phase:'write',observer:true,records:[],answer:emptyAnswer()};
 checkOriginal();
}
function checkOriginal(){
 closeLayer(false);
 const status=originalState();
 D.probed=true;D.windowBusy=status==='busy';
 D.view=status==='ended'?'source':status==='closed'||!status?'closed':'other';
 if(!status)D.probed=false;
 if(D.view==='source'){D.closedDone=true;D.observer=false;releaseOwner()}
 render();
}
function stopOriginal(){
 if(originalState()!=='busy'){
  try{localStorage.setItem(watchPrefix+attempt(),'ended')}catch{}
 }
 D.observer=false;releaseOwner();
}
function receiveInterrupt(){
 clearTimeout(timer);closeLayer(false);ownerKey='';
 D.view='source';D.closedDone=true;D.answer=emptyAnswer();manual=false;
 releaseOwner();render();
}
window.addEventListener('storage',event=>{
 if(!attempt()||event.key!==watchPrefix+attempt())return;
 if(D.observer)checkOriginal();
 else if(ownerKey&&event.newValue==='ended')receiveInterrupt();
});
window.addEventListener('pagehide',()=>{if(ownerKey)notifyWindow('closed')});
document.getElementById('openWindow').onclick=()=>window.open(location.href,'_blank','noopener');
