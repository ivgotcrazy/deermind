let st,size=10,scene,delay,sequence=0;
const free=()=>({space:0,tab:'list',fault:'',query:'',input:'',pages:{},pos:{},chapter:0,locate:-1,kc:false,
 event:0,eventTrace:false,invalid:'',upper:134,draft:clean(),applied:clean(),drawer:'',parents:[],folds:[],task:0,aspect:0,proof:'main',answer:true,more:false});
function snapshot(){
 if(!st)return;
 for(const el of appRoot.querySelectorAll('.tgScroll,.spBody'))st.pos[el.id]=el.scrollTop;
 if($('#drawerBody'))st.pos[st.drawer]=$('#drawerBody').scrollTop;
 const key=document.activeElement?.dataset.act;
 if(key&&key!=='back'&&!key.startsWith('close'))st.focus=key;
}
function save(push=false){
 history[push?'pushState':'replaceState']({st,size,scene},'',location.href);
}
function focusKey(key){
 const dest=(st.drawer?layer:appRoot).querySelector('[data-act="'+CSS.escape(key)+'"]');
 if(!dest)return;
 dest.focus({preventScroll:true});
 if(dest.getBoundingClientRect().bottom>board.getBoundingClientRect().bottom)dest.scrollIntoView({block:'center'});
}
function paint(focus=''){
 dismiss(false);fit();clearTimeout(delay);
 const current=++sequence;
 appRoot.innerHTML=`<aside>${side()}</aside><div class="space">${header()}<section class="workArea spArea">${workspace()}</section></div>`;
 for(const el of appRoot.querySelectorAll('.tgScroll,.spBody'))el.scrollTop=st.pos[el.id]||0;
 if(st.drawer){drawer();$('#drawerBody').scrollTop=st.pos[st.drawer]||0}
 if(focus)focusKey(focus);
 if(st.invalid&&!st.drawer)$('#'+(st.invalid.includes('活动')?'activity':'number'))?.setAttribute('aria-invalid','true');
 if(matches('loading','bookLoading','eventLoading')&&!st.outside){
  delay=setTimeout(()=>{if(current===sequence){snapshot();st.fault='';paint();save()}},2200);
 }
}
function navigate(change,focus=''){
 snapshot();save();change();st.focus=focus;paint(focus);save(true);
}
function overlay(type){
 if(st.drawer)st.parents.push({drawer:st.drawer,focus:st.focus,folds:st.folds});
 else st.trigger=st.focus;
 st.drawer=type;st.folds=[];st.pos[type]=0;
}
function returnLayer(all){
 snapshot();
 const parent=all?null:st.parents.pop();
 if(parent)Object.assign(st,parent);
 else{st.drawer='';st.parents=[];st.folds=[];st.focus=st.trigger}
 paint(st.focus);save();
}
function enterSpace(i){
 const {query,input,pages,pos}=st;
 st={...free(),space:i,tab:'book',chapter:spaces[i].adoption?Math.min(...spaces[i].adoption.tasks.flatMap(t=>t.ch))-1:0,query,input,pages:{roster:pages.roster},pos:{roster:pos.roster},seen:spaces[i].id};
}
function filterEvents(){
 const {number,activity}=st.draft;
 st.invalid=activity&&activityIndex(activity)<0&&!uuid.test(activity)?'请输入完整的活动编号。':
 number&&!uuid.test(number)&&!(/^[1-9]\d*$/.test(number)&&Number.isSafeInteger(+number))?'请输入正整数序号或完整的事件编号。':'';
 if(st.invalid){
  const target=st.invalid.includes('活动')?'activity':'number';
  paint();$('#'+target).focus();save();return;
 }
 st.applied={...st.draft};st.pages.eventList=1;st.pos.eventList=0;st.event=0;
 if(matches('newEvents'))st.upper=135;
 if(!matches('noEvents','directory'))st.fault='';
 paint('filter');save();
}
function goPage(id,n){
 const max=Math.ceil((id==='eventList'?eventList().length:id==='divisionTable'?2:rosterRows().length)/size);
 const input=$('[data-jump="'+id+'"]');
 if(!Number.isInteger(n)||n<1||n>max){input.value=st.pages[id];input.focus();toast('请输入 1 到 '+max+' 的页码');return}
 st.pages[id]=n;st.pos[id]=0;paint();
 $('#'+id+' tbody button')?.focus({preventScroll:true});save();
}
function openInfo(key){
 const s=activeSpace();
 if(key==='identity')modal('空间信息',`<dl class="facts">${sum('学生',s.name+' · '+s.account)+sum('空间编号',s.id)+sum('教材',s.book)+sum('学习目标',s.title)+sum('采用版本','v'+s.course)+sum('目标修订','v'+s.version)+sum('领域模型版本','v'+(s.model||(s.course===2?12:11)))+sum('最近学习',s.last)}</dl>`);
 if(key==='source')modal('教材出处',`<h2>${s.book}</h2><dl class="facts">${sum('采用版本','v'+s.course)+sum('章节',chapters[st.chapter])+sum('章节范围',chapterData[st.chapter][0])+sum('当前内容','印刷页 '+[2,4,7,9][st.chapter]+' · 文件第 '+[1,3,6,8][st.chapter]+' 页')+sum('内容',chapterData[st.chapter][1])}</dl><p>仅核对该学习空间采用的内容。</p>`);
}
function act(key){
 const [op,a,b]=key.split(':');
 if(op==='close'){dismiss();return}
 if(op==='back'||op==='closeAll'){returnLayer(op==='closeAll');return}
 if(op==='menu'){if(compact())modal('管理导航','',true);else{collapsed=!collapsed;fit()}return}
 if(op==='inbox')return AdminDesk.linkedInbox();
 if(op==='identity'||op==='source'){openInfo(op);return}
 if(op==='nav'||op==='leaveDenied'||op==='return'){
  dismiss();navigate(()=>{st.outside=op==='leaveDenied'?'领域管理':a==='学习空间'||op==='return'?'':a});return;
 }
 if(op==='space'){navigate(()=>enterSpace(+a),'tab:book');return}
 if(op==='list'){navigate(()=>{st.tab='list';st.fault=''},'space:'+st.space);return}
 if(op==='tab'){
  if(st.tab===a)return;
  navigate(()=>{st.fault='';st.tab=a;st.locate=-1},key);return;
 }
 if(op==='page'){goPage(a,+b);return}
 if(op==='filter'||op==='clearEvents'){
  if(op==='clearEvents')st.draft=clean();
  filterEvents();return;
 }
 if(op==='proofs'){navigate(()=>{st.task=+a;st.aspect=+b;st.eventTrace=false;overlay('proofs')});return}
 if(op==='detail'||op==='refs'){
  navigate(()=>{st.event=+a;st.eventTrace=true;overlay(op==='detail'?'event':'proofs')});return
 }
 if(op==='evidence'){navigate(()=>{st.proof=a;st.answer=true;overlay('evidence')});return}
 snapshot();
 switch(op){
  case 'search':case 'clear':
   if(op==='clear')st.input='';
   st.query=st.input.trim();st.pages.roster=1;st.pos.roster=0;st.seen='';if(!matches('empty'))st.fault='';break;
  case 'chapter':st.chapter=+a;st.pos.reading=0;st.fault='';break;
  case 'knowledge':st.kc=!st.kc;st.locate=-1;break;
  case 'locate':st.locate=+a;break;
  case 'refreshGoal':
   if(matches('waiting','pending','retained','calcFail')){st.fault='';st.kc=false}
   toast('已重新读取该空间的目标结果');break;
  case 'refreshEvents':
   if(matches('newEvents')){st.upper=135;st.fault=''}
   st.pages.eventList=1;st.event=0;st.pos.eventList=0;toast('已按上次筛选条件刷新');break;
  case 'toggleSource':st.answer=!st.answer;break;
  case 'more':st.more=true;st.fault='more';break;
  case 'imageRetry':toast('附件仍不可用，保留提交记录');return;
  case 'retry':case 'ignore':st.fault='';break;
  default:return;
 }
 paint(key);
 if(op==='locate'){
  const el=$('#task'+a);el.focus({preventScroll:true});el.scrollIntoView({block:'start'});
 }
 if(op==='more')$('#layer [data-act="evidence:prior4"]')?.focus();
 if(op==='clear')$('#query').focus();
 if(op==='retry'&&!st.drawer)$('#board .spTabs [aria-pressed="true"],#query')?.focus();
 snapshot();save();
}

