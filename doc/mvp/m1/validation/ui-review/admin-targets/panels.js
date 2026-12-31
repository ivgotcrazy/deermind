function matching(){
 const q=list.q.trim().toLowerCase();
 return db.filter(r=>(!list.domain||r.domain===list.domain)&&(!list.course||r.course===list.course)&&
  [titleOf(r),courseFor(r.course)?.name||''].some(s=>s.toLowerCase().includes(q)));
}
function targetState(r){
 if(r.request||r.removing)return tag((r.removing?'删除':'发布')+'待核对','warning');
 return r.published?tag('已发布','positive'):tag('草稿','neutral');
}
const domainOptions=(value,label)=>opt('',label,value)+domains.map(x=>opt(x,x,value)).join('');
function results(){
 if(mode==='loading'||mode==='readError')return emptyBox(mode==='loading'?'正在读取学习目标…':'暂时无法读取学习目标',mode==='loading'?'':'已保留筛选条件，请稍后重试。',button('read',mode==='loading'?'查看结果':'重新读取','aux'));
 const empty=db.length?emptyBox('没有匹配的学习目标','请尝试其他名称或清除筛选。',button('reset','重置筛选','aux')):
  emptyBox('尚未创建学习目标','可以从右上角新建，或从已发布的领域模型创建。');
 return table('goals','学习目标',['学习目标','所属领域','所属课程','任务数','目标修订','状态','操作'],matching(),r=>{
  const c=courseFor(r.course);
  return `<tr data-goal="${r.id}" class="${list.selected===r.id?'marked':''}">
  <td>${button('open:'+r.id,esc(titleOf(r)),'link nameLink')}${r.request||r.removing?'<small>请先核对上次操作</small>':''}<small class="merged">${r.domain?r.domain+' · '+(c?.name.replace(r.domain+' · ','')||'课程待选择'):'尚未选择领域和课程'}</small></td>
  <td>${r.domain||'待选择'}</td><td>${c?.name||'待选择'}</td><td>${r.ids.length}</td><td>v${r.rev}</td><td>${targetState(r)}</td>
  <td>${r.request||r.removing?button('open:'+r.id,'核对结果'):button('remove:'+r.id,'删除','danger',`aria-label="删除${esc(titleOf(r))}"`)}</td></tr>`;
 },empty);
}
function listPanel(){
 const search=`<label class="tgQuery">${icon('search',16)}<input type="search" id="find" placeholder="搜索目标或课程" aria-label="搜索目标或课程" value="${esc(list.q)}"></label>`;
 return `<section class="sheet goalList">
 <div class="tgFilters">${select('domainFilter','所属领域',domainOptions(list.domain,'全部领域'))}
 ${select('courseFilter','所属课程',opt('','全部课程',list.course)+courses.filter(c=>c.book&&(!list.domain||c.domain===list.domain)).map(c=>opt(c.id,c.name,list.course)).join(''))}
 ${search}${button('reset','重置')}${rowBtn('create',icon('plus',16)+'新建学习目标','primary',mode==='loading'||mode==='readError')}</div>
 ${problem?notice(esc(problem),mode==='openError'?button('open:'+list.selected,'重新打开'):button('clear','知道了'),'warn'):''}
 <div id="results">${results()}</div></section>`;
}
function modelPanel(){
 const c=courseFor(other);
 return `${backTo?notice('正在核对「'+esc(titleOf(backTo.g))+'」的领域模型。',button('resume','返回目标草稿')):''}
 ${V.html().replace('第一单元 分数除法',c.book)}`;
}
function outsidePanel(){
 if(other==='领域管理')return `<section class="sheet external"><div class="bind"><h2>${esc(g?.domain||'')} · 课程与教材</h2><p>${g?.domain==='小学数学'?'「小学数学 · 圆」尚未绑定教材，请在该课程的教材原件中导入。':'请先在当前领域创建课程，再导入教材原件。'}</p><small>本批核对跳转与原草稿返回，课程及教材操作沿用已通过的第一、二批样板。</small>${button('resume','返回目标草稿','aux')}</div></section>`;
 return `<section class="sheet external">${emptyBox(other,'本样板仅演示学习目标的跨页返回。',button('resume','返回学习目标','aux'))}</section>`;
}
function coursePanel(){
 const c=courseFor(g.course),options=courses.filter(x=>x.domain===g.domain),bound=options.some(x=>x.book);
 const msg=problem==='required';
 return `<div class="wizardScroll courseStep"><h2>目标信息</h2>
 <div class="courseForm">
 <label for="title">目标名称</label>
 <div class="nameField"><input id="title" class="field" value="${esc(g.title)}" maxlength="160" placeholder="例如：独立解决分数应用题" ${editsLocked()?'readonly':''} aria-describedby="titleError" aria-invalid="${msg&&!g.title.trim()}"><small>${g.title.length} / 160</small></div>
 <div id="titleError" class="inlineError">${msg&&!g.title.trim()?'请填写目标名称。':''}</div>
 <label for="domain">所属领域</label>${select('domain','所属领域',domainOptions(g.domain,'选择领域'),'aria-describedby="domainError" '+disable(editsLocked()))}
 <div class="inlineError" id="domainError">${msg&&!g.domain?'请选择领域。':''}</div>
 <label for="course">所属课程</label>
 <div class="coursePicker">${button('pick',`<span>${c?.name||'按课程名称查找'}</span>${icon('chevron-down',16)}`,'field','id="course" aria-describedby="courseError" aria-haspopup="dialog" '+disable(!g.domain||editsLocked()||!options.length))}
 </div><div class="inlineError" id="courseError">${msg&&g.domain&&!c?'请选择已绑定教材的课程。':''}</div>
 ${c?`<div class="bookLine">${icon('book-marked',18)}<span>绑定教材</span><b>${c.book}</b></div>`:g.domain&&!bound?notice('当前领域没有已绑定教材的课程。',button('bind','前往领域管理'),'warn'):'<small>只能选择已绑定教材的课程。</small>'}
 ${origin&&g.course===origin.course&&g.model===origin.model?notice('已带入领域模型 v'+g.model+'，可在下一步核对任务。'):''}
 </div></div>`;
}
function chooseCourse(){
 const entries=courses.filter(x=>x.domain===g.domain);
 modal('选择课程',`<label class="tgQuery">${icon('search',16)}<input id="searchCourse" type="search" aria-label="按课程名称查找" placeholder="按课程名称查找"></label>
 <div class="choices">${entries.map(c=>rowBtn('choose:'+c.id,`<span>${c.name}</span>${!c.book?'<small>待绑定教材</small>':c.id===g.course?'<small>已选择</small>':''}`,'link',!c.book)).join('')}</div>
 <p id="missingCourse" hidden>没有匹配课程，请更改搜索内容。</p>
 ${entries.some(c=>!c.book)?button('bind','前往领域管理绑定教材'):''}`,null,null,{no:'取消'});
 $('#searchCourse').focus();
}
function filteredTasks(){
 const q=filter.q.trim().toLowerCase();
 return taskPool(g).filter(t=>(!filter.only||g.ids.includes(t.id))&&(!filter.ch||t.ch.includes(filter.ch))&&
  [t.name,t.kc].some(s=>s.toLowerCase().includes(q)));
}
function taskRows(){
 const data=filteredTasks(),currentTask=data.find(t=>t.id===filter.cursor)||data[0];
 const missing=problem==='task';
 const n=data.filter(t=>g.ids.includes(t.id)).length,lock=editsLocked();
 return `<div class="taskSplit">
 <div class="taskChoices">
 <div class="taskTools">${select('chapter','按章节筛选',opt(0,'全部章节',filter.ch)+chapterNames(g.course).map((name,i)=>opt(i+1,name,filter.ch)).join(''))}
 <label class="tgQuery">${icon('search',16)}<input id="taskFind" aria-label="搜索任务或知识" placeholder="搜索任务或知识" type="search" value="${esc(filter.q)}"></label></div>
 <div class="batch"><b>${lock?'已纳入':'匹配'} ${data.length} 项</b>
 ${lock?'':rowBtn('all','全选筛选结果','link',!data.length||n===data.length)+rowBtn('clearItems','清空筛选结果','link',!n)}</div>
 ${missing?notice('部分任务要求读取失败，未纳入目标。',button('retryTask','重试'),'warn'):''}
 <div id="taskList" role="group" aria-label="目标任务">${data.map(t=>`<div class="taskRow ${t===currentTask?'activeRow':''}">
 ${lock?'':`<label class="pickTask"><input type="checkbox" data-item="${t.id}" aria-label="纳入目标：${t.name}" ${g.ids.includes(t.id)?'checked':''}></label>`}
 ${button('inspect:'+t.id,`<b>${t.name}</b><small>${filter.only?t.kc+' · ':''}${labels(g,t)}</small>`,'taskName',`aria-pressed="${currentTask===t}"`)}</div>`).join('')||
 emptyBox(filter.only&&!g.ids.length?'尚未选择任务':'没有符合条件的任务','',button('clearFilter','查看全部任务'))}</div></div>
 <div class="taskDetails">${currentTask?taskDetail(currentTask):'<p>选择任务后可在这里查看完整要求。</p>'}</div></div>`;
}
function taskDetail(t){
 const list=t.req.map(x=>'<li>'+x+'</li>').join('');
 const selected=g.ids.includes(t.id);
 return `<div class="titleLine"><h2>${t.name}</h2>${selected?tag('已纳入','positive'):''}</div>
 <small>${t.kind}　·　${labels(g,t)}</small>
 <h3>能力要求</h3><ol>${list}</ol>
 <h3>评价方面</h3><dl class="aspects">${t.aspects.map(a=>`<dt>${a}</dt><dd>${a==='独立'?'无实质帮助，满足全部能力要求。':a==='理解'?t.under+'。':'在变化情境中完成同一任务。'}</dd>`).join('')}<dt>保持</dt><dd>对上述方面安排延时复测。</dd></dl>
 <h3>关联知识</h3><p>${t.kc}</p>
 ${t.pre.length?'<h3>前置任务</h3><p>'+t.pre.join('、')+'（不自动纳入）</p>':''}`;
}
function taskPanel(){
 const models=courseFor(g.course).models;
 const state=taskState();
 const empty=noVersion()?emptyBox('尚无已发布的领域模型','发布领域模型后，才可以选择目标任务。',button('models','前往领域模型','aux')):state==='noRule'||state==='noTasks'?
 emptyBox(state==='noRule'?'此版本缺少任务判据':'此版本没有可选任务','请核对领域模型或选择其他已发布版本。',button('models','查看领域模型','aux')):
 state?emptyBox(state==='taskError'?'未能读取该版本的任务':'正在读取任务…','',button('read',state==='taskError'?'重新读取':'查看结果','aux')):'';
 return `<div class="taskBar"><label for="version">领域模型</label>
 ${select('version','领域模型',models.length?models.map(v=>opt(v,'领域模型 v'+v,g.model)).join(''):'<option>无可用版本</option>',disable(editsLocked()||noVersion()))}
 <span class="count">已选 <b>${g.ids.length}</b> 项</span>
 ${editsLocked()?'':button('only',filter.only?'全部任务':'仅看已选','link',`aria-pressed="${filter.only}"`)}
 ${rowBtn('preview','学生端预览','aux',!g.ids.length||!!empty)}</div>
 ${mode==='blocked'&&check==='blocked'?notice('请核对「分数除法（三）」的任务，可更换版本或移出未覆盖的任务。','','warn'):''}${g.legacy?notice('历史版本按发布时保存的要求回看，仅供查阅。'):''}${empty||`<div id="taskArea">${taskRows()}</div><small class="taskHint">整项采用任务要求及关联章节。筛选不会改变已选范围，前置任务不自动加入。</small>`}`;
}
function preview(){
 if(!g.ids.length)return;
 modal('学生端预览',`<div class="studentExample"><small>${courseFor(g.course).name}　·　${picked(g).length} 项能力</small>
 <h1>${esc(titleOf(g))}</h1>
 ${picked(g).map((t,i)=>`<article><b>${i+1}　${t.name}</b><small>${t.kind==='知识理解任务'?t.kc:'知识运用'}</small><p>${t.req.join('，').replace(/。$/,'')}。</p>
 <small>需要做到　${t.aspects.join('、')}${t.under?'<br>理解要求　'+t.under:''}</small></article>`).join('')}
 <p>保持　之后会安排复测，看看你还记不记得。</p></div>`,null,null,{wide:true,no:'返回目标'});
}

