const rubric={G:['符合任务约束','能力要求不变','核心关系与范围','新增必要判断','变化不可绕过','材料与评分完整'],A:['去掉表征','只改关系','还原原题'],B:['删除干扰','分别改动','错用试验','去掉捷径'],C:['输入性质','新增变化','原处理失效','判断必要','同类与跨类对照']};
const types={A:'从新表征中读出必要关系。',B:'辨别真正需要的条件，排除干扰信息。',C:'输入性质改变，原来的简化处理失效。'};
function findings(r){
 if(!r.card||['checking','stale','waiting'].includes(r.status)||!r.blind)return [];
 const groups={Q:['答案与解法','材料完整性','题意清楚','独立作答','学段适宜','评分依据'],B:['考查目标','能力覆盖','额外要求','提前提示','错误做法'],...(r.role==='I'?{S:['作答位置','必要情形','常规情形','小问冗余']}:{G:rubric.G,['类型'+r.role]:rubric[r.role]})};
 const tests=Object.entries(groups).flatMap(([k,v])=>v.map((n,i)=>[k+(i+1),n]));
 tasks[r.task].req.forEach((s,i)=>tests.push(['要求 '+(i+1),s]));r.card.parts.forEach((p,i)=>tests.push(['删问 '+(i+1),'检查删去本问后是否仍能完整作答']));
 return tests;
}
function evidence(r){
 if(!r.initial)return '尚未取得该类型的适用性判断。';
 if(r.status==='excluded')return esc(r.reason);
 if(r.role==='A'&&r.task===1)return '对照方法　隐去活动记录，只保留设问。\n对照结果　无法读出跳绳人数及其对应的分率。换回文字直述后，仍能用原来的数量关系求解。';
 if(r.role==='B'&&r.task===1)return '反向复核　加入踢毽人数，让学生辨别哪个数量与分率对应。删去这一条件，求总人数的方法和结果均不变。';
 return types[r.role];
}
function proof(r){
 const t=tasks[r.task],checks=findings(r);
 return `<div class="aGroup"><h3>考查目标</h3><p>${t.goal}</p></div>
 <div class="aGroup"><h3>能力要求 · 全部必备</h3>${t.req.map((s,i)=>'<p>'+(i+1)+'. '+s+'</p>').join('')}</div>
 ${r.role!=='I'?`<div class="aGroup"><h3>类型判断 · ${labels[r.role]}</h3><p>${evidence(r)}</p></div>`:''}
 <div><h3>全部检查记录 · ${checks.length}</h3>${checks.map(([k,name])=>{
  const flag=(r.missing&&k==='Q2'||!r.missing&&r.reason&&r.status!=='excluded'&&k===(r.id==='2I'?'S4':r.id==='1B'?'类型B1':'Q6'));
  return `<div class="aCheck"><b>${k}　${esc(name)}</b>${tag(flag?r.missing?'不通过':'不确定':'通过',flag?'warning':'positive')}<span>${flag?esc(r.reason):checkText(k,r)}</span></div>`;
 }).join('')||'<p>未取得完整复核记录，不能据此确认通过。</p>'}</div>`;
}
function checkText(k,r){
 const req=tasks[r.task].req;
 const checks={Q1:'参考解法与独立试答的结果一致。',Q2:'题面给出了作答所需的信息。',Q3:'待求对象和作答方式明确。',Q4:'不需要额外的口头说明。',Q5:'使用本单元已学习的方法。',Q6:'评分与各问交付内容一致。',B1:tasks[r.task].goal,B2:req.join('，'),B3:'允许等价表达，无新增限制。',B4:'题面未给出关键计算过程。',B5:'只有答案，不能证明完整的求解过程。',S1:'各问有单独作答位置。',S2:'已有相应的必要情形。',S3:'使用本节常规情境。',S4:'各问分别提供作答证据。',G1:'沿用本任务的条件。',G2:'与独立题的能力目标相同。',G3:'未改变求解对象的角色。',G4:types[r.role],G5:'新增判断不能直接跳过。',G6:'作答所需信息在题面可见。',类型A1:'隐藏记录后缺少已知条件。',类型A2:'改变人数与分率的对应关系，列式随之改变。',类型A3:'还原为文字后目标不变。'};
 return esc(checks[k]||(k.startsWith('删问')?'删去后将缺少本问的作答证据。':k.startsWith('要求')?'见学生题面与对应的评分依据。':types[r.role]));
}
function compareBlock(r){
 const ref=independent(r);
 if(r.role==='I')return `<div class="aGroup"><h3>学生题面 · ${r.card?.parts.length||0} 问</h3>${cardHtml(r.card)}</div>`;
 return `<div class="aPair"><div class="aGroup ref"><h3>对照独立题</h3>${cardHtml(ref.card)}</div><div class="aGroup"><h3>学生题面 · ${labels[r.role]}</h3>${cardHtml(r.card)}</div></div>
 <div><b>迁移对照</b><p>${evidence(r)}</p></div>`;
}
function answers(r){
 return r.card?.parts.map((p,i)=>`<div class="aGroup"><h3>第 ${i+1} 问 · 答案与评分</h3><div class="aAnswers">
 <div><b>参考答案</b><p>${math(answerText(p))}</p></div><div><b>评分依据</b><p>${math(p.basis)}</p></div></div>
 <details><summary>查看解法与独立试答</summary><div class="aAnswers"><div><b>参考解法</b><p>${math(p.solution)}</p></div><div><b>独立试答</b><p>${math(r.blind?.[i]||'暂无试答')}</p></div></div></details></div>`).join('')||'';
}
function reviewHint(r){
 if(request)return '上次提交结果待核对，先查原请求。';
 if(busy())return '批次执行中，仅可查阅。';
 if(alertText)return alertText;
 if(r.status==='checking')return '已保存，等待复核结果。复核完成后仍需逐张确认。';
 if(r.status==='inactive')return '旧基准题已停用。可重新生成同类型替代题，原审核和作答记录保留。';
 if(r.status==='binding')return '替代题已审核通过。确认替换后，本任务按原迁移范围更新引用。';
 if(r.status==='excluded')return (published?'已发布版本锁定迁移类型，调整范围请复制为草稿。':'已排除此类。')+r.reason;
 if(!usable(r))return '请先确认本任务的独立题，再生成或审核迁移题。';
 if(r.status==='accepted')return '已由'+(r.reviewer||'验收管理员')+'确认。'+(r.note||'');
 return r.reason||(!r.card?'尚无候选题，可重新生成或补建。':'未提示疑点。请核对题面、评分和解法，再确认是否采用。');
}
function controls(r){
 const state=stateOf(r),q=eligible(),alt=button('regenerate','重新生成','aux')+button('edit',r.card?'修订题目':'补建题目','aux');
 if(request)return button('receipt','核对原请求','primary');
 if(busy())return button('close','返回队列','aux');
 if(alertText.includes('版本已变化'))return button('reread','重新读取','primary');
 if(state==='checking')return button('recheck','查看复核结果','primary');
 if(state==='stale')return button('definition','查看任务定义','aux');
 if(state==='inactive')return button('edit','修订题目','aux')+button('regenerate','生成替代题','primary');
 if(state==='binding')return button('replace','确认替换','primary');
 if(!usable(r))return button('independent','查看独立题','primary');
 if(state==='excluded')return published?button('close','返回队列','aux'):alt;
 if(state==='accepted')return (published?'':button('reject','否决本题','danger'))+button('history','查看处理记录')+'<span class="aGap"></span>'+alt;
 const left=published?'':button('reject','否决本题','danger')+(r.role!=='I'&&r.initial&&state!=='confirmation'?button('exclude','排除此类'):'');
 const confirm=reviewable(r)?(q.length>1?button('skip','暂时跳过','aux'):'')+button('confirm',q.length>1?'确认并审核下一题':'确认通过','primary',r.reason&&!reason.trim()?'disabled':''):'';
 return left+'<span class="aGap"></span>'+alt+confirm;
}
function paintReview(){
 const r=selected,main=detailTab==='main',hint=reviewHint(r);
 const warn=request||alertText||r.reason&&needs(r)||['inactive','review'].includes(r.status);
 const header=`<div class="abTabs aInspectBar">${button('tab:main',r.role==='I'?'题面与评分':'迁移对照与评分','',`aria-pressed="${main}"`)}${button('tab:checks','考查目标与检查记录','',`aria-pressed="${!main}"`)}${badge(r)}</div>`;
 const note=!alertText.includes('版本已变化')&&!request&&!busy()&&reviewable(r)&&r.reason?`<div class="aNote"><label for="approval">通过理由（必填）</label><textarea id="approval" maxlength="2000" placeholder="核实为误报时，说明仍可采用的理由。">${esc(reason)}</textarea></div>`:'';
 const body=`<div class="aReview"><div class="${warn?'aWarn':r.status==='accepted'?'aOK':'aInfo'}" role="status"><b>${alertText?'提交提示':warn?'请核对':'复核意见'}</b><span>${esc(hint)}</span></div>
 ${main?compareBlock(r)+answers(r):proof(r)}</div>`;
 showDialog(r.card?.title||labels[r.role]+' · 暂无候选题',header+body+note+'<div class="modalFoot">'+controls(r)+'</div>','inspect',dialogNote(r));
 if($('#approval'))$('#approval').oninput=e=>{reason=e.target.value;const b=$('[data-act="confirm"]');if(b)b.disabled=!reason.trim()};
}
function decision(kind){
 const r=selected,ex=kind==='exclude';mode='decision';reason=reply=rule='';
 const entry=Object.entries({G:rubric.G,[r.role]:rubric[r.role]}).filter(([k,v])=>v).flatMap(([k,v])=>v.map((s,i)=>[k+(i+1),s]));
 const extra=ex?`<label for="rule">不适用的判据</label>${select('rule','不适用的判据',opt('','选择通用或本类判据','')+entry.map(([code,name])=>opt(code,code+' · '+name,'')).join(''))}`:'';
 showDialog(ex?'排除迁移类型':'否决本题',`<div class="aDecision">
 <div class="aWarn">${ex?'排除后，本任务不再采用「'+labels[r.role]+'」类型。其余迁移类型保留。':'只否决当前候选，不排除本类型。该位置仍需补题并重新审核。'}</div>
 ${compareBlock(r)}${extra}<label for="why">${ex?'与判据的具体冲突':'否决理由'}（必填）</label><textarea id="why" maxlength="1900" rows="2" placeholder="${ex?'结合题面说明具体冲突，至少连续 5 个非空白字符。':'说明本题不满足的要求及具体原因。'}"></textarea>
 ${ex&&r.challenge?'<label for="reply">为何已有可行方案仍不成立？（必填）</label><textarea id="reply" maxlength="1800" rows="2" placeholder="回应上方的可行方案或反例。"></textarea>':''}
 <p class="aProblem" id="decError" role="alert"></p></div>
 <div class="modalFoot">${button('close','取消','aux')}${button('decide:'+kind,ex?'确认排除此类':'确认否决本题','redBtn')}</div>`,'inspect',dialogNote(r));
 $('#why').oninput=e=>{reason=e.target.value;$('#decError').textContent=''};
 if(ex){$('#rule').onchange=e=>{rule=e.target.value;$('#decError').textContent=''};if($('#reply'))$('#reply').oninput=e=>{reply=e.target.value;$('#decError').textContent=''}}
}
