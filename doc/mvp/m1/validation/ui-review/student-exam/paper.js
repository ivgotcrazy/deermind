const currentId=()=>D.ids[D.at];
const current=()=>cards[currentId()];
const isLast=()=>D.at===D.ids.length-1;
const locked=()=>D.phase!=='write';
const covered=(answer,key)=>answer.photos.some(p=>p.keys.includes(key))||(key==='why'&&answer.lines.length>0);
function filled(answer,key){
 return covered(answer,key)||!!String(answer.values[key]??'').trim();
}
function tally(){
 const missing=[];let total=0,count=0;
 current().qs.forEach((q,i)=>{
  const keys=partKeys(q),left=keys.filter(k=>!filled(D.answer,k));
  total+=q.reason?2:1;
  if(!left.length)count+=q.reason?2:1;
  else if(q.reason){
   count+=2-left.length;
   left.forEach(key=>missing.push({key,label:key==='v'?'判断':'理由'}));
  }else{
   let label='第 '+(i+1)+(q.before?' 空':' 问');
   if(q.fraction&&left.length===1)label+=left[0]==='num'?'的分子':'的分母';
   missing.push({key:left[0],label});
  }
 });
 const any=count>0;
 return {missing,total,count,any};
}
function banner(title,copy='',action='',label='',color='warm'){
 return `<div class="banner ${color}"><div><b>${title}</b>${copy?'<div>'+copy+'</div>':''}</div>${action?btn(action,label,'link'):''}</div>`;
}
function options(q,answer,read){
 const {key,options,multiple}=q;
 return `<div class="options" role="group" aria-label="${esc(q.text)}">${options.map((opt,i)=>{
  const on=multiple?answer.values[key]?.includes(String(i)):answer.values[key]===String(i);
  return `<label class="exam-choice ${on?'chosen':''}"><input data-key="${key}" name="${key}" value="${i}" type="${multiple?'checkbox':'radio'}" ${on?'checked':''} ${read?'disabled':''}>${options===yn?'':String.fromCharCode(65+i)+'. '}<span>${opt}</span></label>`;
 }).join('')}</div>`;
}
function blank(q,answer,read){
 const box=(key,hint)=>read?`<strong class="number-echo">${esc(answer.values[key]||'空')}</strong>`:
 `<input data-key="${key}" inputmode="numeric" maxlength="12" aria-label="${hint}" value="${esc(answer.values[key]||'')}">`;
 const inside=q.fraction?box('num','第 3 空的分子')+'<i></i>'+box('den','第 3 空的分母'):
 q.denominator?box(q.key,'第 1 空的分子')+'<i></i>'+q.denominator:box(q.key,'第 2 空');
 return `<div class="equation"><span>${q.before}</span><div class="fraction-entry">${inside}</div></div>`;
}
function toolsFor(q,i){
 return `<div class="write-tools">
 ${btn('math:'+i,icon('calculator',18)+'数学键盘','link')}
 ${q.reason?btn('sketch',icon('pencil-line',18)+'图上作答','link'):''}
 ${btn('camera:'+i,icon('camera',18)+'拍照','link',D.answer.photos.length>=6)}
 ${btn('file:'+i,icon('image',18)+'传图','link',D.answer.photos.length>=6)}
 ${D.answer.photos.some(p=>!p.keys.some(k=>partKeys(q).includes(k)))?btn('reuse:'+i,'复用照片','link'):''}</div>`;
}
function textEntry(q,i,answer,read){
 const key=q.reason?'why':q.key,v=answer.values[key]||'',hint=q.reason?'写下理由，或在图上画一画…':'写下你的想法，或拍照作答…';
 return read?`<div class="echo">${esc(v.trim()?v:covered(answer,key)?'见所附作答':'未作答')}</div>`:
 `<div class="field"><textarea data-key="${key}" aria-label="${q.reason?'理由':'第 '+(i+1)+' 问作答'}" placeholder="${hint}" maxlength="4096">${esc(v)}</textarea>
 <small class="capacity" ${v.length<3996?'hidden':''}>还可输入 ${4096-v.length} 字</small>${toolsFor(q,i)}</div>`;
}
function photoList(q,answer,read){
 return answer.photos.map((p,n)=>{
  if(!p.keys.some(k=>partKeys(q).includes(k)))return '';
  const names=p.keys.map(k=>k==='why'?'理由':k==='v'?'判断':'第 '+k.slice(1)+' 问').join('、');
  if(p.lost)return `<div class="attachment">照片 ${n+1} · ${names}　此页未找回原图，原答仍为只读。</div>`;
  return `<div class="attachment">
  ${btn('photo:'+n,`<img src="${p.src}" alt="放大作答照片 ${n+1}">`,'thumbnail')}
  <div>照片 ${n+1} · ${names}<small>${p.failed?'仅本页可见，上传失败':'已上传'}</small></div>
  ${read?'':`<div class="line">${p.failed?btn('reupload:'+n,'重试上传','link',D.offline):''}${btn('range:'+n,'调整范围','link')}${btn('remove:'+n+':'+q.key,'从本问移除','link')}</div>`}</div>`;
 }).join('');
}
function question(q,i,answer,read,id,feedback=''){
 let control='';
 if(q.options)control=options(q,answer,read);
 if(q.before)control=blank(q,answer,read);
 if(!q.options&&!q.before||q.reason){
  if(q.reason)control+='<div class="reason-label">理由</div>';
  if(!feedback||q.reason||filled(answer,q.key))control+=textEntry(q,i,answer,read);
  if(q.reason&&answer.lines.length)control+=btn(read?'large':'sketch','查看我的图上作答','link');
  control+=photoList(q,answer,read);
 }
 const many=cards[id].qs.length>1;
 return `<div class="item" data-part="${i}"><div class="prompt">${many?'<b>'+(i+1)+'</b>':''}<p>${q.text}${q.options&&q.options!==yn?'<span class="choice-kind">'+(q.multiple?'多选':'单选')+'</span>':''}</p></div>${control}${feedback}</div>`;
}
function paperMessage(){
 const phase=D.phase;
 if(!locked()&&overCapacity())return banner('作答有点长','整题已超过 4096 字，请保留关键步骤再提交。');
 if(phase==='unknown')return banner('还不确定有没有交上',D.checked?'暂时没有查到回执，请再核对一次。':'你的作答已保留，先核对结果，不用再交。');
 if(phase==='rejected')return banner('已确认没有交上','可以重新提交这份原答。');
 if(phase==='invalid')return banner('这道题已失效','没有收到提交确认，不能继续交这道题。');
 if(D.draftMismatch)return banner('已切到下一题','上一题的作答已收到，这道题需要重新作答。','','','info');
 if(D.lostFile){
  const key=D.missingKeys?.[0];
  const label=key==='why'?'理由':key==='v'?'判断':key?'第 '+key.slice(1)+' 问':'';
  return banner('有照片没能找回','已保留可恢复的文字和笔迹，请重新添加'+label+'的照片。',key?'goto:'+key:'dismissLost',key?'去查看':'知道了');
 }
 if(D.recovered)return banner('找回了第 1 问的草稿','第 2 问的照片没能找回，请重新添加。','goto:m2','去第 2 问');
 
 if(D.answer.photos.some(p=>p.failed))return banner('照片还没上传','请在对应题目下重试上传，或移除后提交。');
 if(D.answer.photos.length>=6)return banner('这道题已附 6 张照片','还可以复用已上传的照片，或移除一张再添加。','','','info');
 if(D.flagged&&tally().missing.length)return banner('还有内容没填',tally().missing.map(m=>m.label).join('、'),'find','去补答');
 return '';
}
function foot(){
 const final=isLast(),wait=D.phase==='sending'||D.phase==='checking';
 if(['received','skipped'].includes(D.phase))return `<span class="done">${icon('circle-check-big')}第 ${D.at+1} 题${D.phase==='received'?'已收到':'已跳过，未评价'}</span>
 ${btn('next','继续下一题 '+icon('arrow-right',18),'action primary far',D.offline)}`;
 if(locked()){
  const cmd={unknown:['check','核对提交结果'],rejected:['resend','重新提交原答'],sending:['','正在提交…'],checking:['','正在核对…'],invalid:['leave','结束检测']}[D.phase];
  return `<span>保留本题原答</span>${btn(cmd[0],cmd[1],'action primary far',D.offline||wait)}`;
 }
 return btn('helpPaper','我有疑问','link')+btn('skip','跳过本题','action far',D.offline)+
 btn('submit',(final?'提交并结束':'提交作答')+icon('arrow-right',18),'action primary',!canSubmit());
}
function overCapacity(){
 return Object.values(D.answer.values).reduce((n,v)=>n+(typeof v==='string'?Array.from(v).length:0),0)>4096;
}
function canSubmit(){return !overCapacity()&&!locked()&&!D.offline&&!D.noImage&&tally().any&&!D.answer.photos.some(p=>p.failed)}
function examHeader(name,title,extra){
 return `<div class="exam-head"><div class="line">${icon('clipboard-check',24)}<h3>${name}</h3><i class="divider"></i><span>${title}</span>${extra}</div></div>`;
}
function renderPaper(){
 const id=currentId(),read=locked(),card=cards[id];
 const stop=['sending','checking','unknown'].includes(D.phase)||D.offline;
 return `<div class="exam ${D.conditions?'conditions':''}">
 ${examHeader('学习检测',`第 ${D.at+1} 题，共 ${D.ids.length} 题`,D.phase==='invalid'?'':btn('leave','结束检测','link far',stop))}
 ${offlineBar()}
 <main class="panel exam-body">${material(id,D.answer,false)}
 <article><div class="line"><h3>${read?'本题原答':'我的作答'}</h3>${btn('reveal',D.conditions?'收起题干':'查看题干','link reveal')}<span class="far" id="count"></span></div>
 <div class="answers" aria-label="小问与作答"><div id="message">${paperMessage()}</div>
 ${D.phase==='skipped'?'<p class="skipped">这道题已跳过，没有提交作答。</p>':card.qs.map((q,i)=>question(q,i,D.answer,read,id)).join('')}
 ${id==='blank'&&!read?btn('math:0',icon('calculator')+'数学键盘','link blank-math'):''}</div>
 </article></main><footer class="exam-foot"><div class="line">${foot()}</div></footer></div>`;
}
function updatePaper(){
 if(!el('count'))return;
 const {total,count}=tally();
 el('count').textContent=D.phase==='skipped'?'已跳过':`已填写 ${count} / ${total} 项`;
 if(!locked()){
  $one('[data-do=submit]').disabled=!canSubmit();
  el('message').innerHTML=paperMessage();
 }
}
function goKey(key){
 D.recovered=D.lostFile=false;updatePaper();
 const target=$one(`[data-key="${key}"]`);
 target?.scrollIntoView({block:'center'});target?.focus({preventScroll:true});
}
function writeField(input){
 if(locked()||D.view!=='paper')return;
 const key=input.dataset.key;D.draftMismatch=false;
 D.answer.values[key]=input.type==='checkbox'?[...document.querySelectorAll(`[data-key="${key}"]:checked`)].map(x=>x.value):input.value;
 if(input.type==='radio'||input.type==='checkbox'){
  document.querySelectorAll('.exam-choice').forEach(label=>label.classList.toggle('chosen',label.firstElementChild.checked));
 }else if(input.tagName==='TEXTAREA'){
  const c=input.nextElementSibling;c.hidden=input.value.length<3996;
  c.textContent=`还可输入 ${4096-input.value.length} 字`;
 }
 if(key==='m2')D.recovered=false;
 updatePaper();save();
}
