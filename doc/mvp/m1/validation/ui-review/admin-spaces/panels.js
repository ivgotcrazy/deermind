// 每张表保留最后提交的条件。输入框中的改动只在明确搜索后生效。
function rosterRows(){
 return spaces.filter(s=>[s.name,s.account,s.id,s.book,s.title,s.name+' · '+s.title].join(' ').toLowerCase().includes(st.query.toLowerCase()));
}
function listPanel(){
 const q=st.query.toLowerCase(),list=rosterRows();
 let content=table('roster','学习空间',['学生','教材','学习目标','最近学习'],list,s=>`<tr class="${st.seen===s.id?'marked':''}"><td>${button('space:'+spaces.indexOf(s),s.name,'link nameLink',`aria-label="${s.name} ${s.account}"`)}<small>${s.account}</small></td>
 <td>${s.book}${q&&s.id.includes(q)?'<small>空间编号 '+s.id+'</small>':''}</td>
 <td>${s.title}<small>采用版本 v${s.course} · 目标修订 v${s.version}</small></td><td>${s.last}</td></tr>`,errorBox('没有匹配的学习空间','可以试试账号、空间编号或目标中的关键词。','clear','重置条件'));
 if(matches('empty'))content=emptyBox('暂无学习空间','学生建立学习空间后，记录会显示在这里。');
 if(matches('loading'))content=emptyBox('正在查找学习空间…','请稍候。');
 if(matches('failed'))content=errorBox('学习空间读取失败','查询条件已保留，请重新读取。');
 if(matches('denied'))content=errorBox('没有查看权限','请核对当前账号的管理权限。','leaveDenied','返回领域管理');
 return `<div class="sheet spList">${matches('denied')?'':`<form id="lookup" class="spTools"><label for="query">查找空间</label><div class="tgQuery">${icon('search',16)}<input type="search" id="query" value="${esc(st.input)}" placeholder="学生姓名、账号、空间编号、教材或目标"></div>${button('search','搜索','primary',disable(matches('loading')))}${action('clear','重置')}</form>
 <div class="spNote" id="queryNote" role="status" ${st.input.trim()===st.query||matches('failed','loading')?'hidden':''}>搜索词已更改，下面仍是${q?'“'+esc(st.query)+'”的':'上次的'}结果。</div>`}
 ${matches('missing')?notice('原学习空间已不可访问。请重新选择。',action('ignore','知道了'),'warn'):''}${content}</div>`;
}

function adoptedChapters(){
 const a=activeSpace().adoption;
 return a?[...new Set(a.tasks.flatMap(t=>t.ch))].sort((x,y)=>x-y):chapters.map((_,i)=>i+1);
}
function bookPanel(){
 const k=st.chapter,[pages,title,prompt,tip,eq]=chapterData[k];
 let body='';
 if(matches('noBook'))return '<div class="sheet">'+emptyBox('空间暂未采用教材章节','仍可查看学习目标与空间事件。',button('tab:goal','查看学习目标','aux'))+'</div>';
 if(matches('bookLoading'))body=emptyBox('正在读取章节…','请稍候。');
 else if(matches('bookFail'))body=errorBox('本节内容读取失败','仍在查看当前空间采用的教材，可以重试或切换章节。');
 else if(matches('blank'))body=emptyBox('本节暂无展示内容','请切换其他已采用章节。');
 else {
  const parts=k===1?6:5;
  const bars=`<div class="barModel ex${k}" aria-label="${tip}" role="img">${Array.from({length:parts},(_,j)=>`<span class="${j<2?'dark':j<4||k===1?'pale':''}"></span>`).join('')}</div>`;
  const chart=`<dl class="comparisons"><dt>除数大于 1</dt><dd>6 ÷ 2 = 3，商小于被除数</dd><dt>除数等于 1</dt><dd>6 ÷ 1 = 6，商等于被除数</dd><dt>除数小于 1</dt><dd>6 ÷ 1/2 = 12，商大于被除数</dd></dl>`;
  const comparison=k===1?'<h3>分数除法与乘法</h3>'+table('divisionTable','分数除法与乘法',['除法','乘法','结果'],[
    ['2/5 ÷ 2/3','2/5 × 3/2','3/5'],['5/6 ÷ 3/4','5/6 × 4/3','10/9']
   ],values=>'<tr>'+values.map(v=>'<td>'+math(v)+'</td>').join('')+'</tr>'):'';
  body=`<article class="readingBlock"><div class="spRow"><h2>${chapters[k]}</h2>${action('source',icon('book-open',16)+pages+' · 查看出处')}</div>
   <h3>${title}</h3><p>${prompt}</p>${k===3?notice('原表格排版不可用，以下按行显示。')+chart:
    matches('broken')?notice('插图暂时无法显示。下方文字仍可查看。',action('retry','重试插图'),'warn'):bars}
   <p>${tip}</p>${eq?`<div class="equation">${math(eq)}</div>`:''}${comparison}</article>`;
 }
 return `<div class="sheet spBook"><nav aria-label="已采用章节"><h2>已采用章节</h2>${adoptedChapters().map(n=>n-1).map(i=>button('chapter:'+i,`<span>${chapters[i]}</span><small>${chapterData[i][0]}</small>`,'',`aria-pressed="${i===k}"`)).join('')}</nav>
 <div id="reading" class="spBody">${body}</div></div>`;
}