board.addEventListener('click',e=>{
 const btn=e.target.closest('[data-act]');
 if(btn&&!btn.disabled)act(btn.dataset.act);
 if(e.target===layer&&!layer.classList.contains('drawer'))dismiss();
});
board.addEventListener('submit',e=>{e.preventDefault();act(e.target.id==='lookup'?'search':'filter')});
board.addEventListener('input',e=>{
 const el=e.target;
 if(el.id==='query'){st.input=el.value;$('#queryNote').hidden=st.input.trim()===st.query||matches('failed','loading')}
 else if(Object.hasOwn(st.draft,el.name)){
  st.draft[el.name]=el.value.trim();st.invalid='';$('#evError').hidden=true;$('#eventNote').hidden=!dirty();$('#eventForm [aria-invalid]')?.removeAttribute('aria-invalid');
 }
});
board.addEventListener('change',e=>{
 if(!e.target.hasAttribute('data-size'))return;
 size=+e.target.value;st.pages={};st.pos.roster=0;st.pos.eventList=0;paint();$('#'+e.target.id)?.focus({preventScroll:true});save();
});
board.addEventListener('toggle',e=>{
 if(e.target.tagName!=='DETAILS'||!e.target.isConnected)return;
 st.folds=Array.from(layer.querySelectorAll('details[open]'),el=>el.id);save();
},true);
document.addEventListener('keydown',e=>{
 if(e.isComposing)return;
 if(e.key==='Escape'&&!layer.hidden){e.preventDefault();if(st.drawer)returnLayer(false);else dismiss();return}
 if(e.key==='Tab'&&!layer.hidden){
  const list=[...layer.querySelectorAll('button:not(:disabled),summary')].filter(x=>x.offsetWidth);
  if(e.shiftKey&&document.activeElement===list[0]){e.preventDefault();list.at(-1).focus()}
  else if(!e.shiftKey&&document.activeElement===list.at(-1)){e.preventDefault();list[0].focus()}
 }
 if(e.key==='Enter'&&e.target.dataset.jump){e.preventDefault();goPage(e.target.dataset.jump,Number(e.target.value));return}
 if(e.key==='Enter'&&e.target.tagName==='INPUT'&&e.target.form){e.preventDefault();act(e.target.id==='query'?'search':'filter')}
});

