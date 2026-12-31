Object.assign(scenarios,{
 'A22 · 节点详情':{detail:'原题与题内图',detailFold:'题干原图与小问',detailText:'无图的原文',detailRead:'已发布 · 只读原文',detailError:'节点截图读取失败'},
 'A23 · 节点编辑':{edit:'编辑节点',addChild:'新增下级',addSibling:'新增同级',supplement:'补录缺漏',badData:'结构化内容错误',multiEdit:'多页与下级范围'},
 'A24 · 选区调整':{cropError:'选区原页读取失败',cropMulti:'多来源页框选',cropClear:'清除选区 · 可撤销'},
 'A25 · 删除节点':{deleteTree:'删除节点和下级',deleteLeaf:'删除单个节点',deleteCheck:'关联核对记录'}
});
let previewUnavailable,structureOpen;
const awaitingNode=id=>ctx.checks.some(c=>c.id===id&&waiting(c));
window.showNodeScene=key=>{
 previewUnavailable=key==='detailError';
 const root={detail:84,detailRead:84,detailError:84,detailFold:14,detailText:35,edit:37,badData:37,addChild:84,addSibling:35,supplement:86,multiEdit:126,cropMulti:126,cropError:37,cropClear:37,deleteTree:14,deleteLeaf:73,deleteCheck:72}[key];
 if(!root)return;
 if(key==='detailRead')chooseVersion(versions.find(v=>v.published),root);
 locate(root);
 if([84,37].includes(root))find(37).data=JSON.stringify({'图中标注':{'妈妈':'？cm','聪聪':'150 cm'}},null,2);
 render(true);
 if(key.startsWith('detail'))return details();
 if(key.startsWith('delete'))return removeNode();
 if(key.startsWith('crop')){
  broken=key==='cropError';
  begin('edit');adjust('adjust');
  if(key==='cropClear')cropTool.clear();
  return;
 }
 begin(({addChild:'add',addSibling:'sibling',supplement:'supplement'})[key]||'edit');
 if(key==='badData'){editing.data='["妈妈","聪聪"]';$('#dataField').value=editing.data;syncForm();saveNode();}
};

