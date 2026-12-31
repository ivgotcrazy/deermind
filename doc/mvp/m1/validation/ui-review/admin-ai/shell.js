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
 layer.hidden=true;layer.replaceChildren();appRoot.inert=false;$('#review').inert=false;
 if(restore&&opener?.isConnected)opener.focus({preventScroll:true});
 opener=null;
}
function modal(title,body,nav=false){
 if(layer.hidden)opener=document.activeElement;
 appRoot.inert=true;$('#review').inert=true;layer.hidden=false;
 layer.className=nav?'mobileNav':'';
 const close=button('close',icon('x'),'closeX','aria-label="关闭"');
 layer.innerHTML=`<section role="dialog" aria-modal="true" aria-label="${esc(title)}">${nav?close+side():
 `<div class="modalTitle"><h2>${esc(title)}</h2>${close}</div><div class="modalBody">${body}</div>
 <div class="modalFoot">${button('close','关闭','aux','id="safe"')}</div>`}</section>`;
 ($('#safe')||$('#layer .closeX')).focus({preventScroll:true});
}
let toastTimer,opener,width=1366,height=768,focused=false,collapsed=false;
const tall=()=>width<960,compact=()=>width<1200;

const disable=condition=>condition?'disabled':'';
const notice=(message,act='',tone='')=>`<div role="status" class="hintBox ${tone}"><span>${message}</span>${act}</div>`;
function paging(id,count){
 if(!count)return '';
 const n=Math.ceil(count/size),p=st.pages[id],turn=k=>'page:'+id+':'+k;
 const control=(k,dir,l)=>button(turn(k),icon(dir,15),'aux',`aria-label="${l}" ${disable(k<1||k>n)}`);
 return `<div class="tgPager"><span>共 ${count} 条</span>${select('size-'+id,'每页条数',[10,20,50,100].map(v=>opt(v,v+' 条/页',size)).join(''),'data-size')}
 ${control(p-1,'chevron-left','上一页')}${Array.from({length:n},(_,i)=>button(turn(i+1),i+1,'link',i+1===p?'aria-current="page"':'')).join('')}${control(p+1,'chevron-right','下一页')}
 <label>前往 <input class="field" type="text" inputmode="numeric" aria-label="前往页码" data-jump="${id}" value="${p}" ${disable(n<2)}> 页</label></div>`;
}
function table(id,name,cols,data,makeRow,empty=''){
 const max=Math.max(1,Math.ceil(data.length/size));
 const p=st.pages[id]=Math.min(st.pages[id]||1,max);
 return `<div class="tgScroll" id="${id}" data-count="${data.length}"><table aria-label="${name}"><thead><tr>${cols.map(c=>`<th>${c}</th>`).join('')}</tr></thead>
 <tbody>${data.slice((p-1)*size,p*size).map(makeRow).join('')}</tbody></table>${!data.length?empty:''}${paging(id,data.length)}</div>`;
}
const emptyBox=(title,sub,action='')=>`<div class="tgEmpty" role="status"><h2>${title}</h2><p>${sub}</p>${action}</div>`;

const action=(key,label)=>button(key,label,'link');
const badge=(text,kind='')=>`<span class="aiBadge ${kind}">${text}</span>`;
function side(){
 return `<div class="brand">${brand}DeerMind</div>`+globalItems.map(([glyph,label])=>{
  const active=label===(st.outside||'AI 模型管理');
  return button('nav:'+label,icon(glyph)+label,'item'+(active?' active':''),active?'aria-current="page"':'');
 }).join('');
}
function header(){
 const path=[st.outside||'AI 模型管理'];
 return `<div class="top">${button('menu',icon(compact()||collapsed?'panel-left':'panel-left-close'),'toggleNav',`aria-label="切换导航" aria-expanded="${!compact()&&!collapsed}"`)}
 ${AdminDesk.returnLink()}<nav class="path" aria-label="当前位置">${path.map(x=>'<span>'+x+'</span>').join(icon('chevron-right',14))}</nav>
 <div class="admin">${button('inbox',icon('list-checks',17)+'待处理'+(AdminDesk.jobs.length?' <b>'+AdminDesk.jobs.length+'</b>':''),'inbox')}${AdminDesk.user()}</div></div>`;
}
