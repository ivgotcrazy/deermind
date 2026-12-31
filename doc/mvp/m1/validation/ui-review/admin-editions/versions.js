// 评审预设分开演示解析请求、可用版本和版本操作回执。
const versionScenes={
 noOriginal:'尚未导入原件',versionRead:'版本列表读取失败',versionLoad:'正在读取版本',versionsLong:'长列表 · 13 个版本',versionOld:'新旧草稿并存',
 publishReady:'发布教材内容',publishBlocked:'待核对 · 暂不能发布',publishConflict:'确认发布时版本变化',
 versionCopy:'复制已发布版本',versionDrop:'删除草稿',versionUsed:'发布版仍被模型使用',versionFail:'删除失败 · 版本保留',versionLost:'复制结果待核对',
 extractionRetry:'领域模型 · 技术故障后继续提炼'
};
scenarios['版本操作与恢复']=versionScenes;
let versionState;
const requestName=()=> 'J-'+String(jobSerial).padStart(3,'0');
const runningJob=()=>!!job&&!['failed','finished'].includes(job);
const isEditionView=()=>view==='versions';
function editionMenu(){return view==='extractionRetry'?'领域模型':isEditionView()?'教材内容':'教材解析';}
function resetVersions(key){
 versionState={load:'',extra:[],last:0,operation:null,issue:null,run:'failed',used:0,flag:key};
 if(key in versionScenes)view=key==='extractionRetry'?key:'versions';
 if(['versionRead','versionLoad','noOriginal'].includes(key)){versionState.load=key;versions=[];}
 if(key==='versionsLong')for(let n=5;n<=15;n++)versions.unshift(newVersion(n,true));
 if(key==='versionOld')versions.push(newVersion(2));
 if(['publishReady','publishConflict'].includes(key)){
  const done=newVersion(4,true);done.published=false;versions[0]=done;chooseVersion(done);
 }
 if(key==='versionUsed')versionState.used=3;
 if(key==='versionLost')versionState.operation={action:'copy',num:3,state:'lost'};
 versionState.last=Math.max(0,...versions.map(v=>v.num));
 if(['queued','parsing','disconnected','failed'].includes(job))jobVersion=++versionState.last;
}
function showVersionDialog(key){
 const command={publishReady:'publish:4',publishBlocked:'publish:4',publishConflict:'publish:4',versionCopy:'copy:3',versionDrop:'drop:4',versionUsed:'drop:3',versionFail:'drop:4'}[key];
 if(command)versionAction(...command.split(':'));
}
window.exportVersionState=()=>({versionState,versionPage,pageSize});
window.importVersionState=data=>{
 if(!data?.versionState)return;
 ({versionState,versionPage,pageSize}=data);
 if(versionState.operation)versionState.operation.state='lost';
};
function changeView(dest){
 if(dest==='versions'&&view!=='versions')versionState.backToProgress=!!jobs[view];
 remember();focused=false;
 if(dest==='versions'&&scene==='unbound')dest='unbound';
 view=dest;render();
}
function goVersion(v,first=false){
 problem=null;
 if(!v)return toast('该版本已不可用，请返回教材内容重新选择。');
 if(v!==ctx)chooseVersion(v);
 if(first&&pending(v).length){locate(pending(v)[0].id);filter=true;expanded=new Set(ctx.nodes.map(n=>n.id));records=false;tab='tree';}
 view='parse';render(first||!scrolls.tree);
}
function availability(){
 const [title,body]=versionState.load==='versionLoad'?['正在读取教材内容…','正在核对原件和版本列表。']:versionState.load==='versionRead'?['暂时无法读取版本列表','请检查网络后重试。']:['尚未导入教材原件','请先到「教材原件」导入文件，再创建教材内容。'];
 const action=versionState.load==='noOriginal'?button('nav:教材原件','前往教材原件','aux'):versionState.load==='versionRead'?vButton('reload','重新读取','aux'):'';
 return `<section class="sheet versionList"><div class="panelTop"><h2>教材内容版本</h2><span></span>${button('create','创建教材内容','primary','disabled')}</div>
 <div class="emptyVersions" role="status"><h2>${title}</h2><p>${body}</p>${action}</div></section>`;
}
const vButton=(id,label,cls='link',attr='')=>`<button type="button" data-v="${id}" class="${cls}" ${attr}>${label}</button>`;
function versionsPage(){
 if(versionState.load)return availability();
 const {operation,extra,issue}=versionState;
 const lock=runningJob()||!!operation||!!issue;
 const rows=[...versions,...extra];
 if(job&&job!=='finished')rows.push({num:jobVersion,job,request:requestName()});
 rows.sort((a,b)=>(b.num??Infinity)-(a.num??Infinity));
 const count=rows.length,last=Math.max(1,Math.ceil(count/pageSize));
 versionPage=Math.max(1,Math.min(versionPage,last));
 const notices=[];
 if(job&&job!=='failed')notices.push(`${requestName()}　${jobs[job][0]}${jobVersion?' · 教材内容 v'+jobVersion:''}${button('job',job==='finished'?'查看结果':'查看解析状态')}`);
 if(operation){
  const op=opText[operation.action]+'教材内容 v'+operation.num;
  notices.push(operation.state==='lost'?`${op}的结果待核对。请先查询原请求。${vButton('receipt','核对原请求')}`:`正在${operation.state==='checking'?'核对原请求':op}…`);
 }
 if(issue)notices.push(`${esc(issue.text)}${vButton('resolve',issue.retry?'重新确认':'刷新版本')}`);
 return `<section class="sheet versionList">
 <div class="panelTop"><h2>教材内容版本</h2><small>第一单元 分数除法 · 9 页原件</small><span></span>${button('create','创建教材内容','primary',lock?'disabled':'')}</div>
 ${notices.map(s=>`<div role="status" class="notice ${issue||operation?.state==='lost'||jobTask()?'warn':''}">${s}</div>`).join('')}
 <div class="versionBody"><table aria-label="教材内容版本"><thead><tr><th>名称与版本</th>${tall()?'':'<th>原件</th>'}<th>状态</th><th>核对进度</th>${tall()?'':'<th>创建时间</th>'}<th>操作</th></tr></thead><tbody>
 ${rows.slice((versionPage-1)*pageSize,versionPage*pageSize).map(v=>versionRow(v,lock)).join('')}</tbody></table>
 ${count?'':'<div class="emptyVersions"><h2>尚未生成教材内容</h2><p>创建教材内容后，可在这里查看进度、核对和发布。</p></div>'}</div>
 ${count?`<div class="pageFoot"><small>共 ${count} 条</small>${select('size','每页数量',[10,20,50,100].map(s=>opt(s,s+' 条/页',pageSize)).join(''))}
 ${button('backList',icon('chevron-left',15),'aux','aria-label="上一页版本" '+(versionPage===1?'disabled':''))}
 ${Array.from({length:last},(_,i)=>vButton('page:'+ (i+1),i+1,'pageNum',versionPage===i+1?'aria-current="page"':'')).join('')}
 ${button('nextList',icon('chevron-right',15),'aux','aria-label="下一页版本" '+(versionPage===last?'disabled':''))}
 <label>前往 <input id="jump" class="field" type="number" aria-label="跳转到页码" min="1" max="${last}" value="${versionPage}" ${last===1?'disabled':''}> 页</label></div>`:''}</section>`;
}
function versionRow(v,locked){
 const cnt=v.job?0:pending(v).length,n=v.num;
 const active=v.job&&v.request===requestName(),failed=v.job==='failed',isNew=v.job&&!n;
 const status=v.job?tag(failed?'解析失败':isNew?(v.job==='submitting'?'正在提交':'提交待核对'):v.job==='queued'?'排队中':v.job==='disconnected'?'进度中断':'解析中',failed?'fix':v.job==='parsing'?'neutral':'warning'):tag(v.published?'已发布':'草稿',v.published?'positive':'neutral');
 const date=isNew?'—':'2026-12-'+String(Math.min(30,18+Math.floor(n/2))).padStart(2,'0')+(n%2?' 15:30':' 10:30');
 const name=isNew?'教材内容创建请求':'教材内容 v'+n;
 const amount=isNew?'—':'9 份';
 const blocked=locked?'disabled':'';
 return `<tr data-version="${n??'new'}"><td>${v.job?name:button('open:'+n,name)}
 ${tall()&&!isNew?`<small>${amount}原件 · ${date}</small>`:''}${v.job?`<small>${v.request}</small>`:''}</td>
 ${tall()?'':`<td>${amount}</td>`}<td>${status}</td>
 <td>${v.job?'—':cnt?button('review:'+n,'待核对 '+cnt):v.nodes.length?'已核对':'暂无内容'}</td>
 ${tall()?'':`<td>${date}</td>`}<td><div class="rowActions">
 ${v.job?(active?button('job',failed?'查看原因':'查看进度'):vButton('reason','查看原因')):
 v.published?button('extract:'+n,'提炼模型','link',blocked)+button('copy:'+n,'复制为草稿','link',blocked):button('publish:'+n,'发布','link',blocked)}
 ${!v.job||failed?button('drop:'+n,'删除','danger',blocked):''}
 </div></td></tr>`;
}

