(() => {
// 仅加载本机留档。交互状态只存在于这次预览的内存中。
const images = {domain:'m1-ui1/07-domain',bank:'m1-ui1/08-bank',waiting:'m1-ui1/24-filter',tall:'m1-ui1/18-bank-port',space:'m1-ui1/16-spaces',model:'mm-copy'};
const url = k=>'../../../../../../output/playwright/'+images[k]+'.png';
const samples={
  bank:{name:'课程题库',code:'A45',presets:{waiting:'待核验原图',try:'筛选与分页',menu:'更多操作',retire:'停用确认',none:'无匹配结果'},
    cue:'试试「待核验」、页码排序和行尾「更多」。交互时按 13 道可核对的题重新计数，重置条件后仍保留这组试用数据。',
    text:'快捷筛选和状态下拉共用一个值，先按其他条件统计各状态，再决定显示哪些题。查看、核验或完善留在行内，停用收进更多。不同筛选不共享页码。'},
  domain:{name:'领域管理',code:'A04 / A05',presets:{create:'新建领域',error:'名称未填写',pending:'保存结果未知',empty:'首次为空'},
    cue:'按名称或短 ID 即时查找。点「新建领域」，试试名称留空、填写备注、取消和保存。',
    text:'即时筛选不额外放搜索按钮。短表单使用居中对话框，标签紧跟字段，选填项与计数就近显示。提交结果未知时，先查询原请求，避免重复新建。'},
  space:{name:'学习空间',code:'A63',presets:{editing:'输入尚未提交',loading:'搜索中',none:'无匹配结果',failed:'查询失败'},
    cue:'输入「测试学生」后先看原列表，再按回车。试试「查询失败」和重试，留意已应用条件。',
    text:'服务端搜索需显式提交。输入与已用条件不同时标出结果对应的搜索词。保留账号辅助分辨同名学生。无匹配、加载和失败使用不同的提示及操作。'},
  model:{name:'AI 模型管理',code:'A77',presets:{bad:'参数不合法',testing:'正在测试',failed:'测试未通过',ready:'测试通过',expired:'凭证已过期'},
    cue:'模拟连接测试不调用模型。试试超时填 601，改回 160 后测试，再改一次参数查看保存按钮。',
    text:'长配置放在侧边抽屉。名称和模型 ID、能力与推理、请求限制分组展示。测试前说明限制，测试后明确有效期。更改设置要重新测试，保存并启用不改变业务分配。'}
};
const size={desk:[1366,768],wide:[1024,768],tall:[768,1024],large:[1440,940]};
const $=id=>document.getElementById(id);
const esc=v=>String(v).replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]));
const raw=new URLSearchParams(location.search).has('raw');
const tones={'已核验':'positive','待核验':'warning','待完善':'fix','已停用':'neutral'};
const statuses=['全部题目','待核验','待完善','已核验','已停用'];
const bankRows=rows.concat([
  ['求长颈鹿一天的饮水量','整题','解答题','分数除法（三）',8],
  ['求八折衣服的原价','整题 · 含原图','解答题','分数除法（三）',8],
  ['画算巧克力1/2平均分3份','整题 · 含原图','解答题','分数除法（一）',3],
  ['画涂表示4/7的一半和再等份','2 个小问 · 含原图','解答题','分数除法（一）',3],
  ['求宇宙飞船每秒约运行多少千米','整题 · 含原图','解答题','整理与复习',10],
  ['4张饼按不同份数平均分','4 个小问 · 含原图','填空题','分数除法（二）',4]
]).map(([name,detail,type,chapter,page],id)=>({id,name,detail,type,chapter,page,origin:page?'教材原题':'系统生成',status:page?'待核验':'已核验'}));
const people=[
  ['题型验收学生','qt-3e4aade892274d','暂无学习记录'],
  ['测试学生','e02-review-student','2026/12/27 08:55'],
  ['错题本验收学生','m1-nb-54db32661e8abbf8','2026/12/27 05:25'],
  ['题型验收学生','qt-f9db899cbf994b','暂无学习记录'],
  ['题型验收学生','qt-fd295719f80646','暂无学习记录'],
  ['题型验收学生','qt-ebbf520197ae44','暂无学习记录']
];
const defaultParams={name:'DeepSeek Flash · 副本',provider:'DeepSeek',model:'deepseek-flash',thinking:'关闭',input:'文字和图片',tokens:'65536',timeout:'160'};
let scene,device,mode,preset,full=false,capacity=10,timer,toastTimer,ticketTimer,local;
function init(){
  clearTimeout(timer);clearTimeout(ticketTimer);
  local={page:1,trial:false,status:0,sort:0,retired:new Set(),menu:null,dialog:'',busy:false,
    chapter:'',type:'',origin:'',q:'',used:'',fetch:'',domainName:'',memo:'',invalid:false,noDomains:false,pending:false,retry:false,
    params:{...defaultParams},test:'',drawer:true,dirty:false,discard:false,checked:false};
  const a=local;
  if(scene==='bank'){
    a.trial=!['base','waiting'].includes(preset);
    if(preset==='waiting')a.status=1;
    if(preset==='menu')a.menu=0;
    if(preset==='retire'){a.index=0;a.dialog='retire'}
    if(preset==='none')a.q='未匹配的题名';
  }
  if(scene==='domain'){
    a.noDomains=preset==='empty';
    if(['create','error','pending'].includes(preset))a.dialog='create';
    if(preset==='error')a.invalid=true;
    if(preset==='pending'){a.pending=true;a.domainName='小学科学';a.memo='六年级上册'}
  }
  if(scene==='space'){
    if(preset!=='base')a.q=preset==='none'?'未匹配的名字':'测试学生';
    if(preset==='none')a.used=a.q;
    if(['loading','failed'].includes(preset))a.fetch=preset;
  }
  if(scene==='model'){
    if(preset==='bad'){a.params.timeout='601';a.checked=true}
    if(preset!=='base')a.test=preset;
    if(a.test==='ready')expireTicket();
  }
}
function btn(action,label,cls='',extra=''){
  return `<button type="button" class="${cls}" data-act="${action}" ${extra}>${label}</button>`;
}
function options(items,current){
  return items.map(x=>{const [v,label]=Array.isArray(x)?x:[x,x];return `<option value="${esc(v)}" ${String(current)===String(v)?'selected':''}>${esc(label)}</option>`}).join('');
}
function select(id,label,items,value,extra=''){
  return `<span class="selectBox"><select id="${id}" aria-label="${label}" ${extra}>${options(items,value)}</select>${icon('chevron-down',15)}</span>`;
}
function query(label){
  return `<div class="field searchBox">${icon('search',16)}<input id="query" type="search" placeholder="${label}" aria-label="${label}" value="${esc(local.q)}" autocomplete="off" ${local.fetch==='loading'?'disabled':''}></div>`;
}
function hint(msg,kind='info'){
  return `<div class="alert ${kind}" role="${kind==='error'?'alert':'status'}">${msg}</div>`;
}
function empty(title,explain,action='',style=''){
  return `<div class="emptyBox ${style}" role="status">${icon(style==='problem'?'panels-top-left':'search',26)}<b>${title}</b><span>${explain}</span>${action}</div>`;
}
function pager(n){
  const last=Math.max(1,Math.ceil(n/capacity)),p=local.page=Math.min(last,Math.max(1,local.page));
  return `<div class="pager" data-end="${last}" role="navigation" aria-label="表格分页">
    <span aria-live="polite">共 ${n} 条</span>${select('count','每页条数',[10,20,50,100].map(v=>[v,v+' 条/页']),capacity)}
    ${btn('prev',icon('chevron-left',16),'','aria-label="上一页" '+(p===1?'disabled':''))}
    ${Array.from({length:last},(_,i)=>btn('page-'+(i+1),i+1,'',p===i+1?'aria-current="page"':'')).join('')}
    ${btn('next',icon('chevron-right',16),'','aria-label="下一页" '+(p===last?'disabled':''))}
    <label>前往 <input aria-label="跳转页码" id="jump" type="number" min="1" max="${last}" value="${p}" ${last===1?'disabled':''}> 页</label></div>`;
}
function paged(list){
  local.page=Math.min(local.page,Math.max(1,Math.ceil(list.length/capacity)));
  return list.slice((local.page-1)*capacity,local.page*capacity);
}
function header(){
  const isBank=scene==='bank';
  const nav=items=>items.map(([glyph,label])=>`<div class="item ${samples[scene].name===label?'active':''}">${icon(glyph)}${label}</div>`).join('');
  const trail=isBank?['领域管理','小学数学','小学数学 · 分数除法','课程题库']:[samples[scene].name];
  return `<aside><div class="brand">${brand}DeerMind</div>${isBank?`<div class="course">${icon('book-marked')}小学数学 · 分数除法</div>${nav(courseItems)}<hr>`:''}${nav(globalItems)}</aside>
    <div class="space"><div class="top"><span class="toggleNav">${icon(device==='desk'||device==='large'?'panel-left-close':'panel-left')}</span>
    <div class="path">${trail.map(x=>`<span>${x}</span>`).join(icon('chevron-right',14))}</div>
    <div class="admin">${icon('user-round',16)}管理员</div></div>`;
}
function bank(){
  const a=local, state=r=>a.retired.has(r.id)?'已停用':r.status;
  const filtered=bankRows.filter(r=>['type','chapter','origin'].every(k=>!a[k]||r[k]===a[k])&&r.name.includes(a.q.trim()));
  const counts=a.trial?statuses.map((x,i)=>!i?filtered.length:filtered.filter(r=>state(r)===x).length):[78,35,3,40,0];
  const matches=filtered.filter(r=>a.status===0||state(r)===statuses[a.status]);
  if(a.sort)matches.sort((x,y)=>!x.page||!y.page?Number(!x.page)-Number(!y.page):a.sort*(x.page-y.page));
  const data=a.trial?paged(matches):matches.slice(0,a.status?8:7);
  const filter=(id,name,list)=>select(id,name,[['','全部'+name],...list],a[id]);
  const direction=a.sort===1?'升序':a.sort===-1?'降序':'未排序';
  const sort=btn('sort',`页码 ${a.sort?(a.sort===1?'↑':'↓'):icon('arrow-up-down',14)}`,'sortBtn',`aria-label="页码${direction}，切换排序"`);
  const list=data.map(r=>{
    const fig=r.detail.includes('含原图'),s=state(r),isStopped=s==='已停用';
    const page=r.page?btn('sample','第 '+r.page+' 页','link'):'—';
    return `<div class="bankRow" data-row="${r.id}">
      <div class="object"><span class="docIcon ${fig?'figure':''}">${icon(fig?'shapes':'file-text')}</span><div><b>${r.name}</b>
      <small>${r.detail}<span class="metaType"> · ${r.type}</span></small><div class="metaMore">${[r.chapter,r.origin,r.page?page:null].filter(Boolean).join(' · ')}</div></div></div>
      <span class="type">${r.type}</span><span class="chapter">${r.chapter||'—'}</span><span class="source">${r.origin}</span><span class="pageno">${page}</span>
      <span>${tag(s,tones[s])}</span>
      <span class="rowTools">${btn('sample',s==='待核验'?'核验':'查看','link',`id="main-${r.id}"`)}
      ${isStopped?'':btn('more-'+r.id,icon('ellipsis'),'kebab',`aria-label="${r.name}的更多操作" aria-expanded="${a.menu===r.id}" id="more-${r.id}"`)}</span>
      ${a.menu===r.id?`<div class="popover">${s==='待核验'?btn('sample','修订题目'):''}${btn('retire-'+r.id,'停用','danger')}</div>`:''}</div>`;
  }).join('');
  return `<div class="sheet bank">
    <div class="bankHead"><div class="states" role="group" aria-label="按状态筛选">
    ${statuses.map((x,i)=>btn('status-'+i,`${x}<small>${counts[i]}</small>`,'',`aria-pressed="${a.status===i}"`)).join('')}</div>
    ${btn('sample','归属审核','aux')}</div>
    <div class="filters">${query('搜索题名或题干')}${filter('chapter','章节',['分数除法（一）','分数除法（二）','分数除法（三）','整理与复习'])}
    ${filter('origin','来源',['教材原题','系统生成','手工录入'])}${filter('type','题型',['选择题','判断题','填空题','解答题'])}
    ${select('state','状态',statuses.map((v,i)=>[i,i?v:'全部状态']),a.status)}
    ${btn('reset','重置','link')}${btn('sample',icon('plus',16)+'手工录题','primary')}</div>
    ${a.trial?'<div class="sampleNote">本地试用 · 仅按留档中可核对的 13 道题统计</div>':''}
    <div class="bankRow heading"><span>题目名称<span class="sortPage">${sort}</span></span><span class="type">题型</span><span class="chapter">所属章节</span><span class="source">来源</span><span class="pageno">${sort}</span><span>状态</span><span>操作</span></div>
    ${list||empty('没有符合条件的题目','可更改搜索词，或清除当前筛选。',btn('reset','重置筛选','aux'))}
    ${a.trial?pager(matches.length):btn('trial','试用分页与筛选 · 13 道留档题','enterTrial link')}</div>`;
}