function begin(mode,paint=true){
 const n=picked();
 if(!n||ctx.published||mode==='edit'&&!n.id)return;
 if(awaitingNode(n.id))return toast('请先核对本次提交的结果。');
 remember();delete scrolls.edit;structureOpen=false;
 originalPage=page;
 const adding=mode!=='edit',source=n.pages.includes(page)?page:n.pages[0];
 editing=adding?{id:Math.max(...ctx.nodes.map(n=>n.id))+1,kind:mode==='supplement'?'subquestion':'paragraph',name:'',text:'',pages:[source],clipPage:source,box:null,role:'',place:mode==='sibling'?'sibling':'child',mode}:
 {...structuredClone(n),name:n.name||'',text:n.text||'',role:n.role||'',mode};
 editing.data??='';editing.clipPage??=source;page=editing.clipPage;
 original=structuredClone(editing);adjusting=false;tab='tree';saveError=false;
 if(paint){render(true);$('#shortTitle').focus({preventScroll:true});}
}
const nodeParent=n=>n.mode==='edit'?find(n.parent):n.place==='child'?picked():find(picked().parent);
function correction(n){
 const c=review();
 return c&&!c.result&&(n.mode==='supplement'||n.mode==='edit'&&!c.missing)?c:null;
}
function sourceChoices(){
 const n=editing,available=nodeParent(n).pages;
 const required=new Set(n.mode==='edit'?kids(n.id).flatMap(k=>k.pages):[]);
 const choices=bookPages.map(p=>{
  const locked=required.has(p)||!available.includes(p);
  return `<label><input type="checkbox" value="${p}" ${n.pages.includes(p)?'checked':''} ${locked?'disabled':''}>第 ${p} 页</label>`;
 }).join('');
 modal('选择来源页',`<p>可选范围为上级节点的${pages(nodeParent(n))}。${required.size?'下级内容用到的页须保留。':''}</p>
 <div id="sourceChoices">${choices}</div><div id="pickHint" role="status"></div>`,'确认选择',()=>{
  remember();n.pages=chosen;
  if(!chosen.includes(n.clipPage)){n.box=null;n.clipPage=chosen[0];}
  page=n.clipPage;render(true);$('#origin').focus({preventScroll:true});
 });
 let chosen;
 const update=()=>{
  chosen=[...layer.querySelectorAll('input:checked')].map(i=>+i.value);
  $('#pickHint').textContent=!chosen.length?'请至少选择一页。':n.box&&!chosen.includes(n.clipPage)?'原截图来自第 '+n.clipPage+' 页。确认后将清除本次修改中的截图。':'已选 '+chosen.length+' 页';
  $('[data-act="yes"]').disabled=!chosen.length;
 };
 $('#sourceChoices').onchange=update;update();
}
function form(){
 const n=editing,adding=n.mode!=='edit',c=correction(n);
 const place=adding&&n.mode!=='supplement'?`<label>插入位置${select('place','插入位置',opt('child','下级末尾',n.place)+(selected?opt('sibling','同级之后',n.place):''))}</label>`:'';
 const origin=n.pages.length>2&&n.pages.length===n.pages.at(-1)-n.pages[0]+1?pages(n):'第 '+n.pages.join('、')+' 页';
 const disabled=adjusting?'disabled':'';
 return `<div class="panelTop"><b>${adding?n.mode==='supplement'?'补内容节点':'新增节点':'编辑节点'}</b><small id="changed">${dirty()?'修改未保存':pages(picked())}</small>${button('cancel','返回内容树')}</div>
 <div class="editBody">
 ${c?`<div class="notice warn">${esc(c.advice)}</div>`:''}
 ${adding?`<p>相对节点　<b>${esc(name(picked()))}</b></p>`:''}
 <div class="formGrid">${place}<label>类型${select('kind','节点类型',Object.entries(kindNames).filter(([k])=>k!=='book').map(([k,v])=>opt(k,v,n.kind)).join(''))}</label>
 <label ${roleAllowed(n.kind)?'':'hidden'}>教学性质${select('role','教学性质',['','原理讲解','开放提问'].map(v=>opt(v,v||'沿用节点类型',n.role)).join(''))}</label>
 <label>来源页 <small>必选</small><button type="button" class="field" id="origin" data-doc="origins" ${disabled}><span>${origin}</span>${icon('chevron-down',16)}</button></label></div>
 <label>目录短标题 <small>正文超过 26 字时必填</small><input id="shortTitle" class="field" value="${esc(n.name)}" placeholder="概括这段内容" maxlength="40"></label>
 <label>教材正文 <small>按原页录入</small><textarea id="bodyText" rows="3" placeholder="输入正文，公式可独立成行">${esc(n.text)}</textarea></label>
 <div class="clipHead"><b>节点截图</b>${n.pages.length>1?select('clipSource','选区来源页',n.pages.map(p=>opt(p,'第 '+p+' 页',n.clipPage)).join(''),disabled):''}
 ${adjusting?(tall()?button('pageTab','返回原页确认选区'):'<small>确认选区后再保存节点</small>'):button('adjust',n.box?'调整原图选区':'框选原图')}</div>
 <div id="thumbnail">${preview(n)}</div>
 ${adjusting?'<small>拖动边框或手柄调整。方向键移动，按住 Shift 微调。</small>':''}
 <details id="structurePanel" ${structureOpen?'open':''}><summary>结构化内容</summary><div id="structured">${structure(n)}</div>
 <label>结构化数据 <small>选填，使用 JSON 对象</small><textarea id="dataField" rows="4" placeholder='例如 {"标注":"150 cm"}'>${esc(n.data)}</textarea></label></details>
 </div>
 <div class="editFoot"><div id="formError" role="alert" ${saveError?'':'hidden'}>${saveError?'保存失败，修改仍保留在本页。请重试。':''}</div>
 <div class="rowActions">${!adding?button('delete','删除节点','danger',adjusting||!connected?'disabled':''):''}<span></span>${button('cancel','取消','aux')}${button('save',saveError?'重试保存':c?'保存并完成核对':'保存节点','primary',adjusting||!connected?'disabled':'')}</div></div>`;
}
function structure(n){
 return (n.text||'').split('\n').filter(Boolean).map((s,i)=>`<p><small>${i+1} · ${/^(图示|图中标注)/.test(s)?'图注':/^[\d\s□×÷+=/－.]+$/.test(s)?'算式':'正文'}</small>　${esc(s)}</p>`).join('')||'<small>暂无正文</small>';
}
function syncForm(){
 if(!editing)return;
 $('#changed').textContent=dirty()?'修改未保存':pages(picked());
 $('#thumbnail').innerHTML=preview(editing);
 $('#structured').innerHTML=structure(editing);
}
board.addEventListener('toggle',e=>{
 if(e.target.id==='structurePanel'&&e.target.isConnected)structureOpen=e.target.open;
},true);
board.addEventListener('change',e=>{
 if(e.target.id!=='clipSource'||!editing)return;
 const n=editing,id=+e.target.value;e.target.value=n.clipPage;
 function switchClip(){remember();n.clipPage=page=id;n.box=null;render(true);$('#clipSource').focus({preventScroll:true});}
 if(n.box)modal('更换选区来源页？',`第 ${n.clipPage} 页的原截图将从本次修改中清除。可以在第 ${id} 页重新框选，取消编辑可恢复原截图。`,'更换来源页',switchClip);
 else switchClip();
});

