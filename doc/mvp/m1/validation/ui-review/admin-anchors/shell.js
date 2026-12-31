const $=s=>document.querySelector(s), board=$('#board'), appRoot=$('.appShell'), layer=$('#layer');
const params=new URLSearchParams(location.search);
const esc=v=>String(v??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const button=(action,html,cls='link',attrs='')=>`<button type="button" class="${cls}" data-act="${action}" ${attrs}>${html}</button>`;
const opt=(id,title,v)=>`<option value="${esc(id)}" ${String(v)===String(id)?'selected':''}>${esc(title)}</option>`;
const select=(id,label,html,extra='')=>`<select id="${id}" class="field" aria-label="${label}" ${extra}>${html}</select>`;
const book='小学数学 · 分数除法';
function side(){
 const entries=items=>items.map(([glyph,label])=>{
  const active=label==='领域模型';
  return button('nav:'+label,icon(glyph)+label,'item'+(active?' active':''),active?'aria-current="page"':'');
 }).join('');
 return `<div class="brand">${brand}DeerMind</div><div class="course">${icon('book-marked',19)}${book}</div>${entries(courseItems)}<hr>${entries(globalItems)}`;
}
function header(){
 const trail=[button('nav:领域管理','领域管理'),button('nav:小学数学','小学数学'),book,...(view==='versions'?['领域模型']:[button('back','领域模型'),view==='task'?'知识与任务':'基准题审核'])];
 const fold=collapsed||compact(),cnt=anchorRows.filter(needs).length;
 return `<div class="top">${button('menu',icon(fold?'panel-left':'panel-left-close'),'toggleNav',`aria-label="${fold?'打开':'收起'}导航" aria-expanded="${!fold}"`)}
 ${AdminDesk.returnLink()}<nav class="path" aria-label="当前位置">${trail.map(x=>'<span>'+x+'</span>').join(icon('chevron-right',14))}</nav>
 <div class="admin">${button('inbox',icon('list-checks',17)+'待处理'+(cnt?' <b>'+cnt+'</b>':''),'inbox')}${AdminDesk.user()}</div></div>`;
}
function fit(){
 const preset=+$('#device').value,frame=$('#frame');
 width=preset||Math.max(768,frame.clientWidth);height=preset?(width===768?1024:768):Math.max(620,frame.clientHeight);
 const factor=Math.min(1,frame.clientWidth/width,frame.clientHeight/height);
 Object.assign(board.style,{width:width+'px',height:height+'px',transform:'scale('+factor+')',left:(frame.clientWidth-width*factor)/2+'px',top:(frame.clientHeight-height*factor)/2+'px'});
 board.className='sample layout'+(compact()?' tablet':'')+(tall()?' tall':'')+(focused?' focused':'')+(collapsed?' closed':'');
}
function toast(text){
 clearTimeout(toastTimer);const el=$('#toast');el.textContent=text;el.hidden=false;toastTimer=setTimeout(()=>el.hidden=true,2600);
}
let width=1366,height=768,collapsed=false,focused=false,toastTimer;
const tall=()=>width<960,compact=()=>width<1200;
let popup,layerOpener;
function dismiss(){
 popup=null;layer.hidden=true;layer.replaceChildren();layer.className='';appRoot.inert=false;$('#review').inert=false;mode='';
 if(layerOpener?.isConnected)layerOpener.focus({preventScroll:true});layerOpener=null;
}
const closeIcon=()=>button('close',icon('x',18),'closeX','aria-label="关闭"');
function showDialog(title,html,cls='inspect',intro=''){
 if(layer.hidden)layerOpener=document.activeElement;
 layer.hidden=false;appRoot.inert=true;$('#review').inert=true;layer.className=cls;
 layer.innerHTML=`<section role="dialog" aria-label="${esc(title)}" aria-modal="true"><div class="modalTitle"><div><h2>${esc(title)}</h2>${intro}</div>${closeIcon()}</div>${html}</section>`;
 $('.closeX').focus({preventScroll:true});
}
function ask(title,body,yes,fn,danger=false,no='取消'){
 const nested=!layer.hidden,focus=document.activeElement;
 const inner=`<div class="modalTitle"><h2>${esc(title)}</h2>${closeIcon()}</div><div class="modalBody">${body}</div><div class="modalFoot">${button('close',no,'aux','id="safe"')}${yes?button('yes',yes,danger?'redBtn':'primary'):''}</div>`;
 if(nested){
  layer.firstElementChild.inert=true;
  layer.insertAdjacentHTML('beforeend',`<div class="nested"><section role="alertdialog" aria-modal="true" aria-label="${esc(title)}">${inner}</section></div>`);
 }else showDialog(title,inner.slice(inner.indexOf('<div class="modalBody">')),'short');
 popup={nested,focus,fn};$('#safe').focus({preventScroll:true});
}
function pop(yes){
 const {nested,focus,fn}=popup;popup=null;
 if(nested){$('.nested').remove();layer.firstElementChild.inert=false;focus?.focus({preventScroll:true})}else dismiss();
 if(yes)fn?.();
}
function showEdit(card){
 mode='edit';Editor.start(card);
 showDialog('修订基准题','<div id="editBody" class="anchorEdit">'+Editor.html()+'</div>','inspect editMode',dialogNote(selected));
}
function discard(fn){
 if(mode==='edit'&&Editor.dirty()||mode==='decision'&&(reason.trim()||rule||reply.trim())||mode==='detail'&&reason.trim())return ask('放弃未保存的修改？','离开后，本次尚未提交的内容将丢失。已保存的记录会保留。','放弃修改',fn,true,'继续编辑');
 fn();
}
function cancelEdit(){discard(()=>inspect(selected.id))}
function closeDialog(){
 if(popup)return pop(false);
 if(mode==='edit')return cancelEdit();
 if(mode==='decision')return discard(()=>inspect(selected.id));
 if(mode==='detail'&&selected)return discard(()=>backToQueue());
 discard(()=>{dismiss();selected=null;reason=reply=rule=''});
}
function submitEdit(card){
 if(scene==='recheckFail'&&!changed){
  changed=true;$('#editBody').insertAdjacentHTML('beforebegin','<div class="aWarn" role="alert">提交复核失败，修改已保留。请重试。</div>');return;
 }
 startCheck(selected,card,'修订');
}

