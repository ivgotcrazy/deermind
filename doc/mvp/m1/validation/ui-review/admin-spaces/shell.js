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
 return `<div class="tgScroll" id="${id}"><table aria-label="${name}"><thead><tr>${cols.map(c=>`<th>${c}</th>`).join('')}</tr></thead>
 <tbody>${data.slice((p-1)*size,p*size).map(makeRow).join('')}</tbody></table>${!data.length?empty:''}${paging(id,data.length)}</div>`;
}
const emptyBox=(title,sub,action='')=>`<div class="tgEmpty" role="status"><h2>${title}</h2><p>${sub}</p>${action}</div>`;

const action=(key,label)=>button(key,label,'link');
const qty=(n,d)=>`<span class="frac"><span>${n}</span><span>${d}</span></span>`;
const math=text=>text.replace(/(\d+)\/(\d+)/g,(_,n,d)=>qty(n,d));
const badge=(text,kind='')=>`<span class="spBadge ${kind}">${text}</span>`;
const activeSpace=()=>spaces[st.space];
const matches=(...keys)=>keys.includes(st.fault);
const errorBox=(title,msg,key='retry',label='重试')=>emptyBox(title,msg,button(key,label,'aux'));
function side(){
 return `<div class="brand">${brand}DeerMind</div>`+globalItems.map(([glyph,label])=>{
  const active=label===(st.outside||'学习空间');
  return button('nav:'+label,icon(glyph)+label,'item'+(active?' active':''),active?'aria-current="page"':'');
 }).join('');
}
function header(){
 const student=activeSpace(),path=st.outside?[st.outside]:st.tab==='list'?['学习空间']:[button('list','学习空间','', 'aria-label="返回学习空间列表"'),student.name+' · '+student.title];
 return `<div class="top">${button('menu',icon(compact()||collapsed?'panel-left':'panel-left-close'),'toggleNav',`aria-label="切换导航" aria-expanded="${!compact()&&!collapsed}"`)}
 ${AdminDesk.returnLink()}<nav class="path" aria-label="当前位置">${path.map(x=>'<span>'+x+'</span>').join(icon('chevron-right',14))}</nav>
 <div class="admin">${button('inbox',icon('list-checks',17)+'待处理'+(AdminDesk.jobs.length?' <b>'+AdminDesk.jobs.length+'</b>':''),'inbox')}${AdminDesk.user()}</div></div>`;
}
function workspace(){
 const s=activeSpace();
 if(st.outside)return `<div class="sheet">${emptyBox(st.outside,'已离开学习空间。本次样板只演示空间查询与追溯。',button('return','返回学习空间','aux'))}</div>`;
 if(st.tab==='list')return listPanel();
 return `<div class="sheet spTop"><div class="spName"><div><h1>${s.name}</h1><small>${s.account}</small></div>
 <div><b>${s.title}</b><small>${s.book}　·　采用版本 v${s.course}　·　目标修订 v${s.version}</small></div>${action('identity','查看空间信息')}</div>
 <nav aria-label="空间详情" class="spTabs">${Object.entries({book:'教材',goal:'学习目标',events:'空间事件'}).map(([k,title])=>button('tab:'+k,title,'',`aria-pressed="${st.tab===k}"`)).join('')}</nav></div>
 ${st.tab==='book'?bookPanel():st.tab==='goal'?goalPanel():eventsPanel()}`;
}
function guide(){
 modal('走查提示',`<p>1　搜索「陈小禾」，核对账号和目标版本。进入空间，切换教材章节，再查看学习目标。</p>
 <p>2　按知识查看，定位「用乘倒数法计算分数除法」，点独立的证据，核对当次题面、学生作答和判读理由。</p>
 <p>3　筛选活动「分数除法单元检测」，翻至第 2 页。查看第 123 号事件引用的两条证据，逐层返回并核对位置。</p>
 <p>4　切换上方场景，检查评价失败、引用缺失、权限变化与新事件到达。所有记录均为本地示例。</p>`);
}