const docAction=(op,id,label,cls='link')=>`<button type="button" class="${cls}" data-doc="${op}" data-id="${id}">${label}</button>`;
function details(){
 const root=picked();if(!root)return;
 const descendants=[];
 function collect(id,depth){
  let method=0;
  for(const n of kids(id)){
   descendants.push({n,depth,title:kindNames[n.kind]+(n.kind==='solution'?' '+(++method):'')});
   collect(n.id,depth+1);
  }
 }
 collect(root.id,0);
 const fold=root.box&&descendants.some(part=>part.n.box);
 function part({n,depth,title}){
  const main=n===root;
  const body=n.box&&n.id===37&&previewUnavailable
   ?`<div class="notice warn">无法读取节点截图。${docAction('retryPicture',n.id,'重试')}</div>`
   :n.box?preview(n):'';
  const media=main&&fold?`<details><summary>题干原图</summary>${body}</details>`:body;
  const controls=ctx.published?'':awaitingNode(n.id)?'<small>请先核对提交结果</small>':`<div class="rowActions">${n.id?docAction('nodeEdit',n.id,'编辑'):''}${docAction('nodeAdd',n.id,'新增')}${n.id?docAction('nodeRemove',n.id,'删除','danger'):''}</div>`;
  return `<article class="nodeBlock" data-part="${n.id}" style="margin-left:${Math.min(2,depth)*14}px">
   <div class="nodeTools"><b>${title}</b>${controls}</div>
   ${!main?docAction('nodeLocate',n.id,esc(name(n))+icon('chevron-right',14),'link partLink'):''}
   ${n.text?`<p>${esc(n.text)}</p>`:!body?'<small>此节点没有正文或截图。</small>':''}
   ${n.data?`<details><summary>结构化原文</summary><pre>${esc(n.data)}</pre></details>`:''}
   ${media}
  </article>`;
 }
 modal('节点详情',`<div class="nodeInfo">
 <small>教材内容 v${current} · ${ctx.published?'已发布，只读':'草稿'} · ${kindNames[root.kind]}${root.role?' · '+esc(root.role):''}</small>
 <h2>${esc(name(root))}</h2>
 <div class="sourceLine">查看原件${root.pages.map(p=>docAction('nodePage',p,'第 '+p+' 页')).join('')}</div>
 ${ctx.published?'<p class="notice">如需修改，请从教材内容列表复制为草稿。</p>':''}
 ${part({n:root,depth:0,title:'原文'})}${descendants.map(part).join('')}</div>`,null,null,{drawer:true});
}
board.addEventListener('click',e=>{
 const trigger=e.target.closest('[data-doc]');if(!trigger||trigger.disabled||busy)return;
 const op=trigger.dataset.doc,id=+trigger.dataset.id;
 if(op==='origins')return sourceChoices();
 if(op==='retryPicture'){
  previewUnavailable=false;
  trigger.closest('.notice').outerHTML=preview(find(id));$('#safe').focus({preventScroll:true});return;
 }
 dismiss(false);
 if(op==='nodePage'){
  remember();page=id;tab='page';delete scrolls.page;render(true);$('.paperScroll')?.focus({preventScroll:true});return;
 }
 if(filter&&id!==selected)filter=false;
 locate(id,id===selected?review():null);tab='tree';render(true);
 if(op==='nodeEdit')begin('edit');
 if(op==='nodeAdd')begin('add');
 if(op==='nodeRemove')removeNode();
 if(op==='nodeLocate')$('.line.picked .lineText')?.focus({preventScroll:true});
});

