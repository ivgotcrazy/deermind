// 只使用当前样板提供的页图。原页号始终按导入顺序计算。
window.reader=(()=>{
 const key='deermind.review.original.read.v01'
 const svg=path=>`<svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${path}"/></svg>`
 const expand=svg('M8 3H3v5m13-5h5v5M3 16v5h5m8 0h5v-5')
 const shrink=svg('M3 8h5V3m8 0v5h5M3 16h5v5m8 0v-5h5')
 const button=(id,title,content)=>`<button type="button" data-r="${id}" aria-label="${title}" title="${title}">${content}</button>`
 let cleanup
 function stop(){cleanup?.();cleanup=null}
 function reset(){try{sessionStorage.removeItem(key)}catch{}}
 function mount(host,book,mode){
  stop()
  const board=host.closest('#board'),base=host.closest('#base')
  const pages=book.files.flatMap(f=>Array.from({length:f.pages},(_,i)=>({
   name:f.name+(f.pages>1?' · 第 '+(i+1)+' 页':''),photo:2+((f.photo||2)-2+i)%9
  })))
  const signature=JSON.stringify(book.files.map(f=>[f.name,f.pages,f.photo]))
  const state={n:1,scale:'page',factor:1,rail:true,signature}
  let previous={}
  try{previous=JSON.parse(sessionStorage.getItem(key))||{}}catch{}
  if(previous[book.id]?.signature===signature)Object.assign(state,previous[book.id])
  function save(){
   previous[book.id]=state
   try{sessionStorage.setItem(key,JSON.stringify(previous))}catch{}
  }
  let badIndex=mode==='indexError',badPage=mode==='pageError',badThumb=mode==='thumbError'
  let factor=1,full=false,timer,drag
  const root=document.createElement('div')
  root.className='rdShell'
  root.setAttribute('aria-label','教材原件预览')
  root.innerHTML=`<div class="rdTools">
    <div class="rdOrigin">${button('rail','切换缩略图',icon('panel-left',16))}<strong>原件预览</strong><span></span></div>
    <div class="rdStep">${button('prev','上一页',icon('chevron-left',16))}<label for="rdPage">原页</label><input id="rdPage" inputmode="numeric" aria-label="跳转到原页" maxlength="6" autocomplete="off"><span></span>${button('next','下一页',icon('chevron-right',16))}</div>
    <div class="rdZoom">${button('minus','缩小',svg('M5 12h14'))}${button('fit','恢复整页','—')}${button('plus','放大',icon('plus',16))}
     <select id="rdScale" aria-label="缩放方式"><option value="page">适合整页</option><option value="width">适合宽度</option><option value="actual">原始大小</option><option value="manual" disabled>自定义</option></select>
    </div>
    ${button('full','全屏阅读',expand)}
   </div>
   <div class="rdHint" role="alert" hidden></div><span class="rdVoice" role="status"></span>
   <div class="rdView"><div class="rdRail" role="region" aria-label="原页缩略图"></div><div class="rdCanvas" tabindex="0" role="region" aria-label="原页图像"></div></div>`
  host.replaceChildren(root)
  const q=s=>root.querySelector(s),b=id=>q('[data-r='+id+']')
  const canvas=q('.rdCanvas'),rail=q('.rdRail'),entry=q('#rdPage'),zoom=q('#rdScale'),hint=q('.rdHint')
  const original=n=>rail.querySelector('[data-original="'+n+'"]')
  function showMessage(msg,retry){
   canvas.replaceChildren()
   canvas.classList.remove('rdPan')
   const message=document.createElement('div')
   message.className='rdStatus';message.setAttribute('role','status')
   message.textContent=msg
   if(retry)message.insertAdjacentHTML('beforeend',button('retry',retry,retry))
   canvas.append(message)
   q('.rdZoom').querySelectorAll('button,select').forEach(el=>el.disabled=true)
   b('fit').textContent='—'
  }
  function fit(){
   const img=q('.rdCanvas>img')
   if(!img||!img.naturalWidth)return
   const w=canvas.clientWidth-34,h=canvas.clientHeight-34
   const sized=state.scale==='width'?w/img.naturalWidth:Math.min(w/img.naturalWidth,h/img.naturalHeight)
   factor=['page','width'].includes(state.scale)?Math.max(.01,sized):state.factor
   img.style.width=Math.floor(img.naturalWidth*factor)+'px'
   img.hidden=false
   canvas.classList.toggle('rdPan',img.offsetWidth>w||img.offsetHeight>h)
   b('fit').textContent=Math.round(factor*100)+'%'
   b('fit').disabled=zoom.disabled=false
   b('minus').disabled=factor<=.05;b('plus').disabled=factor>=5
   zoom.value=state.scale
  }
  function scale(value,step=0){
   if(zoom.disabled)return
   state.factor=value==='manual'?Math.min(5,Math.max(.05,Math.round((factor+step)*100)/100)):1
   state.scale=value==='manual'&&state.factor===1?'actual':value
   fit()
   if(value!=='manual')canvas.scrollTo(0,0)
   save()
  }
  function thumbs(){
   rail.hidden=badIndex||!pages.length||!state.rail
   b('rail').setAttribute('aria-pressed',!rail.hidden)
   if(rail.hidden)return
   if(!rail.childElementCount)pages.forEach((page,i)=>{
    const n=i+1,el=document.createElement('button')
    el.type='button';el.dataset.original=n;el.tabIndex=-1;el.title=page.name
    el.innerHTML=`<span class="rdTile"></span>原页 ${n}`
    rail.append(el)
    const tile=el.firstChild,img=new Image()
    const failed=()=>{
     tile.textContent='加载失败';tile.classList.add('rdFailed')
     el.insertAdjacentHTML('afterend',button('thumbRetry','重试原页 '+n+' 的缩略图','重试缩略图'))
    }
    if(badThumb&&n===1)return failed()
    img.alt='';img.loading='lazy';img.onerror=failed;img.src=demo.photo(page.photo)
    tile.append(img)
   })
   const old=rail.querySelector('[aria-current]')
   if(old){old.removeAttribute('aria-current');old.tabIndex=-1}
   const active=original(state.n)
   active.setAttribute('aria-current','page');active.tabIndex=0
   const dy=active.getBoundingClientRect(),view=rail.getBoundingClientRect()
   if(dy.top<view.top||dy.bottom>view.bottom)rail.scrollTop+=active.offsetTop-rail.offsetTop-rail.scrollTop-8
  }
  function jump(n){
   if(badIndex||!pages.length)return
   if(!Number.isInteger(n)||n<1||n>pages.length){
    entry.value=state.n
    hint.textContent='请输入 1 到 '+pages.length+' 之间的整数。当前仍为原页 '+state.n+'。'
    hint.hidden=false
    return
   }
   const page=pages[n-1]
   hint.hidden=true
   state.n=n;entry.value=n
   b('prev').disabled=n===1;b('next').disabled=n===pages.length
   const file=q('.rdOrigin span')
   file.title=file.textContent=page.name
   q('.rdVoice').textContent='原页 '+n+'，共 '+pages.length+' 页。'+page.name
   save();thumbs()
   showMessage('正在读取原页…')
   const fail=()=>showMessage('原页 '+n+' 暂时无法显示。可重试或查看其他页。','重新读取')
   if(badPage&&n===1)return fail()
   const img=new Image()
   img.alt='原页 '+n+' · '+page.name;img.draggable=false;img.hidden=true
   img.onerror=()=>{if(img.isConnected)fail()}
   img.onload=()=>{if(img.isConnected){q('.rdStatus')?.remove();fit();canvas.scrollTo(0,0)}}
   canvas.append(img);img.src=demo.photo(page.photo)
  }
  function render(){
   const ready=pages.length&&!badIndex
   q('.rdStep span').textContent='/ '+(ready?pages.length:'—')
   b('rail').disabled=b('prev').disabled=b('next').disabled=entry.disabled=!ready
   if(ready){jump(state.n);return}
   thumbs()
   if(badIndex)showMessage('暂时无法读取原页列表。','重新读取')
   else showMessage('原件已登记，暂时没有可预览的原页。','重新检查')
  }
  function fullscreen(open){
   full=open;root.classList.toggle('rdFull',open)
   if(open){
    board.append(root);base.inert=true
    root.setAttribute('role','dialog');root.setAttribute('aria-modal','true')
   }else{
    host.append(root);base.inert=false
    root.removeAttribute('role');root.removeAttribute('aria-modal')
   }
   b('full').innerHTML=open?shrink:expand
   b('full').title=open?'退出全屏':'全屏阅读'
   b('full').setAttribute('aria-label',b('full').title)
   b('full').focus({preventScroll:true});thumbs()
  }
  function turn(step){
   const next=state.n+step
   if(next>0&&next<=pages.length)jump(next)
  }
  function keydown(event){
   if(event.defaultPrevented||event.isComposing||event.altKey||event.metaKey||event.ctrlKey)return
   if(!full&&(base.inert||board.querySelector('[aria-modal=true]')))return
   const el=event.target
   if(full&&event.key==='Escape'){
    event.preventDefault();event.stopImmediatePropagation();fullscreen(false);return
   }
   if(full&&event.key==='Tab'){
    const focusable=[...root.querySelectorAll('button:enabled,input:enabled,select:enabled,[tabindex="0"]')].filter(el=>el.tabIndex>=0&&el.offsetHeight)
    if(!focusable.includes(el)||el===(event.shiftKey?focusable[0]:focusable.at(-1))){
     event.preventDefault();(event.shiftKey?focusable.at(-1):focusable[0]).focus()
    }
    return
   }
   if(el.closest('input,select,textarea,[contenteditable=true]'))return
   const step=({ArrowLeft:-1,ArrowRight:1,ArrowDown:1,ArrowUp:-1})[event.key]
   if(!step||(!el.dataset.original&&['ArrowDown','ArrowUp'].includes(event.key)))return
   if(!root.contains(el)&&el.closest('button,a'))return
   event.preventDefault();turn(step)
   if(el.dataset.original)original(state.n)?.focus()
  }
  document.addEventListener('keydown',keydown,true)
  root.onclick=e=>{
   const btn=e.target.closest('button')
   if(!btn||btn.disabled)return
   if(btn.dataset.original)return jump(+btn.dataset.original)
   switch(btn.dataset.r){
    case 'prev':return turn(-1)
    case 'next':return turn(1)
    case 'minus':return scale('manual',-.1)
    case 'plus':return scale('manual',.1)
    case 'fit':return scale('page')
    case 'rail':state.rail=!state.rail;save();return thumbs()
    case 'full':return fullscreen(!full)
    case 'thumbRetry':{
     const n=btn.previousElementSibling.dataset.original
     badThumb=false;rail.replaceChildren();thumbs();original(+n)?.focus();return
    }
    case 'retry':
     badPage=badIndex=false;showMessage('正在重新读取…')
     timer=setTimeout(()=>{
      if(pages.length){render();canvas.focus({preventScroll:true})}
      else{showMessage('原页仍未就绪，请稍后再检查。','重新检查');b('retry').focus()}
     },350)
   }
  }
  entry.onfocus=()=>entry.select()
  entry.onchange=()=>jump(/^\d+$/.test(entry.value.trim())?Number(entry.value):0)
  entry.onkeydown=e=>{
   if(e.key==='Enter'&&!e.isComposing){e.preventDefault();entry.blur();entry.focus({preventScroll:true})}
  }
  entry.oninput=()=>hint.hidden=true
  zoom.onchange=()=>scale(zoom.value)
  canvas.onpointerdown=e=>{
   if(e.pointerType==='touch'||e.button!==0||!canvas.classList.contains('rdPan')||e.target.tagName!=='IMG')return
   canvas.setPointerCapture(e.pointerId)
   const ratio=canvas.getBoundingClientRect().width/canvas.offsetWidth
   drag={x:canvas.scrollLeft+e.clientX/ratio,y:canvas.scrollTop+e.clientY/ratio,ratio}
  }
  canvas.onpointermove=e=>{
   if(canvas.hasPointerCapture(e.pointerId)&&drag)canvas.scrollTo(drag.x-e.clientX/drag.ratio,drag.y-e.clientY/drag.ratio)
  }
  const resize=new ResizeObserver(()=>{fit();thumbs()})
  resize.observe(canvas)
  cleanup=()=>{
   document.removeEventListener('keydown',keydown,true)
   clearTimeout(timer);resize.disconnect()
   if(full)base.inert=false
   root.remove()
  }
  render()
 }
 return {mount,stop,reset}
})()
