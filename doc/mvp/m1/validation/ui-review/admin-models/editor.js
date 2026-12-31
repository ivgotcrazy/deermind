// A33 / A35 / A36 / A37。编辑时只改副本，保存后才把同版知识、任务和关系一起写回。
window.E=(()=>{
 const scenes={newKC:'新增知识与配套任务',editKC:'编辑知识',newApply:'新增运用任务',missingPair:'缺少理解任务 · 补建',editTask:'编辑运用任务',relations:'任务关系 · 循环拦截',staleRelation:'引用失效 · 重新选择',saveFailure:'保存失败 · 保留输入',remove:'移除运用任务',removeGroup:'整组移除',removeSole:'唯一理解任务',removeBlocked:'仍有前置引用',removeFailure:'移除失败 · 重试'};
 const modes={newKC:['addKC'],editKC:['kc','k1'],newApply:['addTask'],missingPair:['pair','k9'],editTask:['task','t10'],relations:['task','t10'],staleRelation:['task','t10'],saveFailure:['task','t10'],remove:['remove','t11'],removeGroup:['remove','k9'],removeSole:['remove','t9'],removeBlocked:['remove','t10'],removeFailure:['remove','t11']};
 let form,initial,tab,mode,errors={},cachedUnderstanding,failed,retry,serial=0;
 const btn=(act,label,cls,attrs)=>button('e-'+act,label,cls,attrs);
 const read=path=>path.split('.').reduce((obj,key)=>obj[key],form);
 const write=(path,value)=>{const parts=path.split('.'),last=parts.pop();read(parts.join('.'))[last]=value};
 const dirty=()=>!!form&&JSON.stringify(form)!==initial;
 function clear(){form=null;errors={};failed='';cachedUnderstanding=null}
 function setup(key){
   retry=key==='saveFailure'||key==='removeFailure';
   if(key==='missingPair')ctx.tasks=ctx.tasks.filter(t=>t.core!=='k9');
   if(key==='staleRelation')getItem('t10').related.push({id:'removedKC',reason:'参考早期对照方法。',sources:[]});
 }
 function after(key){
   if(!modes[key])return;
   start(...modes[key]);
   if(['relations','staleRelation'].includes(key)){tab='relations';if(key==='staleRelation')check();refresh()}
   if(key==='saveFailure'){form.t.goal='用乘倒数法把除法转化为乘法，正确计算并将结果化为最简分数。';save()}
 }
 const newId=kind=>{let id;do{id=kind+(++serial)}while(getItem(id));return id};
 const sourceFields=({chapter=1,main=[],reuse=[],intents=[]}={})=>({chapter,main:[...main],reuse:[...reuse],intents:[...intents]});
 const emptyRequirement=()=>({text:'',reason:'',sources:[]});
 const tasksFor=id=>ctx.tasks.filter(t=>t.core===id);
 function start(action,id,prefill={}){
   if(!canWrite())return toast('请先进入可编辑的草稿。');
   const current=id&&getItem(id);
   if(action==='remove')return promptRemove(current);
   if(action==='pair'&&tasksFor(id).length)return toast('此知识已有理解任务，请编辑原任务。');
   clear();mode=action;form={};
   if(mode==='kc')form.k=structuredClone(current);
   if(mode==='addKC')form.k={id:newId('k'),name:prefill.name||'',meaning:'',condition:'',...sourceFields(prefill)};
   if(mode==='task')form.t=structuredClone(current);
   if(['pair','addTask','addKC'].includes(mode)){
     const core=mode==='pair'?current:form.k;
     form.t={id:newId('t'),name:core?'':prefill.name||'',goal:'',core:core?.id||'',type:core?'understand':'apply',
       ...sourceFields(core||prefill),requirements:[emptyRequirement()],related:[],prereqs:[],understanding:null,transfer:''};
   }
   tab=form.k?'k':'t';initial=JSON.stringify(form);view='edit';render();focusField(tab+'.name');
 }
 const labels={k:'知识定义',t:'任务定义',req:'能力要求',eval:'评价方面',relations:'任务关系'};
 const titles={addKC:'新增知识与理解任务',addTask:'新增知识运用任务',pair:'补建知识理解任务',kc:'编辑知识',task:'编辑任务'};
 const tabFor=path=>path.startsWith('k.')?'k':({requirements:'req',understanding:'eval',transfer:'eval',core:'relations',type:'relations',related:'relations',prereqs:'relations'})[path.split('.')[1]]||'t';
 const fieldId=p=>'ef-'+p.replaceAll('.','-');
 const aria=p=>`id="${fieldId(p)}" aria-describedby="${fieldId(p)}-error" ${errors[p]?'aria-invalid="true"':''}`;
 const hint=p=>`<span class="eError" id="${fieldId(p)}-error" role="alert">${esc(errors[p])}</span>`;
 function field(path,title,placeholder,multi=false,optional=false){
   const attrs=`${aria(path)} data-ef="${path}" placeholder="${esc(placeholder)}"`,v=esc(read(path));
   return `<div class="eField"><label for="${fieldId(path)}">${title}${optional?'<small>选填</small>':''}</label>
     ${multi?`<textarea rows="2" ${attrs}>${v}</textarea>`:`<input type="text" ${attrs} value="${v}">`}${hint(path)}</div>`;
 }
 const source=id=>sources.find(s=>s.id===id);
 const textOf=s=>`第 ${s.page} 页 · ${s.title}`;
 function origins(path,title,optional=false){
   const intent=path.endsWith('intents'),selected=read(path);
   const items=selected.map((id,i)=>{
     const s=intent?intents.find(x=>x.id===id):source(id);
     const label=s?(intent?s.name:textOf(s)):'引用已失效';
     return `<div class="eSource"><span>${esc(label)}</span>${btn('drop:'+path+'_'+i,'移除','link',`aria-label="移除${esc(label)}"`)}</div>`;
   });
   return `<div class="eField"><div class="eBetween"><b>${title}${optional?'<small>选填</small>':''}</b>${btn('choose:'+path,'添加'+title,'link',aria(path))}</div>${items.join('')}${hint(path)}</div>`;
 }
 function definition(p){
   const x=form[p],isK=p==='k';
   return `<div class="eGrid">
     ${field(p+'.name',isK?'知识名称':'任务名称',isK?'例如，分数除以整数的等分含义':'例如，用乘倒数法计算分数除法')}
     <div class="eField"><label for="${p}-chapter">所属章节</label>${select(p+'-chapter','所属章节',chapters.map((name,i)=>opt(i+1,name,x.chapter)).join(''),`data-ef="${p}.chapter"`)}</div></div>
     ${isK?field('k.meaning','知识含义','写清要理解的关系、规律或方法',true)+field('k.condition','适用条件','写清适用对象与限制',true):field('t.goal','能力目标','学生能够独立完成什么',true)}
     <div class="eGroup">${origins(p+'.main','主出处')}${origins(p+'.reuse','复用出处',true)}${origins(p+'.intents','教学意图')}</div>`;
 }
 function requirements(){
   const req=form.t.requirements;
   return `<div class="eBetween"><span>各项能力要求均为必备，按整体表现评价。</span>${btn('more:requirements','添加能力要求','aux',aria('t.requirements'))}</div>${hint('t.requirements')}
      ${req.map((r,i)=>`<div class="eGroup"><div class="eBetween"><strong>要求 ${i+1}</strong>${btn('drop:t.requirements_'+i,'移除','link',`aria-label="移除要求 ${i+1}"`)}</div>
      ${field(`t.requirements.${i}.text`,'能力要求','描述可观察、可判断的学生表现',true)}
      ${field(`t.requirements.${i}.reason`,'依据说明','为什么这条表现必不可少',false,true)}
      ${origins(`t.requirements.${i}.sources`,'教材依据',true)}</div>`).join('')}`;
 }
 function assessment(){
   const t=form.t,u=t.understanding;
   return `<div class="eGroup"><strong>独立</strong><div>按全部能力要求判断学生是否能独立完成。</div></div>
     <div class="eGroup">${t.type==='understand'?'<strong>理解</strong><div>知识理解任务直接考查知识，不另设理解专项。</div>':
       `<label class="eChoice"><input type="checkbox" data-ef="t.understanding" ${u?'checked':''}>单独评价理解</label>
       ${u?field('t.understanding.goal','理解目标','需要解释什么',true)+u.items.map((r,i)=>`<div class="eRow">${field('t.understanding.items.'+i,'理解要求 '+(i+1),'填写一条可观察的要求')}${btn('drop:t.understanding.items_'+i,'移除','link',`aria-label="移除理解要求 ${i+1}"`)}</div>`).join('')+btn('more:understanding','添加理解要求','link',aria('t.understanding.items'))+hint('t.understanding.items'):''}`}</div>
     <div class="eGroup">${field('t.transfer','迁移约束','没有特殊约束时留空',true,true)}</div>
     <div class="eGroup"><strong>保持</strong><div>通过延时复测观察，无需单独设置。</div></div>`;
 }

 const roleName={related:'教学中运用的知识',prereqs:'前置任务'};
 const ownersOf=id=>ctx.tasks.filter(t=>t.prereqs.some(p=>p.id===id));
 function obstacle(kind,id){
   const t=form.t;
   if(kind==='core')return tasksFor(id).some(x=>x.id!==t.id)?'已有理解任务':'';
   if(kind==='related'&&t.core===id)return '已直接考查';
   if(kind==='prereqs'){
     if(id===t.id)return '不能选择自身';
     const seen=new Set([t.id]);
     for(const key of seen)for(const owner of ownersOf(key))seen.add(owner.id);
     if(seen.has(id))return '会形成循环前置';
   }
   return '';
 }
 function relationGroup(kind){
   const a=form.t[kind];
   return `<div class="eGroup"><div class="eBetween"><strong>${roleName[kind]} · ${a.length}</strong>${btn('choose:t.'+kind,kind==='related'?'关联知识':'添加前置任务','aux',`id="${fieldId('t.'+kind)}"`)}</div>
     ${a.map((rel,i)=>{
       const p=`t.${kind}.${i}`;
       return `<div class="eRelation"><div class="eBetween"><b>${esc(getItem(rel.id)?.name||'本版未找到该引用')}</b>${btn('drop:t.'+kind+'_'+i,'移除','link',aria(p+'.id'))}</div>${hint(p+'.id')}
        ${field(p+'.reason','教学理由',kind==='related'?'完成这项任务时如何用到该知识':'本任务直接用到了哪项已有能力')}
        ${origins(p+'.sources','教材依据')}</div>`;
     }).join('')}</div>`;
 }
 function relations(){
   const t=form.t,k=form.k||getItem(t.core),owners=ownersOf(t.id);
   return `<div class="eGroup"><strong>直接考查</strong>
     ${mode==='task'?`<div class="eChoices">${['understand','apply'].map((v,i)=>`<label class="eChoice"><input type="radio" data-ef="t.type" name="eType" value="${v}" ${t.type===v?'checked':''}>知识${i?'运用':'理解'}任务</label>`).join('')}</div>`:''}
     <div class="eBetween"><span>${t.core?'核心知识 · '+esc(k?.name||'待补全'):t.type==='understand'?'请选择核心知识':'运用任务不直接考查知识。'}</span>
       ${mode==='task'&&t.core?btn('unlink','移除直接考查','link',aria('t.core')):mode==='task'&&t.type==='understand'?btn('choose:t.core','选择核心知识','link',aria('t.core')):''}</div>
       ${hint('t.core')}</div>
     ${relationGroup('related')}${relationGroup('prereqs')}
     <div class="eGroup"><strong>以本任务为前置 · ${owners.length}</strong>${owners.map(o=>`<div>${esc(o.name)}</div>`).join('')||'暂无反向引用。'}</div>`;
 }
 function options(path){
   const [p,kind]=path.split('.'),x=form[p];
   if(['t.related','t.prereqs','t.core'].includes(path)){
     return (kind==='prereqs'?ctx.tasks:ctx.kcs).map(v=>({id:v.id,label:v.name,issue:obstacle(kind,v.id)||(kind!=='core'&&x[kind].some(r=>r.id===v.id)?'已添加':'')}));
   }
   if(kind==='intents')return intents.map(i=>({id:i.id,label:i.name,detail:chapters[i.chapter-1],issue:x.intents.includes(i.id)?'已添加':''}));
   const list=read(path);
   return sources.filter(s=>kind==='main'?s.chapter===x.chapter:kind!=='requirements'||[...x.main,...x.reuse].includes(s.id))
     .map(s=>({id:s.id,label:textOf(s),detail:s.text,issue:list.includes(s.id)?'已添加':kind==='main'&&x.reuse.includes(s.id)?'已作复用出处':kind==='reuse'&&x.main.includes(s.id)?'已作主出处':''}));
 }
 const pickerName=path=>({related:'教学中运用的知识',prereqs:'前置任务',core:'核心知识',main:'主出处',reuse:'复用出处',intents:'教学意图',sources:'教材依据'})[path.split('.').at(-1)];
 function choose(path){
   const all=options(path),title=pickerName(path);
   const rows=all.map((o,i)=>`<button class="eOption" type="button" data-act="e-select:${path}_${i}" ${o.issue?'disabled':''}><span>${esc(o.label)}${o.detail?`<small>${esc(o.detail)}</small>`:''}</span>${o.issue?`<small>${o.issue}</small>`:''}</button>`);
   modal('选择'+title,`<div class="ePicker"><label for="eSearch">搜索${title}</label><input id="eSearch" type="search" placeholder="输入关键词"><div class="eOptionList">${rows.join('')}<p id="eNoRows" ${rows.length?'hidden':''}>${path.includes('requirements')&&!rows.length?'请先在任务定义中选择出处。':'没有匹配的选项，请调整搜索词。'}</p></div></div>`,'',null,{drawer:true,no:'取消'});
   const search=$('#eSearch');
   search.oninput=()=>{
     const q=search.value.trim().toLowerCase();
     const els=[...document.querySelectorAll('.eOption')];
     for(const el of els)el.hidden=!el.querySelector('span').textContent.toLowerCase().includes(q);
     $('#eNoRows').hidden=els.some(el=>!el.hidden);
   };
   search.focus();
 }
 function chooseItem(path,i){
   const option=options(path)[i];if(!option||option.issue)return;
   const id=option.id;
   if(path==='t.core')form.t.core=id;
   else if(['t.related','t.prereqs'].includes(path)){
     const list=read(path);list.push({id,reason:'',sources:[]});refresh();focusField(path+'.'+(list.length-1)+'.reason');return;
   }else read(path).push(id);
   refresh();focusField(path);
 }
 function check(){
   errors={};
   for(const [p,x] of Object.entries(form)){
     const must=(k,msg)=>{if(!x[k]?.trim())errors[p+'.'+k]=msg};
     must('name',p==='k'?'请填写知识名称。':'请填写任务名称。');
     if(p==='k'){must('meaning','请说明这条知识的含义。');must('condition','请说明适用条件。')}
     else must('goal','请填写能力目标。');
     if(!x.main.length||x.main.some(id=>source(id)?.chapter!==x.chapter))errors[p+'.main']='请为当前章节选择主出处，并移除不属于本章的引用。';
     if(x.reuse.some(id=>!source(id)||x.main.includes(id)))errors[p+'.reuse']='请移除失效或与主出处重复的引用。';
     if(!x.intents.length||x.intents.some(id=>!intents.some(i=>i.id===id)))errors[p+'.intents']='请选择至少一条有效的教学意图。';
   }
   const t=form.t;if(!t)return;
   if(!t.requirements.length)errors['t.requirements']='请至少保留一项能力要求。';
   t.requirements.forEach((r,i)=>{
     if(!r.text.trim())errors[`t.requirements.${i}.text`]='请填写能力要求，或移除空白条目。';
     if(r.sources.some(id=>![...t.main,...t.reuse].includes(id)))errors[`t.requirements.${i}.sources`]='请改用任务定义中已选的出处。';
   });
   const u=t.understanding;
   if(t.type==='apply'&&u){
     if(!u.goal.trim())errors['t.understanding.goal']='请填写本任务的理解目标。';
     if(!u.items.length)errors['t.understanding.items']='请添加一条理解要求。';
     const seen=new Set();
     u.items.forEach((r,i)=>{const v=r.trim();if(!v||seen.has(v))errors['t.understanding.items.'+i]='请填写不重复的理解要求。';seen.add(v)});
   }
   const old=getItem(t.id)?.core;
   if(old&&(old!==t.core||t.type!=='understand')&&tasksFor(old).length===1)errors['t.core']='这是原知识唯一的理解任务，请保留知识理解任务类型和原关系。要移除整组，请从知识详情操作。';
   else if(t.type==='apply'&&t.core)errors['t.core']='运用任务不能直接考查知识，请明确移除直接考查关系。';
   else if(t.type==='understand'&&!(form.k||getItem(t.core)))errors['t.core']='请选择本版直接考查的知识。';
   else if(t.core&&obstacle('core',t.core))errors['t.core']='该知识已有理解任务。';
   for(const kind of ['related','prereqs'])t[kind].forEach((r,i)=>{
     const p=`t.${kind}.${i}`;
     const issue=!getItem(r.id)?'引用已失效':obstacle(kind,r.id)||(t[kind].findIndex(x=>x.id===r.id)!==i?'引用重复':'');
     if(issue)errors[p+'.id']=issue+'，请移除后重新选择。';
     else{
       if(!r.reason.trim())errors[p+'.reason']='请填写教学理由。';
       const prev=kind==='prereqs'&&getItem(t.id)?.prereqs.find(o=>o.id===r.id&&o.reason===r.reason&&!o.sources.length);
       if(!r.sources.length&&!prev||r.sources.some(id=>!source(id)))errors[p+'.sources']='请选择至少一处有效的教材依据。';
     }
   });
 }
 function save(){
   check();
   const issues=Object.keys(errors);
   if(issues.length){tab=tabFor(issues[0]);refresh();focusField(issues[0]);return}
   if(retry){retry=false;failed='草稿保存失败，修改已保留。请重试。';refresh();return}
   for(const [p,x] of Object.entries(form)){
     const rows=p==='t'?ctx.tasks:ctx.kcs,index=rows.findIndex(v=>v.id===x.id);
     rows[index===-1?rows.length:index]={...structuredClone(x),modified:true};
   }
   finishEdit(form.k?.id||form.t.id,mode==='addKC'?'知识与配套理解任务已保存。':'修改已保存到草稿。');
 }


 function promptRemove(x,failure=false){
   if(!x)return toast('该条目已不在当前版本。');
   const group=!x.type,direct=group?tasksFor(x.id):[x],ids=direct.map(t=>t.id);
   const refs=ctx.tasks.filter(t=>!ids.includes(t.id)&&(t.prereqs.some(p=>ids.includes(p.id))||group&&t.related.some(k=>k.id===x.id)));
   const sole=!group&&x.core&&tasksFor(x.core).length===1;
   let message='';
   if(refs.length)message='请先调整以下任务中的引用。';
   else if(sole)message='这是「'+esc(getItem(x.core)?.name)+'」唯一的理解任务。需要移除整组时，请从知识详情发起。';
   const list=a=>`<ul class="eRemoval">${a.map(t=>`<li>${esc(t.name)}</li>`).join('')}</ul>`;
   const affected=group?`<p>一并移除 ${direct.length} 项直接考查任务。</p>${list(direct)}`:'';
   modal(message?'暂不能移除':group?'移除知识与配套任务？':'移除这项任务？',
     `${failure?'<p class="eError" role="alert">移除失败，草稿未变更。请重试。</p>':''}<strong>${esc(x.name)}</strong>${affected}
     ${message?`<p>${message}</p>${list(refs)}`:'<p>仅影响当前草稿，移除后不可撤销。已发布版本不受影响。</p>'}`,
     message?'':failure?'重试移除':group?'移除整组':'移除任务',()=>{
       if(retry){retry=false;queueMicrotask(()=>promptRemove(x,true));return}
       const rows=group?ctx.kcs:ctx.tasks,index=rows.findIndex(r=>r.id===x.id);
       ctx.tasks=ctx.tasks.filter(t=>!ids.includes(t.id));
       if(group)ctx.kcs=ctx.kcs.filter(k=>k.id!==x.id);
       const rest=group?ctx.kcs:ctx.tasks;
       finishEdit((rest[index]||rest[index-1])?.id||null,group?'已移除知识和配套任务。':'已移除任务。');
     },{danger:true});
 }
 function nav(){
   const tabs=Object.keys(labels).filter(p=>p==='k'?form.k:form.t);
   if(tabs.length<2)return '';
   return tabs.map(p=>{
     const n=Object.keys(errors).filter(key=>tabFor(key)===p).length;
     return btn('tab:'+p,(p==='t'&&form.k?'配套任务':labels[p])+(n?` <span>${n} 项待补</span>`:''),'eTab',`aria-pressed="${p===tab}"`);
   }).join('');
 }
 function html(){
   const body=tab==='req'?requirements():tab==='eval'?assessment():tab==='relations'?relations():definition(tab);
   const subject=mode==='pair'?getItem(form.t.core)?.name:mode==='kc'||mode==='task'?getItem((form.k||form.t).id)?.name:'';
   return `<div class="eEditor">
     <div class="eHead"><h2>${titles[mode]}</h2>${subject?`<span title="${esc(subject)}">${esc(subject)}</span>`:''}<small>领域模型 v${ctx.num} · 草稿</small></div>
     <div class="eTabs">${nav()}</div>
     <div class="eScroll"><div class="eForm">${body}</div></div>
     <div class="eFoot">${failed?`<span class="eError" role="alert">${failed}</span>`:`<small>${mode==='addKC'?'配套任务与知识将一起保存。':'未标选填的输入项均需填写。'}</small>`}${mode==='addKC'&&tab==='k'?btn('pair','填写配套任务','link'):''}${btn('cancel','取消','aux')}${btn('save',failed?'重试保存':'保存草稿','primary')}</div></div>`;
 }
 function focusField(p){
   const el=$('#'+fieldId(p));
   if(el){el.focus({preventScroll:true});el.scrollIntoView({block:'nearest'})}
 }
 function refresh(force=false,reset=false){
   if(force||Object.keys(errors).length)check();
   const scroll=reset?0:$('.eScroll')?.scrollTop||0;
   render();
   if($('.eScroll'))$('.eScroll').scrollTop=scroll;
 }
 document.addEventListener('input',e=>{
   const path=e.target.dataset.ef;if(!path||!form)return;
   const t=form.t,el=e.target;
   if(path==='t.type'||path==='t.understanding'){
     if(t.understanding)cachedUnderstanding=t.understanding;
     if(path==='t.type')t.type=el.value;
     t.understanding=(path==='t.type'?t.type==='apply'&&cachedUnderstanding:el.checked)?cachedUnderstanding||{goal:'',items:['']}:null;
     refresh(path==='t.type');$('.eChoice input:checked, .eChoice input[type=checkbox]')?.focus();return;
   }
   if(path.endsWith('chapter')){
     const x=form[path[0]];x.chapter=Number(el.value);
     refresh(x.main.length>0);$('#'+el.id)?.focus();return;
   }
   write(path,el.value);
   if(Object.keys(errors).length){
     check();$('.eTabs').innerHTML=nav();
     for(const input of document.querySelectorAll('[data-ef]')){
       const key=input.dataset.ef,help=$('#'+fieldId(key)+'-error');if(!help)continue;
       if(help.textContent!==(errors[key]||''))help.textContent=errors[key]||'';
       input.setAttribute('aria-invalid',!!errors[key]);
     }
   }
 });
 function act(action,arg){
   if(!form)return;
   if(action==='save')return save();
   if(action==='cancel')return leaveEdit();
   if(action==='tab'||action==='pair'){
     tab=arg||'t';
     if(tab==='t'&&mode==='addKC'&&!form.t.main.length&&!form.t.intents.length&&!form.t.reuse.length)Object.assign(form.t,sourceFields(form.k));
     refresh(false,true);$('.eTab[aria-pressed=true]')?.focus();return;
   }
   if(action==='choose')return choose(arg);
   if(action==='select')return chooseItem(...arg.split('_'));
   if(action==='unlink'){
     if(getItem(form.t.id)?.core&&tasksFor(getItem(form.t.id).core).length===1){
        modal('暂不能移除直接考查','这是原知识唯一的理解任务。请保留这项关系，或从知识详情一并移除。');return;
     }
     form.t.core='';refresh(true);return;
   }
   if(action==='drop'){
     const [p,i]=arg.split('_');read(p).splice(+i,1);refresh();focusField(p);
   }
   if(action==='more'){
     const req=arg==='requirements',path=req?'t.requirements':'t.understanding.items',list=read(path);
     list.push(req?emptyRequirement():'');refresh();focusField(path+'.'+(list.length-1)+(req?'.text':''));
   }
 }
 return {scenes,setup,start,html,act,dirty,clear,after};
})();

