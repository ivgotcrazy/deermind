const hasReview=id=>pending().some(r=>r.ids.includes(id));
const formType=x=>x.type==='apply'?'运用任务':x.type==='understand'?'理解任务':'知识';
const originalOf=x=>[...(ctx.original?.tasks||[]),...(ctx.original?.kcs||[])].find(t=>t.id===x.id);
const shortType=()=>filters.type==='k'?'知识':'任务';
function resultList(){
 const list=filters.type==='k'?dataset().kcs:dataset().tasks;
 return list.filter(x=>(!filters.kind||x.type===filters.kind)&&(!filters.chapter||x.chapter===+filters.chapter)&&(!filters.pending||hasReview(x.id))&&x.name.includes(filters.q.trim()));
}
function workHtml(){
 const {kcs,tasks}=dataset(), n=pending().length, q=filters, list=resultList(), x=getItem(selected);
 const version=select('modelVersion','领域模型版本',versions.map(v=>opt(v.num,'模型 v'+v.num+' · '+(v.legacy?'历史只读':v.published?'已发布':'草稿'),current)).join(''));
 const mode=ctx.legacy?'仅供查阅':origMode?'自动原稿 · 只读':ctx.published?'已发布 · 只读':'当前草稿';
 const head=`<div class="mwHead">${version}<span class="mMeta">教材内容 v${ctx.source}</span><div class="mTools">
 ${!ctx.legacy&&ctx.original?button('original',origMode?'返回当前稿':'查看自动原稿','link'):''}
 ${!ctx.legacy&&!origMode?button('reviews',n?'待核对 · '+n:'核对记录','aux'):''}${button('back','返回版本列表','aux')}</div></div>`;
 const switcher=`<div class="mwSwitch">${['k','t'].map((type,i)=>button('type:'+type,(i?'任务':'知识')+' <span>'+[kcs,tasks][i].length+'</span>','mwTab','aria-pressed="'+(q.type===type)+'"')).join('')}</div>`;
 const find=`<div class="mFilter"><label>${icon('search',16)}<input id="mQuery" aria-label="搜索${shortType()}" value="${esc(q.q)}" placeholder="搜索${shortType()}名称"></label>
 ${select('mChapter','章节',opt('','全部章节',q.chapter)+chapters.map((c,i)=>opt(i+1,c,q.chapter)).join(''))}
 ${q.type==='t'&&!ctx.legacy?select('mKind','任务类型',opt('','全部任务',q.kind)+opt('understand','理解任务',q.kind)+opt('apply','运用任务',q.kind)):''}
 </div>`;
 const listPanel=`<div class="sheet mNav">${switcher}${find}<div class="mSummary">${origMode||ctx.legacy?mode:`<label><input type="checkbox" id="mPending" ${q.pending?'checked':''}>只看待核对</label>`}${button('clear','重置')}</div>
 <div class="modelList">${list.map(y=>button('pick:'+y.id,`<strong>${esc(y.name)}</strong><span class="mMeta">${ctx.legacy?'历史记录':(y.type?formType(y)+' · ':'')+chapters[y.chapter-1]}${!origMode&&hasReview(y.id)?'<em>待核对</em>':''}</span>`,'mEntry','aria-pressed="'+(y.id===selected)+'"')).join('')||`<div class="mEmpty">${(q.type==='k'?kcs:tasks).length?'没有匹配的'+shortType()+button('clear','清除筛选'):'本版没有'+shortType()+'记录'}</div>`}</div>
 ${ctx.legacy?'':`<div class="mFoot">${origMode?'自动原稿只读':button('candidates','未入选候选'+(ctx.noCandidates?' · 0':' · 2'))}${canWrite()?button('new',icon('plus',15)+(q.type==='k'?'新增知识':'新增运用任务'),'aux'):''}</div>`}</div>`;
 const detail=`<div class="sheet mRight">${x?modelDetail(x,list,mode):'<div class="mEmpty">请从左侧选择'+shortType()+'</div>'}</div>`;
 return head+`<div class="mwGrid">${tall()&&showDetail&&x?'':listPanel}${!tall()||showDetail&&x?detail:''}</div>`;
}
function modelDetail(x,list,mode){
 const index=list.findIndex(y=>y.id===x.id), records=ctx.reviews.filter(r=>r.ids.includes(x.id)||r.id===tab);
 const prev=button('step:-1',icon('chevron-left',17),'mArrow','aria-label="上一项" '+(index<=0?'disabled':''));
 const next=button('step:1',icon('chevron-right',17),'mArrow','aria-label="下一项" '+(index<0||index===list.length-1?'disabled':''));
 const goBack=trail.length?button('ret',icon('chevron-left',14)+'返回上一项'):tall()?button('list',icon('chevron-left',14)+'返回列表'):'';
 const nav=`<div class="mBreadcrumb">${goBack}${tag(ctx.legacy?shortType():formType(x),'blue')}<span class="mMeta">${mode}${!origMode&&x.modified?' · 已修订':''}</span><div class="mTools">${prev}${index+1} / ${list.length}${next}</div></div>`;
 const options=[['detail',x.type?'任务定义':'知识详情'],['evidence','提炼依据'],['sources','教材出处'],...(!origMode?records.map(r=>[r.id,(r.done?'已核对':'待核对')+(records.length>1?' '+(ctx.reviews.indexOf(r)+1):'')]):[])];
 if(!options.some(o=>o[0]===tab))tab='detail';
 const tabs=ctx.legacy?'':`<div class="mwSwitch">${options.map(([k,t])=>button('tab:'+k,t,'mwTab','aria-pressed="'+(tab===k)+'"')).join('')}</div>`;
 const content=ctx.legacy?legacyInfo(x):tab==='detail'?definition(x):tab==='sources'?sourceInfo(x):tab==='evidence'?evidenceInfo(x):reviewInfo(ctx.reviews.find(r=>r.id===tab));
 return `<div class="mIntro">${nav}<h2>${esc(x.name)}</h2>${tabs}</div><div class="modelBody">${content}</div>${canWrite()&&!tab.startsWith('r')?`<div class="mFoot">${button('remove','移除','danger')}${button('edit',icon('pencil',16)+'编辑'+shortType(),'primary')}</div>`:''}`;
}
const info=(title,text)=>`<div class="mBlock"><h3>${title}</h3><p>${esc(text||'未填写')}</p></div>`;
function ref(id,sub=''){
 const x=getItem(id);
 return !x?'<p class="mWarning">原关联已失效，请核对草稿。</p>':button('jump:'+x.id,`<span>${esc(x.name)}${sub?'<small>'+esc(sub)+'</small>':''}</span>${icon('chevron-right',16)}`,'mRef');
}
function definition(x){
 if(!x.type){
  const direct=dataset().tasks.filter(t=>t.core===x.id),apply=dataset().tasks.filter(t=>t.related.some(r=>r.id===x.id));
  return info('知识含义',x.meaning)+info('适用条件',x.condition)+
  `<div class="mBlock"><h3>直接考查 · ${direct.length}</h3>${direct.length===1?'<p class="mMeta">这项理解任务用于评价该知识的掌握情况。</p>':'<p class="mWarning">'+(direct.length?'存在重复直接考查，请核对后仅保留一个理解任务。':'缺少理解任务，发布前需要补齐。')+'</p>'}
  ${direct.map(t=>ref(t.id)).join('')}${!direct.length&&canWrite()?button('pair','补建理解任务','aux'):''}</div>
  <div class="mBlock"><h3>教学中运用 · ${apply.length}</h3><p class="mMeta">${apply.length?'仅作为解题时用到的知识，不计入本知识的掌握评价。':'暂无运用任务引用这项知识。'}</p>${apply.map(t=>ref(t.id)).join('')}</div>`;
 }
 const back=dataset().tasks.filter(t=>t.prereqs.some(r=>r.id===x.id));
 return info('能力目标',x.goal)+`<div class="mBlock"><h3>能力要求 · 全部必备</h3>${x.requirements.map((r,i)=>`<details><summary>${i+1}. ${esc(r.text)}</summary><p>${esc(r.reason)}</p>${nodeLinks(r.sources)}</details>`).join('')}</div>
 <div class="mBlock"><h3>评价要求</h3>
 ${[['独立','自行完成全部能力要求。'],['理解',x.understanding?[x.understanding.goal,...x.understanding.items].join(' · '):x.type==='understand'?'已包含在任务目标中，不另设理解评价。':'本任务未单独启用。'],['迁移',(ctx.anchorsReady?'按基准题核定的范围评价。':'等待基准题核定适用范围。')+(x.transfer||'')],['保持','通过到期复测观察已达标方面的保持情况。']].map(([a,b])=>`<div class="mAspect"><b>${a}</b><span>${esc(b)}</span></div>`).join('')}
 ${origMode?'':button('v-anchors:'+ctx.num,'查看基准题'+icon('chevron-right',14))}</div>
 <div class="mBlock"><h3>${x.core?'直接考查':'教学中运用'}</h3>${x.core?ref(x.core):x.related.map(r=>ref(r.id,r.reason)).join('')||'暂无关联知识'}</div>
 <div class="mBlock"><h3>前置任务</h3>${x.prereqs.map(r=>ref(r.id,r.reason)).join('')||'暂无前置任务'}</div>
 <div class="mBlock"><h3>后续任务</h3>${back.map(t=>ref(t.id)).join('')||'暂无后续任务'}</div>`;
}
const getNode=id=>sources.find(s=>s.id===id);
function nodeLinks(ids=[]){
 return '<div class="mRow">'+ids.map(id=>getNode(id)?button('source:'+id,'第 '+getNode(id).page+' 页 · '+esc(getNode(id).title)):'<span class="mWarning">节点已失效</span>').join('')+'</div>';
}
function showSelection(id,keep=false){
 if(!getItem(id))return toast('此条目已不在当前版本中。');
 if(!keep){filters=freshFilters();filters.type=id[0];scrollYList=0}
 selected=id;showDetail=true;tab='detail';scrollYBody=0;render();
 $('.mEntry[aria-pressed=true]')?.scrollIntoView({block:'nearest'});
}
function savePlace(){trail.push(structuredClone({selected,filters,tab,showDetail,scrollYBody,scrollYList}))}
function returnPlace(){
 const s=trail.pop();
 if(!s||!getItem(s.selected)){showDetail=false;return applySearch()}
 ;({selected,filters,tab,showDetail,scrollYBody,scrollYList}=s);render();
}
function applySearch(){
 const matches=resultList();
 if(!matches.some(x=>x.id===selected))selected=matches[0]?.id||'';
 trail=[];showDetail=false;scrollYBody=scrollYList=0;tab='detail';render();
}
appRoot.addEventListener('input',e=>{
 if(e.target.id!=='mQuery'||e.isComposing)return;
 const pos=e.target.selectionStart;filters.q=e.target.value;applySearch();
 $('#mQuery').focus();$('#mQuery').setSelectionRange(pos,pos);
});
appRoot.addEventListener('compositionend',e=>{if(e.target.id==='mQuery')e.target.dispatchEvent(new Event('input',{bubbles:true}))});
appRoot.addEventListener('change',e=>{
 const t=e.target;
 if(t.id==='modelVersion')return openModel(+t.value);
 if(t.id==='mChapter')filters.chapter=t.value;
 else if(t.id==='mKind')filters.kind=t.value;
 else if(t.id==='mPending')filters.pending=t.checked;
 else return;
 applySearch();$('#'+t.id)?.focus();
});
function workAct(k,arg,el){
 const x=getItem(selected);
 if(k==='pick')return showSelection(arg,true);
 if(k==='step')return showSelection(resultList()[resultList().indexOf(x)+Number(arg)]?.id,true);
 if(k==='type'||k==='clear'){filters={...freshFilters(),type:arg||filters.type};return applySearch()}
 if(k==='list'){showDetail=false;return render()}
 if(k==='jump'){savePlace();return showSelection(arg)}
 if(k==='ret')return returnPlace();
 if(k==='tab'){tab=arg;scrollYBody=0;return render()}
 if(k==='original'){
  origMode=!origMode;filters.pending=false;trail=[];tab='detail';
  if(!getItem(selected)||!resultList().includes(getItem(selected))){applySearch();return toast('此条目在切换后的版本中不存在。')}
  scrollYBody=0;return render()
 }
 if(k==='reviews')return reviewList();
 if(k==='new')return E.start(filters.type==='k'?'addKC':'addTask');
 if(k==='edit')return E.start(x.type?'task':'kc',selected);
 if(k==='pair'||k==='remove')return E.start(k,selected);
 return proofAction(k,arg,x,el);
}