// 任务整体与各方面的状态按返回值展示。无结果时不生成推算值。
function taskData(){
 const all=[
  {name:tasks[0],value:'85.0%',state:'待加强',rows:[['独立','已达标','92.0%','92.0%',2],['理解','待加强','76.0%','76.0%',1],['迁移','待复测','94.0%','87.0%',1]]},
  {name:tasks[1],state:'未测',rows:[['独立','未测']]},
  {name:tasks[2],state:'作答依据不足',rows:[['独立','作答依据不足',null,null,1],['迁移','未测']]},
  {name:tasks[3],value:'92.0%',state:'已达标',rows:[['独立','已达标','92.0%','92.0%',1]]}
 ];
 if(matches('unmeasured'))return [all[1],all[2]];
 if(matches('due'))all[2]={...all[2],state:'待加强',value:'71.0%',initial:true,rows:[['独立','已达标','92.0%','92.0%',1],['迁移','未测']]};
 if(matches('met'))return [all[3]];
 if(matches('noKc'))return [all[0],all[2]];
 if(matches('methods'))return [{...all[0],value:'92.0%',state:'已达标',name:'用不同方法计算分数除以整数',method:'按分数单位个数平均分',rows:[['独立','已达标','92.0%','92.0%',1]]},{...all[1],name:'用不同方法计算分数除以整数',method:'乘倒数法'}];
 if(matches('notReady'))all[1]={name:tasks[1],state:'暂不能评价',rows:[]};
 return all;
}
const tone=label=>label==='已达标'||label==='通过'?'ok':['待加强','待复测','准备不足','未通过','暂不能评价','评价失败'].includes(label)?'warning':'';
function taskCard(t,i){
 return `<article class="spTask ${st.locate===i?'located':''}" id="task${i}" tabindex="-1">
 <div class="spRow"><h2>${t.name} ${badge(t.state,tone(t.state))}</h2>${t.value?'<span>'+(matches('retained','pending')?'上次':'当前')+'综合掌握度 <b>'+t.value+'</b></span>':''}</div>
 ${t.initial?'<p><small>综合值含未测方面的初始估计。</small></p>':''}
 ${t.method?'<p>方法 · '+t.method+'</p>':''}
 ${t.rows.length?t.rows.map(([a,label,obs,prob,n],j)=>`<div class="aspectLine"><b>${a}</b>${badge(label,tone(label))}
 <span>${obs?'观测概率　'+obs:''}</span><span>${prob?(matches('retained','pending')?'当时':'当前')+'估计　'+prob:''}</span>
 ${n?action('proofs:'+i+':'+j,n+' 条证据'+icon('chevron-right',14)):'<small>暂无有效证据</small>'}</div>`).join(''):notice('本任务的评价资料不完整，请核对该版本领域模型中的任务要求。','','warn')}</article>`;
}
function byKnowledge(data,old){
 const groups=[['分数除法中商的包含意义',tasks[1]],['分数除以整数的等分含义',tasks[3]]];
 const locate=t=>button('locate:'+data.indexOf(t),t.name+icon('chevron-right',15),'link nameLink',disable(!t.rows.length));
 const direct=groups.map(([name,task])=>{
  const t=data.find(r=>r.name===task);
  if(!t)return '';
  return `<div class="spGroup"><div class="spRow"><b>${name}</b><small>${!old&&t.value?'掌握概率 '+t.value+' · 已达标 1/1':t.state}</small></div>${locate(t)}</div>`;
 }).join('');
 const rest=data.filter(t=>!groups.some(g=>t.name===g[1]));
 return `<div class="spKnowledge">${direct||notice('本目标没有直接考查的知识。')}${rest.length?`<div class="spGroup"><b>单独评价的任务</b>${rest.map(locate).join('')}</div>`:''}</div>`;
}
function goalPanel(){
 const adopted=activeSpace().adoption;
 if(adopted){
  const cards=adopted.tasks.map(t=>`<article class="spTask"><h2>${esc(t.name)}</h2>
   <p>${t.ch.map(n=>chapters[n-1]).join('、')}</p>${[...t.aspects,'保持'].map(a=>`<span class="aMinor">${esc(a)} · ${a==='保持'?'待首次达标':'未测'}　</span>`).join('')}</article>`).join('');
  return `<section class="sheet spGoal spBody" id="goalsBody"><h2>领域模型 v${+adopted.model} · ${adopted.tasks.length} 项任务</h2><p>采用版本 v${+adopted.app} · 目标修订 v${+adopted.rev} · 等待首次评价</p>${cards}</section>`;
 }
 if(matches('changed','goalFail'))return '<div class="sheet">'+(matches('changed')?errorBox('目标版本无法核对','当前结果与空间采用的目标不一致。请返回列表重新进入。','list','返回空间列表'):errorBox('学习目标读取失败','已保留当前账号和空间。'))+'</div>';
 const old=matches('retained','pending'),none=matches('waiting','calcFail')||st.space>=19,failed=matches('calcFail','retained');
 const title=none?'待计算':matches('met')?'已达标':matches('notReady')?'准备不足':matches('unmeasured','methods')?'待确认':'待加强';
 const label=failed?'本次评价失败':old||none?'等待评价':'本次评价已完成';
 const time=eventAt(133);
 const data=taskData(),summary=`<div class="spSummary"><div><small>${old?'上一次目标结果':'当前目标结果'}</small><h1>${title}</h1></div>
 <div><b>${badge(label,failed?'warning':none||old?'':'ok')}</b><small>${old?'本次涉及的任务尚未确定。以下保留上次结果。':none?'暂无可用结果。':'按目标修订 v'+activeSpace().version+' 评价'}${none?'':'　·　'+(old?'12-29 16:53':time.date.slice(5)+' '+time.when.slice(0,5))}</small></div>
 ${button('refreshGoal','刷新结果','aux')}</div>`;
 const body=none?emptyBox(failed?'暂无可回看的评价结果':'正在等待首次评价','稍后刷新结果，或查看本空间的事件记录。',action('tab:events','查看空间事件')):
 `<div class="spRow subhead"><h2>任务掌握情况 <small>${matches('methods')?'1 项任务 · 2 种方法':data.length+' 项'}</small></h2>
 ${button('knowledge',st.kc?'收起知识汇总':'按知识查看','link',`aria-expanded="${st.kc}"`)}</div>
 ${st.kc?byKnowledge(data,old):''}${data.map(taskCard).join('')}`;
 return `<div class="sheet spGoal spBody" id="goalsBody">${summary}${body}</div>`;
}