function removeNode(){
 if(!selected||ctx.published||busy||!connected||adjusting)return;
 const n=picked(),ids=new Set([selected]);
 for(const id of ids)kids(id).forEach(k=>ids.add(k.id));
 const count=ids.size-1,subject=`<small>教材内容 v${current} · ${kindNames[n.kind]} · ${pages(n)}</small><h3>${esc(name(n))}</h3>`;
 if(ids.has(84)||ctx.checks.some(c=>ids.has(c.id)))return modal('无法删除此节点',`${subject}<p>${ids.has(84)?'所选内容中有练习仍被课程题库引用。':'所选内容关联原文核对记录。'}请保留原节点，可在编辑中修正内容。</p>`);
 const remove=()=>{
  if(deleteError){deleteError=false;return modal('删除失败',subject+'<p>本次未删除节点，原内容仍保留。</p>','重试删除',remove,{danger:true});}
  ctx.nodes=ctx.nodes.filter(t=>!ids.has(t.id));editing=null;locate(n.parent);filter=false;render(true);
  $('.line.picked .lineText')?.focus({preventScroll:true});toast('已删除 '+ids.size+' 个节点。');
 };
 modal('删除内容节点？',`${subject}<p>将删除${count?'此节点及其 '+count+' 个下级节点':'此节点'}。教材原件和其他版本不受影响。</p>`,'删除节点',remove,{danger:true});
}
function saveNode(){
 if(busy||!connected||adjusting||!editing||ctx.published)return;
 const n=editing;
 function invalid(id,msg){
  $('#formError').hidden=true;
  if(id==='#dataField')$('#structurePanel').open=true;
  const el=$(id);
  board.querySelectorAll('.fieldError').forEach(e=>e.remove());
  $('.editBody').querySelectorAll('[aria-invalid]').forEach(e=>{e.removeAttribute('aria-invalid');e.removeAttribute('aria-describedby');});
  el.insertAdjacentHTML('afterend',`<span class="fieldError" role="alert" id="field-error">${msg}</span>`);
  el.setAttribute('aria-invalid','true');el.setAttribute('aria-describedby','field-error');el.focus();el.closest('label').scrollIntoView({block:'nearest'});
 }
 if(!n.name.trim()&&n.text.trim().length>26)return invalid('#shortTitle','正文超过 26 字，请填写目录短标题。');
 if(!n.name.trim()&&!n.text.trim()&&!n.box&&!n.data.trim())return invalid('#bodyText','请填写正文、目录短标题，或添加原图。');
 if(n.data.trim()){
  try{const value=JSON.parse(n.data);if(!value||typeof value!=='object'||Array.isArray(value))throw Error();}
  catch{return invalid('#dataField','请输入有效的 JSON 对象。');}
 }
 const c=correction(n);
 if(!dirty()&&c&&n.mode==='edit')return invalid('#shortTitle','还没有修改。原内容无误时，请返回并标记原内容正确。');
 const parent=nodeParent(n);
 if(!n.pages.length||!n.pages.every(p=>parent.pages.includes(p)))return invalid('#origin','来源页需在上级节点的'+pages(parent)+'内。');
 if(n.mode==='edit'&&kids(n.id).some(k=>k.pages.some(p=>!n.pages.includes(p))))return invalid('#origin','请保留所有下级内容的来源页。');
 if(n.box&&!n.pages.includes(n.clipPage))return invalid('#origin','请保留截图所在的第 '+n.clipPage+' 页，或重新框选。');
 busy=true;$('#formError').hidden=true;$('.editBody').inert=true;
 const save=$('[data-act="save"]');save.disabled=true;save.textContent='正在保存…';
 saveTimer=setTimeout(()=>{
  busy=false;
  if(failOnce){
   failOnce=false;saveError=true;$('.editBody').inert=false;
   const failure=$('#formError');failure.hidden=false;failure.textContent='保存失败，修改仍保留在本页。请重试。';
   const retry=$('[data-act="save"]');retry.disabled=false;retry.textContent='重试保存';retry.focus({preventScroll:true});return;
  }
  const {mode,place,...updated}=n;
  if(!roleAllowed(updated.kind))updated.role='';
  updated.name=updated.name.trim();
  if(!updated.box)updated.clipPage=null;
  if(mode==='edit')Object.assign(picked(),updated);
  else{
   updated.parent=parent.id;
   const siblings=kids(parent.id);
   const end=(siblings.at(-1)?.seq||0)+1;
   const gap=siblings.findIndex((child,i)=>child.seq>i+1);
   updated.seq=mode==='supplement'&&gap>=0?gap+1:place==='sibling'?picked().seq+1:end;
   siblings.filter(t=>t.seq>=updated.seq).forEach(t=>t.seq++);
   ctx.nodes.push(updated);
  }
  if(c){
   c.result=mode==='supplement'?'已补录':'已修正';c.missing=false;
   c.note=`教材内容 v${current} · 已保存“${name(updated)}”。`;
   if(mode==='supplement')c.id=updated.id;
   rememberCheck(c);
  }
  editing=null;saveError=false;records=!!c;filter=false;locate(updated.id,c);render(true);
  $('.line.picked .lineText')?.focus({preventScroll:true});toast(c?'节点已保存，核对记录已更新。':'节点已保存。');
 },480);
}

