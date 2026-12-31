// 为第一个知识与对应任务提供逐条记录示例，避免为缺少记录的条目虚构判断。
const reasons={
 k1:['可以独立陈述每份量与商的关系。','含义描述数量关系，画图是表达方式。','限于平均分，份数是正整数。','从两个等分例子中抽出共同关系。','本节用分纸引出分数除法的含义。','没有可比的前序记录。','已学习的分数表示仅作为前提。','教材第 2 页展示平分为两份和三份。','改变份数仍然成立。','横分和竖分表达相同的关系。','两份、三份作为同一知识的例子。','与包含除不同，此处未知量是每份的量。','两道例题与后续练习均可回查。'],
 t1:['学生说明平均分后每份的量。','给出待分的量和正整数份数，不涉及按每份量求份数。','更换纸张比例或分的份数后仍可评价。','第 2 页提出每份占整张纸的几分之几。','等分意义是解释目标，涂色是表现方式之一。','教材明确要求给出每份的量，是否限定画图需要核对。','可从图或文字中观察学生如何理解商。','若不指出分的对象，就不知道一份相对于哪一个整体。','只有计算结果，无法证明已理解等分的含义。','两份和三份使用相同评价要求。','按单位个数平均分是另一种能力目标。','本项直接考查知识，不适用原综合任务标准。']
};
function evidenceInfo(x){
 if(x.manual||!x.intents.length)return info('手工录入','没有自动提炼记录。可在教材出处核对当前条目的依据。');
 const old=originalOf(x),checks=reasons[x.id],proof=x.intents.map(id=>intents.find(i=>i.id===id)).filter(Boolean);
 return `${x.modified&&old&&!origMode?`<div class="mBlock mTip"><b>当前稿已修订 · 以下依据对应自动原稿</b><p>原稿　${esc(old.goal||old.meaning)}</p><p>当前　${esc(x.goal||x.meaning)}</p></div>`:''}
 <div class="mBlock"><h3>教学意图</h3>${proof.map(i=>`<p>${esc(i.name)}</p>${nodeLinks(i.sources)}`).join('')||'原记录未保留教学意图。'}</div>
 ${x.merged?info('合并记录','“除以非零整数”作为通则的特例保留，来源见第 3 页。')+nodeLinks([64]):''}
 ${checks?`<div class="mBlock"><h3>两轮判断</h3><p>初提　要求学生画图并说明每份的量。</p><p>复核　练习指定画图，但判断等分意义时还可接受文字说明。</p>${!origMode?button('tab:r1',ctx.reviews[0].done?'查看核对结论':'查看分歧 · 待核对'):''}</div>
 <div class="mBlock"><h3>原稿判断标准 · ${checks.length}</h3>${criteria[x.id[0]].map(([code,name,rule],i)=>`<details><summary>${code}　${name}</summary><p class="mMeta">${esc(rule)}</p><p>${checks[i]}</p></details>`).join('')}</div>`:info('提炼记录','未保留逐项判断和轮次。可对照教学意图与原文。')}`;
}
const cleanText=t=>esc(t).replace(/\\\(|\\\)/g,'').replace(/\\(?:d|t)?frac\s*\{?(\d+)\}?\s*\{?(\d+)\}?/g,'$1/$2').replace(/\\div/g,'÷').replace(/\\times/g,'×');
function sourceInfo(x){
 function rows(ids,title){
  return `<div class="mBlock"><h3>${title} · ${ids.length}</h3>${ids.map((id,i)=>{
   const s=getNode(id);
   if(!s)return '<p class="mWarning">节点已失效。请在编辑中重新选择本版教材出处。</p>';
   return `<details ${!i?'open':''}><summary>第 ${s.page} 页　${esc(s.title)}</summary><p>${cleanText(s.text)}</p><div class="mRow">${button('source:'+id,'对照原页','aux')}${[62,63,42,52,79,131].includes(id)?button('problem:'+id,'相关题目'):''}</div></details>`;
  }).join('')||'<p class="mMeta">没有关联节点。</p>'}</div>`;
 }
 return `<div class="mBlock mMeta">教材内容 v${ctx.source}　·　第一单元　分数除法</div>`+(x.main.length||x.reuse.length?rows(x.main,'主教学出处')+rows(x.reuse,'复用出处'):info('尚无教材出处','当前记录没有关联教材节点。'));
}
function showPage(id,retry=false){
 const s=getNode(+id);if(!s)return toast('此节点已失效。');
 if(scene==='pageMissing'&&!retry)return modal('原页未加载','请检查连接。当前核对内容和选择仍然保留。','重新加载',()=>showPage(id,true));
 const clips=s.box?[s.box]:sourceNodes.filter(n=>n.parent===s.id&&n.box&&n.clipPage===s.page).map(n=>n.box);
 modal('教材内容 v'+ctx.source+' · 第 '+s.page+' 页',`<div class="mScan"><img src="${photo(s.page)}" alt="第 ${s.page} 页教材原件">${clips.map(([x,y,w,h])=>`<mark style="left:${x}%;top:${y}%;width:${w}%;height:${h}%"></mark>`).join('')}</div>`,'',null,{no:'返回原处'});
 layer.classList.add('mPage');
 const img=$('.mScan img');img.onload=()=>$('.mScan mark')?.scrollIntoView({block:'center'});img.onerror=()=>modal('原页不可用','本地未找到原件，仍可查看提炼时引用的教材文字。');
}
function legacyInfo(x){
 const titleOnly=!x.meaning&&!x.goal;
 return `<div class="mBlock mTip">历史版本仅供查阅。${ctx.tasks.length?'旧版定义未转换为当前评价要求。':'只保留知识名称，未记录任务。'}</div>${titleOnly?info('历史记录','没有保存定义或提炼依据。'):info('历史定义',x.goal||x.meaning)+button('history','查看历史详情','aux')}`;
}
function reviewList(global=false){
 const items=(global?versions:[ctx]).flatMap(v=>v.legacy?[]:v.reviews.filter(r=>!global||!r.done).map(r=>button('resolve:'+v.num+'-'+r.id,`<span>${esc(r.name)}<small>模型 v${v.num} · 教材内容 v${v.source} · 第 ${getNode(r.node).page} 页</small></span>${tag(r.done?'已核对':'待核对',r.done?'positive':'warning')}`,'mRef')));
 if(global&&V.pending())items.unshift(button('v-resume','领域模型 · 查看异常处理','mRef'));
 modal(global?'待处理 · 领域模型':'模型 v'+ctx.num+' · 核对记录',items.join('')||'本次评审范围内没有待处理事项。','',null,{drawer:true});
}
function reviewInfo(r){
 const valid=r.ids.map(getItem).filter(Boolean),node=getNode(r.node),x=getItem(selected);
 const add=!valid.length&&r.gap;
 return `<div class="mBlock"><h3>${esc(r.name)}</h3><p>${esc(r.question)}</p>
 <div class="mBrief"><b>教材内容 v${ctx.source} · 第 ${node.page} 页</b><p>${cleanText(node.text)}</p>${button('source:'+r.node,'对照原页')}</div></div>
 <div class="mBlock"><h3>关联条目</h3>${valid.map(t=>t.id===selected?`<p>${esc(t.name)} · 当前</p>`:button('reviewJump:'+t.id,esc(t.name)+icon('chevron-right',14),'mRef')).join('')||(add?'尚未关联任务，可核对后补建。':'原条目已移出，仍需单独确认核对结论。')}</div>
 ${r.reason?info(r.done?'核对结论':'重新打开的原因',r.reason):''}${r.log?.length?`<details class="mBlock"><summary>历次说明 · ${r.log.length}</summary>${r.log.map(l=>'<p>'+esc(l)+'</p>').join('')}</details>`:''}
 ${!canWrite()?'':r.done?button('decision:reopen','重新打开','aux'):`<div class="mBlock"><p class="mMeta">保存草稿只会更新条目，完成核对需另行确认。</p>
 <div class="mRow">${button('decision:done','确认已解决','primary')}${button('decision:keep','保留现状','aux')}${add?button('supplement','补建运用任务','aux')+button('supplementKC','补建知识与理解任务'):valid.length?button('edit','编辑'+formType(x),'aux')+(x.type==='apply'?button('resolveRemove','移出这项任务','danger'):''):''}</div></div>`}`;
}
function candidates(id){
 const items=[['excluded','直接用约分简化运算','排除','本节将约分用作计算工具，没有独立讲授新的约分方法。',91,'r2'],['merged','分数除以非零整数','合并','已并入“除以一个不为零的数等于乘它的倒数”。',64,'r2']];
 const a=items.find(x=>x[0]===id);
 const html=ctx.noCandidates?'此版本没有未入选候选。':a?`<div class="mBlock"><h3>${a[1]}</h3>${tag(a[2],'warning')}<p>${a[3]}</p><div class="mBrief">${cleanText(getNode(a[4]).text)}</div><div class="mRow">${button('source:'+a[4],'对照原页','aux')}${button('resolve:'+ctx.num+'-'+a[5],ctx.reviews[1].done?'已核对 · 看结论':'查看关联核对项')}</div>${button('candidates','返回候选列表')}</div>`:items.map(([key,name,why])=>button('candidates:'+key,name+tag(why,'warning'),'mRef')).join('');
 modal('未入选候选 · 模型 v'+ctx.num,html,'',null,{drawer:true});
 if(a)layer.dataset.candidate=id;
}
function decision(r,choice,value='',error=''){
 const keep=choice==='keep',reopen=choice==='reopen',title=reopen?'重新打开核对项':keep?'保留现状':'确认已解决';
 const label=reopen?'重新打开的原因':keep?'保留理由':'处理说明';
 modal(title,`<div class="mBlock"><h3>${esc(r.name)}</h3><label>${label}${keep||reopen?'（必填）':'（选填）'}<textarea id="resolution" maxlength="500">${esc(value)}</textarea></label>${error?'<p class="mWarning" role="alert">'+error+'</p>':''}</div>`,reopen?'确认重新打开':keep?'保留并完成核对':'完成核对',()=>{
  if((reopen||keep)&&!value.trim())return decision(r,choice,value,'请填写'+label+'。');
  if(scene==='reviewFailed'&&!r.retry){r.retry=true;return decision(r,choice,value,'保存失败，已保留说明，请再次提交。')}
  if(r.reason)(r.log??=[]).push(r.reason);
  r.done=!reopen;r.reason=(keep?'已保留现状 · ':reopen?'':'已解决 · ')+(value.trim()||'已核对草稿。');
  if(filters.pending&&r.done)filters.pending=false;
  render();toast(r.done?'核对完成，整版剩余 '+pending().length+' 项。':'已重新打开，发布前需再次核对。');
 });
 $('#resolution').oninput=e=>value=e.target.value;$('#resolution').focus();
}
function proofAction(k,arg,x){
 const r=ctx.reviews.find(a=>a.id===tab);
 if(k==='source')return showPage(arg);
 if(k==='problem'){
  const s=getNode(+arg);
  return modal('相关题目 · 教材原题',info(s.title,cleanText(s.text))+nodeLinks([s.id]),'',null,{drawer:true});
 }
 if(k==='history')return modal('模型 v'+ctx.num+' · 历史详情',info(x.name,x.goal||x.meaning)+info(x.type?'原版方法':'原适用条件',x.type?x.requirements.map(y=>y.text).join('、'):x.condition),'',null,{drawer:true});
 if(k==='candidates')return candidates(arg);
 if(k==='resolve'){
  const [n,id]=arg.split('-');
  if(+n!==current||view!=='work'||origMode)openModel(n);else savePlace();
  const rec=ctx.reviews.find(t=>t.id===id);
  const next=rec.ids.find(getItem)||ctx.kcs[0]?.id||ctx.tasks[0]?.id;
  if(!next)return toast('没有可用条目，请先恢复教学内容。');
  showSelection(next);tab=id;return render();
 }
 if(k==='reviewJump'){savePlace();showSelection(arg);tab=r.id;return render()}
 if(k==='decision')return decision(r,arg);
 if(k==='supplement'||k==='supplementKC')return E.start(k==='supplement'?'addTask':'addKC',null,{chapter:getNode(r.node).chapter,main:[r.node],reuse:[],intents:['i3']});
 if(k==='resolveRemove'){
  if(ctx.tasks.some(t=>t.prereqs.some(p=>p.id===x.id)))return modal('暂不能移出','还有任务以此为前置，请先调整关联。');
  modal('移出并完成核对？',info(x.name,'只从本版草稿中移出这一运用任务，保留知识、教材原文和核对记录。'),'移出并完成核对',()=>{
   r.done=true;r.reason='从草稿移出「'+x.name+'」。';ctx.tasks=ctx.tasks.filter(t=>t!==x);finishEdit('k3','已移出并完成核对。');reviewList()
  },{danger:true});
 }
}
