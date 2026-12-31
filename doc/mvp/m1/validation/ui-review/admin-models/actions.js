const examples={workspace:'工作区 · 待核对',knowledge:'知识详情',original:'自动原稿',published:'已发布只读',noResult:'筛选无结果',orphan:'无关联知识',duplicate:'重复直接考查',evidence:'提炼依据 · 两轮分歧',manual:'手工录入 · 缺原记录',combined:'合并依据',sources:'主教学与复用出处',sourceLost:'出处失效',sourceEmpty:'未关联教材',task:'运用任务 · 评估要求',understand:'理解任务 · 评价边界',review:'核对事项 · 关联多个条目',reviewAll:'整版核对记录',gap:'教学缺口 · 补建',removedReview:'原条目已移出',reviewRemove:'核对时移出任务',pageMissing:'原页加载失败',historyMethod:'旧版任务 · 原方法',reviewDone:'已处理 · 重新打开',reviewFailed:'核对保存失败',candidates:'未入选候选',candidateMerged:'已合并候选',candidateEmpty:'无未入选候选',legacy:'旧版定义 · 只读',legacyThin:'仅有名称 · 缺任务'};
const scenarios={...window.V?.scenes,...examples,...window.E?.scenes};
const cacheKey='dm-models-review:'+location.search;
const edits={editKC:'k1',missingPair:'k9',editTask:'t10',relations:'t10',staleRelation:'t10',saveFailure:'t10',remove:'t11',removeGroup:'k9',removeSole:'t9',removeBlocked:'t10',removeFailure:'t11'};
function reset(key,restore=false){
 returnDialog=null;dismiss(false);window.E?.clear();$('#toast').hidden=true;
 scene=key;$('#scene').value=key;
 versions=[newModel(12),newModel(11,true),newModel(10,true,true)];ctx=versions[0];current=12;
 filters=freshFilters();origMode=false;view=key in (window.V?.scenes||{})?'models':'work';trail=[];tab='detail';showDetail=true;scrollYList=scrollYBody=0;
 selected=edits[key]||({task:'t10',understand:'t1',evidence:'t1',original:'t1',manual:'k9',combined:'k3',sources:'k1',orphan:'k9',duplicate:'k9',review:'t1',reviewFailed:'t1',reviewDone:'t1'}[key]||'k1');
 if(key==='workspace'){filters.pending=true;showDetail=false}
 if(key==='noResult'){filters.q='多边形';selected='';showDetail=false}
 if(key==='original')origMode=true;
 if(key==='published'||key==='historyMethod'||key.startsWith('legacy')){ctx=versions[key==='published'?1:2];current=ctx.num}
 if(key==='legacyThin'){ctx.tasks=[];ctx.kcs=[{id:'k1',name:ctx.kcs[0].name,main:[],reuse:[],intents:[],chapter:1}]}
 if(key==='manual'){ctx.kcs[8].manual=true;ctx.kcs[8].intents=[]}
 if(key==='orphan')ctx.tasks=ctx.tasks.filter(t=>t.id!=='t9');
 if(key==='duplicate')ctx.tasks.push({...ctx.tasks[8],id:'t15',name:'说出计数单位等分的相同之处'});
 if(key==='combined')ctx.kcs[2].merged=true;
 if(key==='historyMethod')selected='t10';
 if(key==='pageMissing')tab='sources';
 if(key==='gap'||key==='removedReview'||key==='reviewRemove'){
  const remove=key==='reviewRemove';selected=remove?'t11':'k3';tab='r3';
  ctx.reviews.push({id:'r3',node:42,ids:remove?['t11']:[],gap:key==='gap',name:remove?'是否保留独立纠错任务':'是否补建分数除法练习任务',question:remove?'请核对教材是否专门训练了纠错能力。':'核对交流注意事项的练习是否已由现有任务覆盖。'});
 }
 if(key==='sourceLost')ctx.kcs[0].main=[199];
 if(key==='sourceEmpty')ctx.kcs[0].main=ctx.kcs[0].reuse=[];
 if(key==='candidateEmpty')ctx.noCandidates=true;
 if(key==='reviewDone')Object.assign(ctx.reviews[0],{done:true,reason:'核对了第 3 页，保留当前稿。'});
 if(['manual','combined','evidence'].includes(key))tab='evidence';
 if(['sources','sourceLost','sourceEmpty'].includes(key))tab='sources';
 if(['review','reviewDone','reviewFailed'].includes(key))tab='r1';
 filters.type=selected[0]||'k';window.V?.reset(key);window.E?.setup(key);
 if(restore)try{
  const s=JSON.parse(sessionStorage.getItem(cacheKey));
  if(s&&s.scene===key){
   ({versions,current,view,filters,trail,tab,selected,origMode,showDetail,scrollYList,scrollYBody}=s);
   ctx=versions.find(v=>v.num===current)||versions[0]||ctx;V.importState(s.extra);render();return;
  }
 }catch{}
 render();window.V?.after(key);window.E?.after(key);
 if(key==='reviewAll')reviewList();
 if(key.startsWith('candidate'))candidates(key==='candidateMerged'?'merged':'');
}
window.addEventListener('pagehide',()=>{
 remember();try{sessionStorage.setItem(cacheKey,JSON.stringify({scene,versions,current,view:view==='edit'?'work':view,filters,trail,tab,selected,origMode,showDetail,scrollYList,scrollYBody,extra:V.exportState()}))}catch{}
});
addEventListener('beforeunload',e=>{if(view==='edit'&&E.dirty()){e.preventDefault();e.returnValue=''}});
let returnDialog;
function closeDialog(){
 const prev=returnDialog;returnDialog=null;dismiss();
 if(prev)prev();
}
function handle(action,el){
 const [key,...rest]=action.split(':'),arg=rest.join(':');
 if(key==='yes'){const cb=modalCallback;dismiss();return cb?.()}
 if(key==='close')return closeDialog();
 if(!layer.hidden){
  const origin=layer.dataset.candidate;
  if(key==='source'&&origin)returnDialog=()=>candidates(origin);
  dismiss();
 }
 if(key.startsWith('v-'))return V.act(key.slice(2),arg,el);
 if(key.startsWith('e-'))return E.act(key.slice(2),arg,el);
 if(key==='menu'){if(compact())return modal('导航','','',null,{nav:true});collapsed=!collapsed;fit();return}
 if(key==='back'||key==='nav'&&arg==='领域模型')return protect(()=>{view='models';render()});
 if(key==='nav')return protect(()=>{if(view==='work')render();toast('「'+arg+'」在其他批次评审，已保留当前页面。')});
 if(key==='inbox'){
  const rows=versions.flatMap(v=>v.legacy?[]:pending(v).map(r=>({
   group:1,count:1,label:'领域模型 v'+v.num+' · '+r.name,
   open:()=>protect(()=>handle('resolve:'+v.num+'-'+r.id))
  })));
  if(V.pending())rows.push({group:5,count:V.pending(),label:'领域模型 · 查看异常处理',open:()=>protect(()=>handle('v-resume'))});
  return AdminDesk.inbox(rows);
 }
 if(view==='work'||key==='resolve')workAct(key,arg,el);
}
board.addEventListener('click',e=>{
 const el=e.target.closest('[data-act]');if(el&&!el.disabled){remember();handle(el.dataset.act,el)}
});
function pure(on){document.body.classList.toggle('pure',on);$('#leavePure').hidden=!on||params.has('pure');fit()}
document.addEventListener('keydown',e=>{
 if(e.key==='Escape'){
  if(!layer.hidden)closeDialog();
  else if(view==='edit')leaveEdit();
  else if(document.body.classList.contains('pure'))pure(false);
 }
 if(e.altKey&&e.key.toLowerCase()==='r'){e.preventDefault();pure(!document.body.classList.contains('pure'))}
 if(e.key==='Tab'&&!layer.hidden){
  const f=[...layer.querySelectorAll('button:not(:disabled),a[href],input,textarea,select')].filter(x=>x.offsetWidth);
  if(e.shiftKey&&document.activeElement===f[0]){e.preventDefault();f.at(-1).focus()}
  else if(!e.shiftKey&&document.activeElement===f.at(-1)){e.preventDefault();f[0].focus()}
 }
});
$('#scene').innerHTML=Object.entries(scenarios).map(([k,t])=>opt(k,t,scene)).join('');
$('#scene').onchange=()=>{const k=$('#scene').value;$('#scene').value=scene;protect(()=>reset(k))};
$('#restart').onclick=()=>protect(()=>reset(scene));
$('#guide').onclick=()=>modal('走查提示','<p>选择版本进入知识与任务，查看提炼依据、教材出处和核对记录。修改草稿后需单独完成核对。</p><p>本地演示使用第一单元原页和模拟版本。切场景或重置将还原样例。按 Alt + R 切换纯预览。</p>');
$('#pure').onclick=()=>pure(true);$('#leavePure').onclick=()=>pure(false);
if(['1366','1024','768'].includes(params.get('device')))$('#device').value=params.get('device');
if(params.has('pure'))pure(true);
function resizeBoard(){
 const prev=tall(),small=compact();remember();fit();if((prev!==tall()||small!==compact())&&['work','models'].includes(view))render();
}
$('#device').onchange=resizeBoard;window.addEventListener('resize',resizeBoard);
reset(Object.hasOwn(scenarios,params.get('scene'))?params.get('scene'):Object.keys(scenarios)[0],performance.getEntriesByType('navigation')[0]?.type==='reload');

AdminDesk.protect(protect);
