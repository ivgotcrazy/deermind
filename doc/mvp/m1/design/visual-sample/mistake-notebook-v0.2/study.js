'use strict';
const session=$('#session');
const labels={redo:'重做原题',practice:'照这道题练一练',calc:'只练计算',teach:'原题讲解'};
let current;
function studyUnavailable(){
  popup('暂时不能重做这道题',`<p>还不能确定这道题的答案和解法。可以先听听老师怎么分析，或回到原题。</p>
    <div class="foot">${action('dismiss','返回原题')}${action('teach','讲讲这道题','chat',true)}</div>`);
}
function startStudy(mode){
  if(!selected||selected.card.retired)return;
  const original=selected.card.q, sample=sampleOf(original);
  if(!sample){
    popup('需要重新核对题目',question(original)+'<p>这道题的内容改过了。演示中没有对应的解答，不能沿用修改前的答案。</p><div class="foot">'+action('dismiss','返回原题')+'</div>');
    return;
  }
  const task=mode==='calc'?sample.calc:mode==='practice'?{...sample.similar,why:sample.why,right:sample.answer}:
    {...original,why:sample.solution,right:sample.right};
  const label=labels[mode];
  current={mode,task,sample};
  go('session');
  session.innerHTML=`<div class="study-head"><button class="small-link" data-do="back">${icon('chevronLeft')}返回原题</button>
    <h2 tabindex="-1">${label}</h2>${mode==='practice'?action('calc','只练计算','swap'):mode==='calc'?action('practice','练同类题','swap'):'<span></span>'}</div>
    <div class="study-main"></div>`;
  $('.study-head h2').focus({preventScroll:true});
  if(mode==='teach')return teach(0);
  if(mode==='redo'&&!selected.card.ready){
    const run=current;
    $('.study-main').innerHTML=`<div class="blank" role="status">${deer}<h2>小鹿老师正在核对答案和解法…</h2></div>`;
    setTimeout(()=>{
      if(area!=='session'||run!==current||selected.card.retired)return;
      selected.card.ready=true;
      prepare();
    },800);
  }else prepare();
}
function teach(n){
  const {task:q,sample}=current;
  const multi=q.parts?.length>1;
  const focus=multi?`<div class="focus" role="group" aria-label="选择讲解的小问">${q.parts.map((_,i)=>
    `<button data-focus="${i}" aria-pressed="${n===i}">第 ${i+1} 问</button>`).join('')}</div>`:'';
  $('.study-main').innerHTML=`<details open class="reference"><summary>这次要讲的题</summary>${question(q)}</details>
    <div class="teacher">${deer}小鹿老师</div>
    ${focus}<div class="speech">${math(multi?'我们先看第 '+(n+1)+' 问。':'')}${math(sample.hint)}</div>
    <p class="speech" id="explain" hidden>${math(q.why[n])}</p>
    <div class="actions">${action('next','接着讲','arrowRight',true)}${action('redo','重做原题','redo')}${action('practice','照这道题练一练','edit')}</div>`;
  $('.focus')?.addEventListener('click',e=>{
    const b=e.target.closest('button[data-focus]');
    if(b)teach(Number(b.dataset.focus));
  });
  $('[data-do=next]').onclick=e=>{
    $('#explain').hidden=false;
    const next=q.parts&&n+1<q.parts.length;
    e.currentTarget.innerHTML=next?'讲下一问':'我明白了';
    e.currentTarget.onclick=()=>next?teach(n+1):go('book');
    $('#explain').scrollIntoView({block:'nearest'});
  };
}
function prepare(){
  const {task:q,mode}=current;
  space.seen.add(key(q));
  const drafts=space.drafts;
  if(!drafts.has(selected.id))drafts.set(selected.id,{});
  const cache=drafts.get(selected.id);
  const questions=q.parts?.length?q.parts:[''];
  current.rows=cache[mode]??=questions.map((stem,i)=>{
    const kind=q.kind||'free';
    const fields=kind==='blank'?Array.from({length:q.stem.split('＿').length-1},(_,n)=>`第 ${n+1} 空`):
      kind==='mixed'?['选择','理由']:[{judge:'判断',single:'选择',many:'选择',free:'解答'}[kind]];
    return {stem,fields,values:fields.map(()=>''),photos:[]};
  });
  renderPractice();
}
const hasValue=(row,j)=>String(row.values[j]).trim()!==''||row.photos.some(p=>p.field===j||p.field===-1);
function toolsFor(n,text){
  return `<div class="entry-tools">${text?`<button type="button" data-op="keys">${icon('calc',16)}数学键盘</button>`:''}
  <button type="button" data-op="shoot">${icon('camera',16)}拍照</button>
  <button type="button" data-op="file">${icon('image',16)}传图</button>
  <input type="file" accept="image/*" aria-label="第 ${n+1} 问图片" hidden></div>
  <div class="symbols" hidden>${['÷','×','/','=','（','）','+','−','＜','＞'].map(s=>`<button type="button" data-char="${s}">${s}</button>`).join('')}</div>`;
}
function blanks(q,row,ro){
  return q.stem.split('＿').map((chunk,j)=>math(chunk)+(j===row.fields.length?'':ro?
    `<span class="given-slot">${math(row.values[j])||(hasValue(row,j)?'见图':'未答')}</span>`:
    `<input class="slot" aria-label="${row.fields[j]}" data-index="${j}" autocomplete="off" placeholder="${'①②③④'[j]||''}" maxlength="35">`)).join('');
}
function options(q,row,ro){
  const opts=q.kind==='judge'?['正确','错误']:q.opts;
  if(!opts)return '';
  return `<div class="pick ${q.kind}" role="group" aria-label="${kindLabel(q)}">${opts.map((s,i)=>{
    const checked=q.kind==='many'?row.values[0].includes(i):row.values[0]===i;
    return `<button type="button" data-pick="${i}" aria-pressed="${checked}" ${ro?'disabled':''}>
      ${q.kind==='judge'?icon(i?'close':'check'):`<b>${String.fromCharCode(65+i)}</b>`}
      <span>${math(s)}</span>${checked&&q.kind!=='judge'?icon('check',16):''}</button>`;
  }).join('')}</div>`;
}
function rowHtml(q,row,n,ro) {
  const {fields,values}=row;
  const title=row.stem?`<div class="ask-title"><span class="qnum">${n+1}</span><span>${math(row.stem)}</span></div>`:'';
  const j=fields.length-1;
  const free=['理由','解答'].includes(fields[j]);
  const entry=free?(ro?`<div class="given">${math(values[j])||(hasValue(row,j)?'见图':'未填写'+fields[j])}</div>`:
    `<textarea rows="2" aria-label="第 ${n+1} 问${fields[j]}" placeholder="${j?'说说你这样选的理由…':'写下你的想法，或拍照作答…'}" data-index="${j}"></textarea>`):'';
  const body=q.kind==='blank'?`<div class="equations">${blanks(q,row,ro)}</div>`:options(q,row,ro);
  return `<section class="ask" data-row="${n}">${title}${body}
    <div class="entry ${free?'free':''}">${entry}<div class="photos"></div>${ro?'':toolsFor(n,free)}</div>
    ${ro?feedback(q,row,n):''}</section>`;
}
function checkNumber(value,answer){
  const number=s=>{
    const parts=String(s).trim().match(/^([+-]?\d+(?:\.\d+)?)(?:\s*\/\s*(\d+))?$/);
    if(!parts||Number(parts[2])===0)return null;
    return Number(parts[1])/Number(parts[2]||1);
  };
  const n=number(value);
  return n===null?null:n===number(answer);
}
function feedback(q,row,n){
  let wrong=false,review=false;
  const summary=row.fields.map((name,j)=>{
    if(!hasValue(row,j))return name+'未答';
    let result=null;
    if(!row.photos.some(pic=>pic.field<0||pic.field===j)){
      const v=row.values[j];
      if(q.kind==='many')result=v.length===q.right.length&&v.every(k=>q.right.includes(k));
      if(q.kind==='single'||(q.kind==='mixed'&&j===0))result=v===q.right;
      if(q.kind==='judge')result=v===q.right[n];
      if(q.kind==='blank')result=checkNumber(v,q.right[j]);
    }
    if(result===null){review=true;return name+'待核对'}
    if(!result){wrong=true;return name+'有误'}
    return name+'正确';
  });
  return `<div class="verdict ${wrong?'retry':review||summary.some(s=>s.includes('未答'))?'compare':'good'}">
    <strong>${summary.join(' · ')}</strong>${review?'<p>原型不自动判断这部分，看看参考思路吧。</p>':''}
    <details open><summary>参考思路</summary><p>${math(q.why[n])}</p></details></div>`;
}
function setPhotos(n,ro=false){
  const row=current.rows[n];
  $(`[data-row="${n}"] .photos`).innerHTML=row.photos.map((pic,i)=>
    `<div class="attachment" data-photo-index="${i}"><button type="button" data-op="enlarge"><img src="${pic.src}" alt="查看第 ${n+1} 问的图片 ${i+1}"></button>
    ${ro?'':`<button type="button" data-op="detach" aria-label="移除图片">${icon('close',16)}</button>`}
    ${row.fields.length===1?'':ro?`<span>${row.fields[pic.field]||'整问'}</span>`:`<select aria-label="图片作答范围" data-target="${i}"><option value="-1">整问</option>${row.fields.map((f,j)=>`<option value="${j}" ${pic.field===j?'selected':''}>${f}</option>`).join('')}</select>`}</div>`).join('');
}
function renderPractice(ro=false){
  const {rows,task:q,mode}=current;
  const main=$('.study-main');
  const title=q.kind==='blank'?'':`<div class="scene-row"><div>${math(q.stem)}</div>${q.picture?illustration(q):''}</div>${q.diagram?illustration(q):''}`;
  main.innerHTML=`<div class="exercise">
    <div class="purpose">${icon('edit',16)}随堂练习 · 不计入掌握情况<span>${kindLabel(q)}</span></div>
    ${title}${rows.map((r,n)=>rowHtml(q,r,n,ro)).join('')}
    ${ro?'<div class="submitted" role="status">'+icon('check')+'本次练习已提交</div>':'<div class="submit-row"><span id="amount"></span>'+action('send','提交作答','arrowRight',true)+'</div>'}
    </div>${ro?`<div class="actions">${action('back','返回原题','chevronLeft')}${action('teach','听原题讲解','chat')}${mode==='redo'?action('practice','照这道题练一练','edit'):action('redo','重做原题','redo')}</div>`:''}`;
  rows.forEach((row,n)=>{
    setPhotos(n,ro);
    if(!ro)document.querySelectorAll(`[data-row="${n}"] [data-index]`).forEach(el=>el.value=row.values[Number(el.dataset.index)]);
  });
  if(!ro)updateAmount();
}
function updateAmount(){
  const fields=current.rows.flatMap(r=>r.fields.map((_,i)=>hasValue(r,i)));
  const done=fields.filter(Boolean).length;
  $('#amount').textContent=`已填写 ${done} / ${fields.length} 项`;
  $('[data-do="send"]').disabled=!done;
}
function turnIn(){
  const {rows}=current;
  const missing=[];
  rows.forEach((row,n)=>row.fields.forEach((field,j)=>{
    if(!hasValue(row,j)) missing.push({n,j,label:(rows.length>1?`第 ${n+1} 问`:'')+(row.fields.length===1&&rows.length>1?'':field)});
  }));
  if(!missing.length)return finish();
  popup('还有内容没答',`<p>${missing.map(m=>m.label).join('、')}还没填写。要先交已写好的部分吗？</p>
    <div class="foot">${action('resume','继续作答')}<button class="btn primary" id="sendAnyway">仍然提交</button></div>`,false);
  $('[data-do=resume]').onclick=()=>{
    $('#pop').close();
    const {n,j}=missing[0],el=$(`[data-row="${n}"]`);
    (el.querySelector(`[data-index="${j}"]`)||el.querySelector('[data-pick]'))?.focus();
  };
  $('#sendAnyway').onclick=()=>{$('#pop').close();finish()};
}
function finish(){
  const {mode,task}=current;
  if(current.finished)return;
  current.finished=true;
  space.drafts.get(selected.id)[mode]=undefined;
  space.records.unshift({mode,stem:task.stem});
  renderPractice(true);
  $('.verdict').scrollIntoView({block:'nearest'});
}
session.addEventListener('input',e=>{
  const el=e.target;
  if(el.dataset.index===undefined)return;
  current.rows[Number(el.closest('.ask').dataset.row)].values[Number(el.dataset.index)]=el.value;
  updateAmount();
});
session.addEventListener('change',e=>{
  const el=e.target,ask=el.closest('.ask');
  if(!ask)return;
  const n=Number(ask.dataset.row),row=current.rows[n];
  if(el.dataset.target!==undefined){
    row.photos[Number(el.dataset.target)].field=Number(el.value);
  }else if(el.type==='file'&&el.files?.length){
    const file=el.files[0];
    if(!/^image\/(jpeg|png|webp|gif)$/.test(file.type))return notify('请选择清晰的图片文件。');
    row.photos.push({src:URL.createObjectURL(file),field:current.task.kind==='mixed'?1:-1});
    setPhotos(n);el.value='';
  }
  updateAmount();
});
session.addEventListener('click',e=>{
  const button=e.target.closest('button');
  if(!button)return;
  if(button.dataset.do==='send')return turnIn();
  const el=button.closest('.ask');
  if(!el)return;
  const n=Number(el.dataset.row),row=current.rows[n];
  const {op,pick,char}=button.dataset;
  const index=Number(button.closest('.attachment')?.dataset.photoIndex);
  if(op==='enlarge')return popup('作答图片',`<img class="zoom" alt="作答图片" src="${row.photos[index].src}">`);
  if(current.finished)return;
  if(pick!==undefined){
    const i=Number(pick);
    if(current.task.kind==='many'){
      const set=new Set(row.values[0]);
      set.has(i)?set.delete(i):set.add(i);
      row.values[0]=[...set];
    }else row.values[0]=row.values[0]===i?'':i;
    el.querySelector('.pick').outerHTML=options(current.task,row,false);
    el.querySelector(`[data-pick="${i}"]`).focus({preventScroll:true});
  }else if(op==='keys'){
    const panel=el.querySelector('.symbols');panel.hidden=!panel.hidden;
    if(!panel.hidden)panel.scrollIntoView({block:'nearest'});
  }else if(char){
    const editor=el.querySelector('textarea');editor.focus();
    editor.setRangeText(char,editor.selectionStart,editor.selectionEnd,'end');
    editor.dispatchEvent(new Event('input',{bubbles:true}));
  }else if(op==='shoot'||op==='file'){
    const input=el.querySelector('input[type=file]');
    if(op==='shoot')input.setAttribute('capture','environment');else input.removeAttribute('capture');
    input.click();
  }else if(op==='detach'){
    URL.revokeObjectURL(row.photos[index].src);
    row.photos.splice(index,1);
    setPhotos(n);
  }
  updateAmount();
});
