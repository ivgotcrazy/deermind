const $=id=>document.getElementById(id);
const all=(sel,scope=document)=>Array.from(scope.querySelectorAll(sel));
const params=new URLSearchParams(location.search),capture=params.has('capture');
const sizes=[[1366,768],[1024,768],[768,1024]];
const num=(s,n,max)=>params.has(s)&&Number.isInteger(+params.get(s))&&+params.get(s)>=0&&+params.get(s)<=max?+params.get(s):n;
const autoDevice=()=>innerWidth>=1190?0:innerWidth>=960?1:2;
let manual=params.has('device')||capture;
const device=sizes[num('device',autoDevice(),2)];
let scene=num('scene',0,5),d=sizes.indexOf(device),mode=num('mode',1,2),zoom=false;
const custom=capture&&params.has('w')?[+params.get('w'),+params.get('h')]:null;
const dims=()=>custom||sizes[d];

function fit(){
 const [w,h]=dims(),pair=mode===2;
 const box=$('stage');
 const scale=zoom||capture?1:Math.min(1,getComputedStyle(box).flexDirection==='row'&&pair?(box.clientWidth-16)/(2*w):box.clientWidth/w,Math.max(484,innerHeight-document.querySelector('.control').offsetHeight-56)/h);
 all('.screen').forEach(el=>{
  el.style.width=w*scale+'px';el.style.height=h*scale+'px';
  el.firstElementChild.style.transform='scale('+scale+')';
 });
 all('.scale').forEach(el=>el.textContent=w+' × '+h+' · '+Math.round(100*scale)+'%');
 $('zoom').textContent=zoom?'适应窗口':'原尺寸';
 $('zoom').setAttribute('aria-pressed',String(zoom));
}

