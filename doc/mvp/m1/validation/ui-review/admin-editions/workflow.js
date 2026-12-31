let job=null,modalCallback=null,opener=null,versionPage=1,pageSize=10;
const note=(title,description,action='')=>`<section class="sheet blank"><div class="marker">${icon('book-open',28)}</div><h1>${title}</h1><p>${description}</p>${action}</section>`;
function otherPage(){
 if(view==='versions')return versionsPage();
 if(view==='extractionRetry')return extractionProgress();
 if(view==='empty'&&versionState.load)return availability();
 if(view==='unbound')return note('尚未绑定教材','请先在教材原件中导入原页，再创建教材内容。',button('nav:教材原件','前往教材原件','aux'));
 if(view==='empty')return note('尚未生成教材内容','《第一单元　分数除法》共 9 页原件。解析完成后可逐页核对教材内容。',button('create','创建教材内容','primary'));
 const [heading,detail]=jobs[view];
 const finished=view==='finished',failed=view==='failed',waiting=['submitting','unknown','queryFail','retryable'].includes(view);
 const progress=finished?4:waiting?0:view==='queued'?1:2;
 const next={submitting:'查看提交结果',unknown:'核对原请求',queryFail:'继续核对原请求',retryable:'重试原请求',queued:'更新进度',parsing:'更新进度',disconnected:'重新连接',failed:'重新解析',finished:'打开草稿'};
 const stage=failed?'fix':['unknown','queryFail','retryable','disconnected'].includes(view)?'warning':finished?'positive':'neutral';
 return `<section class="sheet job">
 <div class="jobHead"><h1>第一单元　分数除法</h1>${tag(heading,stage)}${button('versions','查看教材内容')}</div>
 <p>9 页原件　·　请求 J-${String(jobSerial).padStart(3,'0')} ${jobVersion?'　·　教材内容 v'+jobVersion:''}</p>
 <ol>${['提交请求','排队','解析教材','生成草稿'].map((s,i)=>`<li class="${i<progress?'complete':i===progress?'now':''}"><b>${i<progress?'✓':i+1}</b>${s}</li>`).join('')}</ol>
 <div class="progressInfo" role="status"><h2>${heading}</h2><p>${detail}</p>
 ${progress>=2&&!failed?`<progress max="9" value="${finished?9:5}"></progress>`:''}
 ${failed?'<small>之前的教材内容不受影响。重新解析会创建新请求并消耗额度。</small>':''}</div>
 <div class="rowActions">${button('advance',next[view],failed?'aux':'primary')}${versions.length&&!finished?button('open:'+versions[0].num,'查看现有版本'):''}</div>
 </section>`;
}
function createDialog(){
 if(versionState.operation)return changeView('versions');
 if(runningJob())return changeView(job);
 modal('创建教材内容','<p>将解析《第一单元　分数除法》的全部 9 页原件，生成新的教材内容草稿。</p><p>本次生成会消耗模型额度，已有版本将保留。</p>','开始生成',()=>{
  if(job==='failed')versionState.extra.push({job,request:requestName(),num:jobVersion});
  versionPage=1;jobSerial++;jobVersion=null;job='submitting';changeView(job);
  requestTimer=setTimeout(()=>{job='queued';jobVersion=++versionState.last;if(view==='submitting')changeView(job);else if(view==='versions')render();},1300);
 });
}
function advance(){
 clearTimeout(requestTimer);
 if(view==='failed')return createDialog();
 if(view==='finished')return goVersion(versions.find(v=>v.num===jobVersion),true);
 job={queryFail:'unknown',retryable:'queued',unknown:'parsing',submitting:'queued',disconnected:'parsing',queued:'parsing',parsing:'finished'}[view];
 if(['queued','parsing','finished'].includes(job)&&!jobVersion)jobVersion=++versionState.last;
 if(job==='finished'){const v=newVersion(jobVersion);versions.unshift(v);chooseVersion(v);}
 changeView(job);
}
function toast(text){
 clearTimeout(toastTimer);const el=$('#toast');el.textContent=text;el.hidden=false;toastTimer=setTimeout(()=>el.hidden=true,2600);
}
function dismiss(restore=true){
 layer.hidden=true;layer.replaceChildren();appRoot.inert=false;$('#review').inert=false;modalCallback=null;
 if(restore&&opener?.isConnected)opener.focus({preventScroll:true});
 opener=null;
}
function modal(title,body,yes,fn,options={}){
 if(layer.hidden)opener=document.activeElement;
 appRoot.inert=true;$('#review').inert=true;layer.hidden=false;modalCallback=fn;
 layer.className=options.drawer?'drawer':options.nav?'mobileNav':'';
 const close=button('close',icon('x'),'closeX','aria-label="关闭"');
 layer.innerHTML=`<section role="dialog" aria-modal="true" aria-label="${esc(title)}">${options.nav?close+side():
 `<div class="modalTitle"><h2>${esc(title)}</h2>${close}</div><div class="modalBody">${body}</div>
 <div class="modalFoot">${button('close',options.no||(yes?'取消':'关闭'),'aux','id="safe"')}${yes?button('yes',yes,options.danger?'redBtn':'primary'):''}</div>`}</section>`;
 ($('#safe')||$('.closeX')).focus({preventScroll:true});
}
function guard(fn){
 if(versionState.operation&&versionState.operation.state!=='lost')return toast('正在处理版本操作，请稍候。');
 if(busy)return toast('正在保存，请稍候。');
 function leave(){
  if(editing)page=originalPage;
  editing=null;adjusting=false;saveError=false;delete scrolls.edit;
  fn();
 }
 if(dirty())modal('放弃尚未保存的修改？','离开后，本次对节点文字和截图的修改将丢失。已保存的教材内容会保留。','放弃并离开',leave,{no:'继续编辑',danger:true});
 else leave();
}