function domain(){
  const a=local,visible=!a.noDomains&&('小学数学 e8b1eba0'.includes(a.q.trim().toLowerCase()));
  return `<div class="sheet">
    <div class="finder"><label for="query">查找领域</label>${query('搜索领域名称或 ID')}${btn('create',a.pending?'核对保存结果':icon('plus',16)+'新建领域','primary')}</div>
    <div class="domainRow heading"><span>领域 ID</span><span>领域名称</span><span>创建时间</span><span>备注</span><span>操作</span></div>
    ${visible?`<div class="domainRow"><span class="shortId">e8b1eba0 ${btn('sample','<svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor"><rect x="6" y="6" width="8" height="9" rx="1"/><path d="M4 11H2V1h9v3"/></svg>','','aria-label="复制完整领域 ID"')}</span>${btn('sample','小学数学','link')}<span>2026/12/22 18:43:52</span><span>六年级上册</span>${btn('sample','删除','danger')}</div>`:
      a.noDomains?empty('还没有领域','使用右上角的「新建领域」添加第一个领域。'):empty('没有匹配的领域','换个名称或 ID 试试。',btn('reset','清空搜索','aux'))}
    ${pager(visible?1:0)}</div>`;
}
function createForm(){
  const a=local,locked=a.pending||a.busy;
  const disabled=locked?'disabled':'';
  return `<div class="dialogHeading"><h1>新建领域</h1></div>
    <div class="fields">
      ${a.pending?hint(a.retry?'暂未查到保存记录，可用原请求重试。':'尚未确认保存结果。请先查询，避免重复创建。','warn'):''}
      <label>领域名称<span class="required">必填</span>
        <input id="domainName" placeholder="例如，小学科学" autocomplete="off" value="${esc(a.domainName)}" aria-describedby="nameError" aria-invalid="${a.invalid}" ${disabled}></label>
      <div class="errorText" id="nameError" role="alert">${a.invalid?'请填写领域名称。':''}</div>
      <label>备注<span class="optional">选填</span><textarea id="memo" maxlength="500" rows="3" placeholder="可记录适用年级或其他补充信息" ${disabled}>${esc(a.memo)}</textarea></label>
      <div class="charCount" id="memoCount">${a.memo.length} / 500</div>
    </div>
    <div class="actions">${btn('close',a.pending?'关闭':'取消','aux',a.busy?'disabled':'')}
      ${a.pending?btn('lookup','查询保存结果',a.retry?'aux':'primary')+(a.retry?btn('saveDomain','用原请求重试','primary'):'')
        :btn('saveDomain',a.busy?'保存中…':'保存领域','primary',a.busy||!a.domainName.trim()?'disabled':'')}</div>`;
}
function space(){
  const a=local;
  const found=people.filter(([n,account])=>(n+account+'第一单元 分数除法').includes(a.used));
  const wait=a.fetch==='loading';
  const msg=a.used?'「'+esc(a.used)+'」':'全部空间';
  const body=wait?`<div class="loading" role="status"><b>正在搜索「${esc(a.q)}」…</b><i></i><i></i><i></i></div>`
    :a.fetch==='failed'?empty('未能读取学习空间','已保留本次搜索条件，请稍后重试。',btn('submit','重试','aux'),'problem')
    :(paged(found).map(([name,id,time])=>`<div class="studentRow"><div>${btn('sample',name,'link')}<small>${id}</small></div><span>第一单元 分数除法</span><div>第一单元 · 分数除法<small>课程 v1 · 目标 v1</small></div><span>${time}</span></div>`).join('')||empty('没有找到相关学习空间','请核对学生姓名、账号、教材或目标。',btn('reset','清空搜索','aux')))+pager(found.length);
  return `<div class="sheet">
    <div class="finder"><label for="query">查找空间</label>${query('学生姓名、账号、空间名称、教材或目标')}
      ${btn('reset','重置','link',wait?'disabled':'')}${btn('submit',wait?'搜索中…':'搜索','primary',wait?'disabled':'')}</div>
    <div class="applied" id="applied" role="status" ${a.q.trim()===a.used||a.fetch?'hidden':''}>尚未提交，当前结果仍对应${msg}。</div>
    <div aria-busy="${wait}"><div class="studentRow heading"><span>学生</span><span>教材</span><span>学习目标</span><span>最近学习</span></div>${body}</div></div>`;
}
function modelList(){
  return `<div class="sheet modelHome">
    <div class="modelTabs"><span>模型分配</span><b>模型列表</b><span>供应商</span></div>
    <div class="finder">${field('搜索模型名称或模型 ID',true)}${field('全部状态')}<span class="link">重置</span>${btn('copyModel','复制为新模型','primary')}</div>
    <div class="modelRow heading"><span>模型 / 模型 ID</span><span>供应商</span><span>输入能力</span><span>推理强度</span><span>操作</span></div>
    <div class="modelRow"><div><b>DeepSeek Flash</b><small>deepseek-flash</small></div><span>DeepSeek</span><span>文字和图片</span><span>关闭</span>${btn('copyModel','复制','link')}</div>
    ${pager(1)}</div>`;
}
function paramErrors(){
  const p=local.params,errors={};
  if(!p.name.trim())errors.name='请填写显示名称。';
  if(!p.model.trim())errors.model='请填写模型 ID。';
  for(const [k,n] of [['timeout',600],['tokens',65536]]){
    if(!/^[0-9]+$/.test(p[k])||Number(p[k])<1||Number(p[k])>n)errors[k]=`请输入 1 至 ${n} 的整数。`;
  }
  return errors;
}
function modelPanel(){
  const a=local,p=a.params,doing=a.test==='testing',valid=a.test==='ready';
  const errors=a.checked?paramErrors():{};
  const fieldOf=(key,label,items,extra='')=>`<div class="param"><label for="${key}">${label}</label>
    ${items?select(key,label,items,p[key],doing?'disabled':''):`<input id="${key}" value="${esc(p[key])}" ${extra} aria-invalid="${!!errors[key]}" aria-describedby="err-${key}" ${doing?'disabled':''}>`}
    <div class="errorText" id="err-${key}">${errors[key]||''}</div></div>`;
  return `<div class="dialogHeading"><h1>复制为新模型</h1>${btn('close',icon('x'),'closeIcon','aria-label="关闭配置" '+(doing?'disabled':''))}</div>
    <div class="fields">
      <div class="formGroup"><h2>模型信息</h2>
        ${fieldOf('name','显示名称',null,'maxlength="36"')}
        ${fieldOf('provider','供应商',['DeepSeek'])}${fieldOf('model','模型 ID',null,'maxlength="96"')}</div>
      <div class="formGroup"><h2>调用设置</h2>
        <div class="paramPair">${fieldOf('thinking','推理强度',['关闭','供应商默认','高'])}${fieldOf('input','输入能力',['仅文字','文字和图片'])}
        ${fieldOf('tokens','输出上限（Token）',null,'inputmode="numeric"')}${fieldOf('timeout','超时（秒）',null,'inputmode="numeric"')}</div>
        <small>实际执行仍受业务预算限制。模型必须支持结构化输出。</small></div>
      <div class="formGroup"><h2>连接测试</h2>
        <small>正式测试使用固定样例，可能产生少量费用，不发送业务数据。此处只做本地模拟。</small>
        <div id="testNotice">${testNotice()}</div></div>
    </div>
    <div class="actions">${btn('close','取消','aux',doing?'disabled':'')}
      ${btn('test',doing?'测试中…':valid?'重新测试':'测试连接',valid?'aux':'primary',doing?'disabled':'')}
      ${btn('enable','保存并启用',valid?'primary':'aux',valid?'':'disabled aria-describedby="testNotice"')}</div>`;
}
function testNotice(){
  const s=local.test;
  if(s==='ready')return hint('模拟测试通过，5 分钟内有效。启用后不改变当前模型分配。','success');
  if(s==='expired')return hint('测试结果已过期，请重新测试。','warn');
  if(s==='failed')return hint('模拟测试未通过。请核对模型 ID 和供应商后重新测试。','error');
  if(s==='testing')return hint('正在模拟测试，完成前请保留当前窗口。');
  if(s==='changed')return hint('设置已更改，请重新测试后再保存。','warn');
  return hint('测试通过后才能保存并启用。');
}
function dialog(){
  const a=local;
  if(a.discard)return confirmBox('放弃本次修改？','尚未保存的内容将丢失。','继续编辑','放弃修改','discard');
  if(a.dialog==='retire')return confirmBox('停用这道题？',`<b>${bankRows[a.index].name}</b><p>新活动将无法选用这道题。历史作答仍可回看。</p>`,'取消','确认停用','stop');
  if(a.dialog==='create')return `<section class="sheet modal" role="dialog" aria-label="新建领域" aria-modal="true">${createForm()}</section>`;
  if(scene==='model'&&a.drawer)return `<section class="drawer" role="dialog" aria-label="复制为新模型" aria-modal="true">${modelPanel()}</section>`;
  return '';
}
function confirmBox(title,body,cancel,submit,action){
  return `<section class="sheet modal confirmBox" role="alertdialog" aria-label="${title}" aria-modal="true"><div class="dialogHeading"><h1>${title}</h1></div><div class="fields">${body}</div><div class="actions">${btn('close',cancel,'aux')}${btn(action,submit,'redBtn')}</div></section>`;
}

