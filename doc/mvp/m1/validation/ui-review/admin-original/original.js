// 阶段 4 第二批。所有课程、请求和回执只在本地样板中演示。
(()=>{
const $=id=>document.getElementById(id),board=$('board'),base=$('base'),overlay=$('overlay')
const params=new URLSearchParams(location.search),key='deermind.review.original.1'
const esc=t=>String(t??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const btn=(id,text,cls='link',attr='')=>`<button type="button" data-cmd="${esc(id)}" class="${cls}" ${attr}>${text}</button>`
const opt=(k,t,value)=>`<option value="${esc(k)}" ${k===value?'selected':''}>${esc(t)}</option>`
const groups={
 'A11 · 绑定与创建教材':{unbound:'尚未绑定',bind:'绑定教材',bindLost:'登记回执中断',bindMissing:'未收到原请求',bindRejected:'登记失败',bindRace:'已由他人绑定',bindReload:'保存成功但读取失败',bindRead:'读取失败'},
 'A12 · 直达与列表':{goal:'从学习目标查看',direct:'直接定位教材',invalid:'无效教材地址',list:'教材列表',empty:'尚无教材',noMatch:'没有匹配项',domainGone:'所属领域不可用',domainError:'领域读取失败',listError:'列表读取失败',searchFail:'提交搜索后失败',choose:'选课后创建教材'},
 'A13 · 文件与顺序':{registered:'已绑定，待导入',pick:'选择原件',import:'核对原件顺序',badFile:'不支持的文件',uploadFail:'全部上传失败',partial:'部分上传或登记失败',importLost:'导入回执中断',importBlocked:'未决登记无法暂存',importFail:'原件登记被拒绝',importLong:'长名单与多页文件',importLimit:'超过容量限制'},
 'A14 · 教材原件':{preview:'浏览原件',protected:'已有教材内容',pageError:'原页读取失败',thumbError:'缩略图读取失败',indexError:'页目录读取失败',noPages:'原页尚未就绪',longBook:'120 页教材',longTitle:'长教材名称'},
 'A15 · 删除教材':{remove:'确认删除',blocked:'已有内容受保护',checkFail:'删除前核对失败',changed:'确认时依赖变化',removeFail:'删除失败',removeLost:'删除结果未知',listRemove:'从教材列表删除'}
}
const options=Object.assign({},...Object.values(groups))
const [binding,listing,uploading,reading,deleting]=Object.values(groups)
const first='c2000001-3344-4872-8432-000000000022',target='小学数学 · 分数除法'
const courseKeys=['original','parse','content','model','bank'],globalKeys=['domains','goals','spaces','models']
const names=Object.fromEntries([...courseKeys,...globalKeys].map((k,i)=>[k,[...courseItems,...globalItems][i][1]]))
const narrow=()=>board.clientWidth<1200
let cached=true,S,R,scene,dialog,returnFocus,timer,noticeTimer,hold,editing,working=false
const course=()=>S.courses.find(x=>x.id===R.course)
const current=()=>S.books.find(x=>x.course===R.course)
const domain=id=>S.domains.find(x=>x.id===id)?.name||'所属领域不可用'
const entry=(view,course='')=>({view,course,pos:0})
const sampleFiles=()=>Array.from({length:9},(_,i)=>({name:String(i+5).padStart(3,'0')+'.jpg',pages:1,photo:i+2}))
function sample(s){
 const titles=['第一单元 分数除法','第二单元 比较','分数乘法','观察物体','百分数','比的认识','圆的周长与面积','数据处理','数学好玩','负数','分数与小数','正比例与反比例','整理与复习']
 const domains=['小学数学','初中数学','小学语文'].map((name,i)=>({name,id:'d'+i}))
 const courses=titles.map((title,i)=>({id:'c'+i,name:i?title+' · 教学课程':target,domainId:i===11?'d1':'d0'}))
 courses.push({id:'c13',name:'分数除法 · 拓展练习',domainId:'d0'})
 const books=titles.map((title,i)=>({title,id:i?'c2'+String(i+1).padStart(6,'0')+first.slice(8):first,course:'c'+i,source:'北师大版',edition:'第 1 版',date:'2026-12-18 09:30',files:i===1?[]:sampleFiles(),status:['待解析','待导入','待核对','教材已采用','解析中','待补充','解析未完成'][i%7],block:i>1&&i%7!==0}))
 books[8].files=[]
 if(s==='longBook')books[0].files=[{name:'六年级数学上册.pdf',pages:120,photo:2}]
 if(s==='longTitle')books[0].title='北师大版小学数学六年级上册 · 第一单元 分数除法 · 课堂讲解、知识理解及综合运用教学材料（教师用书附录）'
 if(['protected','blocked','goal','direct'].includes(s))Object.assign(books[0],{block:true,status:AdminDesk.origin.edition?'已发布':'待核对'})
 if(s==='noPages')books[0].files=[{name:'分数除法.pdf',pages:0,photo:2}]
 if(s in uploading)Object.assign(books[0],{status:'待导入',files:[]})
 if(s in binding&&s!=='bindRead')books.shift()
 if(s==='domainGone')courses[1].domainId='unavailable'
 if(s==='empty')books.length=0
 return {domains,courses,books,scene:s,token:crypto.randomUUID(),list:{domain:'',q:s==='noMatch'?'小提琴':'',page:1,size:10,pos:0},read:s==='bindRead'?'read':s==='listError'?'list':s==='domainError'?'domain':'',goal:'第一单元 · 分数除法',chosen:'d0',receipt:null}
}
function persist(){
 cached=!(scene==='importBlocked'&&S.receipt)
 try{sessionStorage.setItem(key,JSON.stringify(cached?S:{...S,receipt:null,lostProof:{bookId:S.receipt.bookId,files:S.receipt.files}}))}catch{cached=false}
 history.replaceState({key:S.token,R},'')
}
function toast(message){
 clearTimeout(noticeTimer);$('notice').textContent=message;$('notice').hidden=false
 noticeTimer=setTimeout(()=>$('notice').hidden=true,2200)
}
const demo=window.demo={
 photo:n=>window.photos?.[n]||'../../../../../../.tmp/bnu-books-nov27/6a/'+String(+n+3).padStart(3,'0')+'.jpg',
 book:current,toast,
 get recoverable(){return cached},
 get receipt(){return S.receipt},
 set receipt(v){S.receipt=v;persist();if(v)render();else updateJobs()},
 imported(files,failed=[]){
  const b=current()
  Object.assign(b,{files,failed,date:new Date().toLocaleString('zh-CN'),status:failed.length?'部分未导入':'待解析'})
  S.receipt=null;R.pos=0;render();if(!failed.length)toast('导入完成，共 '+files.length+' 份原件')
 }
}
window.app={get domains(){return S.domains},get courses(){return S.courses},get domainId(){return S.chosen},render,toast,
 saved(kind,row){
  if(kind==='domain'){S.chosen=row.id;S.selected=''}else S.selected=row.id
  render();toast('已创建「'+row.name+'」')
 }}
const job=()=>S.pending||S.receipt
function updateJobs(){const em=base.querySelector('.jobs em');if(em)em.textContent=job()?1:0}
function fallback(){
 if(R.course&&!course())R=entry('catalog')
 if(R.view==='original'&&R.bookId&&R.bookId!==current()?.id){R=entry('invalid');R.why='原教材已移除或已更换，无法恢复原位置。'}
}
function launch(title,desc,actions,glyph='book-open'){
 return `<section class="paper launch"><div><div class="glyph">${icon(glyph,31)}</div><h2>${esc(title)}</h2><p>${esc(desc)}</p><div class="bar">${actions}</div></div></section>`
}
function menu(){
 function group(items,keys){
  return items.map(([glyph,label],i)=>{
   const k=keys[i],disabled=keys===courseKeys&&!current()&&i>0&&i<4
   const active=k===R.view||(k==='domains'&&!course()&&!globalKeys.includes(R.view))
   return btn('nav:'+k,icon(glyph)+label,'item'+(active?' active':''),(active?'aria-current="page" ':'')+(disabled?'disabled':''))
  }).join('')
 }
 return `<aside class="leftNav" aria-label="管理导航"><div class="brand">${brand}DeerMind</div><nav>${course()?`<div class="course">${icon('book-marked')}${esc(course().name)}</div>${group(courseItems,courseKeys)}${current()?'':'<p class="soft">先绑定教材，再使用解析、内容和领域模型。</p>'}<hr>`:''}${group(globalItems,globalKeys)}</nav></aside>`
}
function crumbs(){
 let a=[btn('domains','领域管理')]
 if(course())a.push(btn('catalog:'+course().domainId,esc(domain(course().domainId))),`<span title="${esc(course().name)}">${esc(course().name)}</span>`,names[R.view])
 else if(globalKeys.includes(R.view))a=[names[R.view]]
 else if(R.view==='catalog')a.push(esc(domain(S.chosen)))
 else if(R.view==='choose')a.push(btn('list','教材列表'),'选择所属课程')
 else a.push('教材列表')
 a[a.length-1]='<span>'+a.at(-1)+'</span>'
 return a.join(icon('chevron-right',14))
}
function header(){
 const visible=!narrow()&&!S.collapsed
 return (visible?menu():'')+`<div class="work"><div class="top">
 ${btn('menu',icon(visible?'panel-left-close':'panel-left',19),'tool','aria-label="'+(visible?'收起':'展开')+'菜单" aria-expanded="'+visible+'"')}
 <div class="divider"></div>${AdminDesk.returnLink()}<nav class="path" aria-label="当前位置">${crumbs()}</nav>
 ${btn('jobs',icon('list-checks')+'待处理 <em>'+(job()?1:0)+'</em>','jobs')}
 ${btn('account',icon('user-round')+'<span>管理员</span>'+icon('chevron-down',14),'admin','aria-label="管理员账号"')}</div>`
}
function info(b){
 const count=b.files.reduce((sum,x)=>sum+x.pages,0)
 return `<section class="paper bookHead"><div class="headTitle"><h2 title="${esc(b.title)}">${esc(b.title)}</h2>
 ${b.block?`<span class="soft reason">${AdminDesk.origin.edition?'教材内容 v'+Number(AdminDesk.origin.edition)+' 已发布 · ':''}已有教材内容，需先清理</span>`:''}
 ${btn('remove:'+b.id,'删除教材','link danger right',b.block||job()?'disabled':'')}</div>
 <div class="details"><span>教材 ID ${btn('copy:'+b.id,b.id.slice(0,8)+'… '+icon('files',15),'ref','aria-label="复制教材完整编号" title="'+b.id+'"')}</span>
 <span>导入时间 <b>${b.files.length?esc(b.date):'尚未导入'}</b></span><span>原件 <b>${b.files.length} 份</b></span>
 <span>总页数 <b>${count?count+' 页':b.files.length?'待确认':'—'}</b></span>${btn('details','教材详情 '+icon('chevron-right',14),'link right')}</div></section>`
}
function original(){
 const b=current(),busy=job(),pending=busy?.course===R.course||S.receipt&&S.receipt.bookId===b?.id
 const back=R.from?btn('back',icon('arrow-left',16)+(R.from==='goals'?'返回目标草稿':'返回教材列表')):''
 const line=back?'<div class="bar">'+back+'</div>':''
 if(S.read==='read'||S.read==='loading')return line+launch(S.read==='read'?'暂时无法读取课程教材':'正在读取教材…','读取成功后才能确认当前绑定状态。',S.read==='read'?btn('read','重新读取','primary'):'')
 if(S.read==='saved')return line+launch('教材已绑定，详情暂未加载','无需再次绑定。请重新读取教材，再导入原件。',btn('read','重新读取','primary'))
 if(S.lostProof&&S.lostProof.bookId===b?.id)return line+launch('上次登记的结果尚未确认','本地没有保存请求编号。请先检查教材和实际登记结果，暂时不要再次导入。',btn('lostReview','重新读取教材','primary'))
 if(!b)return line+launch(pending?'绑定结果待核对':'这门课程尚未绑定教材',pending?'请先核对本次登记，避免重复绑定。':'先登记教材名称和来源，再导入原件。每门课程只能绑定一本教材。',pending?btn('resume','核对登记结果','primary'):btn('bind','绑定教材','primary',busy?'disabled':''),'book-marked')
 let html=line+info(b)
 if(pending)html+=`<div class="alert" role="status">${S.receipt?'原件登记':'删除教材'}结果待核对。${btn('resume','核对结果','link right')}</div>`
 if(!b.files.length)return html+(pending?'':launch('尚未导入教材原件','教材已绑定。可选择 PDF、JPG 或 PNG 文件，确认顺序后导入。',btn('import','导入原件','primary',busy?'disabled':''),'files'))
 if(b.failed?.length)html+=`<div class="alert" role="status">已登记 ${b.files.length} 份，另有 ${b.failed.length} 份未导入。请核对页序。${btn('failures','查看明细','link right')}</div>`
 if(b.files.some(f=>f.local))html+='<p class="soft">本地文件未上传或解析，页数与预览为演示数据。</p>'
 return html+'<section id="readerHost" aria-label="教材原件预览"></section>'
}


function updateUrl(push=false){
 let url=new URL(location.href)
 url.searchParams.set('scene',scene)
 if(['list','invalid'].includes(R.view))url.searchParams.set('textbook',R.view==='list'?'':'unavailable')
 else if(R.view==='original'&&current()&&R.from)url.searchParams.set('textbook',current().id)
 else url.searchParams.delete('textbook')
 history[push?'pushState':'replaceState']({key:S.token,R},'',url)
}
function render(){
 window.reader?.stop()
 fallback()
 if(R.view==='original')R.bookId=current()?.id
 if(!globalKeys.includes(R.view))S.last={...R}
 if(R.view==='original')S.lastOriginal={...R}
 const html=R.view==='original'?original():other()
 base.innerHTML=header()+`<main tabindex="-1" id="workArea" class="${html.includes('readerHost')?'reading':''}">${html}</main></div>`
 const work=$('workArea')
 work.scrollTop=R.view==='list'?S.list.pos:R.pos
 work.onscroll=()=>{if(!work.isConnected)return;R.pos=work.scrollTop;if(R.view==='list')S.list.pos=R.pos;persist()}
 if($('readerHost'))window.reader?.mount($('readerHost'),current(),scene)
 persist()
}
function move(to,push=true){
 close();clearTimeout(timer);working=false
 persist();R=to;S.read='';updateUrl(push);render()
 $('workArea').focus({preventScroll:true})
}
function reset(s,fromUrl=false){
 clearTimeout(timer);clearTimeout(noticeTimer);working=false;$('notice').hidden=true
 close();window.intake?.stop();forms.reset();window.reader?.stop();window.reader?.reset?.()
 S=sample(s);scene=s;$('scene').value=scene
 R=entry('original','c0')
 if(s==='goal')R=entry('goals')
 else if(s==='direct')R.from='list'
 else if(s==='invalid'||s==='choose')R=entry(s)
 else if(s in listing||s==='listRemove')R=entry('list')
 const requested=params.get('textbook')
 if(fromUrl&&requested!==null){
  const match=S.books.find(b=>b.id===requested)
  if(match)R={...entry('original',match.course),from:'list'}
  else R=entry(requested?'invalid':'list')
 }
 updateUrl();render()
 if(s in uploading&&s!=='registered'){base.querySelector('[data-cmd=import]')?.focus();window.intake?.open(s)}
 if(s in binding&&!['unbound','bindRead'].includes(s)){base.querySelector('[data-cmd=bind]')?.focus();bind()}
 if(s in deleting){base.querySelector('[data-cmd^="remove:"]')?.focus();remove(first)}
}
function close(){
 if(!dialog)return
 overlay.replaceChildren();overlay.className='';base.inert=false;dialog=null;editing=null;hold=null
 if(returnFocus?.isConnected)returnFocus.focus({preventScroll:true})
 else if(returnFocus?.dataset.cmd)base.querySelector('[data-cmd="'+CSS.escape(returnFocus.dataset.cmd)+'"]')?.focus({preventScroll:true})
 returnFocus=null
}
function modal(type,title,body,actions='',focus='cancel'){
 if(!dialog)returnFocus=document.activeElement
 dialog=type;base.inert=true;overlay.className=type
 const confirm=['remove','discard'].includes(type)
 overlay.innerHTML=type==='nav'?'<div role="dialog" aria-label="管理菜单" aria-modal="true" style="height:100%;min-height:0">'+menu()+'</div>':
 `<section class="dialogBox ${confirm?'confirmBox':''} ${type==='tray'?'trayBox':''}" role="${confirm?'alertdialog':'dialog'}" aria-labelledby="dialogTitle" aria-modal="true">
 <header class="bar"><h2 id="dialogTitle">${esc(title)}</h2>${btn('cancel',icon('x'),'link right','aria-label="关闭"')}</header>
 <div class="body">${body}</div>${actions?'<footer class="bar">'+actions+'</footer>':''}</section>`
 ;(overlay.querySelector('#'+focus)||overlay.querySelector('footer [data-cmd="'+focus+'"]')||overlay.querySelector('button:enabled'))?.focus()
}
function dirty(){return !!hold||editing&&['title','source','edition'].some(k=>$(k)?.value.trim())}
function guard(next){
 if(working)return
 if(window.intake?.active())return intake.guard(next)
 if(forms.active())return forms.guard(next)
 if(hold)return
 if(!dirty()){close();return next()}
 const values=getValues();hold={next,values,focus:document.activeElement.id}
 modal('discard','放弃未保存的修改？','<p>离开后，刚填写的教材名称、来源说明和版次会丢失。</p>',btn('stay','继续编辑','primary')+btn('discard','放弃并离开','aux'),'stay')
}
function cancel(){
 if(dialog==='discard'){const v=hold;hold=null;return bind(v.values,v.focus)}
 guard(()=>{})
}
function fit(){
 const w=$('frame').clientWidth,h=$('frame').clientHeight,value=+$('device').value
 const width=value||Math.max(w,768),height=value?(value===768?1024:768):h,scale=Math.min(1,w/width,h/height)
 board.style.cssText=`width:${width}px;height:${height}px;transform:scale(${scale});left:${(w-width*scale)/2}px;top:${(h-height*scale)/2}px`
}
function resize(){let was=narrow();fit();if(narrow()!==was){if(dialog==='nav')close();render()}}
function choose(s){$('scene').value=scene;guard(()=>reset(s))}
function init(){
 $('scene').innerHTML=Object.entries(groups).map(([label,v])=>`<optgroup label="${label}">${Object.entries(v).map(([k,t])=>opt(k,t,'')).join('')}</optgroup>`).join('')
 $('device').value=['1366','1024','768'].includes(params.get('device'))?params.get('device'):'fit'
 document.body.classList.toggle('pure',params.has('pure'))
 fit()
 $('device').onchange=resize;$('scene').onchange=ev=>choose(ev.target.value);$('restart').onclick=()=>choose(scene)
 $('pure').onclick=()=>{document.body.classList.toggle('pure');resize()}
 $('guide').onclick=()=>{const text=guide();if(dialog||forms.active()||window.intake?.active())return alert(text);modal('guide','走查提示','<p>'+text+'</p>')}
 window.addEventListener('resize',resize)
 let saved;try{saved=performance.getEntriesByType('navigation')[0]?.type==='reload'&&history.state?.key&&sessionStorage.getItem(key)}catch{}
 if(saved&&JSON.parse(saved).token===history.state.key){
  S=JSON.parse(saved);R=history.state.R;scene=S.scene;$('scene').value=scene;if(S.read==='loading')S.read=''
  render()
 }else reset(Object.hasOwn(options,params.get('scene'))?params.get('scene'):params.has('textbook')?'direct':'preview',true)
}


function courseSelect(){
 const choosing=R.view==='choose'
 const set=S.courses.filter(c=>c.domainId===S.chosen)
 const bound=c=>S.books.find(b=>b.course===c.id)
 const available=set.filter(c=>!choosing||!bound(c))
 if(!available.some(c=>c.id===S.selected))S.selected=available[0]?.id||''
 return `<section class="paper stacked bookChoice"><h2>${choosing?'选择所属课程':'课程'}</h2>
 ${choosing?'<p class="soft">每门课程只能绑定一本教材。已绑定的课程不可重复选择。</p>':''}
 <div class="lineup"><label for="pickDomain">所属领域</label><select id="pickDomain">${S.domains.map(d=>opt(d.id,d.name,S.chosen)).join('')}</select>${btn('newDomain','新建领域')}</div>
 <div class="lineup"><label for="pickCourse">课程</label><select id="pickCourse" ${available.length?'':'disabled'}>${available.length?'':opt('','暂无可选课程','')}${set.map(c=>`<option value="${c.id}" ${c.id===S.selected?'selected':''} ${choosing&&bound(c)?'disabled':''}>${esc(c.name)}${bound(c)?'　· 已绑定':''}</option>`).join('')}</select>${btn('newCourse','创建课程')}</div>
 ${available.length?'':'<p class="soft">该领域暂无可选课程。请创建课程或切换领域。</p>'}
 <div class="bar">${btn('enter',choosing?'下一步，绑定教材':'查看教材原件','primary',S.selected?'':'disabled')}${choosing?btn('list','返回教材列表'):''}</div></section>`
}
function other(){
 if(R.view==='invalid')return launch('无法打开指定教材',R.why||'教材不存在或已无法访问。请核对原链接，或按名称重新查找。',btn('list','查找教材','primary')+btn('catalog','返回课程列表','aux'),'search')
 if(R.view==='list')return list()
 if(['choose','catalog'].includes(R.view))return courseSelect()
 if(R.view==='goals')return `<section class="paper stacked"><h2>创建学习目标</h2><div class="bar"><label for="goalName">目标名称</label><input id="goalName" value="${esc(S.goal)}"></div><p>${target}</p><p>此课程尚无已发布领域模型。${btn('goalBook','查看教材')}</p></section>`
 if(R.view==='domains')return '<section class="paper stacked"><h2>领域管理</h2>'+S.domains.map(d=>'<div>'+btn('catalog:'+d.id,esc(d.name))+'</div>').join('')+'</section>'
 return launch(names[R.view],course()?.name||'本批仅核对进入与返回。',btn('return','返回教材原件','primary'),'files')
}
function list(){
 const l=S.list
 if(S.read==='domain')return launch('暂时无法读取领域','目前无法核对可用范围。请重新读取后再选择教材。',btn('read','重新读取','primary'))
 const query=`<form id="filters" class="filtersRow"><label for="filterDomain">领域</label>
 <select id="filterDomain">${opt('','全部领域',l.domain)}${S.domains.map(d=>opt(d.id,d.name,l.domain)).join('')}</select>
 <label for="filterName">教材名称</label><div class="find">${icon('search',16)}<input id="filterName" type="search" value="${esc(l.q)}" placeholder="按教材名称搜索" maxlength="512"></div>
 <div class="shortActions">${btn('search','搜索','aux blue')}${btn('clear','重置')}${btn('choose',icon('plus',16)+'创建教材','primary right',job()?'disabled':'')}</div></form>`
 const records=S.books.filter(b=>(!l.domain||S.courses.find(c=>c.id===b.course)?.domainId===l.domain)&&b.title.includes(l.q))
 const n=records.length,pages=Math.ceil(n/l.size)
 l.page=Math.max(1,Math.min(l.page,pages))
 const rows=records.slice((l.page-1)*l.size,l.page*l.size).map(b=>{
  const c=S.courses.find(c=>c.id===b.course),missing=!S.domains.some(d=>d.id===c.domainId)
  const style=['待补充','待核对','部分未导入'].includes(b.status)?'warn':b.status==='教材已采用'?'good':b.status==='解析未完成'?'fail':''
  return `<tr class="${l.last===b.id?'picked':''}"><td>${btn('show:'+b.id,esc(b.title),'name',missing?'disabled':'')}<span class="tagID">${b.id.slice(0,8)}…</span><span class="tight subline">${esc(b.source)} · ${esc(b.edition||'—')}</span></td>
  <td>${esc(domain(c.domainId))}<span class="subline">${esc(c.name)}</span></td>
  <td class="loose">${esc(b.edition||'—')}</td><td class="loose">${esc(b.source)}</td>
  <td><span class="status ${style}">${esc(b.status)}</span></td>
  <td><div class="rowAct">${missing?btn('retryDomain','重新读取'):btn('remove:'+b.id,'删除','link danger',b.block||job()?'disabled':'')}</div>${b.block?'<div class="soft" style="text-align:right">已有内容</div>':''}</td></tr>`
 }).join('')
 const temp=S.read?S.read==='loading'?'正在读取教材列表…':'教材列表读取失败。'+btn('read','重新读取'):n?'':l.q||l.domain?'没有匹配的教材。'+btn('clear','清除条件'):'暂无教材，可先为课程创建教材。'
 const page=`<div class="paging"><span aria-live="polite">共 ${n} 条</span>
 <select id="size" class="right" aria-label="每页条数">${[10,20,50,100].map(k=>opt(k,k+' 条/页',l.size)).join('')}</select>
 ${btn('page:'+(l.page-1),icon('chevron-left',14),'','aria-label="上一页" '+(l.page<=1?'disabled':''))}
 ${Array.from({length:pages},(_,i)=>btn('page:'+(i+1),i+1,'',i+1===l.page?'aria-current="page"':'')).join('')}
 ${btn('page:'+(l.page+1),icon('chevron-right',14),'','aria-label="下一页" '+(l.page>=pages?'disabled':''))}
 <label>前往 <input id="jump" value="${l.page}" inputmode="numeric" aria-label="跳至页码" ${pages<2?'disabled':''}> 页</label></div>`
 return `<section class="paper bookList">${query}<p class="isQuery" role="status" id="queryHint" hidden></p>
 <table aria-label="教材列表"><colgroup><col><col width="26%"><col width="11%" class="loose"><col width="15%" class="loose"><col width="126"><col width="108"></colgroup>
 <thead><tr><th>教材名称<span class="tight">来源及版次</span></th><th>所属领域与课程</th><th class="loose">版次</th><th class="loose">来源</th><th>处理状态</th><th>操作</th></tr></thead>
 <tbody>${temp?'<tr><td class="blank" role="status" colspan="6">'+temp+'</td></tr>':rows}</tbody></table>${S.read?'':page}</section>`
}
const getValues=()=>Object.fromEntries(['title','source','edition'].map(k=>[k,$(k).value]))
function bind(values={},focus='title'){
 if(current()||job())return
 const fields=[['title','教材名称','例如，第一单元 分数除法'],['source','来源说明','出版社、教材来源等'],['edition','版次','例如，第 1 版']]
 const inputs=fields.map(([k,label,hint])=>`<div class="stack"><label for="${k}">${label}<span class="soft">${k==='title'?'必填':'选填'}</span></label>
 <input id="${k}" maxlength="512" placeholder="${hint}" value="${esc(values[k])}" ${k==='title'?'required aria-describedby="bindError"':''}>${k==='title'?'<p class="msgError" id="bindError" role="alert"></p>':''}</div>`).join('')
 editing=true
 modal('bind','绑定教材',`<div class="summary">所属课程　<strong>${esc(course().name)}</strong></div>${inputs}<p class="finePrint" id="bindProgress" role="status">确认绑定后，再选择并导入原件。</p>`,btn('cancel','取消','aux')+btn('submit','确认绑定','primary'),focus||'title')
}
function wait(text,done){
 working=true
 const progress=$('bindProgress')
 if(progress)progress.textContent=text
 else overlay.querySelector('.body').insertAdjacentHTML('beforeend','<p role="status">'+text+'</p>')
 overlay.querySelectorAll('button,input').forEach(el=>el.disabled=true)
 timer=setTimeout(()=>{working=false;done()},520)
}
function submit(){
 const values=getValues()
 if(!values.title.trim()){$('bindError').textContent='请填写教材名称。';$('title').setAttribute('aria-invalid','true');$('title').focus();return}
 const payload={id:crypto.randomUUID(),kind:'bind',course:R.course,values}
 S.pending=payload;editing=false;persist()
 wait('正在绑定教材…',()=>{
  if(['bindLost','bindMissing'].includes(scene)&&!S.tried){S.tried=true;return pendingDialog()}
  if(scene==='bindRejected'&&!S.tried){S.tried=true;S.pending=null;persist();bind(values);$('bindError').textContent='绑定未成功，填写的内容已保留。请核对后再提交。';return}
  commit()
 })
}
function commit(){
 const p=S.pending
 if(!p||p.course!==R.course&&p.kind==='bind')return
 if(p.kind==='remove')return erase(p.bookId)
 S.pending=null
 const other=scene==='bindRace'&&!S.tried
 S.tried=true
 if(!current()){
  const v=p.values
  S.books.unshift({id:crypto.randomUUID(),title:other?'第一单元 分数除法（教师版）':v.title.trim(),course:R.course,source:v.source.trim()||v.title.trim(),edition:v.edition.trim(),files:[],status:'待导入'})
 }
 if(scene==='bindReload')S.read='saved'
 close();updateUrl();render()
 if(other)modal('notice','此课程已绑定其他教材','<p>其他管理员先完成了绑定。你的提交未覆盖已有教材。</p><p class="summary">'+esc(current().title)+'</p>',btn('cancel','查看当前教材','primary'))
 else if(!S.read)toast('已绑定教材，可以导入原件')
}
function pendingDialog(){
 const p=S.pending
 if(!p)return
 const label=p.kind==='bind'?'绑定':'删除'
 const text=p.retry?'已确认未收到原请求，可用原请求继续登记。':'尚未收到'+label+'结果，请先核对。关闭后也可以从「待处理」找回。'
 modal('pending',label+'结果待核对',`<p class="summary">${esc(p.values?.title||p.title)}</p><p>${text}</p><p class="soft">请求编号　${p.id}</p>`,btn('cancel','稍后核对','aux')+(p.retry?btn('repeat','继续本次登记','primary'):btn('check','核对结果','primary')),p.retry?'repeat':'check')
 render()
}
function remove(id){
 const b=S.books.find(x=>x.id===id)
 if(!b||job())return
 S.deleting=id
 if(b.block)return modal('notice','暂时不能删除教材','<p>《'+esc(b.title)+'》已有教材内容。请先清理教材内容，再回来删除。</p>',btn('cancel','返回','aux'))
 if(scene==='checkFail'&&!S.checked){S.checked=true;return modal('notice','未能核对关联内容','<p>暂时无法确认是否已有教材内容。此次未执行删除。</p>',btn('cancel','取消','aux')+btn('review','重新核对','primary'))}
 const c=S.courses.find(c=>c.id===b.course)
 modal('remove','删除教材？',`<dl class="data summary"><dt>教材名称</dt><dd>${esc(b.title)}</dd><dt>所属课程</dt><dd>${esc(c.name)}</dd><dt>教材 ID</dt><dd>${b.id}</dd></dl>
 <p>${b.files.length?'将同时删除 '+b.files.length+' 份原件。':''}课程会保留，可以重新绑定教材。</p><p class="msgError" id="removeError" role="alert"></p>`,btn('cancel','取消','aux')+btn('erase','确认删除','primary exit'))
}
function erase(id){
 const i=S.books.findIndex(b=>b.id===id)
 if(i<0||S.books[i].block)return
 const b=S.books[i]
 S.books.splice(i,1);S.pending=null;S.deleting=null
 if(R.view==='original'){R.bookId=null;S.selected=b.course}
 close();updateUrl();render();toast('教材已删除，所属课程已保留')
}
function confirmDelete(){
 const b=S.books.find(b=>b.id===S.deleting)
 if(!b||b.block)return
 S.pending={kind:'remove',course:b.course,id:crypto.randomUUID(),bookId:b.id,title:b.title};persist()
 wait('正在删除教材…',()=>{
  if(scene==='removeLost'&&!S.tried){S.tried=true;return pendingDialog()}
  if(scene==='changed'){
   b.block=true;b.status='待核对';S.pending=null;render()
   return modal('notice','删除已停止','<p>刚刚检测到新增的教材内容。已保留教材和原件，请先处理关联内容。</p>',btn('cancel','返回','aux'))
  }
  if(scene==='removeFail'&&!S.tried){S.tried=true;S.pending=null;persist();remove(b.id);$('removeError').textContent='删除失败，教材仍然保留。请重试或取消。';return}
  erase(b.id)
 })
}

function openBook(b,from){
 if(!b)return move(entry('invalid'))
 if(from==='list')S.list.last=b.id
 S.chosen=S.courses.find(x=>x.id===b.course).domainId;S.selected=b.course
 move({...entry('original',b.course),bookId:b.id,from})
}
function reload(){
 if(S.read==='loading')return
 S.read='loading';render()
 timer=setTimeout(()=>{S.read='';render()},490)
}
function search(){
 const q=$('filterName').value.trim(),domain=$('filterDomain').value
 if(scene==='searchFail'&&!S.searchFailed){
  S.searchFailed=true;persist()
  $('queryHint').hidden=false;$('queryHint').innerHTML='查询失败，仍显示上次结果。'+btn('search','重新搜索')
  return
 }
 Object.assign(S.list,{q,domain,page:1,pos:0})
 reload()
}
function details(b){
 const values=[['教材名称',b.title],['所属课程',course().name],['教材 ID',b.id],['来源说明',b.source],['版次',b.edition||'—'],['当前状态',b.status],['文件顺序',b.files.length?b.files.map(f=>f.name).join('、'):'未导入']]
 modal('info','教材详情','<dl class="data">'+values.map(([k,v])=>'<dt>'+k+'</dt><dd>'+esc(v)+'</dd>').join('')+'</dl>',btn('cancel','关闭','aux'))
}
function tray(){
 const n=job()?1:0
 const task=S.receipt?'核对原件登记':S.pending?.kind==='remove'?'核对删除结果':'核对教材绑定'
 const rows=['教材核对','领域模型核对','基准题处理','题库完善与核验','错题归属审核','操作核对与异常处理']
 modal('tray','待处理事项','<div class="trayBody">'+(!n?'<p>当前没有待处理事项。</p>':'')+rows.map((t,i)=>`<section class="jobGroup"><h3>${t}　${i===5?n:0}</h3>${i===5&&n?btn('resume','<span>'+task+'<small class="soft">'+esc(S.receipt?S.books.find(b=>b.id===S.receipt.bookId)?.title:job().values?.title||job().title)+'</small></span>'+icon('chevron-right'),'goJob'):''}</section>`).join('')+'</div>')
}
function run(command){
 const [k,id]=command.split(':'),b=current(),l=S.list
 switch(k){
 case 'submit':return submit()
 case 'stay':return cancel()
 case 'discard':{const fn=hold.next;close();return fn()}
 case 'cancel':return cancel()
 case 'check':return wait('正在核对本次操作…',()=>{
  if(scene==='bindMissing'){S.pending.retry=true;return pendingDialog()}
  commit()
 })
 case 'repeat':return wait('正在继续原请求…',commit)
 case 'resume':{
  const p=job();if(!p)return
  const dest=S.receipt?S.books.find(x=>x.id===p.bookId)?.course:p.course
  close();if(R.course!==dest)move(entry('original',dest))
  if(S.receipt)return intake.restore()
  return pendingDialog()
 }
 case 'menu':if(narrow())return modal('nav');S.collapsed=!S.collapsed;render();return base.querySelector('[data-cmd=menu]').focus()
 case 'jobs':return tray()
 case 'account':return AdminDesk.account()
 case 'nav':
  if(id==='domains')return move({...S.last||entry('domains')})
  if(globalKeys.includes(id))return move(entry(id))
  if(id==='original'&&S.lastOriginal?.course===R.course)return move({...S.lastOriginal})
  return move(entry(id,R.course))
 case 'return':return move(S.lastOriginal?{...S.lastOriginal}:entry('original','c0'))
 case 'back':return move(entry(R.from==='goals'?'goals':'list'))
 case 'domains':return move(entry('domains'))
 case 'catalog':S.chosen=id||S.chosen;S.selected=R.course;return move(entry('catalog'))
 case 'goalBook':return openBook(S.books.find(book=>book.id===first),'goals')
 case 'list':return move(entry('list'))
 case 'choose':S.chosen=l.domain||'d0';return move(entry('choose'))
 case 'enter':{const pick=S.selected,choose=R.view==='choose';move({...entry('original',pick),from:choose?'list':''});if(choose)bind();return}
 case 'newDomain':return forms.open('domain',null,'fromBook')
 case 'newCourse':return forms.open('course')
 case 'bind':return bind()
 case 'lostReview':{const received=S.lostProof.files;S.lostProof=null;return demo.imported(received)}
 case 'read':return reload()
 case 'show':return openBook(S.books.find(b=>b.id===id),'list')
 case 'retryDomain':S.courses[1].domainId='d0';return reload()
 case 'import':return intake.open('pick')
 case 'search':return search()
 case 'clear':Object.assign(l,{page:1,domain:'',q:'',pos:0});return render()
 case 'page':l.page=Math.max(1,Number(id)||1);l.pos=0;return render()
 case 'remove':return remove(id)
 case 'review':return remove(S.deleting)
 case 'erase':return confirmDelete()
 case 'details':return details(b)
 case 'copy':return copyID(id)
 case 'selectID':return $('copyId').select()
 case 'failures':return modal('notice','未导入的原件','<ol>'+b.failed.map(f=>'<li>'+esc(f)+'</li>').join('')+'</ol><p>已登记的原件会保留，不能单独补页。需要重新导入整本时，请先确认可删除教材，再删除、重新绑定并完整导入。</p>',btn('cancel','返回核对','aux'))
 }
}
async function copyID(id){
 try{await navigator.clipboard.writeText(id);toast('已复制教材完整编号')}
 catch{modal('copy','复制教材编号','<p>浏览器未允许直接复制，请手动复制完整编号。</p><input readonly aria-label="教材编号" id="copyId" value="'+id+'">',btn('selectID','全选编号','aux'));$('copyId').select()}
}
function queryHint(){
 const l=S.list
 $('queryHint').hidden=l.q===$('filterName').value.trim()&&l.domain===$('filterDomain').value
 $('queryHint').textContent='新条件尚未提交。当前显示'+(l.domain?domain(l.domain):'全部领域')+(l.q?'中名称含「'+l.q+'」':'')+'的教材。'
}
board.addEventListener('click',ev=>{
 const a=ev.target.closest('[data-cmd]')
 if(working)return
 if(ev.target===overlay&&dialog==='nav')return close()
 if(!a||a.disabled)return
 if(!dialog)a.focus({preventScroll:true})
 run(a.dataset.cmd)
})
base.addEventListener('submit',e=>{e.preventDefault();if(e.target.id==='filters')search()})
base.addEventListener('input',e=>{
 if(e.target.id==='goalName'){S.goal=e.target.value;persist()}
 if(['filterName','filterDomain'].includes(e.target.id))queryHint()
})
base.addEventListener('change',e=>{
 const el=e.target
 if(el.id==='pickDomain'){S.chosen=el.value;S.selected='';render();$('pickDomain').focus()}
 if(el.id==='pickCourse'){S.selected=el.value;persist()}
 if(el.id==='size'){S.list.size=+el.value;run('page:1');$('size').focus()}
 if(el.id==='jump')run('page:'+parseInt(el.value,10))
})
overlay.addEventListener('input',e=>{
 if(e.target.id==='title'){$('bindError').textContent='';e.target.removeAttribute('aria-invalid')}
})
document.addEventListener('keydown',e=>{
 if(e.isComposing||forms.active()||intake.active()||e.defaultPrevented)return
 if(e.key==='Enter'&&e.target.id==='jump'){e.preventDefault();e.target.blur();$('jump')?.focus();return}
 if(!dialog){if(e.key==='Escape'&&document.body.classList.contains('pure')&&!params.has('pure'))$('pure').click();return}
 if(working){if(e.key==='Tab')e.preventDefault();return}
 if(e.key==='Escape'){e.preventDefault();cancel()}
 if(e.key==='Enter'&&dialog==='bind'&&e.target.tagName==='INPUT'){e.preventDefault();submit()}
 if(e.key==='Tab'){
  const a=[...overlay.querySelectorAll('button:enabled,input:enabled')]
  if(!a.includes(e.target)||e.target===(e.shiftKey?a[0]:a.at(-1))){e.preventDefault();(e.shiftKey?a.at(-1):a[0]).focus()}
 }
})
window.addEventListener('beforeunload',e=>{if(dirty()||(!cached&&job()&&!intake.active())){e.preventDefault();e.returnValue=''}})
window.addEventListener('popstate',e=>{
 const next=e.state
 if(dialog||forms.active()||intake.active()){
  updateUrl(true)
  if(dialog==='discard')return cancel()
  return guard(()=>{if(next?.key===S.token)move(next.R,false)})
 }
 if(next?.key!==S.token)return updateUrl()
 R=next.R;S.read='';render()
})
function guide(){
 if(scene in binding)return '从未绑定课程进入，填写教材名称后试试取消或 Esc。确认后核对教材与原件是否分开。回执中断时可稍后从待处理恢复。'
 if(scene in uploading)return '先核对文件顺序，再导入。模拟结果按所选场景给出。本地文件只展示文件信息，预览用第一单元样例。'
 if(scene in deleting)return '核对课程、教材、编号与原件数。先取消，再确认。已有内容时不允许删除，删除成功后课程保留。'
 if(scene in reading)return '导入序号 1 对应印刷页 2。试试跳页、缩放和平移，进入全屏再按 Esc，检查页码、缩略图和阅读位置。'
 return '从学习目标或教材列表打开教材，检查当前课程、刷新和返回。列表创建时先定位未绑定课程，再登记教材。'
}
AdminDesk.protect(guard);
init()
})();