const opText={publish:'发布',copy:'复制',drop:'删除'};
function versionByNumber(num){
 if(job==='failed'&&num===jobVersion)return {num,job};
 return [...versions,...versionState.extra].find(t=>t.num===num);
}
function versionAction(action,num){
 num=+num;
 const v=versionByNumber(num);
 if(!v)return changeView('versions');
 if(['open','review'].includes(action))return goVersion(v,action==='review');
 if(runningJob()||versionState.operation||versionState.issue)return;
 const label='教材内容 v'+num;
 if(action==='publish'){
  if(!v.nodes.length)return modal('暂时无法发布',label+' 没有内容，需先生成可用的教材内容。');
  if(pending(v).length)return modal('还有 '+pending(v).length+' 处待核对',label+' 需完成全部核对后再发布。','去核对',()=>goVersion(v,true));
 }
 if(action==='drop'&&lostDecision?.version===num)return modal('先核对提交结果',label+' 有一条原文核对提交尚未确认。','去核对',returnToCheck);
 if(action==='drop'&&versionState.used===num)return modal('暂时无法删除',`领域模型 v12 正在使用${label}。请先处理相关引用。`);
 const object=`<p>第一单元 分数除法 · ${label} · ${v.published?'已发布':v.job?'解析失败':'草稿'}</p>`;
 const description={
  publish:'发布后本版本只读，可用于提炼领域模型。如需修改，可复制为新草稿。',
  copy:'将按此版本创建独立草稿。原发布版保持只读，已有草稿不受影响。',
  drop:v.job?'仅移除此失败版本的记录。教材原件和其他版本会保留。':`此版本${v.published?'已发布，':''}及其核对记录将从列表移除。教材原件和其他版本会保留。`
 };
 const yes={drop:v.job||v.published?'删除版本':'删除草稿',copy:'复制为草稿',publish:'发布版本'};
 modal(`${opText[action]}${label}？`,object+'<p>'+description[action]+'</p>',yes[action],()=>performVersionAction(action,num),{danger:action==='drop'});
}
function performVersionAction(action,num,checking=false){
 if(versionState.operation&&!checking)return;
 versionState.issue=null;
 versionState.operation={action,num,state:checking?'checking':'working'};
 render();
 requestTimer=setTimeout(()=>{
  const v=versionByNumber(num),flag=versionState.flag;
  versionState.operation=null;
  if(!v)return render();
  if((flag==='publishConflict'&&action==='publish')||(flag==='versionFail'&&action==='drop')){
   versionState.flag='';
   versionState.issue={action,num,retry:action==='drop',text:action==='publish'?`教材内容 v${num} 已由其他人修改。本次没有发布。`:`未能删除教材内容 v${num}。原版本仍保留。`};
   return render();
  }
  let msg;
  if(action==='drop'){
   versions=versions.filter(t=>t!==v);versionState.extra=versionState.extra.filter(t=>t!==v);
   if(num===jobVersion){job=null;jobVersion=null;}
   if(v===ctx&&versions.length)chooseVersion(versions[0]);
   msg='已删除教材内容 v'+num+'。';
  }else if(action==='copy'){
   const copy={...structuredClone(v),num:++versionState.last,published:false};
   versions.unshift(copy);versionPage=1;
   msg='已从 v'+num+' 创建教材内容 v'+copy.num+' 草稿。';
   if(view==='versions'&&layer.hidden)goVersion(copy);
  }else{
   v.published=true;
   if(job==='finished'&&num===jobVersion){job=null;jobVersion=null;}
   msg='教材内容 v'+num+' 已发布。';
  }
  render();toast(msg);
 },500);
}
function extractionProgress(){
 const state=versionState.run;
 const [title,detail,cta]={
  failed:['提炼中断','上次执行因网络故障中断。可沿用原执行继续提炼，已完成的步骤将保留。','继续提炼'],
  running:['正在提炼','已从原执行继续，正在关联知识与任务。','更新进度'],
  done:['草稿已生成','领域模型 v12 已完成提炼，可在领域模型列表查阅。','查看结果']
 }[state];
 return `<section class="sheet job"><div class="jobHead"><h1>领域模型 v12</h1>${tag(title,state==='failed'?'warning':state==='done'?'positive':'neutral')}${button('versions','查看教材内容')}</div>
 <p>第一单元 分数除法 · 教材内容 v3　　执行 E-012</p>
 <ol>${['读取教材','提炼知识与任务','关联校正','生成草稿'].map((s,i)=>`<li class="${i<2||state==='done'?'complete':i===2?'now':''}"><b>${i<2||state==='done'?'✓':i+1}</b>${s}</li>`).join('')}</ol>
 <div class="progressInfo" role="status"><h2>${title}</h2><p>${detail}</p></div>${vButton('resume',cta,'primary')}</section>`;
}
board.addEventListener('click',e=>{
 const trigger=e.target.closest('[data-v]');
 if(!trigger)return;
 const [id,arg]=trigger.dataset.v.split(':');
 if(id==='resume'){
  if(versionState.run==='done')return modal('领域模型 v12 · 草稿','来源为已发布的教材内容 v3。本次演示到生成结果，后续模型核对在领域模型批次评审。');
  versionState.run=versionState.run==='failed'?'running':'done';
 }
 if(id==='reason')return modal('教材解析失败','此前解析因模型额度不足中断。此版本未生成可用草稿。');
 if(id==='reload'){
  versionState.load='';versions=[newVersion(4),newVersion(3,true)];chooseVersion(versions[0]);versionState.last=4;
 }
 if(id==='resolve'){
  const issue=versionState.issue;
  versionState.issue=null;
  if(issue.retry){render();return versionAction(issue.action,issue.num);}
  const v=versionByNumber(issue.num);
  if(v&&!pending(v).length)delete v.checks[0].result;
 }
 if(id==='receipt'){
  const op=versionState.operation;
  return performVersionAction(op.action,op.num,true);
 }
 if(id==='page')versionPage=Number(arg);
 render();
 if(id==='page')$('.pageNum[aria-current]')?.focus({preventScroll:true});
});