function focus(which){
  const el=document.querySelector('#frame '+which);
  if(el&&el.getClientRects().length)el.focus({preventScroll:true});
}
function toast(message){
  if(!$('toast'))return;
  $('toast').textContent=message;
  clearTimeout(toastTimer);
  toastTimer=setTimeout(()=>{if($('toast'))$('toast').textContent=''},2300);
}
function paint(target='',resetScroll=false){
  if(!$('frame'))return;
  const a=local,top=resetScroll?0:document.querySelector('.workArea')?.scrollTop||0;
  const formScroll=document.querySelector('#frame .drawer .fields')?.scrollTop||0;
  const content={bank,domain,space,model:modelList}[scene]();
  const dialogHTML=dialog();
  $('frame').innerHTML=`<div class="appShell" ${dialogHTML?'inert':''}>${header()}<div class="workArea">${content}</div></div></div>
   ${dialogHTML?`<div class="veil">${dialogHTML}</div>`:''}<div id="toast" role="status"></div>`;
  const work=document.querySelector('.workArea');
  work.scrollTop=top;
  const drawer=document.querySelector('.drawer .fields');
  if(drawer)drawer.scrollTop=formScroll;
  if(a.menu!==null){
    const pop=document.querySelector('.popover');
    if(pop&&pop.getBoundingClientRect().bottom>work.getBoundingClientRect().bottom-3)pop.classList.add('above');
  }
  if(target)focus(target);
  else if(a.discard||a.dialog==='retire')focus('[data-act=close]');
  else if(a.dialog==='create')focus(a.pending?'[data-act=lookup]':'#domainName');
  else if(a.menu!==null)focus('.popover button');
  else if(drawer)focus('.closeIcon');
  const trial=scene==='bank'&&a.trial;
  $('message').textContent=`${samples[scene].code}　${samples[scene].name}　${trial?'试用 13 道留档题':preset!=='base'&&preset!=='waiting'?'模拟状态 · 不写入数据':'建议稿 · 可试用组件'}${mode==='compare'?'　调整前为留档快照':''}`;
}
function bankFilter(){
  local.trial=true;local.page=1;local.menu=null;
}
function submitSearch(){
  if(local.fetch==='loading')return;
  local.fetch='loading';local.page=1;paint('',true);
  clearTimeout(timer);
  timer=setTimeout(()=>{
    local.fetch='';local.used=local.q.trim();paint('#query',true);
  },500);
}
function closePanel(force=false){
  const a=local;
  if(a.busy||a.test==='testing')return;
  if(a.discard&&!force){a.discard=false;paint();return}
  if(a.dirty&&!force&&!a.pending){a.discard=true;paint();return}
  const was=a.dialog;
  a.discard=false;a.dirty=false;a.drawer=false;a.dialog='';a.test='';
  if(force){a.pending=false;a.retry=false}
  clearTimeout(ticketTimer);
  paint(was==='retire'?`#more-${a.index}`:was==='create'?'[data-act=create]':'[data-act=copyModel]');
}
function expireTicket(){
  clearTimeout(ticketTimer);
  ticketTimer=setTimeout(()=>{
    if(local.test==='ready'){local.test='expired';paint('[data-act=test]')}
  },300000);
}
function simulateTest(){
  const a=local;
  a.checked=true;
  const key=Object.keys(paramErrors())[0];
  if(key){
    a.test='bad';paint('#'+key);
    $(key).scrollIntoView({block:'nearest'});return;
  }
  clearTimeout(ticketTimer);
  a.test='testing';paint();
  timer=setTimeout(()=>{
    a.test='ready';paint('[data-act=enable]');expireTicket();
    $('testNotice')?.scrollIntoView({block:'nearest'});
  },800);
}
function action(v){
  const a=local;
  if(v==='sample'){toast('此处仅展示样式，不执行这项业务操作。');return}
  if(v==='trial'){bankFilter();paint('',true);return}
  if(v.startsWith('status-')){
    bankFilter();a.status=Number(v.slice(7));paint(`[data-act="${v}"]`,true);return;
  }
  if(v.startsWith('page-')||v==='prev'||v==='next'){
    a.page=v.startsWith('page-')?Number(v.slice(5)):a.page+(v==='next'?1:-1);paint('',true);focus('.pager [aria-current]');return;
  }
  if(v.startsWith('more-')){
    const id=Number(v.slice(5));a.menu=a.menu===id?null:id;paint(a.menu===null?'#more-'+id:'');return;
  }
  if(v.startsWith('retire-')){
    a.index=Number(v.slice(7));a.menu=null;a.dialog='retire';paint();return;
  }
  switch(v){
    case 'stop':
      a.retired.add(a.index);a.dialog='';a.trial=true;
      paint();focus(document.getElementById('main-'+a.index)?'#main-'+a.index:'.bankRow .link');
      toast('已模拟停用，仅对本次试用有效。');break;
    case 'reset':
      a.used=a.q=a.origin=a.chapter=a.type=a.fetch='';a.sort=a.status=0;
      if(scene==='bank')bankFilter();
      paint('#query',true);break;
    case 'sort':
      bankFilter();a.sort=({0:1,1:-1,'-1':0})[a.sort];paint(device==='tall'?'.sortPage button':'.pageno .sortBtn',true);break;
    case 'submit':submitSearch();break;
    case 'create':
      if(!a.pending)a.memo=a.domainName='';
      a.invalid=false;a.dialog='create';paint();break;
    case 'lookup':
      a.retry=true;paint('[data-act=saveDomain]');break;
    case 'saveDomain':
      if(!a.domainName.trim())return;
      a.busy=true;a.pending=false;paint();
      timer=setTimeout(()=>{a.busy=false;closePanel(true);toast('已模拟保存，领域列表未改动。')},650);break;
    case 'close':closePanel();break;
    case 'discard':closePanel(true);break;
    case 'copyModel':a.params={...defaultParams};a.drawer=true;a.checked=false;paint();break;
    case 'test':simulateTest();break;
    case 'enable':
      if(a.test==='ready'){closePanel(true);toast('模拟保存完成，未修改模型或业务分配。')}break;
  }
}
function setParam(el){
  const a=local;
  a.params[el.id]=el.value;a.dirty=true;
  if(a.test==='ready'||a.test==='expired')a.test='changed';else if(a.test!=='changed')a.test='';
  clearTimeout(ticketTimer);
  if(a.checked&&$('err-'+el.id)){
    const error=paramErrors()[el.id];
    el.setAttribute('aria-invalid',String(!!error));
    $('err-'+el.id).textContent=error||'';
  }
  $('testNotice').innerHTML=testNotice();
  const test=document.querySelector('[data-act=test]'),save=document.querySelector('[data-act=enable]');
  test.className='primary';test.textContent='测试连接';save.className='aux';save.disabled=true;
  save.setAttribute('aria-describedby','testNotice');
}
function onInput(el){
  const a=local;
  if(el.id==='query'){
    a.q=el.value;
    if(scene==='space'){
      if(a.fetch==='failed'){a.fetch='';paint('#query');return}
      $('applied').hidden=a.q.trim()===a.used;return;
    }
    const cursor=el.selectionStart;
    if(scene==='bank')bankFilter();
    paint('#query',true);$('query').setSelectionRange(cursor,cursor);return;
  }
  if(el.id==='domainName'){
    a.domainName=el.value;a.dirty=true;a.invalid=!a.domainName.trim();
    $('nameError').textContent=a.invalid?'请填写领域名称。':'';
    el.setAttribute('aria-invalid',String(a.invalid));
    document.querySelector('[data-act=saveDomain]').disabled=a.invalid;
  }
  if(el.id==='memo'){a.memo=el.value;a.dirty=true;$('memoCount').textContent=a.memo.length+' / 500'}
  if(el.closest('.drawer')&&el.tagName==='INPUT')setParam(el);
}
$('stage').addEventListener('compositionstart',e=>{e.target.dataset.composing='1'});
$('stage').addEventListener('compositionend',e=>{delete e.target.dataset.composing;onInput(e.target)});
$('stage').addEventListener('input',e=>{if(!e.isComposing&&!e.target.dataset.composing)onInput(e.target)});
$('stage').addEventListener('change',e=>{
  const el=e.target;
  if(el.closest('.drawer')&&el.tagName==='SELECT'){setParam(el);return}
  if(el.id==='count'){capacity=Number(el.value);local.page=1;paint('#count');return}
  if(['state','type','chapter','origin'].includes(el.id)){
    bankFilter();
    if(el.id==='state')local.status=Number(el.value);else local[el.id]=el.value;
    paint('#'+el.id,true);
  }
});
$('stage').addEventListener('click',e=>{
  const b=e.target.closest('button[data-act]');
  if(b)action(b.dataset.act);
  else if(local.menu!==null&&!e.target.closest('.popover')){local.menu=null;document.querySelector('.popover')?.remove();document.querySelector('.kebab[aria-expanded=true]')?.setAttribute('aria-expanded','false')}
});
document.addEventListener('keydown',e=>{
  if(e.isComposing||$('note').open||mode==='before')return;
  const a=local,el=e.target;
  if(e.key==='Enter'&&el.id==='query'&&scene==='space')submitSearch();
  if(e.key==='Enter'&&el.id==='jump'){
    if(!el.checkValidity()||!el.value){el.reportValidity();return}
    action('page-'+el.value);
  }
  const overlay=document.querySelector('#frame .veil');
  if(e.key==='Escape'){
    if(overlay)closePanel();
    else if(a.menu!==null){const id=a.menu;a.menu=null;paint('#more-'+id)}
  }
  if(e.key==='Tab'&&overlay?.contains(el)){
    const controls=[...overlay.querySelectorAll('input,textarea,button,select')].filter(x=>!x.disabled);
    if(el===(e.shiftKey?controls.at(-1):controls[0])){
      e.preventDefault();(e.shiftKey?controls[0]:controls.at(-1))?.focus({preventScroll:true});
    }
  }
});

