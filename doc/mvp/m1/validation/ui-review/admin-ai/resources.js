// A74–A78 仅处理本地资源。连接测试采用模拟结果，凭据不进入配置、历史或评审地址。
const resources=(()=>{
 const groups={
  'A74 模型列表':{
   models:'模型与当前分配',modelLong:'长模型名和标识',modelNone:'模型搜索无匹配',modelOff:'仅已停用模型',modelPage:'模型列表第二页',modelNoSupplier:'没有启用的供应商'
  },
  'A75 供应商列表':{
   providers:'供应商与凭据版本',providerNone:'供应商搜索无匹配',providerOff:'仅已停用供应商',providerPage:'供应商列表第二页'
  },
  'A76 供应商配置与凭据':{
   providerEdit:'管理已采用的连接',providerAdd:'添加供应商',providerKey:'新连接缺少凭据',providerInvalid:'凭据未通过授权',providerOffEdit:'已停用连接 · 不能换密钥',providerChanged:'更换凭据 · 核对影响',providerDiscard:'关闭前保护输入'
  },
  'A77 模型配置与复制':{
   modelEdit:'复制为新模型',modelAdd:'添加模型',modelLocked:'已生效模型只读',modelHistory:'历史引用只读',modelDraft:'暂存引用只读',modelBad:'参数超出范围',modelDuplicate:'名称已使用',modelResponses:'仅支持供应商默认推理',modelReady:'测试通过待保存',modelChanged:'改参后测试失效',modelExpired:'五分钟已过期',modelConflict:'配置修订变化',modelUnsure:'保存结果待核对'
  },
  'A78 测试、启停和使用明细':{
   usage:'模型的生效步骤',providerUsage:'供应商的关联模型',usageNone:'未分配的模型',modelProbe:'测试模型 · 核对费用',providerProbe:'测试连接与授权',modelTimeout:'模型测试超时',modelTruncated:'测试输出额度不足',modelImage:'图片或结构化回执无效',modelQuota:'额度不足',modelBlocked:'生效引用阻止停用',draftBlocked:'暂存引用阻止停用',providerBlocked:'存在启用的关联模型',modelEnable:'测试并启用模型',modelDisable:'停用未分配模型',providerDisable:'停用空闲供应商',modelMissing:'关联供应商已停用'
  }
 };
 const endpoints={openai_chat:'https://api.deepseek.com',zhipu_chat:'https://open.bigmodel.cn/api/paas/v4',openai_responses:'https://api.openai.com/v1'};
 const adapters={openai_chat:'Chat Completions · DeepSeek',zhipu_chat:'Chat Completions · 智谱',openai_responses:'Responses · OpenAI'};
 const modes={provider_default:'供应商默认',disabled:'关闭',high:'高'};
 const provider=(name,adapter='openai_chat',enabled=true,generation=1)=>({name,adapter,url:endpoints[adapter],enabled,generation});
 const model=(name,model,provider='deepseek',image=false,thinking='disabled',enabled=true,output=8192,timeout=160)=>({name,model,provider,image,thinking,enabled,output,timeout});
 const blank=()=>({q:'',status:'',only:''});
 let box,expiryTimer,testTimer,serial;
 function reset(){
  clearTimers();box=null;serial=0;
  st.providers={
   deepseek:provider('DeepSeek','openai_chat',true,3),zhipu:provider('智谱','zhipu_chat',true,2),
   openai:provider('OpenAI','openai_responses'),reserve:provider('备用连接'),archived:provider('教学实验连接','zhipu_chat',false)
  };
  st.models={
   flash:model('DeepSeek Flash','deepseek-v4-flash'),pro:model('DeepSeek Pro High','deepseek-v4-pro','deepseek',false,'high',true,32768,480),
   vision:model('智谱 · 图文识别','glm-vision-sample','zhipu',true,'provider_default'),
   spare:model('Flash · 短答','deepseek-v4-flash','deepseek',false,'disabled',true,4096,60),
   retired:model('历史教学模型','legacy-tutor','deepseek',false,'provider_default',false),
   responses:model('图文理解 · 备用','vision-sample','openai',true,'provider_default'),
   orphan:model('教学实验模型','demo-tutor','archived',false,'provider_default',false)
  };
  st.locked=['flash','pro','vision','retired'];
  for(let i=1;i<=7;i++){
   const k='lab'+i;
   st.providers[k]=provider('实验连接 '+i,'openai_chat',false);
   st.models[k]=model('实验模型 '+i,'demo-'+i,k,false,'disabled',false);
  }
  st.filters={models:blank(),providers:blank()};
 }


 const rbtn=(key,label,cls='link',attrs='')=>button('r:'+key,label,cls,attrs);
 const isModel=()=>st.tab==='models';
 const kind=()=>isModel()?'模型':'供应商';
 const children=id=>Object.entries(st.models).filter(([,m])=>m.provider===id);
 const routes=id=>steps.filter(s=>effective(s,st.live)===id);
 const eligibleProviders=()=>Object.entries(st.providers).filter(([,p])=>p.enabled);
 const references=(id,d)=>Object.keys(d).filter(key=>d[key]===id);
 function items(tab){
  const f=st.filters[tab],q=f.q.trim().toLowerCase();
  return Object.entries(st[tab]).filter(([id,x])=>(!f.only||id===f.only||x.provider===f.only)&&
   (!f.status||x.enabled===(f.status==='on'))&&[x.name,x.model||x.url].some(v=>v.toLowerCase().includes(q)));
 }
 function row([id,x]){
  const m=isModel(),supplier=m?st.providers[x.provider].name:'';
  const protocol=x.adapter==='openai_responses'?'Responses':'Chat Completions';
  const desc=m?supplier+' · '+(x.image?'文字、图片':'文字')+' · 推理'+modes[x.thinking]:protocol+' · 凭据 v'+x.generation;
  const primary=`<td><b>${esc(x.name)}</b><small>${esc(x.model||x.url)}</small><small class="resMerged">${esc(desc)}</small></td>`;
  const extra=m?`<td>${esc(supplier)}</td><td>${x.image?'文字、图片':'文字'}</td><td>${modes[x.thinking]}</td>`:
   `<td>${protocol}</td><td>•••• · v${x.generation}</td>`;
  const count=m?routes(id).length:children(id).length;
  const op=(k,v,cls='')=>rbtn(k+':'+id,v,'link '+cls,`aria-label="${v} · ${esc(x.name)}"`);
  return `<tr>${primary}${extra}<td>${rbtn('usage:'+id,count+' 个','link',`aria-label="${esc(x.name)} · ${count} 个${m?'生效步骤':'关联模型'}"`)}</td>
  <td>${badge(x.enabled?'已启用':'已停用',x.enabled?'ok':'')}</td>
  <td><div class="resActions">${op('edit',m?'配置':'管理')}${op('test','测试')}${op('status',x.enabled?'停用':'启用',x.enabled?'resStop':'')}</div></td></tr>`;
 }
 function panel(){
  const tab=st.tab,m=isModel(),f=st.filters[tab];
  const placeholder=m?'搜索模型名称或模型 ID':'搜索供应商名称或地址';
  const headers=m?['模型 / 模型 ID','供应商','输入能力','推理强度','生效步骤','状态','操作']:['供应商 / API 地址','接口协议','凭据版本','关联模型','状态','操作'];
  const empty=Object.keys(st[tab]).length?emptyBox('没有匹配的'+kind(),'试试其他关键词，或重置筛选条件。',rbtn('reset','重置筛选','aux')):emptyBox('暂无'+kind(),'可从右上角添加。');
  const target=f.only&&st.providers[f.only];
  return `<div class="sheet resList ${m?'resModels':'resProviders'}">
   <div class="resTools"><label class="tgQuery">${icon('search',16)}<input id="resSearch" type="search" aria-label="${placeholder}" placeholder="${placeholder}" value="${esc(f.q)}"></label>
   ${select('resFilter','启用状态',opt('','全部状态',f.status)+opt('on','已启用',f.status)+opt('off','已停用',f.status))}
   ${rbtn('reset','重置')}${rbtn('add',icon('plus',16)+'添加'+kind(),'primary')}</div>
   ${target?notice((m?'仅查看关联模型 · ':'已定位供应商 · ')+esc(target.name),rbtn('reset','查看全部')):''}
   ${table(tab,kind()+'列表',headers,items(tab),row,empty)}</div>`;
 }
 function updateFilter(input){
  const state=st.filters[st.tab];
  const q=input.id==='resSearch',caret=input.selectionStart;
  if(q)state.q=input.value;else state.status=input.value;
  st.pages[st.tab]=1;st.pos[st.tab]=0;paint();
  const next=$('#'+input.id);next.focus({preventScroll:true});
  if(q)next.setSelectionRange(caret,caret);
 }
 document.addEventListener('input',ev=>{
  if(!ev.isComposing&&ev.target.id==='resSearch')updateFilter(ev.target);
 });
 document.addEventListener('compositionend',ev=>{
  if(ev.target.id==='resSearch')updateFilter(ev.target);
 });
 document.addEventListener('change',ev=>{
  if(ev.target.id==='resFilter')updateFilter(ev.target);
 });
 const locked=id=>isModel()&&id&&(st.locked.includes(id)||references(id,st.live).length||references(id,st.draft).length);
 const blocked=id=>isModel()?[...new Set([...references(id,st.live),...references(id,st.draft)])]:children(id).filter(([,m])=>m.enabled);
 const unavailable=()=>isModel()&&!st.providers[box.v.provider]?.enabled;
 function clearTimers(){clearTimeout(expiryTimer);clearTimeout(testTimer)}
 function open(mode,id='',copy=false){
  snapshot();clearTimers();
  const current=st[st.tab][id];
  const v=current?{...current}:isModel()?model('','',eligibleProviders()[0]?.[0]||'',false,'provider_default'):provider('');
  if(copy){v.name=v.name.slice(0,30)+' · 副本';v.enabled=true}
  const trigger=mode==='edit'&&!id?'r:add':'r:'+mode+':'+id;
  box={mode,id:copy?'':id,trigger,copy,v,base:{...v},secret:'',errors:{},result:'',rev:st.revision};
  show();
 }
 const dirty=()=>!!box&&box.mode==='edit'&&(!!box.secret||Object.keys(box.v).some(k=>box.v[k]!==box.base[k]));
 function end(focus=true){
  const key=box.trigger;
  clearTimers();box=null;layer.hidden=true;layer.replaceChildren();layer.className='';appRoot.inert=false;$('#review').inert=false;
  if(focus)appRoot.querySelector(`[data-act="${key}"]`)?.focus({preventScroll:true});
 }
 function close(){
  if(!box||box.busy)return;
  if(box.confirm){box.confirm=false;show();return}
  if(dirty()){box.confirm=true;show();return}
  end();
 }
 function title(){
  const {mode,id,copy}=box,m=isModel();
  if(box.confirm)return '放弃尚未保存的输入？';
  if(mode==='status')return box.v.enabled?(blocked(id).length?'暂时无法停用':'停用'+kind()):'启用'+kind();
  if(mode==='usage')return m?'生效步骤':'关联模型';
  if(mode==='test')return '测试连接';
  return copy?'复制为新模型':!id?'添加'+kind():m?'模型配置':'管理供应商';
 }
 function usage(status){
  const {v,id}=box;
  const m=isModel(),ref=blocked(id);
  const intro=`<h3>${esc(v.name)}</h3>`;
  const go=(target,desc)=>rbtn('go:'+target,esc(desc)+icon('chevron-right',14),'link resJump');
  if(!m){
   const list=status?ref:children(id);
   return intro+(status?notice('先停用以下关联模型，再停用此供应商。','','warn'):'')+
    (list.length?list.map(([k,x])=>`<div class="resUse">${rbtn('link:'+k,esc(x.name)+icon('chevron-right',14),'link resJump')}${badge(x.enabled?'已启用':'已停用',x.enabled?'ok':'')}</div>`).join(''):emptyBox('还没有关联模型','可以在添加模型时选择此供应商。'));
  }
  if(status)return intro+notice('请先将生效中的分配改用其他模型并确认生效。暂存中的分配可以修改或放弃。','','warn')+
   ref.map(key=>`<div class="resUse">${go(key,scope(key))}<small>${[st.live[key]===id?'已生效':'',st.draft[key]===id&&st.live[key]!==id?'暂存':''].filter(Boolean).join(' · ')}</small></div>`).join('');
  const list=routes(id);
  return intro+`<p>当前用于 ${list.length} 个步骤。仅统计已生效的分配。</p>`+
   (list.length?list.map(s=>`<div class="resUse">${go(s.key,scope(s.key))}<small>${source(s,st.live)}</small></div>`).join(''):
   emptyBox('没有生效步骤',ref.length?'仍存在分配引用，停用前请先核对。':'模型不参与当前分配。'));
 }


 function field(k,label,options=null,attrs='',readonly=false){
  const {v,errors,id,busy}=box,freeze=busy||readonly||locked(id)||box.unknown||box.conflict;
  const common=`id="res-${k}" data-resource="${k}" class="field" aria-invalid="${!!errors[k]}" aria-describedby="resErr-${k}" ${disable(freeze)} ${attrs}`;
  const control=options?`<select ${common}>${options}</select>`:`<input ${common} value="${esc(v[k]??'')}">`;
  return `<div class="resParam"><label for="res-${k}">${label}</label>${control}<div class="resError" role="alert" id="resErr-${k}">${errors[k]||''}</div></div>`;
 }
 function form(){
  const {id,v}=box;
  const list=(map,selected,freeze=()=>false)=>Object.entries(map).map(([key,txt])=>
   opt(key,txt,selected).replace('<option ',freeze(key)?'<option disabled ':'<option ')).join('');
  if(isModel()){
   const providers=Object.fromEntries(Object.entries(st.providers).map(([k,p])=>[k,p.name+(p.enabled?'':' · 已停用')]));
   const simple=st.providers[v.provider]?.adapter==='openai_responses';
   return `${locked(id)?notice('该模型有分配或历史引用。要修改参数，请复制为新模型，再单独调整分配。'):''}
    <div class="resGroup"><h2>模型信息</h2>
     ${field('name','显示名称',null,'maxlength="36" placeholder="列表中显示的名称"')}
     ${field('provider','供应商',(!v.provider?opt('','暂无可用供应商',''):'')+list(providers,v.provider,k=>!st.providers[k].enabled))}
     ${field('model','模型 ID',null,'maxlength="96" placeholder="供应商提供的模型标识"')}
    </div>
    <div class="resGroup"><h2>调用设置</h2><div class="resPair">
     ${field('thinking','推理强度',list(modes,v.thinking,k=>simple&&k!=='provider_default'))}
     ${field('image','输入能力',list({false:'仅文字',true:'文字和图片'},v.image))}
     ${field('output','输出上限（Token）',null,'inputmode="numeric"')}
     ${field('timeout','超时（秒）',null,'inputmode="numeric"')}
    </div><small>${simple?'此协议仅支持供应商默认推理。':''}实际执行仍受业务预算限制。模型必须支持结构化输出。</small></div>`;
  }
  return `<div class="resGroup"><h2>连接信息</h2>
    ${field('name','供应商名称',null,'maxlength="36" placeholder="列表中显示的名称"')}
    ${field('adapter','接口协议',list(adapters,v.adapter),'',!!id)}
    ${field('url','API 地址',null,'readonly')}
    <small>仅使用协议对应的受信任地址。更改协议或地址请添加新连接。</small></div>
   <div class="resGroup"><h2>访问凭据</h2>
    ${field('secret',id?'API Key（选填）':'API Key',null,`type="password" maxlength="512" autocomplete="new-password" placeholder="${!v.enabled?'启用后可更换凭据':id?'留空保留原凭据':'输入模拟值'}"`,!v.enabled)}
    <small>样板请只用模拟值。已保存的密钥不可查看。</small>
    ${id&&v.enabled?notice('更换凭据会影响该连接下的 '+children(id).length+' 个模型，包括运行中的任务。','','warn'):''}
   </div>`;
 }
 function validate(){
  const {v,id,secret}=box,e={};
  if(!v.name.trim())e.name='请填写'+(isModel()?'显示名称。':'供应商名称。');
  else if(Object.entries(st[st.tab]).some(([k,x])=>k!==id&&x.name.toLowerCase()===v.name.trim().toLowerCase()))e.name='名称已被使用，请更换名称。';
  if(isModel()){
   if(!/^[a-zA-Z0-9_./:-]{1,96}$/.test(v.model.trim()))e.model='请填写模型 ID，仅支持字母、数字和 _ . / : -。';
   for(const [k,n] of [['output',65536],['timeout',600]]){
    if(!/^\d+$/.test(v[k])||Number(v[k])<1||Number(v[k])>n)e[k]='请输入 1 至 '+n+' 的整数。';
   }
  }else if(!id&&!secret)e.secret='请填写新连接的 API Key。';
  else if(secret&&!/^[!-~]+$/.test(secret))e.secret='请使用不含空格的可见英文字符。';
  box.errors=e;
  return Object.keys(e)[0];
 }
 function result(){
  const {result,problem,busy,unknown,conflict}=box;
  if(unknown)return notice(busy?'正在核对保存结果…':'保存回执未收到。先核对结果，不会再次提交。','','warn');
  if(conflict)return notice('配置修订已变化，请重新读取后再核对。当前输入不会覆盖新版本。','','warn');
  if(busy)return notice(busy+'…');
  if(problem)return notice(problem,'','warn');
  if(result==='ok')return notice('模拟测试通过，5 分钟内有效。当前模型分配未更改。','','good');
  if(result==='changed')return notice('参数已改变，请重新测试当前配置。','','warn');
  if(result==='expired')return notice('测试已过期，请重新测试。','','warn');
  return '';
 }
 function footer(){
  const {mode,id,v,confirm,busy,unknown,conflict,result}=box;
  const btn=(key,label,cls='primary',off=false)=>rbtn(key,label,cls,disable(off||busy));
  if(confirm)return btn('resume','继续编辑','aux')+btn('discard','放弃输入','redBtn');
  const cancel=btn('close',mode==='edit'&&!locked(id)?'取消':'关闭','aux');
  if(unknown)return cancel+btn('verify','核对保存结果');
  if(conflict)return cancel+btn('reload','重新读取');
  if(mode==='usage')return cancel+(!isModel()&&children(id).length?btn('linked','查看关联模型'):'');
  if(mode==='status'&&v.enabled&&blocked(id).length)return cancel+btn('linked',isModel()?'查看分配':'查看模型');
  if(mode==='edit'&&locked(id))return cancel+btn('copy','复制为新模型');
  if(unavailable())return cancel+btn('supplier','查看供应商');
  if(mode==='test')return cancel+btn('probe',busy?'测试中…':result==='ok'?'重新测试':'开始测试');
  if(mode==='status')return cancel+(v.enabled?btn('save',busy?'停用中…':'确认停用','redBtn'):btn('activate',busy?'验证中…':'测试并启用'));
  const ready=result==='ok'||!v.enabled;
  const probe=v.enabled?btn('probe',busy==='测试中'?'测试中…':ready?'重新测试':'测试连接',ready?'aux':'primary'):'';
  return cancel+probe+btn('save',busy==='保存中'?'保存中…':id?'保存更改':'保存并启用',ready?'primary':'aux',!ready);
 }
 function body(){
  const {mode,v,id,confirm}=box;
  if(confirm)return '<p>仅放弃本次表单输入。已保存的资源与本次暂存的模型分配都会保留。</p>';
  if(mode==='usage'||mode==='status'&&v.enabled&&blocked(id).length)return usage(mode==='status');
  const top=mode==='edit'?form():`<h3>${esc(v.name)}</h3><p class="resMeta">${esc(v.model||v.url)}</p>`;
  if(mode==='edit'&&locked(id))return top;
  if(unavailable())return top+notice(v.provider?'请先启用关联的供应商，再测试或启用模型。':'暂无启用的供应商。请先添加或启用供应商。','','warn');
  if(mode==='status'&&v.enabled)return top+'<p>停用后不能用于新分配。已受理的执行仍使用原设置，历史记录保留。</p>'+result();
  if(mode==='edit'&&!v.enabled)return top+notice('仅保存停用状态下的更改。启用前仍需测试。')+result();
  return top+`<div class="resGroup"><h2>连接测试</h2>
   <small>${isModel()?'使用固定样例核验'+(v.image?'图片输入与':'')+'结构化输出，正式测试可能产生少量费用。':'仅检查连接与授权。'}不发送教材或学生数据。本次为本地模拟。</small>
   ${mode==='status'?'<p>验证通过后启用，不会自动改变业务分配。</p>':''}
   <div id="resResult">${result()}</div></div>`;
 }
 function show(focus='',bottom=false){
  const scroll=layer.querySelector('.modalBody')?.scrollTop||0;
  const name=title();
  const short=box.confirm||(box.mode==='status'&&box.v.enabled&&!blocked(box.id).length);
  appRoot.inert=true;$('#review').inert=true;layer.hidden=false;
  layer.className=short?'resource':'drawer resource';
  layer.innerHTML=`<section role="dialog" aria-modal="true" aria-label="${esc(name)}">
   <div class="modalTitle"><h2>${name}</h2>${rbtn('close',icon('x'),'closeX','aria-label="关闭" '+disable(box.busy))}</div>
   <div class="modalBody" tabindex="-1">${body()}</div>
   <div class="modalFoot">${footer()}</div></section>`;
  if($('#res-secret'))$('#res-secret').value=box.secret;
  const area=layer.querySelector('.modalBody');
  area.scrollTop=bottom?area.scrollHeight:scroll;
  const el=(focus&&$('#res-'+focus))||layer.querySelector('.modalFoot button:not(:disabled)')||area;
  el.focus({preventScroll:true});
  if(focus)el.scrollIntoView({block:'nearest'});
 }
 function change(ev){
  const el=ev.target,k=el.dataset.resource;
  if(!box||!k||box.busy||!el.isConnected||el.readOnly||el.disabled)return;
  if(k==='secret')box.secret=el.value;
  else box.v[k]=k==='image'?el.value==='true':el.value;
  if(k==='adapter')box.v.url=endpoints[el.value];
  if(k==='provider')box.v.thinking='provider_default';
  if(box.result==='ok'){box.result='changed';clearTimeout(expiryTimer)}
  box.problem='';
  if(box.errors[k]){
   validate();
   $('#resErr-'+k).textContent=box.errors[k]||'';
   el.setAttribute('aria-invalid',String(!!box.errors[k]));
  }
  if(el.tagName==='SELECT'){show(k);return}
  if($('#resResult'))$('#resResult').innerHTML=result();
  layer.querySelector('.modalFoot').innerHTML=footer();
 }
 document.addEventListener('input',ev=>{if(ev.target.tagName==='INPUT')change(ev)});
 document.addEventListener('change',ev=>{if(ev.target.tagName==='SELECT')change(ev)});


 function passed(){
  box.result='ok';box.until=Date.now()+300000;
  clearTimeout(expiryTimer);
  expiryTimer=setTimeout(()=>{
   if(!box||box.result!=='ok')return;
   box.result='expired';show('',true);
  },300000);
 }
 function save(){
  const {mode,id,v,secret}=box;
  const k=id||'local'+(++serial);
  const obj={...v,name:v.name.trim()};
  if(mode==='status')obj.enabled=!v.enabled;
  if(isModel()){
   obj.output=Number(v.output);obj.timeout=Number(v.timeout);obj.model=v.model.trim();
  }else if(id&&secret)obj.generation++;
  const verb=mode==='status'?(obj.enabled?'启用':'停用'):id?'更新':'添加';
  const msg=verb+kind()+' · '+obj.name;
  const detail=isModel()?(st.providers[obj.provider].name+' · '+obj.model+' · '+modes[obj.thinking]):('凭据 v'+obj.generation+(secret&&id?' · 已更换':''));
  end(false);st[st.tab][k]=obj;
  recordChange(msg,detail);
  if(!id){
   st.filters[st.tab]=blank();st.pages[st.tab]=1;st.pos[st.tab]=0;
   st[st.tab]=Object.fromEntries([[k,obj],...Object.entries(st[st.tab])]);
  }
  const visible=items(st.tab).some(([key])=>key===k);
  paint(visible?'r:edit:'+k:'r:reset');
  toast('已'+msg+(visible?'':'。当前筛选不包含此项。'));
 }
 function submit(op){
  if(box.busy)return;
  const {mode,id,v}=box;
  if(mode==='edit'){
   const first=validate();
   if(first){show(first);return}
   if(locked(id))return;
  }
  if(unavailable()||mode==='status'&&v.enabled&&blocked(id).length)return;
  if(op==='save'&&mode==='edit'&&v.enabled&&(!box.until||Date.now()>=box.until||box.result!=='ok')){
   box.result='expired';show('',true);return;
  }
  if(st.revision!==box.rev){box.conflict=true;show('',true);return}
  clearTimers();
  box.problem='';box.result='';
  box.busy=op==='save'?(mode==='status'?'停用中':'保存中'):op==='verify'?'核对中':'测试中';
  show('',true);
  testTimer=setTimeout(()=>{
   box.busy='';
   if(st.revision!==box.rev){box.conflict=true;show('',true);return}
   if(op==='probe'){passed();show('',true);return}
   save();
  },420);
 }
 function act(key){
  const [,op,id]=key.split(':');
  if(box?.busy)return;
  if(op==='reset'){
   st.filters[st.tab]=blank();st.pages[st.tab]=1;st.pos[st.tab]=0;
   paint();$('#resSearch').focus();return;
  }
  if(op==='add'){open('edit');return}
  if(['edit','status','test','usage'].includes(op)){open(op,id);return}
  if(!box)return;
  if(op==='close'){close();return}
  if(op==='resume'){box.confirm=false;show();return}
  if(op==='discard'){end();return}
  if(op==='copy'){open('edit',box.id,true);return}
  if(op==='reload'){open('edit',box.id);return}
  if(op==='go'||op==='linked'&&isModel()){
   const target=id||blocked(box.id)[0];
   end(false);jumpStep(target);return;
  }
  if(['link','linked','supplier'].includes(op)){
   const supplier=op==='supplier';
   const only=supplier?box.v.provider:box.id;
   if(dirty()){box.confirm=true;show();return}
   end(false);st.tab=supplier?'providers':'models';
   st.filters[st.tab]={...blank(),only};
   st.pages[st.tab]=1;st.pos[st.tab]=0;paint('r:reset');
   if(op==='link')open('edit',id);
   return;
  }
  if(['probe','save','verify','activate'].includes(op))submit(op);
 }


 function preset(key){
  const p=key.startsWith('provider');
  st.tab=p?'providers':'models';
  const f=st.filters[st.tab];
  if(key.endsWith('Page'))st.pages[st.tab]=2;
  if(key.endsWith('Off'))f.status='off';
  if(key.endsWith('None')&&key!=='usageNone')f.q='旧项目';
  if(key==='modelLong'){
   st.models.flash.name='DeepSeek Flash · 教材解析与学生对话共用的默认模型';
   st.models.flash.model='demo-'.repeat(18)+'202612';
  }
  if(key==='draftBlocked'||key==='modelDraft')st.draft['domain.dependency']='spare';
  if(key==='modelNoSupplier')for(const item of [...Object.values(st.providers),...Object.values(st.models)])item.enabled=false;
  const fixtures={
   providerEdit:['edit','deepseek'],providerAdd:['edit'],providerKey:['edit'],providerInvalid:['edit','zhipu'],providerOffEdit:['edit','archived'],
   providerChanged:['edit','deepseek'],providerDiscard:['edit','deepseek'],modelAdd:['edit'],modelNoSupplier:['edit'],
   modelLocked:['edit','flash'],modelHistory:['edit','retired'],modelDraft:['edit','spare'],modelResponses:['edit','responses'],
   modelConflict:['edit','spare'],modelUnsure:['edit','spare'],usage:['usage','flash'],providerUsage:['usage','deepseek'],usageNone:['usage','spare'],
   modelProbe:['test','flash'],providerProbe:['test','zhipu'],modelTimeout:['test','pro'],modelTruncated:['test','spare'],modelImage:['test','vision'],modelQuota:['test','flash'],
   modelBlocked:['status','flash'],draftBlocked:['status','spare'],providerBlocked:['status','deepseek'],modelEnable:['status','retired'],
   modelDisable:['status','spare'],providerDisable:['status','reserve'],modelMissing:['status','orphan']
  };
  const messages={
   providerInvalid:'授权失败，凭据无效或已过期。请更换凭据后重新测试。',
   modelTimeout:'模型响应超时。请稍后重试，或检查超时设置。',
   modelTruncated:'测试输出被截断。请检查输出上限和模型响应。',
   modelImage:'图片或结构化输出未通过验证。请检查输入能力与模型支持情况。',
   modelQuota:'供应商额度不足。请核对额度后重试。'
  };
  const copy=['modelEdit','modelBad','modelDuplicate','modelReady','modelExpired','modelChanged'].includes(key);
  if(!fixtures[key]&&!copy)return;
  return ()=>{
   if(copy)open('edit','flash',true);else open(...fixtures[key]);
   if(key==='providerKey')box.v.name='教学连接';
   if(key==='providerDiscard'||key==='providerChanged'||key==='providerInvalid')box.secret='demo-local';
   if(key==='providerDiscard'){close();return}
   if(key==='modelBad'){box.v.timeout='601';box.v.output='0'}
   if(key==='modelDuplicate')box.v.name=st.models.flash.name;
   if(['providerKey','modelBad','modelDuplicate'].includes(key)){show(validate());return}
   if(key==='modelChanged'){box.v.output='2048';box.result='changed'}
   if(key==='modelExpired')box.result='expired';
   if(key==='modelReady')passed();
   if(key==='modelConflict'||key==='modelUnsure'){
    box.v.name='Flash · 短答调整';box.conflict=key==='modelConflict';box.unknown=!box.conflict;
   }
   box.problem=messages[key];
   if(box.problem||box.result||box.secret||box.conflict||box.unknown)show('',true);
  };
 }
 return {groups,reset,panel,preset,act,close,opened:()=>!!box,dirty,count:id=>items(id).length};
})();