const adoption=AdminDesk.origin.adoption;
if(adoption){
 Object.assign(spaces[0],{id:uid(1,955),account:'math.6125',title:esc(adoption.title),course:+adoption.app,version:+adoption.rev,model:+adoption.model,adoption,last:'暂无学习记录'});
}
const normalStudent={...spaces[0]};
function setRosterSample(key){
 Object.assign(spaces[0],normalStudent);
 if(key==='long')Object.assign(spaces[0],{name:'陈小禾（六年级数学实验班）',title:'分数除法 · 计算与推理、图形表达和实际问题的综合运用 · 第一单元拓展练习与单元复习',book:'小学数学六年级上册 · 第一单元分数除法（含整理与复习）'});
}
function preset(key){
 const group=Object.values(groups).findIndex(items=>Object.hasOwn(items,key));
 if(group<0)return preset('list');
 setRosterSample(key);scene=key;$('#scene').value=key;size=10;st=free();collapsed=false;$('#toast').hidden=true;
 st.tab=['list','book','goal','goal','events','events'][group];st.fault=key;
 if(adoption)st.chapter=adoptedChapters()[0]-1;
 if(key==='editing')st.input='陈小禾';
 if(key==='second')st.pages.roster=2;
 if(key==='none')st.query=st.input='不存在的学生';
 if(key==='failed')st.query=st.input='陈小禾';
 if(key==='older')st.space=1;
 if(key==='chart')st.chapter=3;
 if(['knowledge','task','notReady','noKc'].includes(key))st.kc=true;
 if(key==='invalid'){st.draft.number='12x';st.invalid='请输入正整数序号或完整的事件编号。'}
 if(key==='invalidAct'){st.draft.activity='d4c9';st.invalid='请输入完整的活动编号。'}
 if(key==='noMatch')st.draft.number=st.applied.number='836';
 if(key==='eventEdit')st.draft.type='提交作答';
 if(['filtered','detail','references','eventSource','newEvents','detailFail','gone','facts'].includes(key)){
  st.applied.activity=st.draft.activity=activityNames[0];st.pages.eventList=2;
 }
 if(group===5||key==='eventSource'){
  st.tab='events';st.eventTrace=true;
  st.event=({message:130,change:133,update:132,unconfirmed:129,delayed:131})[key]||123;
  st.focus='detail:'+st.event;overlay('event');
  if(key==='facts')st.folds=['factIds'];
  if(['references','eventSource','gone'].includes(key)){st.focus='refs:'+st.event;overlay('proofs')}
  if(key==='eventSource'){st.focus='evidence:main';overlay('evidence')}
 }else if(group===3){
  if(key==='insufficient')st.task=2;
  st.focus='proofs:'+st.task+':0';
  if(key==='estimate'){st.tab='events';st.eventTrace=true;st.event=128;st.focus='refs:128'}
  overlay('proofs');
  if(!['proofs','proofFail','noProof','more','moreFail'].includes(key)){
   st.proof=({ineligible:'ineligible',help:'ineligible',estimate:'estimate',picture:'picture',pictureFail:'picture',insufficient:'insufficient'})[key]||'main';
   st.focus='evidence:'+st.proof;overlay('evidence');
  }
 }
 paint();
 if(key==='source')openInfo('source');
 if(['task','unmeasured','due'].includes(key)){
  st.locate=0;paint();$('#task0').scrollIntoView({block:'start'});
 }
 snapshot();save();
}
function pure(on){
 document.body.classList.toggle('pure',on);
 $('#leavePure').hidden=!on||params.has('pure');fit();
}
function restore(state){
 if(!state?.st)return;
 ({scene,st,size}=state);setRosterSample(scene);$('#scene').value=scene;paint(st.focus);
}
window.addEventListener('popstate',ev=>restore(ev.state));
window.addEventListener('resize',()=>{
 fit();if(!compact()&&layer.matches('.mobileNav:not([hidden])'))dismiss();
});
window.addEventListener('pagehide',()=>{snapshot();save()});
$('#scene').innerHTML=Object.entries(groups).map(([label,items])=>`<optgroup label="${label}">${Object.entries(items).map(([k,v])=>opt(k,v,'')).join('')}</optgroup>`).join('');
$('#scene').onchange=e=>preset(e.target.value);
$('#restart').onclick=()=>preset(scene);$('#guide').onclick=guide;
$('#pure').onclick=()=>pure(true);$('#leavePure').onclick=()=>pure(false);
$('#device').onchange=fit;
if(params.has('device'))$('#device').value=params.get('device');
pure(params.has('pure'));
if(history.state?.st&&performance.getEntriesByType('navigation')[0]?.type==='reload')restore(history.state);
else preset(params.get('scene')||'list');
