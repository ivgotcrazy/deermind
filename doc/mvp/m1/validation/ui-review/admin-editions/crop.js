// 百分比坐标相对整张原页。拖动只预览，松手后才更新外部草稿。
const Crop=(()=>{
 const edges={n:'上边',e:'右边',s:'下边',w:'左边',nw:'左上角',ne:'右上角',sw:'左下角',se:'右下角'};
 const bound=(n,min=0,max=100)=>Math.max(min,Math.min(max,n));
 const round=n=>Math.round(n*10)/10;
 const rectangle=([x,y],[u,v])=>[Math.min(x,u),Math.min(y,v),Math.abs(x-u),Math.abs(y-v)].map(round);
 function position(element,box){
  element.hidden=!box;
  if(!box)return;
  const [x,y,w,h]=box;
  Object.assign(element.style,{left:x+'%',top:y+'%',width:w+'%',height:h+'%'});
 }
 function shift([x,y,w,h],mode,dx,dy){
  if(mode==='move')return [bound(x+dx,0,100-w),bound(y+dy,0,100-h),w,h].map(round);
  const right=x+w,bottom=y+h;
  const l=mode.includes('w')?bound(x+dx,0,right-.1):x;
  const t=mode.includes('n')?bound(y+dy,0,bottom-.1):y;
  const r=mode.includes('e')?bound(right+dx,x+.1):right;
  const b=mode.includes('s')?bound(bottom+dy,y+.1):bottom;
  return [l,t,r-l,b-t].map(round);
 }
 function mount(element,{src,box=null,reference=null,editable=false,error=false,onChange,onRetry,onState}){
  const page=document.createElement('div');
  page.className='crop-page';
  element.replaceChildren(page);
  const stack=[];
  let current=box,drag=null,redrawing=false,anchor=null,cursor=[50,50];
  const drawing=()=>redrawing||!current;
  page.innerHTML='<img class="crop-image" draggable="false" alt="教材原页">'+
   '<div class="crop-reference" aria-label="核对参考范围（只读）"></div>'+
   '<div class="crop-box" data-mode="move"></div><span class="crop-point" hidden></span>';
  const image=page.querySelector('img'),area=page.querySelector('.crop-box'),point=page.querySelector('.crop-point');
  position(page.querySelector('.crop-reference'),reference);
  position(area,current);
  function fail(){
   if(!page.isConnected)return;
   for(const control of page.closest('.scan')?.querySelectorAll('.cropActions button:not([data-act=cancelBox])')||[])control.disabled=true;
   if(page.closest('.scan')?.querySelector('.cropActions'))page.closest('.scan').querySelector('#key').textContent='选区已保留';
   editable=false;
   page.removeAttribute('tabindex');
   page.removeAttribute('aria-label');
   page.className='crop-error';
   page.innerHTML='<span role="status">教材原页加载失败，已保留当前选区。</span><button class="crop-retry" type="button">重新加载</button>';
   page.querySelector('button').onclick=()=>onRetry?.();
  }
  image.onerror=fail;
  if(error||!src)fail();
  else image.src=src;
  if(editable){
   page.classList.add('crop-editable');
   page.setAttribute('role','group');
   page.setAttribute('aria-label','原图选区。方向键移动，按住 Shift 精调。重新框选时用回车确定两个对角。');
   page.tabIndex=0;
   for(const [mode,name] of Object.entries(edges)){
    const handle=document.createElement('button');
    handle.type='button';
    handle.dataset.mode=mode;
    handle.setAttribute('aria-label','调整'+name);
    Object.assign(handle.style,{cursor:mode+'-resize',left:mode.includes('w')?'0':mode.includes('e')?'100%':'50%',top:mode.includes('n')?'0':mode.includes('s')?'100%':'50%'});
    area.append(handle);
   }
   page.onpointerdown=begin;
   page.onpointermove=preview;
   page.onpointerup=e=>{
    if(drag?.id===e.pointerId)commit(preview(e));
   };
   page.onpointercancel=page.onlostpointercapture=e=>{if(drag?.id===e.pointerId)cancel()};
   page.onkeydown=keyboard;
   refresh();
  }
  function refresh(){
   position(area,current);
   page.classList.toggle('crop-drawing',drawing());
   point.hidden=!drawing();
   point.style.left=cursor[0]+'%';
   point.style.top=cursor[1]+'%';
   onState?.({drawing:drawing(),canUndo:stack.length>0});
  }
  function cancel(){
   if(!editable)return;
   drag=null;anchor=null;redrawing=false;
   refresh();
  }
  function commit(next,remember=true){
   if(!editable)return;
   if((next&&(!next[2]||!next[3]))||String(next)===String(current))return cancel();
   if(remember)stack.push(current);
   current=next;
   if(!current)cursor=[50,50];
   cancel();
   onChange?.(current?.slice()??null);
  }
  function location(e){
   const r=image.getBoundingClientRect();
   return [round(bound((e.clientX-r.left)*100/r.width)),round(bound((e.clientY-r.top)*100/r.height))];
  }
  function begin(e){
   if(!editable||drag||e.button!==0||!e.isPrimary||!image.naturalWidth)return;
   const mode=drawing()?'draw':e.target.closest('[data-mode]')?.dataset.mode;
   if(!mode)return;
   anchor=null;
   drag={id:e.pointerId,mode,from:location(e)};
   page.focus({preventScroll:true});
   page.setPointerCapture(e.pointerId);
   e.preventDefault();
  }
  function preview(e){
   if(drag?.id!==e.pointerId)return;
   const {from,mode}=drag,to=location(e);
   const result=mode==='draw'?rectangle(from,to):shift(current,mode,to[0]-from[0],to[1]-from[1]);
   position(area,result);
   return result;
  }
  function keyboard(e){
   if(!editable)return;
   if(e.key==='Escape'&&(drag||redrawing||anchor)){
    e.preventDefault();e.stopPropagation();cancel();return;
   }
   if(drag)return;
   const n=e.shiftKey ? .1 : 1;
   const delta={ArrowLeft:[-n,0],ArrowRight:[n,0],ArrowUp:[0,-n],ArrowDown:[0,n]}[e.key];
   if(delta){
    e.preventDefault();e.stopPropagation();
    if(!drawing())return commit(shift(current,e.target.dataset.mode||'move',...delta));
    cursor=cursor.map((v,i)=>round(bound(v+delta[i])));
    refresh();
    if(anchor)position(area,rectangle(anchor,cursor));
   }else if(drawing()&&(e.key==='Enter'||e.key===' ')){
    e.preventDefault();e.stopPropagation();
    if(anchor)commit(rectangle(anchor,cursor));
    else anchor=cursor;
   }
  }
  return {
   refresh,clear:()=>commit(null),reset:()=>commit(box),cancel,
   undo(){if(stack.length)commit(stack.pop(),false);else cancel()},
   redraw(){
    if(!editable)return false;
    redrawing=!redrawing;
    anchor=null;drag=null;
    if(current)cursor=current.slice(0,2);
    refresh();page.focus({preventScroll:true});
    return drawing();
   }
  };
 }
 return {mount};
})();
