// 只读取可见题面。模拟作答留在当前题目的预览中，不调用评价。
const BankPreview=(()=>{
 function mount(container,{item,state,confirm}){
  const host=document.createElement('div');
  container.replaceChildren(host);
  const {parts,stem}=item;
  const pics=(item.pics||[]).filter(p=>p.role!=='仅核原文');
  const missing=item.missing||(!parts.length||parts.some(p=>!p.inputs.length)?'请先补全各问的作答项。':
   parts.some((p,i)=>missingFigure(item,i))||pics.some(p=>p.role!=='辅助图'&&(!p.confirmed||!p.box))?'必需图或作答底图尚未确认，请先核对配图。':'');
  if(missing){
   host.innerHTML=`<div class="pv-blocked" role="alert"><b>暂时无法模拟作答</b><p>${esc(missing)}</p></div>`;
   return;
  }
  if(state.id!==item.id)Object.assign(state,{id:item.id,values:{},files:{},strokes:{},submitted:false});
  const at=s=>host.querySelector(s);
  const all=s=>[...host.querySelectorAll(s)];
  const btn=(act,label,key='',cls='')=>`<button type="button" data-pv="${act}" data-at="${key}" class="${cls}">${label}</button>`;
  const inputList=parts.flatMap((part,i)=>part.inputs.map((q,j)=>{
   const group=part.inputs.filter(s=>s.kind===q.kind),n=group.indexOf(q)+1;
   const label=q.label||(q.kind==='填空'?'第 '+n+' 空':q.kind==='解答'&&part.inputs.length>1?'理由或过程':q.kind+(group.length>1?' '+n:''));
   return {key:i+'-'+j,kind:q.kind,options:q.options,label,full:'第 '+(i+1)+' 问 · '+label};
  }));
  const answered=key=>!!(String(state.values[key]??'').trim()||state.files[key]||state.strokes[key]?.length);
  const left=()=>inputList.filter(q=>!answered(q.key));
  const scoped=n=>pics.filter(p=>+p.scope===n&&p.box&&p.confirmed);
  const clipWidth=(pic,height)=>pic?Math.min(660,Math.round(pic.box[2]*1087*height/(pic.box[3]*1536)))+'px':'100%';
  function pictures(n){
   return scoped(n).filter(p=>p.role!=='作答底图').map(p=>`<figure class="pv-pic" style="--large:${clipWidth(p,430)}" data-required="${p.role!=='辅助图'}">
    ${clipHTML({...p,name:'题目配图'})}${btn('zoom','放大配图')}</figure>`).join('');
  }
  function drawing(i,key){
   const base=scoped(i+1).find(p=>p.role==='作答底图');
   if(!base&&!parts[i].draw||key!==i+'-'+parts[i].inputs.findIndex(q=>q.kind==='解答'))return '';
   const lines=(state.strokes[key]||[]).map(line=>`<polyline points="${line}"></polyline>`).join('');
   return `<div class="pv-sketch">${!state.submitted?`<div class="pv-tools"><span>在下方画图</span>${btn('undo','撤销',key)}${btn('clear','清除笔迹',key)}</div>`:''}
    <div class="pv-pad ${base?'':'empty'}" style="--base:${clipWidth(base,320)}" data-required="true">${base?clipHTML({...base,name:'作答底图'}):''}
    <svg aria-label="第 ${i+1} 问图上作答" viewBox="0 0 1000 1000" preserveAspectRatio="none" data-pen="${key}">${lines}</svg></div></div>`;
  }
  function answer(q,i){
   const {key,kind,label,full}=q,read=state.submitted,val=state.values[key]??'';
   const attrs=`data-pv="answer" data-at="${key}" aria-label="${esc(full)}"`;
   if(kind==='填空')return read?`<strong class="pv-echo">${esc(val.trim()||'未作答')}</strong>`:
     `<input class="pv-blank" ${attrs} value="${esc(val)}" autocomplete="off" maxlength="100">`;
   if(kind==='解答'){
    const mixed=parts[i].inputs.length>1;
    const file=state.files[key];
    const heading=mixed||q.label!=='解答'?`<div class="pv-kind">${esc(label)}</div>`:'';
    return heading+drawing(i,key)+(read?`<div class="pv-echo">${esc(val.trim()||(file||state.strokes[key]?.length?'见所附作答':'未作答'))}</div>`:
      `<div class="pv-write"><textarea ${attrs} placeholder="${mixed?'写下理由或过程…':'写下你的想法，或拍照作答…'}" maxlength="2000" rows="2">${esc(val)}</textarea>
       <div class="pv-tools">${btn('keyboard','数学键盘',key)}${btn('camera','拍照',key)}${btn('file','传图',key)}</div>
       <div class="pv-keyboard" hidden>${['＋','－','×','÷','=','/','＞','＜','（','）'].map(s=>btn('symbol',s,key)).join('')}</div>
       <input hidden type="file" accept="image/jpeg,image/png,image/webp" data-file="${key}"><span class="pv-error" role="alert"></span></div>`)
     +(file?`<div class="pv-attachment"><img alt="第 ${i+1} 问作答照片" src="${file}"><span>${esc(full)} · 仅本次预览可见</span>${read?'':btn('remove','移除',key)}</div>`:'');
   }
   const options=kind==='判断'?['正确','错误']:q.options;
   const multi=kind==='多选';
   return `<div class="pv-kind">${esc(label)}${read&&!answered(key)?' · 未作答':''}</div>
    <div class="pv-options" role="group" aria-label="${esc(full)}">${options.map((s,n)=>{
     const selected=multi?val.includes(s):val===s;
     return `<label><input type="${multi?'checkbox':'radio'}" name="pv-${key}" value="${esc(s)}" data-pv="answer" data-at="${key}" ${selected?'checked':''} ${read?'disabled':''}>
      ${kind==='判断'?'':String.fromCharCode(65+n)+'. '}<span>${math(s)}</span></label>`;
    }).join('')}</div>`;
  }
  function partHTML(part,i){
   const inputs=inputList.filter(q=>q.key.startsWith(i+'-'));
   const blanks=inputs.filter(q=>q.kind==='填空');
   let n=0;
   const prompt=part.prompt.split('___').map((p,j)=>(j&&blanks[n]?answer(blanks[n++],i):'')+math(p)).join('');
   const content=inputs.filter(q=>q.kind!=='填空').map(q=>answer(q,i)).join('');
   return `<section class="pv-part">
    <div class="pv-question">${parts.length>1?`<b>${i+1}</b>`:''}<div>${prompt}</div></div>
    ${pictures(i+1)}${blanks.slice(n).map(q=>`<label>${esc(q.label)} ${answer(q,i)}</label>`).join('')}${content}
   </section>`;
  }
  function sync(){
   const filled=inputList.length-left().length;
   at('.pv-count').textContent='已填写 '+filled+' / '+inputList.length+' 项';
   const submit=at('[data-pv=submit]');
   if(submit)submit.disabled=!filled||!!at('.pv-blocked');
   all('[data-pv=undo],[data-pv=clear]').forEach(b=>b.disabled=!state.strokes[b.dataset.at]?.length);
  }
  function render(){
   host.innerHTML=`<div class="pv ${state.submitted?'read':''}"><div class="pv-bar"><span>学生视角 · 整题一次提交</span><span class="pv-count" aria-live="polite"></span></div>
    <div class="pv-card">${stem||scoped(0).length?`<div class="pv-stem">${math(stem||'')}${pictures(0)}</div>`:''}
    ${parts.map(partHTML).join('')}</div>
    <div class="pv-bar pv-footer"><span role="status">${state.submitted?'模拟提交完成，未保存或判分。':'仅供预览，不计入能力评价。'}</span>
     ${state.submitted?btn('retry','重新作答','','aux'):btn('submit','模拟提交','','primary')}</div></div>`;
   for(const img of all('[data-required] img')){
    img.onerror=()=>{
     const el=img.closest('[data-required]');
     if(!host.contains(el)||!host.isConnected)return;
     if(el.dataset.required==='true'){
      el.innerHTML='<div class="pv-blocked" role="alert">必要配图未加载。'+btn('reload','重新加载')+'</div>';
      sync();
     }else el.hidden=true;
    };
   }
   if(!state.submitted)all('[data-pen]').forEach(bindPen);
   sync();
  }
  function bindPen(svg){
   const key=svg.dataset.pen;
   let pen;
   function draw(e){
    if(!pen||pen.pointer!==e.pointerId)return;
    const r=svg.getBoundingClientRect();
    const coord=x=>Math.max(0,Math.min(1000,Math.round(x*1000)));
    pen.points+=coord((e.clientX-r.left)/r.width)+','+coord((e.clientY-r.top)/r.height)+' ';
    pen.line.setAttribute('points',pen.points);
   }
   svg.onpointerdown=e=>{
    if(!e.isPrimary||e.button!==0)return;
    svg.setPointerCapture(e.pointerId);
    const line=document.createElementNS('http://www.w3.org/2000/svg','polyline');
    svg.append(line);pen={pointer:e.pointerId,points:'',line};draw(e);
   };
   svg.onpointermove=draw;
   svg.onpointerup=e=>{
    if(!pen||pen.pointer!==e.pointerId)return;
    draw(e);(state.strokes[key]??=[]).push(pen.points);pen=null;sync();
   };
   svg.onlostpointercapture=()=>{if(pen)pen.line.remove();pen=null;};
  }
  function submitted(){
   state.submitted=true;render();at('[data-pv=retry]').focus({preventScroll:true});
  }
  host.oninput=e=>{
   const t=e.target,key=t.dataset.at;
   if(t.dataset.pv!=='answer'||state.submitted)return;
   state.values[key]=t.type==='checkbox'?all(`[data-pv=answer][data-at="${key}"]:checked`).map(el=>el.value):t.value;
   sync();
  };
  host.onchange=e=>{
   const t=e.target,key=t.dataset.file,file=t.files?.[0];
   if(!key||!file||state.submitted)return;
   t.value='';
   const error=t.parentElement.querySelector('.pv-error');
   if(!['image/jpeg','image/png','image/webp'].includes(file.type)||file.size>10*1024*1024){
    error.textContent='请选择 10 MB 以内的 JPG、PNG 或 WebP 图片。';return;
   }
   const reader=new FileReader();
   reader.onload=()=>{
    const img=new Image();
    img.onload=()=>{if(!state.submitted&&host.isConnected&&host.contains(t)){state.files[key]=reader.result;render();}};
    img.onerror=()=>error.textContent='图片未能读取，请重新选择。';
    img.src=reader.result;
   };
   reader.onerror=()=>error.textContent='图片未能读取，请重新选择。';
   reader.readAsDataURL(file);
  };
  host.onclick=e=>{
   const b=e.target.closest('button[data-pv]');
   if(!b||!host.contains(b))return;
   const {pv,at:key}=b.dataset;
   if(pv==='zoom'){
    const large=b.parentElement.classList.toggle('large');
    b.textContent=large?'收起配图':'放大配图';return;
   }
   if(pv==='reload')return render();
   if(pv==='retry'){
    Object.assign(state,{submitted:false,values:{},files:{},strokes:{}});
    render();at('[data-pv=answer]')?.focus();return;
   }
   if(state.submitted)return;
   const input=at(`[data-pv=answer][data-at="${key}"]`);
   if(pv==='submit'){
    const rest=left();
    if(!rest.length)return submitted();
    confirm('还有 '+rest.length+' 项未作答',rest.map(q=>q.full).join('、')+' 还没填写。确认后将按当前内容模拟提交。','仍然提交',submitted,
     ()=>at(`[data-pv=answer][data-at="${rest[0].key}"]`)?.focus());
   }else if(pv==='keyboard'){
    const pad=b.closest('.pv-write').querySelector('.pv-keyboard');
    pad.hidden=!pad.hidden;b.setAttribute('aria-expanded',String(!pad.hidden));
   }else if(pv==='symbol'){
    input.setRangeText(b.textContent,input.selectionStart,input.selectionEnd,'end');
    input.focus();input.dispatchEvent(new Event('input',{bubbles:true}));
   }else if(pv==='file'||pv==='camera'){
    const file=at(`[data-file="${key}"]`);
    if(pv==='camera')file.setAttribute('capture','environment');else file.removeAttribute('capture');
    file.click();
   }else if(pv==='remove'){
    delete state.files[key];render();at(`[data-pv=file][data-at="${key}"]`)?.focus();
   }else if(pv==='undo'||pv==='clear'){
    if(pv==='undo')state.strokes[key].pop();else state.strokes[key]=[];
    render();
   }
  };
  render();
 }
 return {mount};
})();
