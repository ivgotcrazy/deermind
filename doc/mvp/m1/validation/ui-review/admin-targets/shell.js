const $=s=>document.querySelector(s), board=$('#board'), appRoot=$('.appShell'), layer=$('#layer');
const params=new URLSearchParams(location.search);
const esc=v=>String(v??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const button=(action,html,cls='link',attrs='')=>`<button type="button" class="${cls}" data-act="${action}" ${attrs}>${html}</button>`;
const opt=(id,title,v)=>`<option value="${esc(id)}" ${String(v)===String(id)?'selected':''}>${esc(title)}</option>`;
const select=(id,label,html,extra='')=>`<select id="${id}" class="field" aria-label="${label}" ${extra}>${html}</select>`;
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
 layer.hidden=true;delete layer.dataset.candidate;layer.replaceChildren();appRoot.inert=false;$('#review').inert=false;modalCallback=null;onClose=null;
 if(restore&&opener?.isConnected)opener.focus({preventScroll:true});
 opener=null;
}
function modal(title,body,yes,fn,options={}){
 if(layer.hidden)opener=document.activeElement;
 appRoot.inert=true;$('#review').inert=true;layer.hidden=false;modalCallback=fn;onClose=options.cancel;
 layer.className=options.nav?'mobileNav':options.wide?'wide':'';
 const close=button('close',icon('x'),'closeX','aria-label="关闭"');
 layer.innerHTML=`<section role="dialog" aria-modal="true" aria-label="${esc(title)}">${options.nav?close+side():
 `<div class="modalTitle"><h2>${esc(title)}</h2>${close}</div><div class="modalBody">${body}</div>
 <div class="modalFoot">${button('close',options.no||(yes?'取消':'关闭'),'aux','id="safe"')}${yes?button('yes',yes,options.danger?'redBtn':'primary'):''}</div>`}</section>`;
 ($('#safe')||$('.closeX')).focus({preventScroll:true});
}
let onClose, toastTimer,opener,modalCallback,width=1366,height=768,focused=false,collapsed=false;
const tall=()=>width<960,compact=()=>width<1200;

const disable=condition=>condition?'disabled':'';
const notice=(message,act='',tone='')=>`<div role="status" class="hintBox ${tone}"><span>${message}</span>${act}</div>`;
const rowBtn=(key,label,cls='link',disabled=false)=>button(key,label,cls,disable(disabled));
function side(){
 const section=items=>items.map(([glyph,label])=>{
  const active=label===(view==='models'?'领域模型':view==='outside'?other:'学习目标');
  return button('nav:'+label,icon(glyph)+label,'item'+(active?' active':''),active?'aria-current="page"':'');
 }).join('');
 return `<div class="brand">${brand}DeerMind</div>${view==='models'?`<div class="course">${icon('book-marked',19)}${courseFor(other).name}</div>${section(courseItems)}<hr>`:''}${section(globalItems)}`;
}
function header(){
 const path=view==='models'?[button('nav:领域管理','领域管理'),courseFor(other).domain,courseFor(other).name,'领域模型']:
 view==='outside'?[other]:view==='edit'?[button('list','学习目标'),esc(g.title.trim()||(!g.rev?'新建学习目标':'未命名学习目标'))]:['学习目标'];
 const count=db.filter(r=>r.request||r.removing).length;
 return `<div class="top">${button('menu',icon(compact()||collapsed?'panel-left':'panel-left-close'),'toggleNav',`aria-label="切换导航" aria-expanded="${!compact()&&!collapsed}"`)}
 ${AdminDesk.returnLink()}<nav class="path" aria-label="当前位置">${path.map(x=>'<span>'+x+'</span>').join(icon('chevron-right',14))}</nav>
 <div class="admin">${button('inbox',icon('list-checks',17)+'待处理'+(count?' <b>'+count+'</b>':''),'inbox')}${AdminDesk.user()}</div></div>`;
}
function paging(id,count){
 if(!count)return '';
 const n=Math.ceil(count/size),p=id==='goals'?list.page:pages[id],turn=k=>'page:'+id+':'+k;
 const control=(k,dir,l)=>button(turn(k),icon(dir,15),'aux',`aria-label="${l}" ${disable(k<1||k>n)}`);
 return `<div class="tgPager"><span>共 ${count} 条</span>${select('size-'+id,'每页条数',[10,20,50,100].map(v=>opt(v,v+' 条/页',size)).join(''),'data-size')}
 ${control(p-1,'chevron-left','上一页')}${Array.from({length:n},(_,i)=>button(turn(i+1),i+1,'link',i+1===p?'aria-current="page"':'')).join('')}${control(p+1,'chevron-right','下一页')}
 <label>前往 <input class="field" type="text" inputmode="numeric" aria-label="前往页码" data-jump="${id}" value="${p}" ${disable(n<2)}> 页</label></div>`;
}
function table(id,name,cols,data,makeRow,empty=''){
 const max=Math.max(1,Math.ceil(data.length/size));
 const p=id==='goals'?(list.page=Math.min(list.page,max)):(pages[id]=Math.min(pages[id]||1,max));
 return `<div class="tgScroll" id="${id}"><table aria-label="${name}"><thead><tr>${cols.map(c=>`<th>${c}</th>`).join('')}</tr></thead>
 <tbody>${data.slice((p-1)*size,p*size).map(makeRow).join('')}</tbody></table>${!data.length?empty:''}${paging(id,data.length)}</div>`;
}
const emptyBox=(title,sub,action='')=>`<div class="tgEmpty" role="status"><h2>${title}</h2><p>${sub}</p>${action}</div>`;
function render(keep=''){
 fit();
 const content=view==='list'?listPanel():view==='edit'?editorPanel():view==='models'?modelPanel():outsidePanel();
 appRoot.innerHTML=`<aside>${side()}</aside><div class="space">${header()}<section class="workArea tgArea">${content}</section></div>`;
 if($('#goals'))$('#goals').scrollTop=list.scroll;
 if($('#taskList'))$('#taskList').scrollTop=filter.scroll;
 if($('.checkScroll'))$('.checkScroll').scrollTop=pages.top||0;
 if(keep)focusOn(keep);
}
function focusOn(selector){
 const element=$(selector);
 if(element){element.focus({preventScroll:true});element.scrollIntoView({block:'nearest'});}
}
function restoreRow(){
 const trigger=appRoot.querySelector('[data-act="open:'+list.selected+'"]');
 if(trigger){trigger.focus({preventScroll:true});trigger.closest('tr').scrollIntoView({block:'nearest'});}
}
function cancelDialog(){
 if(layer.hidden||busy)return;
 const fn=onClose;
 dismiss();fn?.();
}
function guide(){
 modal('走查提示',`<p>1　从「领域管理」进入模型列表，试用 v11 创建学习目标。检查是否保留了指定版本。</p>
 <p>2　筛选章节，纳入任务，再切到「已选」。核对跨章节任务、学生端预览与发布条件。</p>
 <p>3　试着在修改名称后立即切换菜单。用保存失败场景核对保留输入、重试和放弃。</p>
 <p>4　在「发布超时」场景稍后核对，返回列表或刷新，再查回执。分别尝试删除已被引用和未被引用的目标。</p>
 <p>所有操作在本地样例上进行。切换场景会重置数据。</p>`);
}