const clean=()=>({day:'',type:'',activity:'',number:''});
const uuid=/^[\da-f]{8}-(?:[\da-f]{4}-){3}[\da-f]{12}$/i;
const activityIndex=value=>activityNames.findIndex((name,i)=>name===value||uid(3,i)===value.toLowerCase());
const dirty=()=>Object.keys(clean()).some(k=>st.draft[k]!==st.applied[k]);
function eventList(){
 const f=st.applied,a=activityIndex(f.activity);
 if(activeSpace().adoption||st.space>=19||matches('noEvents','eventLoading','eventsFail'))return [];
 return Array.from({length:st.upper-99},(_,i)=>eventAt(st.upper-i)).filter(row=>
  (!f.day||row.date===f.day)&&(!f.type||row.type===f.type||kinds[row.type]===f.type)&&
  (!f.activity||row.activity===a)&&(!f.number||row.id===f.number.toLowerCase()||row.n===Number(f.number)));
}
function eventsPanel(){
 const f=st.draft,items=eventList(),fail=matches('eventsFail'),wait=matches('eventLoading');
 const ask=(id,label,hint,attrs='')=>`<label>${label}<input class="field" name="${id}" id="${id}" placeholder="${hint}" value="${esc(f[id])}" ${attrs}></label>`;
 const empty=wait?emptyBox('正在读取空间事件…','请稍候。'):fail?errorBox('未能读取事件','请重试，筛选条件已保留。'):
 activeSpace().adoption||st.space>=19||matches('noEvents')?emptyBox('暂无空间事件','该空间尚无可查看的活动记录。'):errorBox('没有匹配的事件','请修改筛选条件或查看全部。','clearEvents','重置条件');
 const tbl=table('eventList','空间事件',['序号','事件','发生时间','证据引用','操作'],items,r=>`<tr class="${st.event===r.n?'marked':''}">
 <td>${r.n}</td><td>${kinds[r.type]}<small>${activityNames[r.activity]}</small></td><td>${r.date} <span>${r.when}</span></td>
 <td>${r.count?action('refs:'+r.n,r.count+' 条证据'):'—'}</td><td>${button('detail:'+r.n,'查看详情','link',`aria-label="查看详情 · 序号 ${r.n}"`)}</td></tr>`,empty);
 return `<div class="sheet spList">
 <form id="eventForm" class="evTools">${ask('day','发生日期','','type="date"')}${ask('type','事件类型','全部类型','list="types"')}<datalist id="types">${Object.values(kinds).map(name=>opt(name,name,'')).join('')}</datalist>
 ${ask('activity','活动','选择或输入活动编号',matches('directory')?'':'list="acts"')}<datalist id="acts">${activityNames.map(name=>opt(name,name,'')).join('')}</datalist>
 ${ask('number','事件编号','输入序号或完整编号')}<div>${button('filter','筛选','primary',disable(wait))}${action('clearEvents','重置')}</div></form>
 <div id="evError" role="alert" ${st.invalid?'':'hidden'}>${st.invalid}</div>
 <div class="spNote" id="eventNote" role="status" ${dirty()?'':'hidden'}>条件已更改，列表仍按上次筛选显示。</div>
 ${matches('directory')?notice('活动目录暂不可用，仍可输入完整活动编号。',action('retry','重试'),'warn'):''}
 <div class="spRow eventMeta"><small>${matches('newEvents')?'有新事件，当前列表位置已保留。':'按空间序号从新到旧排列 · 北京时间'}</small>${button('refreshEvents',matches('newEvents')?'查看新事件':'刷新列表','link',disable(wait||fail))}</div>
 ${tbl}</div>`;
}
const sum=(label,value)=>`<dt>${label}</dt><dd>${value}</dd>`;
const fold=(id,title,html)=>`<details id="${id}" ${st.folds.includes(id)?'open':''}><summary>${title}</summary>${html}</details>`;
const subTitle=()=>`<div class="spContext"><strong>${activeSpace().name}</strong>　${activeSpace().account}　·　目标修订 v${activeSpace().version}</div>`;
function detailBody(){
 if(matches('detailFail'))return errorBox('未能读取第 '+st.event+' 号事件','请重试，或返回原列表。');
 const r=eventAt(st.event),kind=r.type,delayed=matches('delayed');
 let text='';
 if(kind==='AnswerSubmitted')text=`<h3>原始作答</h3><div class="answer">${r.n===123?math('5/6 × 4/3 = 10/9')+'<p>除数取倒数，被除数不变。</p>':r.n===131?'4 个五分之一平均分成两份，每份 2 个，每人分得 2/5 张。':r.n===124?'30 本':r.n===121?math('4/5 × 3/2 = 6/5'):'每份有 3 个。'}</div>`;
 if(kind==='ChatMessageRecorded')text='<h3>消息内容</h3><p class="answer">我想再看一遍，为什么可以把除法改成乘法？</p>';
 if(kind==='GoalEvaluationCompleted')text='<h3>目标状态变化</h3><p>待确认　→　待加强</p>';
 if(kind==='BeliefEvaluationCompleted')text=`<h3>独立 · 更新掌握状态</h3><dl class="facts">${sum('观测概率','86.0% → 92.0%')+sum('掌握估计','83.0% → 92.0%')+sum('评价判据','C-17 · v2')+sum('算法与参数','BKT · M1')}</dl>`;
 if(r.n===129)text=notice('本次评价待确认，尚无可核实的概率变化。');
 return subTitle()+`<div class="spRow"><h2>${kinds[kind]}</h2>${badge('序号 '+r.n)}</div>
 <dl class="facts">${sum('所属活动',activityNames[r.activity])+sum('发生时间',r.date+' '+r.when)+sum('记录时间',r.date+' '+(delayed?'17:03:21':r.when))}</dl>
 ${delayed?notice('这条记录较晚写入，按发生日期查询。'):''}${text}
 <h3>评价证据</h3>${r.count?button('refs:'+r.n,'查看引用本事件的 '+r.count+' 条证据'+icon('chevron-right',15),'link'):'<small>暂无证据引用此事件。</small>'}
 ${fold('factIds','关联编号',`<dl class="facts">${sum('事件编号',r.id)+sum('活动编号',uid(3,r.activity))+sum('空间编号',activeSpace().id)}</dl>`)}`;
}
function proofSet(){
 if(matches('ineligible','help'))return ['ineligible'];
 if(matches('picture','pictureFail'))return ['picture'];
 if(st.eventTrace){
  const n=st.event;
  if(n===123)return ['main','why'];
  if(n===128)return ['estimate'];
  if(n===131)return ['unit'];
  if(n===124)return ['insufficient'];
  if(n===121)return ['transfer'];
  return ['main'];
 }
 if(matches('more','moreFail'))return Array.from({length:st.more?7:4},(_,i)=>i===0?'main':'prior'+i);
 const t=taskData()[st.task];
 if(t.method)return ['method'];
 if(t.name===tasks[3])return ['unit'];
 if(t.name===tasks[2])return [t.initial?'correct':'insufficient'];
 return [['main','prior1'],['why'],['transfer']][st.aspect];
}
function proofItem(id){
 const prior=id.startsWith('prior'),k=prior?Number(id.slice(5)):0;
 const [i,a,n,label,reason]=({
  main:[0,'独立',123,'通过','独立写出正确的乘法算式，计算并化成最简分数。'],
  why:[0,'理解',123,'未通过','说出了怎样改写，但没有解释为什么商不变。'],
  unit:[3,'独立',131,'通过','能说明把 4 个五分之一平均分成两份，每份有 2 个。'],
  method:[3,'独立',131,'通过','用分数单位个数平均分，结果正确。'],
  transfer:[0,'迁移',121,'通过','能在不同的数量表示下正确完成转换。'],
  estimate:[0,'独立',128,'教学后估计','本次教学提供了解释机会，没有新增独立作答观测。'],
  correct:[2,'独立',124,'通过','列式与结果均正确。'],
  insufficient:[2,'独立',124,'作答依据不足','只记录到结果，无法核实列式过程。'],
  ineligible:[0,'独立',123,'不具备资格','本次作答时系统已提示关键转换步骤。'],
  picture:[0,'独立',123,'作答依据不足','第 2 问为图片作答，现有文字不足以完成判读。']
 })[id]||[0,'独立',123,'未通过','改写时把被除数也取了倒数。'];
 return {title:id==='method'?'用不同方法计算分数除以整数':tasks[i],a,n,label,reason,when:prior?'12-'+pad(28-k-Math.floor(st.space/3))+' 15:20':eventAt(n).date.slice(5)+' '+eventAt(n).when.slice(0,5),key:prior?'E-'+(84-k):'E-'+({main:87,why:88,unit:89,correct:95,insufficient:90,transfer:85,estimate:91,method:92,picture:93,ineligible:94}[id]||87)};
}
function proofsBody(){
 if(matches('gone'))return errorBox('引用已不可访问','当前记录无法核实，请返回原事件重新查看。','back','返回原事件');
 if(matches('proofFail'))return errorBox('评价证据读取失败','重试会保留本次查询范围。');
 if(matches('noProof'))return emptyBox('暂无评价证据','当前范围未返回可核对的证据，不能据此认定未通过。');
 const list=proofSet(),q=proofItem(list[0]);
 return subTitle()+`<h2>${st.eventTrace?'引用第 '+st.event+' 号事件的证据':q.title+' · '+q.a}</h2>
 ${list.map(id=>{
  const item=proofItem(id);
  return `<article class="proofRow"><small>${item.when}　·　${id==='estimate'?'教学':'正式检测'}　·　${item.key}</small>
  <div class="spRow">${button('evidence:'+id,item.a+' · '+item.label+icon('chevron-right',15),'link nameLink')}</div>
  ${st.eventTrace?'<b>'+item.title+'</b>':''}<p>${item.reason}</p></article>`;
 }).join('')}
 ${matches('moreFail')?notice('加载失败，已保留前 4 条。',action('more','重试加载'),'warn'):matches('more')&&!st.more?action('more','查看更多证据'):''}`;
}
