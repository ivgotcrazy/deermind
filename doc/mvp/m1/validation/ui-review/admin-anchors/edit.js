// A44 只修改当前题的本地副本。客观答案随作答项和选项键保存，字母按位置显示。
window.Editor=(()=>{
 const kinds={free:'自由作答',blank:'填空',single:'单选',multiple:'多选',boolean:'判断'};
 const fields={title:'题名',stem:'公共题干',prompt:'设问',answer:'参考答案',solution:'参考解法',basis:'判定依据'};
 const btn=(k,title,cls,extra='')=>button('e-'+k,title,cls,extra);
 const free=key=>({key,kind:'free',options:[]});
 const blank=()=>({prompt:'',draw:false,answer:'',solution:'',basis:'',responses:[free('r1')],answer_key:{}});
 const marker=k=>'{{'+k+'}}';
 const letter=i=>String.fromCharCode(65+i);
 const isChoice=r=>['single','multiple'].includes(r.kind);
 const part=()=>draft.parts[index];
 const dirty=()=>!!draft&&JSON.stringify(draft)!==original;
 let draft,original,index,answers,warning,ask;
 function start(card){
  draft=structuredClone(card||{title:'',stem:'',parts:[blank()]});
  for(const p of draft.parts){
   p.answer_key??={};p.responses??=[free('r1')];p.draw??=false;
   for(const r of p.responses)r.options??=[];
  }
  original=JSON.stringify(draft);index=0;answers=ask=false;warning=null;
 }
 function clear(){draft=null;warning=null;ask=false}
 function newKey(prefix,items){
  let i=1;while(items.some(x=>x.key===prefix+i))i++;return prefix+i;
 }
 function type(){
  const list=draft.parts.flatMap(p=>p.responses);
  if(list.every(r=>r.kind==='blank'))return '填空题';
  if(list.every(r=>r.kind==='boolean'))return '判断题';
  return list.every(isChoice)?'选择题':'解答题';
 }
 function change(r,kind){
  const p=part();if(kind===r.kind)return;
  if(r.kind==='blank')p.prompt=p.prompt.replaceAll(marker(r.key),'');
  if(kind==='blank')p.prompt+=marker(r.key);
  delete p.answer_key[r.key];
  if(!kind){p.responses.splice(p.responses.indexOf(r),1);return}
  r.kind=kind;
  r.options=isChoice(r)?r.options.length?r.options:[{key:'o1',text:''},{key:'o2',text:''}]:[];
 }
 function check(){
  const required=(id,name,value,i=0)=>{
   if(!value?.trim()&&id!=='stem')return {id,msg:'请填写'+name+'。',i};
   if(Array.from(value||'').length>4096)return {id,msg:name+'不能超过 4096 个字。',i};
  };
  for(const k of ['title','stem']){
   const err=required(k,fields[k],draft[k]);if(err)return err;
  }
  for(const [i,p] of draft.parts.entries()){
   const err=required('prompt','设问',p.prompt,i);if(err)return err;
   const slots=[...p.prompt.matchAll(/\{\{([A-Za-z0-9_-]{1,64})\}\}/g)].map(m=>m[1]);
   const blanks=p.responses.filter(r=>r.kind==='blank').map(r=>r.key);
   if(slots.sort().join(',')!==blanks.sort().join(','))return {i,id:'prompt',msg:blanks.length?'请在设问里将 '+blanks.map(marker).join('、')+' 各放一次，删除多余空位。':'设问里有未绑定的空位，请添加填空项或移除空位。'};
   if(p.draw&&!p.responses.some(r=>r.kind==='free'))return {i,id:'draw',msg:'画图需要自由作答项。请增加一项自由作答，或取消画图要求。'};
   for(const [n,r] of p.responses.entries()){
    for(const [j,o] of r.options.entries())if(!o.text.trim())return {i,id:'opt-'+n+'-'+j,msg:'请填写选项 '+letter(j)+'。'};
    const val=p.answer_key[r.key];
    if(r.kind==='boolean'?typeof val!=='boolean':isChoice(r)&&!(r.kind==='multiple'?Array.isArray(val)&&val.length:val))
     return {i,id:'key-'+n+'-0',msg:'请标记第 '+(n+1)+' 个作答项的正确答案。'};
   }
   for(const k of ['answer','solution','basis']){
    const err=required(k,fields[k],p[k],i);if(err)return err;
   }
  }
 }
 const attr=id=>`id="ae-${id}" ${warning?.id===id?'aria-invalid="true" aria-describedby="ae-warning"':''}`;
 const hintFor=id=>warning?.id===id?'<span id="ae-warning" role="alert">'+esc(warning.msg)+'</span>':'';
 function clearFixed(){
  if(!warning||check()?.id===warning.id)return;
  const target=$('#ae-'+warning.id);
  target?.removeAttribute('aria-invalid');target?.removeAttribute('aria-describedby');
  $('#ae-warning')?.remove();warning=null;
 }
 function field(k,rows,hint){
  const value=esc(['title','stem'].includes(k)?draft[k]:part()[k]);
  const attrs=`${attr(k)} data-ae="${k}" placeholder="${hint}"`;
  return `<div class="aeField"><label for="ae-${k}">${fields[k]}${k==='stem'?'<small>选填</small>':''}</label>${rows?`<textarea rows="${rows}" ${attrs}>${value}</textarea>`:`<input type="text" ${attrs} value="${value}">`}${hintFor(k)}</div>`;
 }
 function objective(r,n){
  const p=part(),val=p.answer_key[r.key];
  const key=(j,checked,desc)=>`<input type="${r.kind==='multiple'?'checkbox':'radio'}" ${attr('key-'+n+'-'+j)} name="ae-key-${n}" data-answer="${n}" value="${j}" aria-label="作答项 ${n+1} 正确答案 ${desc}" ${checked?'checked':''}>`;
  if(r.kind==='boolean')return `<div class="aeRow"><span>正确答案</span><label>${key(0,val===true,'正确')}正确</label><label>${key(1,val===false,'错误')}错误</label></div>`;
  if(r.kind==='blank')return `<small>已插入 ${marker(r.key)}，请在设问中将它移到对应的填答位置。</small>`;
  if(!isChoice(r))return '';
  return `<small>${r.kind==='multiple'?'勾选所有正确选项':'选中唯一正确选项'}。调整顺序后，答案跟随选项。</small>`+r.options.map((o,j)=>`<div class="aeRow aeOption">
   <label>${key(j,Array.isArray(val)?val.includes(o.key):val===o.key,letter(j))}${letter(j)}</label>
   <input type="text" ${attr('opt-'+n+'-'+j)} aria-label="作答项 ${n+1} 选项 ${letter(j)}" data-option="${n}-${j}" value="${esc(o.text)}" placeholder="填写选项">
   ${btn('up:'+n+'-'+j,'上移','link',j?'':'disabled')}${btn('drop:'+n+'-'+j,'移除','danger',r.options.length>2?'':'disabled')}</div>${hintFor('opt-'+n+'-'+j)}`).join('')+btn('addOpt:'+n,'添加选项');
 }
 function response(r,n){
  return `<div class="aeResponse"><div class="aeRow"><b>作答项 ${n+1}</b>${select('ae-kind-'+n,'作答项 '+(n+1)+' 方式',Object.entries(kinds).map(([id,label])=>opt(id,label,r.kind)).join(''),'data-kind="'+n+'"')}
   ${part().responses.length>1?btn('dropResp:'+n,'移除作答项','danger'):''}</div>${objective(r,n)}${hintFor('key-'+n+'-0')}</div>`;
 }
 function form(){
  const p=part();
  if(answers){
   const keys=p.responses.flatMap(r=>{
    const val=p.answer_key[r.key];
    if(r.kind==='boolean')return ['判断 · '+(typeof val==='boolean'?val?'正确':'错误':'待设置')];
    if(!isChoice(r))return [];
    return [kinds[r.kind]+' · '+(r.options.flatMap((o,j)=>[val].flat().includes(o.key)?[letter(j)]:[]).join('、')||'待设置')];
   });
   return `<div class="aeCol aeInfo"><h3>第 ${index+1} 问</h3>${draft.stem?'<p>'+esc(draft.stem)+'</p>':''}<p>${esc(p.prompt)||'尚未填写设问'}</p>${p.draw?'<small>需要画图作答</small>':''}
    ${keys.length?'<b>已标记的客观答案</b><p>'+keys.join('　')+'</p>':''}${btn('tab:0','返回题面与作答')}</div>
    <div class="aeCol">${field('answer',2,'填写本问的参考答案')+field('solution',3,'说明解题步骤和方法')+field('basis',3,'列明需要核对的关键表现')}</div>`;
  }
  return `<div class="aeCol">${field('title',0,'填写整题题名')+field('stem',2,'只填写各问共用的背景和条件')+field('prompt',3,'填写第 '+(index+1)+' 问要求学生完成的内容')}
   <label class="aeDraw"><input type="checkbox" ${attr('draw')} data-ae="draw" ${p.draw?'checked':''}>需要画图作答</label>${hintFor("draw")}</div>
   <div class="aeCol">${p.responses.map(response).join('')}${btn('addResp',icon('plus',15)+'增加作答项')}</div>`;
 }
 function html(){
  const len=draft.parts.length;
  return `<div class="aeHeader">${['题面与作答','答案与判定'].map((label,i)=>btn('tab:'+i,label,'aeTab','aria-pressed="'+(i===Number(answers))+'"')).join('')}
    <small>整题题型</small><b>${type()}</b></div>
   <div class="aeSwitcher">${select('ae-part','切换小问',draft.parts.map((_,i)=>opt(i,'第 '+(i+1)+' 问 / 共 '+len+' 问',index)).join(''))}
   ${ask?'<b>移除本问及答案？</b>'+btn('keep','取消','aux')+btn('delete','确认移除','danger'):len<8?btn('addPart',icon('plus',15)+'添加小问'):'<small>最多 8 问</small>'}
   ${len>1&&!ask?btn('ask','移除本问','danger'):''}</div>
   <div class="aeScroll"><div class="aeGrid">${form()}</div></div>
   <div class="aeFoot"><small>保存后需重新复核并由管理员确认。</small>
   ${btn('cancel','取消','aux')+btn('save','保存并重新复核','primary',ask?'disabled':'')}</div>`;
 }
 function render(focus,preserve=false){
  const top=$('#editBody .aeScroll')?.scrollTop||0;
  $('#editBody').innerHTML=html();
  const el=$('#editBody .aeScroll');if(preserve)el.scrollTop=top;
  if(focus){
   $('#ae-warning')?.scrollIntoView({block:'nearest'});
   const field=$('#ae-'+focus);field?.focus({preventScroll:true});field?.scrollIntoView({block:'nearest'});
  }
 }
 function act(k,arg){
  if(!draft)return;
  const p=part(),[n,j]=String(arg).split('-').map(Number),r=p.responses[n];
  if(k==='cancel')return cancelEdit();
  if(k==='save'){
   warning=check();
   if(!warning)return submitEdit(structuredClone(draft));
   index=warning.i;answers=['answer','basis','solution'].includes(warning.id);ask=false;
   return render(warning.id);
  }
  warning=null;ask=k==='ask';
  if(k==='tab'){answers=!!n;return render()}
  if(k==='addPart'&&draft.parts.length<8){draft.parts.push(blank());index=draft.parts.length-1;answers=false;return render('prompt')}
  if(k==='delete'&&draft.parts.length>1){draft.parts.splice(index,1);index=Math.min(index,draft.parts.length-1);return render('part')}
  if(k==='addResp'){p.responses.push(free(newKey('r',p.responses)));return render('kind-'+(p.responses.length-1),true)}
  if(k==='dropResp'&&p.responses.length>1)change(r);
  if(k==='addOpt'){r.options.push({key:newKey('o',r.options),text:''});return render('opt-'+n+'-'+(r.options.length-1),true)}
  if(k==='drop'&&r.options.length>2){
   const [o]=r.options.splice(j,1),value=p.answer_key[r.key];
   if(Array.isArray(value))p.answer_key[r.key]=value.filter(v=>v!==o.key);
   if(value===o.key||!p.answer_key[r.key]?.length)delete p.answer_key[r.key];
  }
  if(k==='up'&&j>0)r.options.splice(j-1,0,...r.options.splice(j,1));
  render(null,true);
 }
 document.addEventListener('input',e=>{
  const t=e.target;if(!draft||!t.closest('#editBody'))return;
  const {ae,option}=t.dataset;
  if(ae)(['title','stem'].includes(ae)?draft:part())[ae]=ae==='draw'?t.checked:t.value;
  if(option){const [n,j]=option.split('-');part().responses[n].options[j].text=t.value}
  clearFixed();
 });
 document.addEventListener('change',e=>{
  const t=e.target;if(!draft||!t.closest('#editBody'))return;
  const {kind,answer}=t.dataset,p=part();
  if(t.id==='ae-part'){index=+t.value;ask=false;warning=null;return render('part')}
  if(kind){change(p.responses[kind],t.value);warning=null;return render('kind-'+kind,true)}
  if(answer){
   const r=p.responses[answer],keys=p.answer_key;
   if(r.kind==='boolean')keys[r.key]=t.value==='0';
   if(r.kind==='single')keys[r.key]=r.options[+t.value].key;
   if(r.kind==='multiple'){
    const selected=r.options.filter((_,j)=>$('#ae-key-'+answer+'-'+j).checked).map(o=>o.key);
    if(selected.length)keys[r.key]=selected;else delete keys[r.key];
   }
   clearFixed();
  }
 });
 return {start,clear,dirty,html,act};
})();