function original(){
  if(preset==='waiting'&&device==='desk')return 'waiting';
  if(preset!=='base')return '';
  if(scene==='model')return device==='large'?'model':'';
  if(scene==='bank'&&device==='tall')return 'tall';
  return device==='desk'?scene:'';
}
function fit(){
  if(raw)return;
  const stage=$('stage'),[w,h]=size[device], pair=mode==='compare'&&getComputedStyle(stage).flexDirection==='row';
  const limit=pair?(stage.clientWidth-parseFloat(getComputedStyle(stage).columnGap))/2:stage.clientWidth;
  const scale=full?1:Math.min(1,limit/w);
  stage.style.justifyContent=full&&w>limit?'flex-start':'center';
  for(const board of stage.querySelectorAll('.board')){
    board.style.width=w*scale+'px';board.style.height=h*scale+'px';
  }
  if($('frame'))$('frame').style.transform=`scale(${scale})`;
  $('scale').textContent=Math.round(scale*100)+'%';
  $('zoom').textContent=full?'适应宽度':'原尺寸';$('zoom').disabled=!full&&limit>=w;
  $('zoom').setAttribute('aria-pressed',String(full));
}
function render(){
  const data=samples[scene],before=original();
  if(!before)mode='after';
  const [w,h]=size[device];
  $('device').innerHTML=options([...(scene==='model'?[['large','电脑 · 1440 × 940']]:[]),['desk','电脑 · 1366 × 768'],['wide','平板横屏 · 1024 × 768'],['tall','平板竖屏 · 768 × 1024']],device);
  $('preset').innerHTML=options([['base','原始场景'],...Object.entries(data.presets)],preset);
  document.querySelectorAll('[data-scene]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.scene===scene)));
  document.querySelectorAll('[data-mode]').forEach(b=>{b.setAttribute('aria-pressed',String(b.dataset.mode===mode));b.disabled=!before&&b.dataset.mode!=='after'});
  $('topic').textContent=data.name;
  $('detail').textContent=data.text;
  $('takeaway').textContent=mode==='before'?'历史界面截图。切换到调整后可试用组件。':
    ['loading','testing'].includes(preset)?'此状态为静态演示。选「原始场景」可亲自试用完整过程。':data.cue;
  $('message').textContent=`${data.code}　${data.name}　原始截图`;
  const stage=$('stage');
  stage.classList.toggle('comparing',mode==='compare');
  stage.innerHTML=(mode==='compare'?['before','after']:[mode]).map(p=>`<figure class="view" aria-label="${data.name}${p==='before'?'原图':'建议稿'}">
    ${mode==='compare'?`<figcaption>${p==='before'?'调整前 · 原始截图':'调整后 · 可操作样例'}</figcaption>`:''}
    <div class="board">${p==='before'?`<img class="archive" src="${url(before)}" alt="${data.name}原图">`:`<div class="sample layout components ${device} ${['wide','tall'].includes(device)?'tablet':''}" style="width:${w}px;height:${h}px" id="frame"></div>`}</div></figure>`).join('');
  stage.scrollLeft=0;
  init();paint();fit();
  if(!before)$('message').textContent+='　· 无同状态同尺寸原图';
}
function route(s,d,m,p,push=true){
  scene=Object.hasOwn(samples,s)?s:'bank';
  device=Object.hasOwn(size,d)&&(d!=='large'||scene==='model')?d:scene==='model'?'large':'desk';
  preset=Object.hasOwn(samples[scene].presets,p)?p:'base';
  mode=original()&&['before','compare'].includes(m)?m:'after';
  full=false;
  const hash='#'+[scene,device,mode,preset].join('/');
  if(push&&location.hash!==hash)history.pushState(null,'',hash);
  render();
}
function fromHash(){const [s,d,m='compare',p]=location.hash.slice(1).split('/');route(s,d,m,p,false)}
$('pages').onclick=e=>{
  const b=e.target.closest('button');
  if(b)route(b.dataset.scene,['wide','tall'].includes(device)?device:undefined,mode,'base');
};
$('modes').onclick=e=>{
  const b=e.target.closest('button');
  if(b)route(scene,device,b.dataset.mode,preset);
};
$('device').onchange=e=>route(scene,e.target.value,mode,preset);
$('preset').onchange=e=>route(scene,device,mode,e.target.value);
$('zoom').onclick=()=>{full=!full;fit()};
$('close').innerHTML=icon('x');
$('open').onclick=()=>$('note').showModal();
$('close').onclick=()=>$('note').close();
$('note').onclick=e=>{if(e.clientX<$('note').getBoundingClientRect().left&&e.detail)$('note').close()};
document.addEventListener('error',e=>{
  if(e.target instanceof HTMLImageElement)e.target.outerHTML='<div class="missing">缺少本地留档，请打开内含原图的离线单文件。</div>';
},true);
window.addEventListener('resize',fit);
window.addEventListener('popstate',fromHash);
if(raw) document.body.className='bare';
fromHash();
})();
