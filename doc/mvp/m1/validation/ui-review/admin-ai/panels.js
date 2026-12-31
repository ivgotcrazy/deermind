const sceneSteps=scene=>scene==='all'?steps:steps.filter(s=>s.scene===scene);
const fault=(...keys)=>keys.includes(st.fault);
const hasDraft=()=>diff().length>0;
const pendingResult=()=>fault('unknown','receiptFail');
const lockedAssignment=()=>pendingResult()||fault('pending','conflict');
const historyIcon='<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 11a9 9 0 1 1 2.2 7M3 5v6h6m3-4v5l3 2"/></svg>';
const imageIcon='<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="9" r="1.5"/><path d="m3 17 5-4 4 3 4-5 5 5"/></svg>';
function workspace(){
 if(st.outside)return `<div class="sheet">${emptyBox(st.outside,'本次仅演示离开和返回 AI 模型管理。',button('return','返回 AI 模型管理','aux'))}</div>`;
 if(fault('noPermission','assignmentFail','assignmentLoad')){
  const box=fault('noPermission')?emptyBox('暂无管理权限','请核对当前管理员账号。',button('nav:领域管理','返回领域管理','aux')):
   fault('assignmentFail')?emptyBox('模型配置读取失败','未能取得当前配置，暂时不能调整模型。',button('retryLoad','重新加载','aux')):emptyBox('正在读取配置…','请稍候。');
  return '<div class="sheet">'+box+'</div>';
 }
 const total=diff().length;
 const tabs=Object.entries({assign:'模型分配',models:'模型列表',providers:'供应商'}).map(([id,label])=>
  button('tab:'+id,label+(id==='assign'&&total?badge(total+' 项暂存','warning'):''),'',`aria-pressed="${st.tab===id}" ${disable(lockedAssignment()&&st.tab!==id)}`)).join('');
 return `<nav class="sheet aiTabs" aria-label="AI 模型管理">${tabs}<span class="aiEnd">${button('history',historyIcon+'变更记录','link',disable(lockedAssignment()))}</span></nav>
 ${st.tab==='assign'?assignmentPanel():resources.panel()}
 ${total?draftFooter():''}`;
}
function draftFooter(){
 const message=pendingResult()?'提交结果待核对':fault('conflict')?'配置已由其他管理员更新':diff().length+' 项分配已暂存';
 const summary=impact().length?'将切换 '+impact().length+' 个步骤的模型':'实际模型不变';
 return `<footer class="sheet draftFooter"><div><strong>${message}</strong><span>${lockedAssignment()?'请先核对当前配置':summary+' · 尚未生效'}</span></div>
 ${!lockedAssignment()?button('discard','放弃更改','aux'):''}
 ${button('check',lockedAssignment()?'查看状态':'检查更改',st.tab==='assign'?'primary':'aux')}</footer>`;
}
function assignmentPanel(){
 const d=st.draft,g=d.global,cur=st.scene,all=cur==='all',changed=diff();
 const keys=['all',...Object.keys(scenes)],caption=k=>k==='all'?'全部步骤':scenes[k];
 const sceneDirty=k=>sceneSteps(k).some(s=>effective(s,d)!==effective(s,st.live)||source(s,d)!==source(s,st.live))||changed.includes(k);
 const side=keys.map(k=>button('scene:'+k,icon(sceneIcons[k]||'layers',16)+`<span>${caption(k)}</span>${sceneDirty(k)?'<i aria-label="有暂存更改"></i>':''}<small>${sceneSteps(k).length}</small>`,'',`aria-pressed="${cur===k}"`)).join('');
 const compactScenes=select('scenario','切换业务场景',keys.map(k=>opt(k,caption(k)+' · '+sceneSteps(k).length+' 步'+(sceneDirty(k)?' · 有更改':''),cur)).join(''));
 const choose=(key,label)=>button('choose:'+key,label,'aux',disable(lockedAssignment()));
 const currentModel=key=>nameOf(d[key]||d.global);
 const scopeHeader=all?'<p>同时查看各场景实际采用的模型和来源</p>':
  `<p>场景默认 <b>${currentModel(cur)}</b> ${!d[cur]?badge('沿用全局'):''}${changed.includes(cur)?badge('已暂存','warning'):''}</p>`;
 const heading=`<div class="aiHeading"><div class="sceneName"><h2>${caption(cur)} <small>${sceneSteps(cur).length} 步</small></h2>${compactScenes}${scopeHeader}</div>${all?'':choose(cur,'设置场景默认')}</div>`;
 const tableId='steps-'+cur;
 const grid=table(tableId,'处理步骤与实际模型',['处理步骤',hasDraft()?'采用模型 · 含暂存':'生效模型','配置来源','操作'],sceneSteps(cur),s=>{
  const model=effective(s,d),old=effective(s,st.live),from=source(s,d),previous=source(s,st.live);
  const mark=model!==old||from!==previous;
  const image=s.image?`<span class="pictureReq" aria-label="需要图片输入">${imageIcon}图文</span>`:'';
  return `<tr class="${mark?'modified':''} ${s.key===st.highlight?'located':''}">
  <td>${s.label} ${image}${all?'<small>'+scenes[s.scene]+'</small>':''}</td>
  <td>${nameOf(model)}${model!==old?'<small>生效中 · '+nameOf(old)+'</small>':''}</td>
  <td>${from}${from!==previous?'<small>原为'+previous+'</small>':''}</td>
  <td>${button('choose:'+s.key,'设置','link',`aria-label="设置 · ${s.label}" ${disable(lockedAssignment())}`)}</td></tr>`;
 });
 return `<div class="sheet aiGlobal"><div class="aiSymbol">${icon('layers',19)}</div>
 <div><b>全局默认模型</b><small>未指定模型的场景和步骤沿用此配置</small></div>
 <div class="aiModel"><strong>${nameOf(g)}</strong>${changed.includes('global')?'<small>生效中 · '+nameOf(st.live.global)+'</small>':''}</div>${choose('global','更换模型')}</div>
 ${fault('success')?notice('模型分配已生效，仅用于新受理的执行。',action('ack','知道了'),'good'):''}
 <div class="assignGrid"><nav class="sheet sceneRail" aria-label="业务场景"><div><h2>业务场景</h2><small>${Object.keys(scenes).length} 个</small></div>${side}</nav>
 <div class="sheet aiSteps">${heading}${grid}</div></div>`;
}
function editBody(){
 const s=stepFor(st.key),isGlobal=st.key==='global',parent=s?(st.draft[s.scene]||st.draft.global):st.draft.global;
 const ids=Object.keys(st.models);
 const requirement=s?(s.image?'需要图片输入和结构化输出。':'需要结构化输出。'):(isGlobal?'只调整沿用全局默认的步骤。':'单独指定的步骤保持原设置。');
 const pick=(id,label,desc)=>{
  const msg=reason(choosing(id)),checked=id===st.choice;
  return button('option:'+id,`<span class="radioMark"></span><span><b>${label}</b><small>${desc}</small>${msg?'<small class="badReason">'+esc(msg)+'</small>':''}</span>`,'aiOption',`aria-pressed="${checked}" ${disable(msg)}`);
 };
 const options=ids.map(id=>{
  const m=st.models[id];
  return pick(id,nameOf(id),[esc(st.providers[m.provider].name),m.image?'文字和图片':'仅文字','推理'+power[m.thinking]].join(' · '));
 });
 const alternatives=(isGlobal?ids:['',...ids]).some(id=>id!==(st.draft[st.key]||'')&&!reason(choosing(id)));
 return `<h2>${scope(st.key)}</h2><p class="aiMuted">${requirement}</p>
 ${!alternatives?notice('暂无兼容的替换项。请先在模型列表中验证并启用符合要求的模型。','','warn'):''}
 <div class="aiOptions">${isGlobal?'':pick('',s?'沿用场景默认':'沿用全局默认',nameOf(parent))}${options.join('')}</div>`;
}
function optionFooter(){
 const draft=choosing(st.choice),n=impact(st.draft,draft).length,change=diff(st.draft,draft).length;
 const line=change?(n?'本次选择将切换 '+n+' 个步骤的模型。':'只改变配置来源，实际模型不变。'):'选择后暂存，再统一检查生效。';
 return `<div class="aiFootNote" role="status">${line}</div><div class="modalFoot">${button('close','取消','aux')}${button('stage','暂存更改','primary',disable(!change||reason(draft)))}</div>`;
}
function reviewBody(){
 const changed=diff(),switched=impact(),origins=sourceOnly(),block=reason(st.draft);
 const failure=({
  conflict:'配置修订已变化。请先核对本次调整，重新加载会放弃当前暂存，不会覆盖他人的配置。',
  applyFail:'未能保存分配，已确认本次未生效。可返回调整或重试。',
  unknown:'确认请求已发出，但未收到回执。先核对当前配置，避免重复提交。',
  receiptFail:'暂时无法读取生效结果。请稍后再次核对，不要重复提交。',
  pending:'正在核对并保存分配，请稍候。'
 })[st.fault]||block;
 const pair=(a,b)=>`<span>${a}</span><span class="aiArrow">→</span><b>${b}</b>`;
 function entry(s){
  const model=effective(s,st.draft),lim=s.limit&&s.limit<st.models[model]?.output?'该步骤输出上限为 '+s.limit+' Token':'';
  return `<div class="aiEntry"><b>${scope(s.key)}</b>
   <div>${pair(nameOf(effective(s,st.live)),nameOf(model))}</div>${lim?'<small>'+lim+'</small>':''}</div>`;
 }
 return `${failure?notice(esc(failure),'',fault('pending')?'':'warn'):''}
 ${st.restoreAt?'<p>恢复至第 '+st.restoreAt+' 次变更前的分配。已保存模型和供应商不变。</p>':''}
 <h2>调整 ${changed.length} 项配置，切换 ${switched.length} 个步骤的模型</h2>
 <p class="aiMuted">仅影响新受理的执行。运行中、重试及续跑仍用原配置。</p>
 <h3>分配变化</h3>
 ${changed.map(k=>`<div class="aiEntry"><b>${scope(k)}</b><div>${pair(nameOf(st.live[k]),nameOf(st.draft[k]))}</div></div>`).join('')}
 ${!switched.length?notice('只改变配置来源，实际模型不变。以后上级设置变化时，单独指定的步骤仍使用指定模型。'):
  `<details open><summary>实际切换的步骤（${switched.length}）</summary>${switched.map(entry).join('')}</details>`}
 ${origins.length?`<details ${!switched.length?'open':''}><summary>仅来源改变（${origins.length}）</summary>${origins.map(s=>`<div class="aiEntry"><b>${scope(s.key)}</b><div>${pair(source(s,st.live),source(s,st.draft))}</div><small>${nameOf(effective(s,st.live))}</small></div>`).join('')}</details>`:''}
 <label class="reasonLabel" for="note">变更说明（选填）<small id="length">${st.note.length}/100</small></label>
 <input class="field" id="note" maxlength="100" placeholder="说明为什么调整本次分配" value="${esc(st.note)}" ${disable(lockedAssignment())}>`;
}
function reviewButtons(){
 if(fault('pending'))return button('send','正在生效…','primary','disabled');
 if(pendingResult())return button('close','稍后核对','aux')+button('receipt','核对生效结果','primary');
 if(fault('conflict'))return button('close','返回查看','aux')+button('reload','重新加载','primary');
 return button('close','返回调整','aux')+button('send',fault('applyFail')?'重试生效':'确认生效','primary',disable(reason(st.draft)||!hasDraft()));
}
function historyBody(){
 return notice('恢复只调整模型分配，须重新检查并确认。已保存的资源不变。')+
 (st.history.length?st.history.map((r,i)=>{
  const block=r.previous&&(reason(r.previous)||(hasDraft()?'请先处理尚未生效的分配':!diff(r.previous,st.live).length?'与当前分配相同':''));
  return `<details class="changeLog" ${i?'':'open'}><summary><b>${esc(r.summary)}</b><small>${r.at}　·　管理员　·　修订 ${r.rev}</small></summary>
  <p>${esc(r.details)}</p>${r.previous?button('restore:'+i,'恢复到此次变更前','link',disable(block))+(block?'<small class="badReason">'+esc(block)+'</small>':''):'<small>资源变更不参与恢复。</small>'}</details>`;
 }).join(''):emptyBox('暂无变更记录',''))+'<div class="initial">初始化部署配置</div>';
}