const variants=()=>scenes[scene][3];
const fresh=key=>({
 key,dialog:key==='leave'?'leave':'',answers:['60 里有 6 个十，平均分成 3 份，每份 2 个十，商是 20。',key==='resume'?'计数单位不同，都把单位的个数平均分。':''],
 message:'为什么这里可以乘二分之一？',picked:false,
 date:22,month:new Date(2026,11,1),recordType:0,pending:false,keyword:key==='none'?'圆的面积':'',scroll:{}
});
let st=fresh(variants()[num('state',0,variants().length-1)][0]);
let waitId;
function display(){
 const s=st.key;
 return [messages,practice,testPage,upload,summaryView,journal][scene](s);
}
function render(focus=''){
 const [w,h]=dims(),group=scenes[scene],v=st.withdrawn?['listed','已撤回','listed']:st.showGoals?['late','查看目标','late']:variants().find(t=>t[0]===st.key)||(st.key==='online'?['lesson','网络已恢复','lesson']:['work',st.key==='skipped'?'已跳过':'已提交','work']);
 const source=v[2]||v[0],single=source==='scanError';
 const ref=single?'配图失败 · 电脑原图 1366 × 768':v[2]?'参照 · '+({lesson:'原讲解',problem:'题单准备',sent:'等待讲评',work:'检测作答',picked:'确认收录',listed:'收录结果',late:'上次评价',updated:'更新后',records:'正常列表',report:'检测报告'}[source]):'验收实图 · '+v[1];
 $('scenes').innerHTML=scenes.map(([n],i)=>action('scene:'+i,n,'',i===scene)).join('');
 $('sizes').innerHTML=['电脑','平板横屏','平板竖屏'].map((s,i)=>action('size:'+i,icon(i?'tablet':'monitor',16)+s,'',i===d)).join('');
 $('modes').innerHTML=['调整前','调整后','并排'].map((s,i)=>action('mode:'+i,s,'',i===mode)).join('');
 $('variants').innerHTML=variants().map(([id,n])=>action('state:'+id,n,'',id===st.key)).join('');
 $('help').textContent=mode?['继续准备，或切到消息场景试着重发。','核对提交和继续讲评是两个操作。','试试继续答题或确认中断。','试试从重新框选走到收录。','点查看更新，核对旧结果标记。','试试继续加载或清除筛选。'][scene]:'历史验收画面。切换状态查看相应参照。';
 $('reason').textContent=group[1];$('fact').textContent=group[2];
 $('stage').innerHTML=(mode===2?[0,1]:[mode]).map(n=>`<figure><figcaption><b>调整${n?'后':'前'}</b>${n?v[1]+' · 模拟':ref}<span class="scale"></span></figcaption>
 <div class="screen"><div class="frame" style="width:${w}px;height:${h}px">${n?`<div class="workspace" ${st.dialog?'inert':''}>${display()}</div>`+warning():`<img class="before" src="${asset(source,single?'':sizes[d][0])}" alt="${ref}">`}</div></div></figure>`).join('');
 fit();
 if(st.busy&&mode){
  const msg=document.querySelector('.notice');
  msg.outerHTML=note('wait',st.busy,'');
  all('.workspace button').forEach(b=>b.disabled=true);
 }
 if($('keyword'))$('keyword').value=st.keyword;
 if($('draft'))document.querySelector('[data-do="sendmsg"]').disabled=st.key==='offline'||!st.message.trim();
 for(const [k,top]of Object.entries(st.scroll)){const el=document.querySelector(k);if(el)el.scrollTop=top}
 if(st.dialog&&mode)focus='[data-do="cancel"]';
 const el=focus&&document.querySelector(focus);
 if(el){
  if(el.matches('.record'))el.tabIndex=-1;
  el.focus({preventScroll:true});
  if(el.closest('.workspace'))el.scrollIntoView({block:'nearest'});
 }
}
function saveScroll(){
 for(const k of ['.answers','.rtalk','.decision','.rscan','.archive-scroll','.home-scroll','.history-list']){
  const el=document.querySelector(k);if(el)st.scroll[k]=el.scrollTop;
 }
}
function transition(key,focus='.notice, .stop'){
 st.key=key;st.dialog='';render(focus);
}
function later(key,message){
 st.busy=message;
 const dest=document.querySelector('.notice');
 all('.workspace button').forEach(b=>b.disabled=true);
 dest.innerHTML=`<div class="nsymbol">${icon('clock-3',22)}</div><div class="nsay"><b>${message}</b></div>`;
 dest.className='notice wait';
 $('live').textContent=message;
 waitId=setTimeout(()=>{
  waitId=null;st.busy='';
  transition(key,key==='picked'?'#pick':'.notice');
  $('live').textContent=document.querySelector('.nsay b')?.textContent||'已更新';
 },700);
}
function resetCase(key){
 clearTimeout(waitId);waitId=null;st=fresh(key||variants()[0][0]);
}
function dispatch(code){
 const [k,val]=code.split(':'),n=+val;
 saveScroll();
 if(['scene','state','reset','size','mode'].includes(k)){
  if(k==='scene')scene=n;
  if(k==='size'){d=n;manual=true}
  else if(k==='mode')mode=n;
  else resetCase(val&&k==='state'?val:null);
  render(k==='reset'?'#reset':`[data-do="${code}"]`);return;
 }
 if(waitId)return;
 if(k==='goals'||k==='backstats'){
  st.showGoals=k==='goals';st.homeMode=1;
  return render(st.showGoals?'[data-do="backstats"]':'[data-do="goals"]');
 }
 if(k==='withdraw'){st.dialog='withdraw';return render()}
 if(k==='reconnect')return transition('online','#draft');
 const read={lookup:'sent',resubmit:'sent',progress:'explain',feedback:'explain',checkmsg:'delivered',sendmsg:'delivered',read:'updated',checkbook:'listed'};
 if(k in read){
  later(read[k],{lookup:'正在核对提交结果…',resubmit:'正在核对并提交原答…',progress:'正在查讲评进度…',feedback:'正在继续讲评…',checkmsg:'正在查发送结果…',sendmsg:'正在发送…',read:'正在读取最新结果…',checkbook:'正在查收录结果…'}[k]);
  return;
 }
 if(k==='prepare'||k==='confirm'){
  transition('prep');
  if(k==='prepare')waitId=setTimeout(()=>{waitId=null;transition('ready')},950);
 }else if(k==='leave'||k==='skip'||k==='submit'){
  if(k==='submit'&&countDraft()===2)return transition('submitted');
  st.dialog=k;render();
 }else if(k==='cancel'){
  const exit=st.dialog,field=st.answers.findIndex(a=>!a.trim());
  st.dialog='';
  if(st.key==='leave')st.key='work';
  render(exit==='submit'?`[data-index="${field}"]`:`[data-do="${exit}"]`);
 }else if(k==='commit'){
  if(st.dialog==='withdraw'){st.dialog='';st.withdrawn=true;return render('.stop')}
  if(st.dialog!=='submit')st.answers=['',''];
  transition({skip:'skipped',leave:'ended',submit:'submitted'}[st.dialog]);
 }else if(k==='focus2')document.querySelector('[data-index="1"]').focus();
 else if(k==='recognize'||k==='reselect'){st.picked=false;later('picked','正在识别题目和配图…')}
 else if(k==='crop'){st.fromCrop=st.key;transition('crop')}
 else if(k==='backscan')transition(st.fromCrop||'scanError',st.fromCrop==='picked'?'#pick':'.notice')
 else if(k==='savebook'&&st.picked){st.picked=false;transition('listed')}
 else if(k==='reload'){const extra=st.key==='more';transition('records',extra?'.record:nth-of-type(6)':'[data-do="clearhistory"]');}
 else if(['month','day','pending','clearhistory'].includes(k)){
  if(k==='day')st.date=st.date===n?null:n;
  if(k==='month'){st.month.setMonth(st.month.getMonth()+n);st.date=1}
  if(k==='pending')st.pending=!st.pending;
  if(k==='clearhistory')st=fresh('records');
  transition('records',`[data-do="${code}"]`);
 }
}
document.body.classList.toggle('capture',capture);
document.body.insertAdjacentHTML('afterbegin',symbols+illustrations+'<div class="sr" id="live" role="status"></div>');
document.addEventListener('click',e=>{
 const b=e.target.closest('[data-do],#zoom,#reset');if(!b)return;
 if(b.id==='zoom'){zoom=!zoom;fit();return}
 dispatch(b.dataset.do||'reset');
});
document.addEventListener('keydown',e=>{
 if(!st.dialog||!mode||!e.target.closest('.frame'))return;
 if(e.key==='Escape'){e.preventDefault();dispatch('cancel')}
 if(e.key==='Tab'){
  e.preventDefault();
  document.querySelector('[data-do="'+(e.target.dataset.do==='commit'?'cancel':'commit')+'"]').focus();
 }
});
document.addEventListener('input',({target:t})=>{
 if(t.id==='draft'){
  st.message=t.value;document.querySelector('[data-do="sendmsg"]').disabled=st.key==='offline'||!t.value.trim();
 }
 if(t.dataset.index!==undefined){
  st.answers[+t.dataset.index]=t.value;
  document.querySelector('[data-do="submit"]').disabled=!countDraft();
  $('amount').textContent=`已填 ${countDraft()} / 2 问`;
 }
 if(t.id==='pick'){
  st.picked=t.checked;document.querySelector('.numselected').textContent='已选 '+Number(st.picked)+' 题';document.querySelector('[data-do="savebook"]').disabled=!st.picked;
 }
 if(t.id==='keyword'&&!t.isComposing){
  const pos=t.selectionStart;st.keyword=t.value;transition('records','#keyword');$('keyword').setSelectionRange(pos,pos);
 }
});
document.addEventListener('change',({target:t})=>{
 if(t.id==='recordType'){st.recordType=+t.value;transition('records','#recordType')}
});
window.addEventListener('resize',()=>{
 if(!manual&&d!==autoDevice()){
  const a=document.activeElement,key=a.matches('textarea[data-index]')?'[data-index="'+a.dataset.index+'"]':a.id?'#'+a.id:'';
  const range=a.matches('textarea,input[type=search]')?[a.selectionStart,a.selectionEnd]:null;
  saveScroll();d=autoDevice();render(key);
  if(key&&range)document.querySelector(key)?.setSelectionRange(...range);
 }
 else fit();
});
render();
