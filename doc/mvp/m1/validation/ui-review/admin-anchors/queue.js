const title=()=>'领域模型 v'+modelNumber+(published?' · 已发布':' · 草稿');
const byTask=t=>anchorRows.filter(r=>r.task===t);
const scopeRows=()=>anchorRows.filter(r=>inScope(r));
const pendingFor=(s=taskScope)=>anchorRows.filter(r=>inScope(r,s)&&stateOf(r)==='waiting');
const readyTask=t=>byTask(t).length===4&&!byTask(t).some(needs);
const batchName=t=>t?'当前任务「'+tasks[t].name+'」':'本版全部任务';
function badge(r){
 const s=stateOf(r);return tag(statuses[s],s==='accepted'?'positive':['locked','excluded'].includes(s)?'neutral':['inactive','rejected','stale'].includes(s)?'negative':'warning');
}
function render(){
 fit();
 appRoot.innerHTML=`<aside>${side()}</aside><div class="space">${header()}<div class="workArea anchorArea">${view==='versions'?versionEntry():view==='task'?taskEntry():queueHtml()}</div></div>`;
}
function versionEntry(){
 const open=published?button('createGoal','创建学习目标','aux'):button('publish','发布','aux');
 return `<div class="sheet aSummary"><div class="aLine"><h1>领域模型版本</h1><span class="aMinor">第一单元　分数除法</span></div>
 <div class="aLine entryLine"><b>${title()}</b><span>教材内容 v${AdminDesk.origin.source||3}</span><span>${anchorRows.some(needs)?'基准题待处理 '+anchorRows.filter(needs).length+' 项':'基准题已就绪'}</span>
 <div class="aButtons">${button('task:2','知识与任务')}${button('openAll','基准题','aux')}${open}</div></div></div>`;
}
function taskEntry(){
 const t=tasks[taskScope],n=byTask(taskScope).filter(needs).length;
 return `<div class="sheet aSummary"><div class="aLine"><span class="aMinor">${title()}</span><div class="aButtons">${button('back','返回版本列表','aux')}</div></div>
 <h1>${t.name}</h1><h3>能力目标</h3><p>${t.goal}</p><h3>能力要求 · 全部必备</h3>${t.req.map((s,i)=>'<p>'+(i+1)+'. '+s+'</p>').join('')}
 <div class="aLine entryLine">${n?'基准题待处理 '+n+' 项':'基准题已就绪'}${button('openTask','查看基准题','aux')}</div></div>`;
}
function queueHtml(){
 const local=scopeRows(),blocked=local.filter(needs).length,keys=[...new Set(local.map(r=>r.task))],count=keys.filter(readyTask).length;
 const n=eligible().length;
 const action=busy()?button('stop',phase==='stopping'?'正在停止':'停止本批','aux',phase==='stopping'?'disabled':''):pendingFor().length&&!published?button('prepare',phase==='idle'?'生成基准题':'继续未完成项',n?'aux':'primary'):'';
 const source=taskScope||(scene==='fromTask'?2:scene==='single'?1:0);
 const back=AdminDesk.origin.task?'':button(source?'task:'+source:'back',source?'返回任务详情':'返回版本列表','aux');
 const header=`<div class="aLine queueHead"><h1>领域模型 v${modelNumber}</h1>${tag(published?'已发布':'草稿',published?'positive':'neutral')}${taskScope?button('openAll','查看整版'):''}<div class="aButtons">${button('refresh','刷新')}${button('history','处理记录')}${back}</div></div>`;
 if(readState==='noTask')return header+'<div class="sheet aEmpty">'+esc(AdminDesk.origin.taskName)+' · 当前样例没有该任务的基准题。</div>';
 if(readState||!anchorRows.length)return header+`<div class="sheet aEmpty" role="status">${readState==='loading'?'正在读取基准题…'+button('retry','查看读取结果','aux'):readState==='loadFail'?'未能读取本版基准题，筛选条件已保留。'+button('retry','重新读取','aux'):'本版还没有可用任务，请先补全任务定义。'+button('back','返回版本列表','aux')}</div>`;
 const caption=taskScope?tasks[taskScope].name:'整版进度';
 const summary=`<div class="sheet aSummary"><div class="aLine"><h2>${caption}</h2>${tag(phases[phase],busy()?'blue':phase==='failed'?'negative':'neutral')}<div class="aButtons">${(busy()||phase==='failed')?button('advance',phase==='failed'?'恢复本批':'更新进度','aux'):''}${phase==='failed'||request||busy()&&phase==='stopping'?'':action}${n&&!request&&!busy()&&phase!=='failed'?button('start','开始审核 · '+n,'primary'):''}</div></div>
 <div class="aStats">${taskScope?'<span>迁移评价 <b>'+(blocked?'待核定':local.some(r=>r.role!=='I'&&r.status==='accepted')?'开启':'关闭 · 三类均排除')+'</b></span>':'<span>任务就绪 <b>'+count+' / '+keys.length+'</b></span>'}<span>已通过 <b>${local.filter(r=>r.status==='accepted').length}</b> 张</span><span>已排除 <b>${local.filter(r=>r.status==='excluded').length}</b> 类</span><span>待处理 <b>${blocked}</b> 项</span></div>
 ${batchId?`<p class="aMinor">最近一批 · ${batchName(batchScope)}　${busy()?'执行中':'68 秒'} · ${8*rounds} 次请求 · ${(14682*rounds).toLocaleString()} Token</p>`:''}
 ${request?`<div class="aWarn aLine" role="alert">${request.action==='batch'?'生成':'审核'}结果待核对 · 请先查询原请求，暂不可重复提交。${button('receipt','核对原请求','aux')}</div>`:phase==='failed'?'<div class="aWarn">本次生成失败，已完成的结果保留。恢复时只处理未完成项。</div>':busy()?'<div class="aInfo">'+(phase==='stopping'?'正在等待当前步骤完成，请更新进度。':'批次执行中，可查阅题目。停批将影响整个执行范围。')+'</div>':''}
 </div>`;
 const statusOptions=[['','全部状态'],['todo','需处理'],...Object.entries(statuses)].map(([k,t])=>opt(k,t,filter)).join('');
 return header+summary+`<div class="sheet versionList aList"><div class="aFilter">
 ${taskScope?'':`<label>${icon('search',16)}<input type="search" id="query" aria-label="按任务名称搜索" placeholder="按任务名称搜索" value="${esc(query)}"></label>`}
 ${select('status','状态',statusOptions)}${select('role','基准角色',opt('','全部角色',roleFilter)+Object.entries(labels).map(([k,t])=>opt(k,t,roleFilter)).join(''))}
 ${button('reset','重置')}<span class="aMinor">${n?'筛选内待确认 '+n+' 张':'筛选内无待确认题'}</span>
 </div>${tableHtml()}</div>`;
}
function tableHtml(){
 const list=anchorRows.filter(matches),max=Math.max(1,Math.ceil(list.length/size));page=Math.max(1,Math.min(max,page));
 const pages=Array.from({length:max},(_,i)=>button('page:'+(i+1),i+1,'pageNum',i===page-1?'aria-current="page"':'')).join('');
 const footer=`<div class="pageFoot"><small>共 ${list.length} 条</small>${select('size','每页条数',[10,20,50,100].map(n=>opt(n,n+' 条/页',size)).join(''))}
 ${button('page:'+(page-1),icon('chevron-left',16),'aux','aria-label="上一页" '+(page===1?'disabled':''))}${pages}${button('page:'+(page+1),icon('chevron-right',16),'aux','aria-label="下一页" '+(page===max?'disabled':''))}
 <label>前往<input class="field" id="page" inputmode="numeric" aria-label="前往页码" value="${page}" ${max===1?'disabled':''}>页</label></div>`;
 return `<div class="versionBody"><table><thead><tr>${tall()?'<th>基准题与任务</th>':(taskScope?'':'<th>任务</th>')+'<th class="arole">角色</th><th>基准题</th>'}<th class="astatus">状态</th><th>操作</th></tr></thead>
 <tbody>${list.slice((page-1)*size,page*size).map(r=>{
  const s=stateOf(r),action=busy()||request?'查看':reviewable(r)?'审核':needs(r)?'处理':'查看';
  const name=r.card?.title||(s==='excluded'?'此类型不适用':s==='stale'?'请先完善任务定义':s==='locked'?'独立题通过后生成':'尚无候选题');
  const col=tall()?`<td>${esc(name)}<small>${labels[r.role]}${taskScope?'':' · '+tasks[r.task].name}</small></td>`:`${taskScope?'':'<td>'+tasks[r.task].name+'</td>'}<td>${labels[r.role]}</td><td>${esc(name)}</td>`;
  return `<tr id="row${r.id}">${col}<td>${badge(r)}</td><td>${button('inspect:'+r.id,action,'link','aria-label="'+action+' · '+tasks[r.task].name+' · '+labels[r.role]+'"')}</td></tr>`;
 }).join('')}</tbody></table>${!list.length?'<div class="aEmpty">没有符合筛选条件的题目。'+button('reset','清除筛选')+'</div>':''}</div>${list.length?footer:''}`;
}
function historyPanel(){
 mode='history';
 showDialog('处理记录',`<div class="modalBody"><p class="aMinor">${title()} · 整版记录，最近的排在前面</p>${records.map((h,i)=>`<div class="aRecord"><b>${esc(h.what)}</b><p>${esc(h.title)}</p><p class="aMinor">${esc(h.note)}</p>${h.previous?button('old:'+i,'查看原题版'):''}</div>`).join('')||'<p>尚无处理记录。</p>'}</div><div class="modalFoot">${button('close','关闭','aux')}</div>`,'drawer');
}
