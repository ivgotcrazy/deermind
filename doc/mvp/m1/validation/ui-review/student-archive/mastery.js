// S07–S09 本地评审。能力定义沿用学习室 examples.js，首页与档案读取同一个空间。
const masteryScenes={
 maLong:['48 项已评价 · 连续加载','全单元 66 项。下滑加载，首次失败再试，试着点开后续能力，切到别的菜单再返回。'],
 goalsLong:['学习目标 · 长章节','第一节有 43 项，点加载更多，首次失败可重试。折叠再打开，检查已显示的数量。'],
 mastery:['掌握情况 · 整体','核对 12 项已评价，8 项达标、3 项待加强、1 项暂无法判断。上方统计不随筛选变化。'],
 goals:['按章节查看目标','四节分别有 7、14、6、5 项。打开两节中相同的能力，核对要求与状态。'],
 unassessed:['18 项未评价','打开任一未评价能力。已启用的方面可以检测，无依据时不显示概率。'],
 sections:['按章节 · 第一节待加强','选中第一节待加强。切换到按评价方面，核对筛选已解除。'],
 aspects:['按评价方面 · 迁移待加强','注意已知部分量和分率求整体。整体已达标，迁移仍需加强。'],
 dueMany:['多个方面同时待复测','同一能力的独立、理解都已到期。打开详情查看具体方面，建议复测数量只计一次。'],
 noPast:['暂无可比历史','没有 7 天前的记录，不显示净增减。'],
 notYet:['学过但尚未评价','学习记录与评价分开。去学习目标查看全部能力。'],
 bookError:['教材读取失败 · 目标列表暂不可用','识别教材与目标列表的依赖。教材读取失败时重读，不把能力总数显示成 0。'],
 maStale:['本次评价未完成 · 仍显示上次结果','原评价仍在，重新检查后可继续查看，无需再次作答。'],
 goalError:['学习目标读取失败','重试后按原章节展开，不能把读取失败显示成没有能力。'],
 maError:['掌握情况读取失败','恢复后核对已评价数量。读取失败时不显示错误的零值。'],
 maPending:['本次评价计算中','查看上次结果，更新后新增一项已评能力，再回首页对照。'],
 maEmpty:['筛选后暂无符合项','理解待加强当前为 0 项。清除筛选回到全部 12 项，不影响上方统计。'],
 ability:['能力详情与评价依据','点选具体方面、查看作答依据或发起检测。关闭后检查定位与焦点。'],
 maBusy:['检测准备中','仍可看能力要求，不能重复请求讲解或检测。取消准备后可以重选。'],
 maMiss:['一条评价依据暂不可用','仅独立方面的原记录暂不可查看。重新读取，不改写能力结论。']
};
const maAxes=['独立','理解','迁移','保持'];
// 与学习室 materials.js、cards.js 的同一组关联及分项记录对应。缺少评价记录不能推断为未达标。
const maUnits=[[0,1,2,3,4,12,15],[4,5,6,7,11,13,14,16,17,18,19,20,21,29],[8,9,10,22,23,24],[11,25,26,27,28]];
const maScores=[[96,94,92],[74],[76,94,68],[97,null,91],[89,96,97],[95,null,92],[96],['暂无法判断'],[98,97,75],[94,null,93],[77],[96,92]];
const maOverall=[94,75,80,94,94,94,96,null,91,94,78,94];
const maTopic=['分数除以整数的等分含义','分数单位与平均分','乘倒数法','包含除的意义','分数除法的数量关系','商与被除数的大小关系'];
const maRelated=[0,0,1,0,2,3,2,2,4,4,4,5,1,3,3,1,5,2,3,2,2,2,4,4,4,4,4,5,4,3];
const maTrigger=(code,text,cn='',pressed)=>action('ma:'+code,text,cn,pressed);
const maAbility=id=>s.abilities.find(a=>a.i===id);
// 仅为长列表样板补足不同量与任务的可点击数据，不向常规 30 项样本增加目标。
function maLongSample(){
 const quantity=[['彩带','米'],['果汁','升'],['面粉','千克'],['花圃','平方米'],['路程','千米'],['用时','小时']];
 const titles=['用加法验算平均分','写出平均分算式','用乘法表示每一份','分数单位法计算','比较每份和总量','从每份反推总量'];
 quantity.forEach(([name,unit],j)=>titles.forEach((label,k)=>{
  const i=30+j*6+k,title=name+' · '+label,n=2+j,d=2*n+1;
  const total=2*n+'/'+d,part='2/'+d,word=total+' '+unit+'平均分成 '+n+' 份';
  const sum=Array(n).fill(part).join(' + ')+' = '+total;
  const tasks=[
   ['把每份相加，检查能不能得到总量。',word+'，每份是 '+part+' '+unit+' 吗？用加法验算。',sum+'，所以正确。'],
   ['根据总量与份数列出求每份量的算式。',word+'，怎样列式求每份量？',total+' ÷ '+n],
   ['用总量乘每份所占的分率。',word+'，用乘法表示每份的大小。',total+' × 1/'+n+' = '+part+'（'+unit+'）'],
   ['先数分数单位，再平均分配。',word+'，每份含几个 1/'+d+' '+unit+'？',2*n+' ÷ '+n+' = 2（个）'],
   ['用份数说明每份和总量的大小关系。',word+'，每份和总量哪个更大？为什么？','总量更大，每份只有总量的 1/'+n+'。'],
   ['已知每份量和份数，求原来的总量。','平均分成 '+n+' 份，每份 '+part+' '+unit+'。求总量。',part+' × '+n+' = '+total+'（'+unit+'）']
  ];
  const [goal,question,answer]=tasks[k];
  examples[i]={title,goal,question,answer,teach:goal+question+answer};
  enabledAspects[i]=[0];
  s.abilities.push({i,name:title,status:0});
 }));
 s.previous=null;
 ui.goals[0].n=s.abilities.length;
}
const maInUnit=(j,id)=>id>=30?j===0:maUnits[j].includes(id);
function maInit(){
 return {view:0,row:-1,col:0,onlyNew:false,opened:[0],current:-1,aspect:-1,failed:false,goalsFailed:false};
}
function masteryReset(key){
 const m=s.ma=maInit();
 if(!Object.hasOwn(masteryScenes,key))return;
 if(key==='maLong'||key==='goalsLong'){maLongSample();m.failOnce=true}
 s.archive=['goalsLong','goals','goalError','unassessed','bookError'].includes(key)?1:0;
 m.onlyNew=key==='unassessed';
 m.failed=key==='maError';
 m.goalsFailed=key==='goalError';m.bookFailed=key==='bookError';m.incomplete=key==='maStale';
 m.busy=key==='maBusy';m.lost=key==='maMiss';
 if(key==='sections')Object.assign(m,{view:1,row:0,col:2});
 if(key==='aspects')Object.assign(m,{view:2,row:2,col:2});
 if(key==='dueMany')Object.assign(m,{view:2,row:3});
 if(key==='maEmpty')Object.assign(m,{view:2,row:1,col:2});
 if(key==='noPast')s.previous=null;
 if(key==='maPending'||m.incomplete)s.stale=true;
 if(key==='dueMany')s.due.push({id:4,k:1,last:s.date-8});
}
function masteryLanding(tab,filter=0){
 const m=s.ma??=maInit();
 s.archive=tab;
 if(tab===1){m.pages={};m.onlyNew=filter===4;m.opened=[0]}
 if(tab===0)Object.assign(m,{view:0,row:-1,col:filter,results:null});
}
function maParts(a){
 const due=s.due.filter(d=>d.id===a.i);
 return maAxes.slice(0,3).map((_,k)=>{
   const enabled=enabledAspects[a.i].includes(k);
   const score=!enabled||a.status===3?null:a.retests?.[k]?.score??maScores[a.i]?.[k]??(k===0?[94,72,'暂无法判断'][a.status]:null);
   const status=!enabled?4:score===null?3:typeof score==='number'?Number(score<90):2;
   return {status,score,due:status<2&&due.some(d=>d.k===k)};
 });
}
function updateRetest(){
 if(offlineGuard())return;
 const test=s.latest,{id,k}=test,a=maAbility(id);
 if(!dueAspect(id,k))return notice('复测范围已变化，请重新核对。');
 const score=demoReviewScore(test);
 s.stale=false;s.latest=null;
 if(score==null){paint();return notice('暂时无法判断，保留上次评价。')}
 (a.retests??={})[k]={...test,score};
 const scores=maParts(a).map(p=>p.score).filter(Number.isFinite);
 a.overall=Math.round(scores.reduce((n,v)=>n+v,0)/scores.length);
 a.status=Number(a.overall<90);
 s.due=s.due.filter(d=>d.id!==id||d.k!==k);
 paint();notice('已更新「'+maAxes[k]+'」的评价。');
}
function maFooter(page,n,j){
 const suffix=j==null?'':':'+j;
 return listFooter({shown:Math.min(page.count,n),total:n,step:20,more:'ma:more'+suffix,top:'ma:top'+suffix,unit:'项',state:page.state||'idle'});
}
function maAppend(j){
 const m=s.ma,goal=j!=null,page=goal?m.pages[j]:m.results;
 if(page.state==='busy')return;
 page.state='busy';paint();
 setTimeout(()=>{
  if((goal?m.pages[j]:m.results)!==page)return;
  const before=page.count;
  page.state=m.failOnce||offlineNow?'error':'idle';
  m.failOnce=false;
  if(page.state==='idle')page.count+=20;
  if(s?.ma!==m||s.view!==3||s.archive!==Number(goal)||s.reading||dialog)return;
  const scope=()=>document.querySelector(goal?'[data-section="'+j+'"]':'.ma-results');
  const old=scope()?.querySelector('.dm-pager');
  const visible=old&&old.getBoundingClientRect().top<$('app').getBoundingClientRect().bottom&&old.getBoundingClientRect().bottom>0;
  paint();
  if(!visible)return;
  const next=page.state==='error'?scope()?.querySelector('.dm-pager button'):scope()?.querySelectorAll(goal?'.ma-goal':'.item-link')[before];
  next?.focus({preventScroll:true});next?.scrollIntoView({block:'nearest'});
 },400);
}
function maGoals(){
 const m=s.ma,all=s.abilities.filter(a=>!m.onlyNew||a.status===3);
 m.pages??={};
 const groups=maUnits.map((_,j)=>all.filter(a=>maInUnit(j,a.i)));
 return `<section class="panel ma-goals">
 <div class="line"><h3>分数除法 · ${all.length} 项${m.onlyNew?'未评价':''}能力</h3>
 ${maTrigger('new',m.onlyNew?'查看全部能力':'只看未评价','link far',m.onlyNew)}</div>
 <div class="ma-note">同一项能力可能出现在几个章节里，算总数时只计一次。</div>
 ${groups.map((items,j)=>{
  if(!items.length)return '';
  const open=m.opened.includes(j),page=m.pages[j]??={count:20};
  return `<div class="ma-section" data-section="${j}"><button type="button" data-do="ma:chapter:${j}" aria-expanded="${open}">
   ${icon(open?'chevron-down':'chevron-right',18)}${sections[j]}<span class="far">${items.length} 项</span></button>
   ${open?items.slice(0,page.count).map(a=>maTrigger('item:'+a.i+':'+j,`<span>${examples[a.i].title}</span>${flag(a.status)}${right}`,'ma-goal')).join('')+maFooter(page,items.length,j):''}
   </div>`;
 }).join('')}
 ${all.length?'':'<div class="empty">这里暂时没有符合条件的能力。</div>'}</section>`;
}
const maN=(list,read)=>[0,1,2].map(n=>list.filter(a=>read(a)===n).length);
function maSummary(known){
 const m=s.ma,grouped=m.view!==0;
 const titles=['整体','按章节','按评价方面'];
 const tabs=titles.map((t,i)=>maTrigger('by:'+i,t,'',m.view===i)).join('');
 const stat=(row,col,text,cn='')=>maTrigger('pick:'+row+':'+col,text,cn,m.row===row&&m.col===col);
 let body='',title='全部已评价',items=known,hi=-1;
 if(!grouped){
  const ns=maN(known,a=>a.status);
  const cards=[known.length,...ns].map((n,i)=>{
   const delta=n-s.previous?.[i];
   const change=s.previous?`<small>${delta>0?'+'+delta:delta<0?'−'+Math.abs(delta):'持平'}</small>`:'';
   return stat(-1,i,`<span class="name">${labels[i]}</span><span><b>${n}</b> 项 ${change}</span>`,'a'+i);
  }).join('');
  const extra=s.abilities.length-known.length;
  body=`<div class="bigstats">${cards}</div>${distribution(ns)}${extra?`<div class="line unrated">另有 ${extra} 项还没在这里评过 ${maTrigger('goals','看看有哪些 '+right,'link')}</div>`:''}`;
  if(m.col){title='整体 · '+labels[m.col];items=known.filter(a=>a.status===m.col-1);hi=1}
 }else{
  const bySection=m.view===1;
  body=(bySection?sections:maAxes.slice(0,3)).map((name,j)=>{
   const read=a=>bySection?a.status:maParts(a)[j].status;
   const group=known.filter(a=>bySection?maInUnit(j,a.i):read(a)<3);
   const ns=maN(group,read);
   if(m.row===j){
    title=name+' · '+labels[m.col];
    items=m.col?group.filter(a=>read(a)===m.col-1):group;
    hi=bySection?1:j+2;
   }
   return `<div class="distrow">${stat(j,0,name+' · '+group.length)}
    ${group.length?distribution(ns):'<small>暂无评价</small>'}
    ${ns.map((n,k)=>stat(j,k+1,statusText[k]+' '+n,'t'+k)).join('')}</div>`;
  }).join('');
  if(!bySection){
   const due=known.filter(a=>maParts(a).some(p=>p.due));
   body+=stat(3,0,'保持 · 建议复测 '+due.length+' 项 '+right,'due');
   if(m.row===3){title='建议复测';items=due;hi=5}
  }
 }
 return `<section class="panel overview-box ma-summary">
 <div class="line subtabs">${tabs}${!grouped&&s.previous?'<small class="far">与 7 天前相比</small>':''}</div>
 ${body}</section>
 ${maMatrix(items,title,hi)}`;
}
function maMatrix(items,title,hi){
 const selected=j=>j===hi?'high':'';
 const page=s.ma.results??={count:20};
 const rows=items.slice(0,page.count).map(a=>{
  const parts=maParts(a);
  return `<div role="row" class="matrix-row" data-id="${a.i}">
   <div role="rowheader">${maTrigger('item:'+a.i,examples[a.i].title+right,'item-link')}</div>
   ${[a.status,...parts.map(p=>p.status)].map((n,j)=>`<span role="cell" class="${selected(j+1)}">${flag(n)}</span>`).join('')}
   <span role="cell" class="${selected(5)}">${parts.some(p=>p.due)?'建议复测':'—'}</span></div>`;
 }).join('');
 return `<section class="ma-results panel"><div class="line">
 <h4 role="status">${title} · ${items.length} 项</h4>${hi<0?'':maTrigger('clear','清除筛选','link far')}</div>
 ${items.length?`<div class="matrix" role="table" aria-label="${title}"><div class="matrix-row title" role="row">
 ${['能力名称','整体',...maAxes].map((t,j)=>`<span role="columnheader" class="${selected(j)}">${t}</span>`).join('')}</div>
 ${rows}</div>${maFooter(page,items.length)}`:'<div class="empty">当前条件下没有符合的能力。可以换个条件看看。</div>'}</section>`;
}
function masteryView(){
 const m=s.ma??=maInit(),goal=s.archive===1;
 const known=s.abilities.filter(a=>a.status!==3);
 const failed=m.bookFailed||(goal?m.goalsFailed:m.failed||s.failed);
 if(failed||!known.length&&!goal){
  const title=m.bookFailed?'暂时读不到教材，还不能列出目标能力':failed?`暂时没能读取${goal?'学习目标':'掌握情况'}`:'这里还没有评价记录';
  return `<div class="panel empty ma-none">${stamp('story',86,78)}<div><h3 role="status">${title}</h3>
   ${failed?maTrigger('retry',icon('rotate-ccw')+'重新读取','link'):maTrigger('goals','看看能学什么 '+right,'link')}</div></div>`;
 }
 const wait=m.incomplete&&s.stale?`<div class="line waiting">本次评价未完成，当前显示上次结果。${maTrigger('check','重新检查','link')}</div>`:s.stale?`<div class="line waiting">本次评价还没完成，先看上次的结果。${maTrigger('update','查看更新','link')}</div>`:'';
 return wait+(goal?maGoals():maSummary(known));
}