function readiness(){
 const result=[];
 scopeFor(g).forEach((chapter,i)=>{
  const limit=check==='limited'&&!i;
  result.push([chapter,'教材阅读',limit?'受限':'就绪',limit?'教材原页暂不可用。可使用其他学习功能。':'已采用本章教材内容。'],
   [chapter,'讲解与答疑','就绪','章节关联及讲解、答疑配置已就绪。'],
   [chapter,'练习反馈','就绪','练习与当题反馈所需内容已就绪。'],
   [chapter,'正式检测','就绪','可按目标要求准备本章题单。']);
 });
 // 评价属于整个目标。阻断项放在第一页，避免管理员要翻页才能看见原因。
 if(check==='blocked')result.unshift([titleOf(g),'评价','阻止应用','课程未包含「分数除法（三）」。请核对相关任务及章节。']);
 else result.push([titleOf(g),'评价','就绪','已核对任务的评价依据。']);
 return result;
}
function checkPanel(){
 const waiting=g.request,done=g.published;
 const summary=`<div class="goalSummary">
 <div class="titleLine"><h2>${esc(titleOf(g))}</h2>${targetState(g)}<small>目标修订 v${g.rev}</small></div>
 <div class="summaryMeta"><span>${courseFor(g.course).name}</span><span>领域模型 v${g.model}</span><span>${g.ids.length} 项任务</span>${done&&g.app?' <span>采用版本 v'+g.app+' · 目标修订 v'+g.rev+'</span>':''}</div>
 <p><strong>选用章节</strong>${scopeFor(g).join('、')}</p></div>`;
 let notes='';
 if(waiting)notes=notice(pendingLabel[waiting.state],'','warn');
 else if(check==='checking'||check==='checkError'||check==='stale'||check==='headError'||check==='headMissing'){
 const reason={checking:'正在检查发布条件…',checkError:'暂时无法检查发布条件。',stale:'发布依据已变化，请按最新版本重新检查。',headError:'暂时无法读取采用版本。',headMissing:'未取得完整的采用记录。请重新读取。'};
 return summary+emptyBox(reason[check],done?'目标仍为已发布，只能回看。':'草稿已保留，完成检查后才能发布。',button('recheck',done?'重新读取':check==='checking'?'查看进度':'重新检查','aux'));
 }else if(check==='blocked')notes=notice('有 1 项阻止应用，需核对章节与任务的关联。',button('fixTasks','返回达标要求'),'warn');
 else if(check==='limited')notes=notice('教材阅读受限，当前检查允许发布。请先核对限制。','','warn');
 else if(done)notes=notice(check==='same'?'本次内容与已采用版本一致，沿用采用版本 v'+g.app+'。':'已发布，可用于创建新的学习空间。目标内容只读。','','good');
 const content=pane==='requirements'?table('goalsUsed','学生怎样算达标',['任务','达标要求','评价方面'],picked(g),
  t=>`<tr><td>${t.name}<small>${labels(g,t)}</small></td><td>${t.req.join('；')}${t.under?'<small>理解：'+t.under+'</small>':''}</td><td>${t.aspects.join('、')}<small>保持 · 延时复测</small></td></tr>`):
  table('readiness','课程检查结果',['学生可做什么','准备情况','依据与缺项'],readiness(),
   ([subject,purpose,state,why])=>`<tr><td>${purpose}<small>${esc(subject)}</small></td><td>${tag(state,state==='就绪'?'positive':state==='受限'?'warning':'fix')}</td><td>${why}</td></tr>`);
 return `${summary}${notes}<div class="checkBar">${button('pane:status',done?'采用结果':'检查结果','tabBtn','aria-pressed="'+(pane==='status')+'"')}
 ${button('pane:requirements','学生怎样算达标','tabBtn','aria-pressed="'+(pane==='requirements')+'"')}
 ${!done&&!waiting?tag(check==='blocked'?'暂不能发布':'可发布',check==='blocked'?'fix':'positive'):''}
 ${!done&&!waiting?button('recheck','重新检查'):''}${done&&g.app&&g.course==='div'?button('adoption','查看采用样例'):''}${button('preview','学生端预览')}</div>
 <div class="checkScroll">${content}</div>`;
}
const readyStep=n=>n===1||!!(g.title.trim()&&g.course&&(n===2||g.model&&g.ids.length&&!taskState()));
const canPublish=()=>!editsLocked()&&['ready','limited'].includes(check)&&readyStep(3);
function saveText(){
 if(g.published)return '已发布 · 只读';
 if(g.request)return '发布结果待核对';
 if(save==='failed'||save==='conflict')return '草稿未保存';
 if(save==='saving')return '正在自动保存…';
 return g.rev?'草稿已自动保存':'填写后自动保存';
}
function editorPanel(){
 const warning=['failed','conflict'].includes(save)?notice(save==='conflict'?'草稿已有更新，已保留当前输入。重新读取将放弃本次修改。':'保存未成功，输入已保留。',save==='failed'?button('retrySave','重试保存'):button('reloadDraft','重新读取'),'warn'):'';
 const controls=step<3?rowBtn('next','下一步','primary',step===2&&!readyStep(3)):g.request?button('receipt','核对本次发布','primary'):g.published?'':rowBtn('publish','发布学习目标','primary',!canPublish());
 return `<div class="sheet wizard tgWizard step${step}"><nav class="steps" aria-label="目标配置">${stepNames.map((s,i)=>button('step:'+(i+1),`<span>${i+1}</span>${s}`,'stepBtn',(step===i+1?'aria-current="step" ':'')+disable(!readyStep(i+1)))).join('')}</nav>
 ${warning}${step===1?coursePanel():step===2?taskPanel():checkPanel()}
 <div class="stepActions">${button('list','返回列表','aux')}${origin?button('source','返回领域模型'):''}
 <small role="status" id="saveStatus">${saveText()}</small>${step>1?button('prev','上一步','aux'):''}${controls}</div></div>`;
}
function confirmPublish(){
 if(!canPublish())return;
 modal('发布学习目标？',`<div class="noticeTitle">${esc(titleOf(g))}</div>
 <p>${courseFor(g.course).name} · 领域模型 v${g.model}</p>
 <p>目标修订 v${g.rev} · ${g.ids.length} 项任务</p>
 <p>${scopeFor(g).join('、')}</p>
 ${check==='limited'?notice('部分章节的教材原页不可用，阅读将受限。','','warn'):''}
 <p>${g.app?'新空间将使用新的采用版本。已有空间继续使用采用版本 v'+g.app+'，原学习记录保留。':'发布后目标只读，学生可用此目标创建学习空间。'}</p>`,'确认发布',()=>publish(false));
}
function receipt(){
 const job=g.request;
 if(!job)return;
 const retry=job.state==='absent';
 modal('核对发布结果',`<p class="noticeTitle">${esc(titleOf(g))}</p><p>领域模型 v${g.model} · 目标修订 v${g.rev}</p>
 <p>请求编号　${job.id}</p>${notice(pendingLabel[job.state],'','warn')}`,retry?'用原请求重试':'查询本次结果',retry?()=>publish(true):queryReceipt,{no:'稍后核对'});
 if(busy)lockDialog();
}
function removePrompt(id){
 const r=byId(id);
 if(!r||r.request)return;
 if(r.removing)return modal('核对删除结果',`<p>尚未确认「${esc(titleOf(r))}」的删除结果。请先重新读取列表。</p>`,'重新读取',()=>finishRemove(r),{no:'稍后核对'});
 if(r.spaces)return modal('暂时无法删除',`<p class="noticeTitle">${esc(titleOf(r))}</p><p>已有学习空间使用该目标，不能删除。原目标和学习记录均保留。</p>`,null,null,{no:'返回列表'});
 modal(r.published?'删除已发布的学习目标？':'删除学习目标草稿？',`<p class="noticeTitle">${esc(titleOf(r))}</p>
 <p>${courseFor(r.course)?.name||'尚未选择课程'} · 目标修订 v${r.rev}</p>
 <p>${r.published?'当前未被空间引用。删除后学生无法再用此目标创建学习空间。':'删除后将无法继续编辑这份草稿。'}课程和领域模型不受影响。</p>`,'确认删除',()=>remove(id),{danger:true});
}

