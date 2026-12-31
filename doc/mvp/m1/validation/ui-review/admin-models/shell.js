const $=s=>document.querySelector(s), board=$('#board'), appRoot=$('.appShell'), layer=$('#layer');
const params=new URLSearchParams(location.search);
const esc=v=>String(v??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const button=(action,html,cls='link',attrs='')=>`<button type="button" class="${cls}" data-act="${action}" ${attrs}>${html}</button>`;
const opt=(id,title,v)=>`<option value="${esc(id)}" ${String(v)===String(id)?'selected':''}>${esc(title)}</option>`;
const select=(id,label,html,extra='')=>`<select id="${id}" class="field" aria-label="${label}" ${extra}>${html}</select>`;
const photo=p=>window.photos?.[p]||`../../../../../../.tmp/bnu-books-nov27/6a/${String(+p+3).padStart(3,'0')}.jpg`;
const bookPages=[2,3,4,5,6,7,8,9,10];
const book='小学数学 · 分数除法';
function side(){
 const entries=items=>items.map(([glyph,label])=>{
  const active=label==='领域模型';
  return button('nav:'+label,icon(glyph)+label,'item'+(active?' active':''),active?'aria-current="page"':'');
 }).join('');
 return `<div class="brand">${brand}DeerMind</div><div class="course">${icon('book-marked',19)}${book}</div>${entries(courseItems)}<hr>${entries(globalItems)}`;
}
function header(){
 const trail=[button('nav:领域管理','领域管理'),button('nav:小学数学','小学数学'),book,...(['work','edit'].includes(view)?[button('back','领域模型'),'知识与任务']:['领域模型'])];
 const fold=collapsed||compact(),cnt=versions.reduce((a,v)=>a+pending(v).length,Number(window.V?.pending?.()||0));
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
function dismiss(restore=true){
 layer.hidden=true;delete layer.dataset.candidate;layer.replaceChildren();appRoot.inert=false;$('#review').inert=false;modalCallback=null;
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
let toastTimer,opener,modalCallback,width=1366,height=768,focused=false,collapsed=false;
const tall=()=>width<960,compact=()=>width<1200;
const canWrite=()=>!origMode&&!ctx.published&&!ctx.legacy;
const freshFilters=()=>({type:'k',q:'',chapter:'',kind:'',pending:false});
function render(){
 fit();
 appRoot.innerHTML=`<aside>${side()}</aside><div class="space">${header()}<section class="workArea ${view==='work'?'modelsBoard':''}">${view==='work'?workHtml():view==='edit'?E.html():V.html()}</section></div>`;
 if(view==='work'){
  if($('.modelList'))$('.modelList').scrollTop=scrollYList;
  if($('.modelBody'))$('.modelBody').scrollTop=scrollYBody;
 }
}
function remember(){
 if($('.modelList'))scrollYList=$('.modelList').scrollTop;
 if($('.modelBody'))scrollYBody=$('.modelBody').scrollTop;
}
function protect(fn){
 if(view==='edit'&&E.dirty())modal('放弃未保存的修改？','<p>离开后，本次编辑的内容将丢失。已保存的草稿不受影响。</p>','放弃修改',()=>{E.clear();view='work';fn()},{danger:true,no:'继续编辑'});
 else fn();
}
function leaveEdit(){protect(()=>{E.clear();view='work';render()})}
function finishEdit(id,msg){
 const rec=ctx.reviews.find(r=>r.id===tab&&!r.done);
 if(rec?.gap&&id&&!rec.ids.includes(id))rec.ids.push(id);
 if(rec)msg+=' 核对项仍待确认。';
 E.clear();view='work';origMode=false;
 if(id&&getItem(id)){selected=id;showDetail=true;filters=freshFilters();filters.type=id[0];scrollYList=0}
 else if(!getItem(selected)){filters=freshFilters();selected=ctx.kcs[0]?.id||'';showDetail=false}
 tab='detail';scrollYBody=0;render();toast(msg);
}
function openModel(num,options={}){
 current=+num;ctx=versions.find(v=>v.num===current);view='work';origMode=false;
 filters=freshFilters();trail=[];selected=ctx.kcs[0]?.id||'';tab='detail';showDetail=false;scrollYList=scrollYBody=0;render();
 if(options?.review)reviewList();
}