function evidenceFor(id,k=0){
 if(k<0)k=0;
 const source=k===0?examples[id]:aspectExamples[id+':'+k];
 const part=maParts(maAbility(id))[k];
 if(part.status>2)return null;
 const test=maAbility(id).retests?.[k];
 if(test)return {title:examples[id].title,aspect:maAxes[k],date:'12 月 '+test.date+' 日',question:test.question,answer:test.answer,feedback:'参考答案　'+test.expected,state:statusText[part.status]};
 const due=dueAspect(id,k);
 if(due)return {title:examples[id].title,aspect:maAxes[k],date:'12 月 '+due.last+' 日',question:source.question,answer:source.answer,feedback:'当时这道题答对了。隔了一段时间，可以再试一道。',state:'当时已达标'};
 const review={
   '1:0':['5/6 是总升数，2 是每杯的升数。','2 表示平均分成的份数。商才是每杯的升数。'],
   '2:0':['8 ÷ 4 ＝ 2，所以是 2。','你分对了个数，还要带上分数单位。每份有 2 个 1/9。'],
   '2:2':['5 ÷ 3 除不尽，所以没法分。','可以换成更小的分数单位。把 5/8 写成 15/24 再平均分。'],
   '4:0':['5/6 × 3/4 ＝ 5/8。','改成乘法后，要把除数换成倒数。这里应该乘 4/3。'],
   '7:0':['小云弄错了倒数。','这句话还看不出你想改哪一步。要指出取了谁的倒数，再写出改正后的算式。'],
   '8:2':['15 ÷ 3 ＝ 5（兆）。','5 兆只是一格的大小，整个文件有 8 格，还需要算出 8 格的大小。'],
   '10:0':['黄花有 18 朵，白花有 18 × 3/4 朵。','第一步正确。黄花是白花的 3/4，要求白花的朵数，需要用 18 ÷ 3/4。']
 }[id+':'+k];
 const [answer,feedback]=review||[source.answer,'你完成了这一步。'+source.goal];
 return {title:examples[id].title,aspect:maAxes[k],date:'12 月 '+s.firstDate+' 日',question:source.question,answer,feedback,state:statusText[part.status]};
}
function masteryDetail(id){
 const m=s.ma,a=maAbility(id),parts=maParts(a);
 if(m.current!==id)m.aspect=-1;
 m.current=id;
 const selected=m.aspect;
 const probability=a.status<2?a.overall??maOverall[id]??parts[0].score:null;
 const pages=maUnits.map((_,j)=>maInUnit(j,id)?maTrigger('book:'+j,icon('book-open',17)+sections[j]+' · 第 '+[2,4,7,9][j]+' 页 '+right,'link'):'').join('');
 const levels=parts.map(({status,score,due},k)=>{
  if(status===4)return '';
  const value=typeof score==='number'?`<strong>${score}%</strong>`:'';
  const tag=due?'<span class="ma-retest">待复测</span>':'';
  const evidence=evidenceFor(id,k);
  const proof=!evidence?'<small>暂无作答依据</small>':m.lost&&k===0?
   maTrigger('restore','暂时读不到，重新加载','link'):maTrigger('proof:'+k,evidence.date+' · 看作答 '+right,'link');
  return `<div class="ma-score">${maTrigger('axis:'+k,`<b>${maAxes[k]}</b>${flag(status)}${value}${tag}`,'ma-axis',selected===k)}${proof}</div>`;
 }).join('');
 const remaining=parts.some(p=>p.due);
 const note=parts.every(p=>p.status>=3)?'还没有评价记录，可以先讲一讲或测一测。':
   '掌握概率是根据作答和间隔时间估算的。'+(probability!=null&&parts.some(p=>p.status===3)?'部分方面还没有评价，综合掌握度包含估计值。':'');
 const scope=selected===-1?'整项能力':maAxes[selected];
 const act=selected>=0&&parts[selected].due?'复测':'测一测';
 const controls=m.busy?`<div class="waiting" role="status">正在准备题单…${maTrigger('cancel','取消准备','link far')}</div>`:
  `<div class="line ma-actions"><span>${scope}</span>${maTrigger('teach','请老师讲解','action far')}${maTrigger('test',act,'action primary')}</div>`;
 const topic=maTopic[maRelated[id]??0];
 const summary=`<div class="line ma-meta">${flag(a.status)}${pages}</div>
  <div class="ma-what"><h4>能力要求</h4><p>${examples[id].goal}</p><div class="ma-note">相关知识 · ${topic}</div></div>
  <div class="line"><h4>掌握情况</h4>${probability!=null?`<span class="far">综合掌握度 <b>${probability}%</b></span>`:''}</div>
  <div class="ma-choices">${levels}</div>
  <div class="ma-keep">${icon('clock-3',18)}保持 · ${remaining?'建议复测'+parts.map((p,k)=>p.due?'「'+maAxes[k]+'」':'').join(''):'暂时不用复测'}</div>
  <div class="ma-note">${note}</div>
  <div class="ma-foot">${m.busy?'':'<div class="ma-note">点一个评价方面可以单独检测，再点一次回到整项。</div>'}${controls}</div>`;
 if(!dialog&&m.opener)$('app').querySelector(`[data-do="${m.opener}"]`)?.focus({preventScroll:true});
 openDialog('ma',examples[id].title,summary,'ma-detail');
}
function handleMastery(code){
 const [,cmd,first,second]=code.split(':'),i=+first,m=s.ma;
 let focus=code;
 switch(cmd){
 case 'more':maAppend(first);return;
 case 'top':{
  const main=$('app').querySelector('main');
  if(first!=null&&i>0){
   const section=main.querySelector('[data-do="ma:chapter:'+i+'"]');
   section.focus({preventScroll:true});section.scrollIntoView({block:'start'});
  }else{main.scrollTop=0;main.focus({preventScroll:true})}
  return;
 }
 case 'new': m.pages={};m.onlyNew=!m.onlyNew;m.opened=[maUnits.findIndex((_,j)=>s.abilities.some(a=>maInUnit(j,a.i)&&(!m.onlyNew||a.status===3)))];break;
 case 'chapter':m.opened=m.opened.includes(i)?m.opened.filter(k=>k!==i):[...m.opened,i];break;
 case 'by':Object.assign(m,{results:null,view:i,row:-1,col:0});break;
 case 'pick':m.results=null;m.row=i;m.col=+second;break;
 case 'clear':m.results=null;m.row=-1;m.col=0;focus='ma:by:'+m.view;break;
 case 'goals':archiveAt(1,s.abilities.some(a=>a.status!==3)?4:0);return;
 case 'check':if(!offlineGuard()){m.incomplete=s.stale=false;paint();notice('已核对，已评价能力没有变化。')}return;
 case 'retry':if(!offlineGuard()){m.bookFailed=m.goalsFailed=m.failed=s.failed=false;paint();notice('已重新读取')}return;
 case 'update':respond('update');return;
 case 'item':{
  m.opener=code;m.aspect=-1;
  const row=$('app').querySelector(`[data-do="${code}"]`);
  m.offset=maRowOffset(row);
  masteryDetail(i);return;
 }
 case 'restore':case 'axis':case 'cancel':{
  if(cmd==='axis')m.aspect=m.aspect===i?-1:i;
  if(cmd==='cancel')m.busy=false;
  if(cmd==='restore'){if(offlineGuard())return;m.lost=false}
  const y=$('layer').firstChild.scrollTop;
  masteryDetail(m.current);
  $('layer').firstChild.scrollTop=y;
  const key=cmd==='axis'?code:cmd==='restore'?'ma:proof:0':'ma:test';
  $('layer').querySelector(`[data-do="${key}"]`)?.focus({preventScroll:true});
  return;
 }
 case 'book':case 'teach':case 'test':case 'proof':
  if(offlineNow&&['teach','test'].includes(cmd))return notice('请先重新连接。');
  if(cmd==='proof')history.replaceState({reading:true},'');
  dismiss();maDepart(cmd,m.current,first===undefined?m.aspect:i);return;
 }
 paint(false,focus);
}

// 看详情时，旋转可能使列表整体变短。保留来源能力的位置，空间恢复后再对齐。
function maRowOffset(row){
 const main=$('app').querySelector('main');
 return (row.getBoundingClientRect().top-main.getBoundingClientRect().top)*main.offsetHeight/main.getBoundingClientRect().height;
}
new ResizeObserver(()=>{
 if(ui?.modal!=='ma'||s.ma?.offset==null)return;
 const row=$('app').querySelector(`[data-do="${s.ma.opener}"]`);
 if(row)$('app').querySelector('main').scrollTop+=maRowOffset(row)-s.ma.offset;
}).observe(board);
