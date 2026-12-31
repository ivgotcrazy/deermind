const scenes=$('#scene');
scenes.innerHTML=Object.entries(scenarios).map(([title,items])=>`<optgroup label="${title}">${Object.entries(items).map(([id,t])=>opt(id,t,'label')).join('')}</optgroup>`).join('');
function goPage(p){
 remember();guard(()=>{
  if(!picked()?.pages.includes(p)){
   const target=ctx.nodes.find(n=>n.pages[0]===p&&pending().some(c=>c.id===n.id))||
     ctx.nodes.find(n=>n.pages.length===1&&n.pages[0]===p&&n.box)||
     ctx.nodes.find(n=>n.kind==='section'&&n.pages.includes(p));
   if(target){filter=false;locate(target.id);}
  }
  page=p;tab='page';render(true);
 });
}
function rerender(action){remember();action();render();}
function switchNode(id){
 guard(()=>{locate(id);tab='tree';render(true);});
}
function adjust(mode){
 remember();
 if(mode==='adjust'){carriedCrop=null;priorBox=editing.box;adjusting=true;tab='page';}
 else{
  if(mode==='cancelBox')editing.box=priorBox;
  adjusting=false;tab='tree';
 }
 render(mode==='adjust');
 if(adjusting)$('.crop-page')?.focus({preventScroll:true});
}
function nav(label){
 if(label==='教材解析'&&(view==='parse'||scene==='unbound'))return;
 if(label==='教材内容'&&view==='versions')return;
 if(label==='教材解析')return changeView(job&&job!=='finished'?job:versions.length?'parse':'empty');
 if(label==='教材内容'&&scene!=='unbound')return guard(()=>changeView('versions'));
 modal(label,'本样板仅演示教材解析及相邻的版本操作。其他页面保留入口，可关闭后继续核对。');
}
function checkComplete(){
 const c=review(),n=picked();
 modal(c.missing?'确认无需补录？':'确认原内容正确？',
 `<b>${esc(name(n))}</b><p>将原样保留节点和截图，并记录本次核对结果。之后可重新核对。</p>`,
 c.missing?'无需补录':'确认原内容正确',()=>{
  c.result=c.missing?'无需补录':'原内容正确';c.note='管理员对照原页后保留原内容，未修改截图。';
  records=true;filter=false;render(true);toast('已完成核对，还剩 '+pending().length+' 处。');
 });
}
function act(key,arg,trigger){
 if(key==='close')return dismiss();
 if(key==='yes'){const cb=modalCallback;dismiss();return cb?.();}
 if(busy)return toast('正在保存，请稍候。');
 if(!layer.hidden)dismiss();
 if(['open','review','copy','publish','drop'].includes(key))return guard(()=>versionAction(key,arg));
 switch(key){
  case 'menu':
   if(compact())return modal('课程导航',null,null,null,{nav:true});
   return rerender(()=>collapsed=!collapsed);
  case 'nav':return nav(arg);
  case 'inbox':return modal('待处理事项',`${jobTask()?'<h3>操作核对与异常处理 · 1</h3>'+button('job',jobs[job][0]+'　J-'+String(jobSerial).padStart(3,'0')+icon('chevron-right',16)):''}<h3>教材核对 · ${versions.reduce((a,v)=>a+pending(v).length,0)}</h3>${versions.filter(v=>pending(v).length).map(v=>button('review:'+v.num,book+' · 教材内容 v'+v.num+'　待核对 '+pending(v).length+icon('chevron-right',16))).join('')||'<p>暂无教材待核对项。</p>'}<small>此样板仅展示当前课程的教材解析事项。</small>`,null,null,{drawer:true});
  case 'focus':return rerender(()=>focused=!focused);
  case 'versions':return guard(()=>changeView('versions'));
  case 'create':return createDialog();
  case 'job':return guard(()=>changeView(job));
  case 'advance':return advance();
  case 'backList':versionPage--;return render();
  case 'nextList':versionPage++;return render();
  case 'next':{
   const list=pending(),next=list[(list.findIndex(c=>c.id===selected)+1)%list.length];
   return switchNode(next.id);
  }
  case 'pageTab':case 'treeTab':return rerender(()=>tab=key==='pageTab'?'page':'tree');
  case 'minus':case 'plus':case 'resetZoom':return rerender(()=>zoom=key==='resetZoom'?100:zoom+(key==='plus'?25:-25));
  case 'prevPage':case 'nextPage':case 'goPage':return goPage(arg?+arg:page+(key==='nextPage'?1:-1));
  case 'locate':case 'compare':remember();tab='page';delete scrolls.page;render();$('.paperScroll')?.focus({preventScroll:true});return;
  case 'node':return switchNode(+arg);
  case 'fold':{
   remember();
   const id=+arg;
   if(expanded.has(id)){
    expanded.delete(id);
    let cursor=picked();
    while(cursor&&cursor.id!==id)cursor=find(cursor.parent);
    if(cursor&&selected!==id){selected=id;evidence=false;}
   }else expanded.add(id);
   return render();
  }
  case 'filter':filter=!filter;if(filter){records=false;if(!pending().some(c=>c.id===selected)&&pending().length)locate(pending()[0].id);expanded=new Set(ctx.nodes.map(n=>n.id));}
   else{expanded=new Set([0,38]);if(picked())locate(selected);}
   return render(true);
  case 'records':records=!records;filter=false;return render(true);
  case 'evidence':remember();evidence=!evidence;render();$('.decision')?.scrollIntoView({block:'nearest'});return;
  case 'detail':return details();
  case 'edit':case 'add':case 'supplement':return begin(key);
  case 'approve':return checkComplete();
  case 'reopen':delete review().result;delete review().note;render(true);return toast('已重新列为待核对。');
  case 'cancel':return guard(()=>{tab='tree';render(true);});
  case 'delete':return editing&&dirty()?guard(()=>{render(true);removeNode();}):removeNode();
  case 'adjust':case 'acceptBox':case 'cancelBox':return adjust(key);
  case 'draw':return cropTool.redraw();
  case 'undo':return cropTool.undo();
  case 'clearBox':return cropTool.clear();
  case 'save':return saveNode();
  case 'online':return rerender(()=>connected=true);
 }
}
board.addEventListener('click',e=>{
 const trigger=e.target.closest('[data-act]');if(!trigger||trigger.disabled)return;
 const [action,arg]=trigger.dataset.act.split(':');
 act(action,arg,trigger);
 if(!trigger.isConnected&&layer.hidden&&document.activeElement===document.body){
  const same=Array.from(board.querySelectorAll('[data-act]')).find(b=>b.dataset.act===trigger.dataset.act&&b.offsetWidth);
  same?.focus({preventScroll:true});
 }
});
board.addEventListener('input',e=>{
 const el=e.target;
 if(!editing||!['shortTitle','bodyText','role','kind','place','dataField'].includes(el.id))return;
 const field={shortTitle:'name',bodyText:'text',dataField:'data'}[el.id]||el.id;
 editing[field]=el.value;el.removeAttribute('aria-invalid');el.removeAttribute('aria-describedby');el.closest('label')?.querySelector('.fieldError')?.remove();$('#formError').hidden=true;syncForm();
 if(field==='kind')$('#role').closest('label').hidden=!roleAllowed(editing.kind);
});
board.addEventListener('change',e=>{
 const el=e.target,v=+el.value;
 switch(el.id){
  case 'sheetPage':el.value=page;goPage(v);break;
  case 'edition':el.value=current;guard(()=>{chooseVersion(versions.find(t=>t.num===v));render(true);});break;
  case 'jump':versionPage=Math.min(Math.ceil(versions.length/pageSize),Math.max(1,Math.round(v)||1));render();break;
  case 'size':pageSize=v;versionPage=1;render();break;
  case 'origin':{
   el.value=editing.pages[0];
   const apply=()=>{remember();editing.pages=[v];editing.clipPage=v;editing.box=null;page=v;render(true);};
   if(editing.box)modal('更换来源页？','换页会清除本次编辑的截图，需要重新框选。取消编辑仍可恢复原截图。','更换来源页',apply);else apply();
  }
 }
});
function guide(){
 modal('A19 走查提示',`<p>首屏来自六年级《分数除法》的教材原页。草稿差异和解析状态是本地模拟，切换场景会重新载入样例。</p>
 <h3>1　必要标注与装饰</h3><p>先展开第 8 页原页依据。进入编辑，调整蓝框右边缘，把 150 cm 纳入截图。虚线只用于比对。换到第 5 页，一次核对纸板上的等式，一次核对没有精确位置的题干。</p>
 <h3>2　修改保护</h3><p>改标题或选区后切换版本、下一处或教材内容，试试继续编辑。切到未保存修改场景后，首次保存会模拟失败。再试断连和原页加载失败。</p>
 <h3>3　生成与发布</h3><p>从尚未解析开始创建，通过查看提交结果和更新进度推进演示。回执未知时核对原请求。仅确认未受理且允许重试时可重试原请求。试着发布含待办的版本，再选全部核对完成，发布并复制。</p>
 <h3>4　窗口和键盘</h3><p>切换预览尺寸不会重置内容。按 Esc 逐层返回。纯预览下按 Alt + R 或退出纯预览按钮显示工具栏。</p>`,null,null,{drawer:true});
}
function pure(on){
 remember();document.body.classList.toggle('pure',on);$('#leavePure').hidden=!on||params.has('pure');render();
}
function roleAllowed(kind){return ['paragraph','example','exercise','solution','subquestion'].includes(kind);}
document.addEventListener('keydown',e=>{
 if(e.defaultPrevented)return;
 if(e.target.id==='jump'&&e.key==='Enter'){e.preventDefault();e.target.blur();return;}
 if(e.key==='Tab'&&!layer.hidden){
  const a=Array.from(layer.querySelectorAll('button:not(:disabled),input,select,[tabindex="0"]')).filter(t=>t.offsetWidth);
  if(e.shiftKey&&document.activeElement===a[0]){e.preventDefault();a.at(-1).focus();}
  else if(!e.shiftKey&&document.activeElement===a.at(-1)){e.preventDefault();a[0].focus();}
 }
 if(e.key==='Escape'){
  if(!layer.hidden)dismiss();
  else if(busy)return;
  else if(adjusting)adjust('cancelBox');
  else if(editing)act('cancel');
  else if(focused)act('focus');
  else if(document.body.classList.contains('pure'))pure(false);
 }
 if(e.altKey&&e.key.toLowerCase()==='r'){e.preventDefault();pure(!document.body.classList.contains('pure'));}
});
window.addEventListener('beforeunload',e=>{if(dirty()){e.preventDefault();e.returnValue=true;}});
window.addEventListener('resize',()=>{remember();render();});
$('#device').onchange=()=>{remember();render();};
scenes.onchange=()=>{const key=scenes.value;scenes.value=scene;guard(()=>reset(key));};
$('#guide').onclick=guide;
$('#restart').onclick=()=>guard(()=>reset(scene));
$('#pure').onclick=()=>pure(true);
$('#leavePure').onclick=()=>pure(false);
if(params.has('pure'))document.body.classList.add('pure');
reset(Array.from(scenes.options).find(o=>o.value===params.get('scene'))?.value||'label');
