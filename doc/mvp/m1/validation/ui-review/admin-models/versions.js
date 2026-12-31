// 仅用于本地评审。A27 / A28 沿用教材内容的版本表格与 A18 执行反馈。
(() => {
 const scenes={
  models:'领域模型版本列表',modelEmpty:'尚无模型',modelSource:'尚无已发布教材内容',modelRead:'读取版本失败',modelLong:'长列表 · 13 个版本',
  generate:'生成模型草稿',modelExpired:'提交时来源已不可用',modelQueued:'排队中',modelRunning:'正在提炼',modelUnknown:'提交待核对',
  modelRetry:'未受理 · 重试原请求',modelLost:'状态更新中断',modelFailed:'技术故障 · 继续提炼',modelInvalid:'提炼失败 · 重新生成',modelDone:'草稿已生成',
  modelCopy:'复制已发布版本',modelReceipt:'复制结果待核对',modelBlocked:'发布前还有待核对项',modelStructure:'发布受阻 · 缺少配套任务',modelAnchors:'基准题未就绪',modelPublish:'发布模型',modelConflict:'发布时版本变化',
  modelDelete:'删除模型草稿',modelUsed:'删除受阻 · 目标引用',modelGoal:'创建学习目标'
 };
 const jobs={
  submitting:['正在提交','正在等待受理结果，无需重复提交。','查看提交结果'],
  unknown:['提交待核对','上次提交后未收到回执。先核对原请求，避免重复生成或扣费。','核对原请求'],
  retry:['未受理','已确认原请求未被受理，可以用相同的来源和请求编号重试。','重试原请求'],
  queued:['排队中','请求已受理。可先返回版本列表，稍后再查看进度。','更新进度'],
  running:['正在提炼','正在从教材内容中提炼知识与任务。','更新进度'],
  linking:['关联校正中','知识和任务已提炼，正在核对它们之间的关联。','更新进度'],
  lost:['进度更新中断','网络连接已中断。重新连接只查询执行进度，不会重新生成。','重新连接'],
  failed:['提炼中断','关联校正时服务连接超时。可从原执行继续，已完成的步骤会保留。','继续提炼'],
  invalid:['生成失败','本次提炼没有产生可用的知识与任务，无法从原执行继续。请检查来源后重新生成。','重新生成'],
  done:['草稿已生成','可以打开知识与任务，核对结果并检查发布条件。','打开草稿']
 };
 const failures=['failed','invalid'], waiting=['submitting','unknown','retry'];
 const presets={modelUnknown:'unknown',modelRetry:'retry',modelQueued:'queued',modelRunning:'running',modelLost:'lost',modelFailed:'failed',modelInvalid:'invalid',modelDone:'done'};
 const btn=(action,...args)=>button('v-'+action,...args);
 let state,timer;
 const find=num=>versions.find(v=>v.num===+num);
 const name=num=>'领域模型 v'+num;
 const sourceName=source=>'教材内容 v'+source;
 const busy=()=>state.op||(state.job&&!failures.includes(state.job.status)&&state.job.status!=='done');
 const blocked=()=>!!busy()||!!state.error;
 function reset(key){
  clearTimeout(timer);
  state={key,page:1,size:10,serial:41,last:12,sources:AdminDesk.origin.sources?.slice()||[3,2],job:null,failed:[],op:null,error:null,scroll:0};
  if(!(key in scenes))return;
  view='models';
  if(['modelEmpty','modelSource'].includes(key)){versions=[];state.last=0;}
  if(key==='modelSource')state.sources=[];
  if(key==='modelLong')for(let n=13;n<=22;n++)versions.unshift(newModel(n,true));
  state.last=Math.max(state.last,...versions.map(v=>v.num));
  if(['modelPublish','modelConflict','modelStructure','modelAnchors'].includes(key)){
   ctx.reviews.forEach(r=>Object.assign(r,{done:true,reason:'已对照教材，保留现有定义。'}));
   ctx.anchorsReady=key!=='modelAnchors';
  }
  if(key==='modelStructure')ctx.tasks=ctx.tasks.filter(t=>t.id!=='t9');
  if(key==='modelReceipt')state.op={k:'copy',num:11,title:'复制领域模型 v11',lost:true};
  if(key in presets){
   const status=presets[key];
   state.job={status,num:waiting.includes(status)?null:++state.last,source:3,request:'M-'+state.serial};
   if(status==='done')versions.unshift(newModel(state.job.num));
   view='progress';
  }
 }
 function after(key){
  const commands={generate:'create',modelExpired:'create',modelCopy:'copy:11',modelBlocked:'publish:12',modelStructure:'publish:12',modelAnchors:'publish:12',modelPublish:'publish:12',modelConflict:'publish:12',modelDelete:'delete:12',modelUsed:'delete:11',modelGoal:'goal:11'};
  if(commands[key])act(...commands[key].split(':'));
 }
 function modelRow(v){
  const n=v.num, status=v.status, failed=failures.includes(status), active=state.job===v;
  const count=status||v.published?0:pending(v).length;
  const label=status?jobs[status][0]:v.published?'已发布':'草稿';
  const tone=failed?'fix':['unknown','retry','lost'].includes(status)?'warning':v.published?'positive':'neutral';
  const date=n?'2026-12-'+String(Math.min(30,14+Math.floor(n/2))).padStart(2,'0')+(n%2?' 15:30':' 10:30'):'—';
  const action=(k,title,style='link',attr='')=>btn(k+':'+n,title,style,attr);
  const lock=blocked()?'disabled':'';
  const title=status?(n?name(n):'模型生成请求'):action('open',name(n),'link',`aria-label="打开${name(n)}的知识与任务"`);
  const summary=status?'—':v.legacy?'历史定义':count?action('review','待核对 '+count+' 项'):'已核对';
  let actions='';
  if(status){
   if(active)actions+=btn('progress',failed?'查看原因':'查看进度');
   if(status==='failed')actions+=action('continue','继续提炼','link',lock);
   if(!active)actions+=action('reason','查看原因');
  }else{
   if(v.published&&!v.legacy)actions+=action('goal','创建学习目标');
   if(!v.legacy)actions+=action('anchors','基准题');
   if(v.published)actions+=action('copy','复制','link',lock);
   else actions+=action('publish','发布','link',lock);
  }
  if(!status||failed)actions+=action('delete','删除','danger',lock);
  return `<tr data-version="${n??'new'}"><td>${title}${status?`<small>请求 ${v.request}</small>`:''}${tall()?`<small>${sourceName(v.source)}</small>`:''}${compact()&&n?`<small>${date}</small>`:''}</td>
   ${tall()?'':`<td>${sourceName(v.source)}</td>`}<td>${tag(label,tone)}${tall()?`<small>${summary}</small>`:''}</td>
   ${tall()?'':`<td>${summary}</td>`}${compact()?'':`<td>${date}</td>`}<td><div class="rowActions">${actions}</div></td></tr>`;
 }
 function notice(html,warn=false){return `<div role="status" class="notice${warn?' warn':''}">${html}</div>`;}
 function list(){
  const {job,failed,key,op,error,size,sources}=state;
  const data=[...versions,...failed];
  if(job&&job.status!=='done')data.push(job);
  data.sort((a,b)=>(b.num??Infinity)-(a.num??Infinity));
  const count=data.length,last=Math.max(1,Math.ceil(count/size)),page=state.page=Math.max(1,Math.min(state.page,last));
  const opening=['modelRead','loading'].includes(key);
  const head=`<div class="panelTop"><h2>领域模型版本</h2><small>第一单元 分数除法</small><span></span>${btn('create','生成模型草稿','primary',blocked()||!sources.length||opening?'disabled':'')}</div>`;
  if(opening)return `<section class="sheet versionList dmVersions">${head}<div class="emptyVersions" role="status">${key==='loading'?'<h2>正在读取版本…</h2>':`<h2>暂时无法读取领域模型</h2><p>请检查网络后重试。</p>${btn('reload','重新读取','aux')}`}</div></section>`;
  const notices=[];
  if(job&&!failures.includes(job.status))notices.push(notice(`请求 ${job.request}　${jobs[job.status][0]}${job.num?' · '+name(job.num):''}${btn('progress',job.status==='done'?'查看结果':'查看进度')}`,['unknown','retry','lost'].includes(job.status)));
  if(op)notices.push(notice(op.lost?`${op.title} 的结果待核对，请先查询原请求。${btn('check','核对原请求')}`:`正在${op.title}…`,op.lost));
  if(error)notices.push(notice(error+btn('reload','刷新版本'),true));
  const empty=sources.length?'<h2>尚未生成领域模型</h2><p>从已发布的教材内容生成草稿，再核对知识与任务。</p>':`<h2>尚无已发布的教材内容</h2><p>请先在「教材内容」中核对并发布一个版本。</p>${button('nav:教材内容','前往教材内容','aux')}`;
  return `<section class="sheet versionList dmVersions">${head}${notices.join('')}
   <div class="versionBody"><table aria-label="领域模型版本"><thead><tr><th>名称与版本</th>${tall()?'':'<th>来源教材内容</th>'}<th>状态${tall()?'与核对进度':''}</th>${tall()?'':'<th>核对进度</th>'}${compact()?'':'<th>创建时间</th>'}<th>操作</th></tr></thead>
   <tbody>${data.slice((page-1)*size,page*size).map(modelRow).join('')}</tbody></table>${count?'':`<div class="emptyVersions">${empty}</div>`}</div>
   ${count?`<div class="pageFoot"><small>共 ${count} 条</small>${select('modelSize','每页数量',[10,20,50,100].map(n=>opt(n,n+' 条/页',size)).join(''))}
   ${btn('page:'+(page-1),icon('chevron-left',15),'aux','aria-label="上一页版本" '+(page===1?'disabled':''))}
   ${Array.from({length:last},(_,i)=>btn('page:'+ (i+1),i+1,'pageNum',page===i+1?'aria-current="page"':'')).join('')}
   ${btn('page:'+(page+1),icon('chevron-right',15),'aux','aria-label="下一页版本" '+(page===last?'disabled':''))}
   <label>前往 <input id="modelJump" class="field" type="number" aria-label="跳转到页码" min="1" max="${last}" value="${page}" ${last===1?'disabled':''}> 页</label></div>`:''}</section>`;
 }

 function progress(){
  const {status,num,source,request}=state.job;
  const [title,description,action]=jobs[status];
  const failure=failures.includes(status),done=status==='done';
  const step=waiting.includes(status)?0:status==='queued'?1:done?5:['linking','failed'].includes(status)?3:2;
  const tone=failure?'fix':['unknown','retry','lost'].includes(status)?'warning':done?'positive':'neutral';
  return `<section class="sheet job modelJob"><div class="jobHead"><h1>${num?name(num):'生成模型草稿'}</h1>${tag(title,tone)}${btn('list','返回领域模型列表')}</div>
   <p>第一单元 分数除法　·　${sourceName(source)}　·　请求 ${request}</p>
   <ol>${['提交请求','排队','提炼知识与任务','关联校正','生成草稿'].map((s,i)=>`<li class="${i<step?'complete':i===step?'now':''}" ${i===step?'aria-current="step"':''}><b>${i<step?'✓':i+1}</b>${s}</li>`).join('')}</ol>
   <div class="progressInfo" role="status"><h2>${title}</h2><p>${description}</p>
   ${failure?`<small>${status==='failed'?'仅继续原执行未完成的步骤':'重新生成会发起新的请求'}，会消耗模型额度。其他版本不受影响。</small>`:''}</div>
   <div class="rowActions">${btn('advance',action,'primary')}</div></section>`;
 }
 function switchTo(dest){view=dest;render();}
 function create(){
  if(blocked()||!state.sources.length)return;
  let source=state.sources.includes(AdminDesk.origin.edition)?AdminDesk.origin.edition:state.sources[0];
  modal('生成模型草稿',`<p>从《第一单元 分数除法》提炼知识与任务。</p>
   <label class="modelSource">来源教材内容（必选）${select('modelSource','来源教材内容',state.sources.map(n=>opt(n,sourceName(n)+' · 已发布',source)).join(''))}</label>
   <p>本次生成会消耗模型额度，已有版本将保留。</p>`,'开始生成',()=>{
    if(state.key==='modelExpired'){
     state.key='';state.sources=state.sources.filter(n=>n!==source);
     return modal('来源版本已不可用',sourceName(source)+' 当前不可用。本次没有提交，也没有消耗额度。','重新选择',create);
    }
    if(state.job&&failures.includes(state.job.status))state.failed.push(state.job);
    state.job={status:'submitting',num:null,source,request:'M-'+ ++state.serial};
    state.page=1;state.scroll=0;switchTo('progress');
    timer=setTimeout(()=>{if(state.job?.status==='submitting')advance();},1300);
   });
  $('#modelSource').onchange=e=>{source=Number(e.target.value);};
 }
 function advance(){
  clearTimeout(timer);
  const j=state.job;
  if(!j)return switchTo('models');
  if(j.status==='invalid')return create();
  if(j.status==='done')return openModel(j.num);
  if(j.status==='failed')return continueJob(j);
  j.status={submitting:'queued',retry:'queued',unknown:'running',queued:'running',lost:'running',running:'linking',linking:'done'}[j.status];
  if(!j.num)j.num=++state.last;
  if(j.status==='done'){
   const v=newModel(j.num);
   v.source=j.source;versions.unshift(v);state.page=1;state.scroll=0;
  }
  if(['progress','models'].includes(view))render();
 }
 function continueJob(j){
  if(blocked()||j?.status!=='failed')return;
  modal('继续提炼'+name(j.num)+'？',`<p>${sourceName(j.source)} · 请求 ${j.request}</p>
   <p>沿用原执行，从关联校正继续。已完成的步骤会保留，继续提炼会消耗模型额度。</p>`,'继续提炼',()=>{
   if(state.job!==j){
    state.failed=state.failed.filter(v=>v!==j);
    if(state.job&&failures.includes(state.job.status))state.failed.push(state.job);
    state.job=j;
   }
   j.status='linking';switchTo('progress');
  });
 }
 function handoff(action,v){
  const toGoal=action==='goal';
  if(toGoal&&!v.published)return;
  if(toGoal)return AdminDesk.visit('targets','pinned',{model:v.num,back:'返回模型'});
  const task=view==='work'&&selected.startsWith('t')?v.tasks.find(t=>t.id===selected):null;
  const link={model:v.num,source:v.source,published:v.published,task:task?.id,taskName:task?.name,back:task?'返回任务详情':'返回模型'};
  AdminDesk.visit('anchors',v.published?'ready':'queue',link);
 }
 const labels={publish:'发布',copy:'复制',delete:'删除'};
 function confirmAction(k,v){
  if(blocked())return;
  const title=name(v.num);
  if(k==='publish'){
   if(v.published)return;
   const count=pending(v).length;
   if(count)return modal('还有 '+count+' 处待核对',title+' 完成全部核对后才能发布。','去核对',()=>openModel(v.num,{review:true}));
   const issues=modelIssues(v);
   if(issues.length)return modal('请先修正知识与任务',`<p>${title} 暂时无法发布。</p>${issues.map(text=>`<p>${esc(text)}</p>`).join('')}`,'查看知识与任务',()=>openModel(v.num));
   if(!v.anchorsReady)return modal('基准题尚未就绪',title+' 需完成独立基准题核验和迁移裁决后再发布。','查看基准题',()=>handoff('anchors',v));
  }
  if(k==='copy'&&v.legacy)return modal('历史版本无法复制',title+' 仅保留历史定义，请从已发布教材内容重新生成草稿。','生成模型草稿',create);
  if(k==='delete'&&v.num===11)return modal('暂时无法删除','学习目标「分数除法 · 计算与原理」正在使用'+title+'。请先处理该引用。');
  const text={
   publish:'发布后本版本只读，可用于创建学习目标。如需修改，请复制为新草稿。',
   copy:'将按此版本创建新草稿。原发布版保持只读，已有草稿不受影响。',
   delete:v.status?'仅移除此失败版本的记录，其他版本将保留。':'将移除此版本及其核对记录，无法撤销。来源教材内容和其他版本将保留。'
  };
  const yes={publish:'发布版本',copy:'复制为草稿',delete:v.published||v.status?'删除版本':'删除草稿'};
  const operation=labels[k]+title;
  modal(operation+'？',`<p>第一单元 分数除法 · ${sourceName(v.source)} · ${v.published?'已发布':v.status?'生成失败':'草稿'}</p><p>${text[k]}</p>`,yes[k],()=>{
   state.op={k,num:v.num,title:operation};
   switchTo('models');
   timer=setTimeout(finish,500);
  },{danger:k==='delete'});
 }
 function byNumber(num){return find(num)||[...state.failed,state.job].find(v=>v&&v.num===+num);}
 function finish(){
  if(!state.op)return;
  const {k,num,title}=state.op,v=byNumber(num);
  state.op=null;
  if(!v||(state.key==='modelConflict'&&k==='publish')){
   state.key='';state.error=name(num)+' 已由其他人修改，本次没有'+labels[k]+'。';
   return render();
  }
  if(k==='publish')v.published=true;
  else if(k==='copy'){
   const copy={...structuredClone(v),num:++state.last,published:false,anchorsReady:false};
   versions.unshift(copy);state.scroll=0;state.page=1;
   if(view==='models'&&layer.hidden)openModel(copy.num);else render();
   return toast('已从 v'+num+' 创建'+name(copy.num)+'草稿。');
  }else{
   versions=versions.filter(t=>t!==v);state.failed=state.failed.filter(t=>t!==v);
   if(state.job?.num===num)state.job=null;
   if(ctx===v){ctx=versions[0]||null;current=ctx?.num??null;}
  }
  render();toast('已'+title+'。');
 }

 function act(k,arg){
  if(k==='create')return create();
  if(k==='advance')return advance();
  if(k==='progress')return switchTo('progress');
  if(k==='resume'){
   if(state.op||state.error)return switchTo('models');
   if(state.job&&state.job.status!=='done')return switchTo('progress');
   if(state.failed.length)return act('reason',state.failed[0].num);
   return switchTo(state.job?'progress':'models');
  }
  if(k==='check'&&state.op?.lost)return finish();
  if(k==='list')return switchTo('models');
  if(k==='reload'){
   state.key='loading';state.error=null;render();
   timer=setTimeout(()=>{state.key='';if(view==='models')render();},420);
   return;
  }
  if(k==='page'){
   state.page=Number.isInteger(+arg)?+arg:1;state.scroll=0;render();
   return;
  }
  const v=byNumber(arg);
  if(!v)return toast('此模型已不可用，请重新选择。');
  if(k==='review'||k==='open')return openModel(v.num,{review:k==='review'});
  if(k==='continue')return continueJob(v);
  if(k==='reason')return modal(name(v.num)+' · 生成失败',`<p>${sourceName(v.source)} · 请求 ${v.request}</p><p>${jobs[v.status][1]}</p>`);
  if(k==='goal'||k==='anchors')return handoff(k,v);
  if(k in labels)return confirmAction(k,v);
 }
 board.addEventListener('change',e=>{
  if(e.target.id==='modelSize'){state.size=+e.target.value;act('page',1);}
  if(e.target.id==='modelJump')act('page',e.target.value);
 });
 board.addEventListener('keydown',e=>{
  if(e.key==='Enter'&&e.target.id==='modelJump'){e.preventDefault();act('page',e.target.value);}
 });
 board.addEventListener('scroll',e=>{if(e.target.matches?.('.dmVersions .versionBody'))state.scroll=e.target.scrollTop;},true);
 function html(){
  if(view==='progress'&&state.job)return progress();
  if(state.scroll)queueMicrotask(()=>{const area=$('.dmVersions .versionBody');if(area)area.scrollTop=state.scroll;});
  return list();
 }
 function importState(saved){
  if(!saved)return;
  clearTimeout(timer);state=saved;
  if(state.job?.status==='submitting')state.job.status='unknown';
  if(state.op)state.op.lost=true;
  if(state.key==='loading')state.key='modelRead';
 }
 window.V={scenes,reset,html,act,after,exportState:()=>state,importState,
  pending:()=>Number(!!state?.op?.lost||!!state?.error)+Number(['unknown','lost','retry',...failures].includes(state?.job?.status))+(state?.failed.length||0)};
})();
