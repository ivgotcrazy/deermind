const dialogNote=r=>`<small>${title()}　·　${labels[r.role]}　·　${tasks[r.task].name}</small>`;
const math=s=>esc(s).replace(/(\d+)\/(\d+)/g,'<span class="afr"><span>$1</span><span>$2</span></span>');
function answerText(p){
 const keys=p.responses.map(r=>{
  const val=p.answer_key[r.key];
  if(val===undefined)return '';
  if(r.kind==='boolean')return val?'正确':'错误';
  if(!r.options.length)return String(val);
  return r.options.filter(o=>[val].flat().includes(o.key)).map(o=>o.text).join('、');
 });
 return [...keys,p.answer].filter(Boolean).join(' · ');
}
function cardHtml(card,readOnly=false){
 if(!card)return '<p class="aMinor">尚无候选题。</p>';
 const stem=card.stem.split('\n');
 const column=stem.length===3&&stem[1].includes('｜')?`<p>${math(stem[0])}</p><div class="aData">${stem.slice(1).map(l=>'<div>'+l.split('｜').map(c=>'<span>'+math(c.trim())+'</span>').join('')+'</div>').join('')}</div>`:'<p>'+math(card.stem)+'</p>';
 return `<div class="aCard">${column}${card.parts.map((p,i)=>`<div class="aPart"><b>${i+1}.</b><div>${math(p.prompt.replace(/\{\{[^}]+\}\}/g,'________'))}${p.draw?'　<small>需要画图</small>':''}
 ${p.responses.map(r=>r.kind==='boolean'?'<div>○ 正确　 ○ 错误</div>':r.options.map((o,j)=>'<div>'+String.fromCharCode(65+j)+'. '+math(o.text)+'</div>').join('')).join('')}
 ${readOnly?'<p class="aMinor">答案　'+math(answerText(p))+'</p>':''}</div></div>`).join('')}</div>`;
}
function inspect(id,key=''){
 selected=rowBy(id);const r=selected;
 mode='detail';reason=rule=reply=alertText='';detailTab=key==='checks'?'checks':'main';
 if(['edit','blankEdit','recheckFail'].includes(key))return showEdit(r.card);
 if(['exclude','reject'].includes(key))return decision(key);
 paintReview();
 if(key==='regenerate')regenerate();
 if(key==='binding')replace();
}
function regenerate(){
 const r=selected;
 ask(r.status==='inactive'?'生成同类型替代题？':'重新生成这张题？',`<p>${tasks[r.task].name} · ${labels[r.role]}</p><p>重新生成会调用模型。${published?'原题版与记录保留，复核通过后须单独确认替换。':r.role==='I'?'独立题变化会使本任务的迁移判断重新开始。':'只重出这张候选，保留独立题。'}</p>`,'重新生成',()=>startCheck(r,sampleCard(r.task,r.role,r.attempt+1),'重出'));
}
function replace(){
 const r=selected,group=byTask(r.task),blocked=group.find(x=>!['accepted','excluded','binding'].includes(x.status));
 if(blocked)return ask('暂不能替换','同一任务的「'+labels[blocked.role]+'」尚未就绪。请先处理该项，所有基准就绪后再替换。','查看未完成项',()=>inspect(blocked.id));
 const targets=group.filter(x=>x.status==='binding');
 ask('确认替换本任务的基准题？',`<p>${tasks[r.task].name}</p><p>本次替换　${targets.map(x=>labels[x.role]).join('、')}</p><p>本任务已启用的迁移类型保持不变。原题版、处理记录和学生作答仍保留。</p>`,'确认替换',()=>{
  if(scene==='bindingFail'&&!changed){changed=true;alertText='替换失败，原引用未变。请重试。';return paintReview()}
  targets.forEach(x=>{x.status='accepted';record(x,'已替换基准题','原迁移范围、旧题版及作答记录均保留。',x.old);delete x.old});
  if(AdminDesk.origin.role)AdminDesk.update({bound:modelNumber});
  backToQueue('已完成替换，可在处理记录中回看原题版。');
 });
}
function decide(kind){
 const r=selected,ex=kind==='exclude';
 const error=(name,msg)=>{
  const input=$('#'+name),err=$('#decError');input.after(err);err.textContent=msg;input.focus();err.scrollIntoView({block:'nearest'});
 };
 if(ex&&!rule)return error('rule','请选择排除所依据的判据。');
 if(!reason.trim()||ex&&!/\S{5}/.test(reason))return error('why',ex?'请写明具体冲突，至少连续 5 个非空白字符。':'请填写否决理由。');
 if(ex&&r.challenge&&!reply.trim())return error('reply','请回应可行方案，说明为什么仍不能采用。');
 r.status=ex?'excluded':'rejected';r.reason=[rule,reason.trim(),reply.trim()].filter(Boolean).join(' ');r.note='';r.reviewer='验收管理员';
 record(r,ex?'已排除迁移类型':'已否决本题',r.reason);backToQueue(ex?'当前任务已排除此类。':'已否决本题，仍需处理该项。');
}
function confirmRow(r,note,restored=false){
 if(!reviewable(r)||r.reason&&!note.trim()||busy()||request)return;
 if(!restored&&!changed){
  changed=true;
  if(scene==='conflict'){alertText='版本已变化，当前内容不可提交。请重新读取后复核。';return paintReview()}
  if(scene==='detailFail'){alertText='本次提交失败，已保留通过说明。请重试。';return paintReview()}
  if(scene==='lost'){request={id:r.id,action:'confirm',note};reason='';dismiss();selected=null;return render()}
 }
 const q=eligible(),next=q.length>1?q[(q.indexOf(r)+1)%q.length]:null;
 Object.assign(r,{status:published?'binding':'accepted',reviewer:'验收管理员',note:note.trim()});
 record(r,'确认通过','验收管理员 · '+(note.trim()||'已逐张核对。'));reason='';
 if(published){render();inspect(r.id);return}
 if(next&&!restored){
  render();inspect(next.id);toast('已确认上一题，筛选内剩余 '+eligible().length+' 张。');
 }else backToQueue(r.role==='I'?'已确认独立题。点击「继续未完成项」生成迁移题。':'已确认，当前筛选内没有下一题。');
}
function receipt(){
 if(!request)return;
 if(!request.checked){request.checked=true;render();return ask('原请求仍在处理中','本次查询尚未取得最终结果，不会重新提交。','继续核对',receipt)}
 const req=request;request=null;
 if(req.action==='batch')return beginBatch(0);
 confirmRow(rowBy(req.id),req.note,true);
}
function detailAction(k,arg){
 const r=selected;
 if(k==='receipt')return receipt();
 if(k==='tab'){detailTab=arg;paintReview();$('[data-act="tab:'+arg+'"]').focus({preventScroll:true});return}
 if(k==='independent')return inspect(independent(r).id);
 if(k==='definition'){dismiss();return go('task',r.task)}
 if(k==='reread'){r.reason='题目已更新，请重新核实后说明通过理由。';inspect(r.id);return}
 if(k==='confirm')return confirmRow(r,reason);
 if(k==='decide')return decide(arg);
 if(k==='replace')return replace();
 if(k==='recheck'){
  r.status='confirmation';r.blind=r.card.parts.map(answerText);r.initial=r.challenge=r.role!=='I';
  record(r,'复核完成','仍需管理员逐张确认。');render();inspect(r.id);return;
 }
 discard(()=>{
  reason='';
  if(k==='skip'){const q=eligible();return inspect(q[(q.indexOf(r)+1)%q.length].id)}
  if(k==='edit')return showEdit(r.card);
  if(k==='regenerate')return regenerate();
  if(k==='reject'||k==='exclude')return decision(k);
 });
}
