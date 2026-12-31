let job=null,modalCallback=null,opener=null,versionPage=1,pageSize=10;
const note=(title,description,action='')=>`<section class="sheet blank"><div class="marker">${icon('book-open',28)}</div><h1>${title}</h1><p>${description}</p>${action}</section>`;
const draftNum=()=>Math.max(0,...versions.map(v=>v.num))+1;
function otherPage(){
 if(view==='versions')return versionsPage();
 if(view==='unbound')return note('尚未绑定教材','请先在教材原件中导入原页，再创建教材内容。',button('nav:教材原件','前往教材原件','aux'));
 if(view==='empty')return note('尚未生成教材内容','《第一单元　分数除法》共 9 页原件。解析完成后可逐页核对教材内容。',button('create','创建教材内容','primary'));
 const [heading,detail]=jobs[view];
 const finished=view==='finished',failed=view==='failed',waiting=['submitting','unknown','queryFail','retryable'].includes(view);
 const progress=finished?4:waiting?0:view==='queued'?1:2;
 const next={submitting:'查看提交结果',unknown:'核对原请求',queryFail:'继续核对原请求',retryable:'重试原请求',queued:'更新进度',parsing:'更新进度',disconnected:'重新连接',failed:'重新解析',finished:'打开草稿'};
 const stage=failed?'fix':['unknown','queryFail','retryable','disconnected'].includes(view)?'warning':finished?'positive':'neutral';
 return `<section class="sheet job">
 <div class="jobHead"><h1>第一单元　分数除法</h1>${tag(heading,stage)}${button('versions','查看教材内容')}</div>
 <p>9 页原件　·　请求 J-${String(jobSerial).padStart(3,'0')} ${finished?'　·　教材内容 v'+jobVersion:''}</p>
 <ol>${['提交请求','排队','解析教材','生成草稿'].map((s,i)=>`<li class="${i<progress?'complete':i===progress?'now':''}"><b>${i<progress?'✓':i+1}</b>${s}</li>`).join('')}</ol>
 <div class="progressInfo" role="status"><h2>${heading}</h2><p>${detail}</p>
 ${progress>=2&&!failed?`<progress max="9" value="${finished?9:5}"></progress>`:''}
 ${failed?'<small>之前的教材内容不受影响。重新解析会创建新请求并消耗额度。</small>':''}</div>
 <div class="rowActions">${button('advance',next[view],failed?'aux':'primary')}${versions.length&&!finished?button('open:'+versions[0].num,'查看现有版本'):''}</div>
 </section>`;
}
function versionsPage(){
 const running=job&&!['failed','finished'].includes(job);
 versionPage=Math.max(1,Math.min(versionPage,Math.ceil(versions.length/pageSize)));
 return `<section class="sheet versionList">
 <div class="panelTop"><h2>教材内容版本</h2><small>第一单元　分数除法 · 9 页原件</small><span></span>${button('create','创建教材内容','primary',running?'disabled':'')}</div>
 ${job?`<div class="notice">${jobs[job][0]}${button('job',job==='finished'?'查看结果':'查看解析状态')}</div>`:''}
 <div class="versionBody"><table><thead><tr><th>教材内容</th><th>状态</th><th>核对进度</th><th>操作</th></tr></thead><tbody>
 ${versions.slice((versionPage-1)*pageSize,versionPage*pageSize).map(v=>{
 const cnt=pending(v).length;
 return `<tr><td>${button('open:'+v.num,'教材内容 v'+v.num)}</td><td>${tag(v.published?'已发布':'草稿',v.published?'positive':'neutral')}</td>
 <td>${cnt?button('review:'+v.num,'待核对 '+cnt):v.nodes.length?'已核对':'暂无内容'}</td>
 <td><div class="rowActions">${v.published?button('copy:'+v.num,'复制为草稿'):button('publish:'+v.num,'发布')+button('drop:'+v.num,'删除','danger')}</div></td></tr>`;
 }).join('')}</tbody></table>${versions.length?'':'<p>暂无教材内容版本</p>'}</div>
 <div class="pageFoot"><small>共 ${versions.length} 条</small>${select('size','每页数量',[10,20,50,100].map(s=>opt(s,s+' 条/页',pageSize)).join(''))}
 ${button('backList',icon('chevron-left',15),'aux','aria-label="上一页版本" '+(versionPage===1?'disabled':''))}${versionPage}${button('nextList',icon('chevron-right',15),'aux','aria-label="下一页版本" '+(versionPage*pageSize>=versions.length?'disabled':''))}前往 <input id="jump" class="field" type="number" aria-label="跳转到页码" min="1" max="${Math.max(1,Math.ceil(versions.length/pageSize))}" value="${versionPage}" ${versions.length<=pageSize?'disabled':''}> 页</div></section>`;
}
function changeView(dest){
 remember();focused=false;view=dest;render();
}
function goVersion(v,first=false){
 if(v!==ctx)chooseVersion(v);
 if(first&&pending(v).length){locate(pending(v)[0].id);filter=true;expanded=new Set(ctx.nodes.map(n=>n.id));records=false;tab='tree';}
 view='parse';render(first||!scrolls.tree);
}
function createDialog(){
 if(job&&!['finished','failed'].includes(job))return changeView(job);
 modal('创建教材内容','<p>将解析《第一单元　分数除法》的全部 9 页原件，生成新的教材内容草稿。</p><p>本次生成会消耗模型额度，已有版本将保留。</p>','开始生成',()=>{
  jobSerial++;jobVersion=null;job='submitting';changeView(job);
  requestTimer=setTimeout(()=>{job='queued';if(view==='submitting')changeView(job);else if(view==='versions')render();},1300);
 });
}
function advance(){
 clearTimeout(requestTimer);
 if(view==='failed')return createDialog();
 if(view==='finished')return goVersion(versions.find(v=>v.num===jobVersion),true);
 job={queryFail:'unknown',retryable:'queued',unknown:'parsing',submitting:'queued',disconnected:'parsing',queued:'parsing',parsing:'finished'}[view];
 if(job==='finished'){const v=newVersion(draftNum());jobVersion=v.num;versions.unshift(v);chooseVersion(v);}
 changeView(job);
}
function versionAction(action,num){
 const v=versions.find(t=>t.num===+num);
 if(action==='open'||action==='review')return goVersion(v,action==='review');
 const label='教材内容 v'+num;
 if(action==='drop')return modal('删除'+label+'？','仅删除此草稿及它的核对记录。已发布版本和教材原件会保留。','删除草稿',()=>{
  versions=versions.filter(t=>t!==v);if(v===ctx&&versions.length)chooseVersion(versions[0]);if(v.num===jobVersion){job=null;jobVersion=null;}
  render();toast('已删除'+label+'。');
 },{danger:true});
 if(action==='copy')return modal('复制'+label+'？','复制为可编辑的新草稿。当前发布版保持只读。','复制为草稿',()=>{
  const copy={...structuredClone(v),num:draftNum(),published:false};versions.unshift(copy);goVersion(copy);toast('已创建教材内容 v'+copy.num+' 草稿。');
 });
 if(!v.nodes.length)return modal('暂时无法发布','此版本没有内容，需先生成可用的教材内容。');
 if(pending(v).length)return modal('还有 '+pending(v).length+' 处待核对',label+' 需完成全部核对后再发布。','去核对',()=>goVersion(v,true));
 modal('发布'+label+'？','发布后此版本只读，可用于领域模型提炼。需要再修改时可复制为新草稿。','发布版本',()=>{v.published=true;render();toast(label+' 已发布。');});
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
 if(busy)return toast('正在保存，请稍候。');
 function leave(){
  if(editing)page=originalPage;
  editing=null;adjusting=false;saveError=false;delete scrolls.edit;
  fn();
 }
 if(dirty())modal('放弃尚未保存的修改？','离开后，本次对节点文字和截图的修改将丢失。已保存的教材内容会保留。','放弃并离开',leave,{no:'继续编辑',danger:true});
 else leave();
}
function details(){
 const n=picked(),children=kids(selected);
 const tools=!ctx.published?`<div class="rowActions">${selected?button('edit','编辑节点')+button('delete','删除节点','danger'):''}${button('add','新增节点')}</div>`:'';
 modal('节点详情',`<small>教材内容 v${current} · ${pages(n)} · ${kindNames[n.kind]}${ctx.published?' · 已发布，只读':''}</small>
 <h2>${esc(name(n))}</h2>${tools}<h3>结构化原文</h3>${structure(n)}${n.data?'<p>'+esc(n.data)+'</p>':''}
 <h3>节点截图</h3>${preview(n)}${button('compare','对照原页')}
 ${children.length?'<h3>下级内容</h3>'+children.map(ch=>`<div class="child">${button('node:'+ch.id,esc(name(ch))+icon('chevron-right',14))}${ch.box?preview(ch):''}</div>`).join(''):''}`,null,null,{drawer:true});
}
function removeNode(){
 const n=picked(),ids=new Set([selected]);
 for(const id of ids)kids(id).forEach(k=>ids.add(k.id));
 const count=ids.size-1;
 if(ids.has(84)||ctx.checks.some(c=>ids.has(c.id)))return modal('无法删除此节点',`<b>${esc(name(n))}</b><p>${ids.has(84)?'所选内容中有练习仍被课程题库引用。':'所选内容关联原文核对记录。'}请保留原节点，可在编辑中修正内容。</p>`);
 
 modal('删除内容节点？',`将从教材内容 v${current} 删除“${esc(name(n))}”${count?'及其 '+count+' 个下级节点':''}。教材原件和其他版本不受影响。`,'删除节点',()=>{
  if(deleteError){deleteError=false;return modal('删除失败','本次未删除节点，原内容仍保留。','重试删除',removeNode,{danger:true});}
  ctx.nodes=ctx.nodes.filter(t=>!ids.has(t.id));editing=null;locate(n.parent);filter=false;render(true);toast('节点已删除。');
 },{danger:true});
}
function saveNode(){
 if(busy||!connected||adjusting)return;
 const n=editing;
 function invalid(id,msg){
  $('#formError').hidden=true;
  if(id==='#dataField')$('#structurePanel').open=true;
  const el=$(id);
  document.querySelectorAll('.fieldError').forEach(e=>e.remove());
  el.insertAdjacentHTML('afterend',`<span class="fieldError" role="alert" id="field-error">${msg}</span>`);
  el.setAttribute('aria-invalid','true');el.setAttribute('aria-describedby','field-error');el.focus();el.closest('label').scrollIntoView({block:'nearest'});
 }
 if(!n.name.trim()&&n.text.trim().length>26)return invalid('#shortTitle','正文超过 26 字，请填写目录短标题。');
 if(!n.name.trim()&&!n.text.trim()&&!n.box&&!n.data.trim())return invalid('#bodyText','请填写正文、目录短标题，或添加原图。');
 if(n.data.trim()){
  try{const value=JSON.parse(n.data);if(!value||typeof value!=='object'||Array.isArray(value))throw Error();}
  catch{return invalid('#dataField','请输入有效的 JSON 对象。');}
 }
 if(!dirty()&&n.mode==='edit'&&review()&&!review().result&&!review().missing)return invalid('#shortTitle','还没有修改。原内容无误时，请返回并标记原内容正确。');
 const parent=n.mode==='edit'?find(n.parent):n.place==='child'?picked():find(picked().parent);
 if(!n.pages.every(p=>parent.pages.includes(p)))return invalid('#origin','来源页超出上级范围，需在'+pages(parent)+'内。');
 if(['section','chapter'].includes(n.kind)&&!['book','unit','chapter'].includes(parent.kind))return invalid('#kind','章、节不能放在该节点下，请更换类型。');
 if(n.mode!=='edit'&&n.kind==='subquestion'&&!['example','exercise','group'].includes(parent.kind))return invalid('#kind','小问应添加到例题或练习下面。');
 busy=true;$('#formError').hidden=true;$('.editBody').inert=true;
 const save=$('[data-act="save"]');save.disabled=true;save.textContent='正在保存…';
 saveTimer=setTimeout(()=>{
  busy=false;
  if(failOnce){
   failOnce=false;saveError=true;$('.editBody').inert=false;
   const failure=$('#formError');failure.hidden=false;failure.textContent='保存失败，修改仍保留在本页。请重试。';
   const retry=$('[data-act="save"]');retry.disabled=false;retry.textContent='重试保存';retry.focus({preventScroll:true});return;
  }
  const c=review();
  if(!roleAllowed(n.kind))n.role='';
  if(n.mode==='edit'){Object.assign(picked(),n);}
  else{
   n.parent=parent.id;n.seq=kids(parent.id).length+1;
   if(n.mode==='supplement'||n.place==='sibling'){n.seq=n.mode==='supplement'?2:picked().seq+1;kids(parent.id).filter(t=>t.seq>=n.seq).forEach(t=>t.seq++);}
   ctx.nodes.push(n);
  }
  const close=c&&!c.result&&(n.mode==='supplement'||n.mode==='edit'&&!c.missing);
  if(close){
   c.result=n.mode==='supplement'?'已补录':'已修正';c.missing=false;
   c.note=`教材内容 v${current} · 已保存“${n.name}”。`;
   if(n.mode==='supplement')c.id=n.id;
  }
  editing=null;saveError=false;records=!!close;filter=false;locate(n.id);render(true);toast(close?'节点已保存，核对记录已更新。':'节点已保存。');
 },480);
}
