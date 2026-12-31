// 本地评审数据。登录只接受预设合成账号，密码不落盘。
const demo={name:'study06',pass:'DeerMind-demo-06'};
const entryCases={
 '首次进入 · F01':{
  start:['登录学习空间','已填好演示账号。点登录，阅读测试告知，确认参与后选择目标，创建空间。'],
  checking:['检查登录状态','模拟进入页面时的会话检查。'],
  wrong:['账号或密码错误','账号保留，密码已清空。用「填入示例」再试。'],
  throttle:['尝试过多','模拟服务返回的等待时间，倒计时结束后可重新登录。'],
  unavailable:['连接失败','重新检查仅查询当前会话。'],
  found:['登录回复中断','重新检查时模拟发现已有有效会话，按学生当前条件继续，不重发密码。'],
  busy:['登录服务忙','恢复后需要重新输入密码，不能重发旧密码。'],
  role:['已登录管理员','可以到管理端入口，或先退出再用学生账号。'],
  expired:['登录已过期','不会展示之前的空间内容。']
 },
 '使用确认 · S03':{
  assent:['阅读使用条件','试试返回阅读、确认参与或暂不使用。'],
  declined:['已选择暂不使用','意愿已记录，可返回重新阅读和选择。'],
  guardian:['还需监护确认','本人已确认。第一次检查仍待补齐，第二次模拟管理员已补齐。'],
  verifyGuardian:['监护关系待核实','学生已选择参与。模拟重查后仍需管理员核实关系，学生无法代为确认。'],
  guardianNo:['监护人暂未同意','重查只读取结果，不替监护人改变决定。可退出。'],
  both:['本人和监护均未确认','先完成本人选择，再等待管理员补齐。'],
  conditions:['条件读取失败','重新检查条件，不自动确认。'],
  revised:['使用条件已更新','原决定不沿用。请重新阅读并选择。'],
  consentReceipt:['确认结果未知','查询本次结果，服务端已记录同意。'],
  consentMiss:['未查到暂不使用的结果','先查询，随后用原请求重试，核对仍为暂不使用。'],
  consentDelay:['确认结果核对中','模拟较慢的查询，等待期间不重复提交。'],
  consentError:['确认结果查询失败','保留原请求。重查或重试都沿用原选择。']
 },
 '目标与创建 · S04':{
  choose:['选择学习目标','先选择课程，再浏览学习目标。第一单元可直接创建。'],
  loading:['读取学习目标','只显示读取状态，不提前显示空结果。'],
  noGoals:['暂无目标','刷新查看新发布的目标。'],
  loadError:['目标读取失败','重试后保留课程选择。'],
  long:['25 项学习目标与长标题','向下滚动查看完整名称，加载更多或切换课程。'],
  moreRetry:['更多目标读取失败','首次加载更多失败，保留已读目标。点击重试，查看新一批目标。'],
  changed:['采用版本已更新','创建时发现版本变化，重新选择后才能创建。'],
  exists:['同版空间已存在','另一窗口刚刚创建。再次提交时进入已有空间。'],
  createReceipt:['创建结果未知','先核对原请求，找到已创建的空间。'],
  createMiss:['暂未查到创建结果','用原请求重试，核实只产生一个空间。'],
  createError:['查询创建结果失败','第一次查询失败，第二次查询完成。']
 },
 '空间与账号 · F02':{
  switcher:['我的学习空间','点当前空间继续，或切换到同名另一版本，核对能力、草稿和成就。'],
  home:['最近空间 · 12 项','已评 9 项。在首页写下提问后切换到 9 项空间，再切回。'],
  few:['当前空间 · 9 项','查看本领达标的最高档和获得日期，然后切回 12 项目标。'],
  firstSpace:['多个空间，未选定','没有最近访问记录。选择一个空间进入，或查看可选目标。'],
  onlySpaces:['所有目标均已开通','没有最近空间、所有目标已开通时，直接选已有空间。'],
  hidden:['指定空间不可用','不自动进入其他空间，重新选择。'],
  spaceWait:['读取空间列表','关闭后返回原入口，不让旧请求重新打开弹窗。'],
  spaceError:['读取空间失败','重试当前列表，原空间仍在。'],
  longSpaces:['25 个学习空间','进入前浏览已有空间。加载更多，再查看可选目标，返回检查位置。'],
  spaceMore:['25 个空间与加载失败','进入后首次加载更多失败，重试不重复添加。'],
  longAccount:['从我的账号切换空间','在我的账号中打开空间列表，追加两批再切空间。'],
  openReceipt:['切换结果未知','关闭后仍停在原空间。再打开只核对原请求。'],
  account:['我的账号','切换空间或退出。可先写草稿核对退出提示。'],
  offline:['连接中断','保留原内容和未发送提问。第一次重连失败，再次恢复，不自动发送。'],
  local:['暂存不可用','待核对内容只能留在本页，刷新可能丢失。'],
  signUnknown:['退出结果未知','先遮住学习内容，重查仍登录，再次退出。'],
  swapped:['账号发生变化','不能把上一个账号的记录带到其他账号，重新登录。'],
  exam:['检测独占','检测中不显示学习菜单与空间切换。仅核对中断和退出后的入口。']
 }
};
const catalog=Object.assign({},...Object.values(entryCases));
const courses=['分数除法','分数除法基础巩固','分数除法实际应用'];
const entryBatch=10;
function demoGoals(key){
 const list=[
  ['第一单元 · 分数除法',0,2,3,12],['第一单元 · 分数除法',0,1,1,9],
  ['基础练习 · 分数除以整数',0,1,2,9],['专项学习 · 用倒数计算分数除法',0,1,1,9],
  ['解决问题 · 从部分量和分率求整体',0,2,3,12],['整理与复习 · 用画图、算式和自己的话说明分数除法的意义及其在生活中的应用',0,1,2,12],
  ['拓展练习 · 分数除法',0,2,4,12],['基础巩固 · 分数除以整数',1,1,1,9],
  ['基础巩固 · 分数除以分数',1,1,2,9],['实际应用 · 已知部分量求整体',2,1,1,9],
  ['整理与复习 · 计算与应用',0,1,3,12],['重点回顾 · 平均分与分数单位',0,1,1,9]
 ];
 // 长例中，同一课下的专题目标按内容和学习阶段区分。
 const manySpaces=['longSpaces','spaceMore','longAccount'].includes(key);
 if(manySpaces||key==='long'||key==='moreRetry'){
  const topics=['分数单位与平均分','用图表示分数除法','商与被除数的大小','乘除法的互逆关系','用等式性质推导除法法则','找出除法转化中的错误','分数除法中的约分','求一个数的倒数','分数除以整数的意义','整数除以分数的意义','分数除以分数的意义','小数与分数混合运算','找出单位“1”','从图中读出数量关系','已知部分量和分率求整体','用方程求整体量','连续两次求整体量','分数除法与行程问题','彩带与包装问题','分数除法与面积问题','用乘法验证商'];
  for(let i=0;i<(manySpaces?41:17);i++){
   list.push([['方法梳理','巩固练习'][Math.floor(i/topics.length)]+' · '+topics[i%topics.length],0,1,3,9]);
  }
 }
 return list.map(([name,course,target,edition,n],id)=>({id,name,course,target,edition,n}));
}
const receiptCases={
 consentReceipt:['accept','done'],consentMiss:['decline','missing'],consentDelay:['accept','processing'],consentError:['accept','network'],
 createReceipt:['create','done'],createMiss:['create','missing'],createError:['create','network'],openReceipt:['open','done']
};
let ui,turn,delay,tick;
const pict={
 account:'<circle cx="12" cy="7" r="4"/><path d="M4 21v-2a6 6 0 016-6h4a6 6 0 016 6v2"/>',
 lock:'<rect x="4" y="10" width="16" height="12" rx="3"/><path d="M7 10V7a5 5 0 0110 0v3m-5 5v2"/>',
 open:'<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/>',
 shut:'<path d="m3 3 18 18M9 5.5A12 12 0 0122 12q-.9 1.8-2.5 3.3M6 6.5Q3.4 8.8 2 12q6.2 10 15 5.5M10 10a3 3 0 004 4"/>',
 quit:'<path d="M10 3H5a2 2 0 00-2 2v14a2 2 0 002 2h5m6-14 5 5-5 5M9 12h12"/>',
 close:'<path d="m6 6 12 12M6 18 18 6"/>'
};
const glyph=k=>`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" width="20" height="20" aria-hidden="true">${pict[k]}</svg>`;
const primary=(key,text)=>btn(key,text,'action primary');
const linkTo=(key,text)=>btn(key,text,'link');
const subhead=()=>`<div class="entry-mast mast"><div class="brand">${stamp('brand',34)}DeerMind</div>
 ${ui.page==='login'?(['admin','role'].includes(ui.issue)?'':linkTo('admin','管理端 '+icon('arrow-up-right',17))):ui.page==='out'?'':`<div class="signed-in">${stamp('avatar',36)}小禾${linkTo('leave',glyph('quit')+'退出登录')}</div>`}</div>`;
const message=(line,style='warn')=>`<div class="hint ${style}" role="status">${icon(style==='info'?'clock-3':'lightbulb',20)}<div>${line}</div></div>`;
const smallArt=name=>stamp(name,86,75);
function signIn(){
 const issue=ui.issue;
 if(['role','unavailable','found','checking','expired','swapped','admin'].includes(issue)){
  const [title,body,actions]={
   role:['当前登录的是管理员账号','使用学生功能，请先退出，再用学生账号登录。',primary('admin','前往管理端 '+next)+linkTo('exitNow','退出登录')],
   unavailable:['暂时连不上学习空间','请检查网络连接，再试一次。',primary('checkSession',icon('rotate-ccw')+'重新检查连接')],
   found:['没有收到登录结果','连接刚刚中断了。先检查登录状态，无需重新输入密码。',primary('checkSession','重新检查登录状态')],
   checking:['正在确认登录状态…','请稍等。',''],
   expired:['登录已过期','请重新登录，再打开自己的学习空间。',primary('backLogin','返回登录')],
   swapped:['登录账号已改变','已收起之前的学习内容。请重新确认自己的账号。',primary('backLogin','重新登录')],
   admin:['管理端入口','这里是学生端的本地评审样板，不会登录或打开正式管理端。',primary('fromAdmin','返回学生端')]
  }[issue];
  return statusPanel(title,body,actions);
 }
 const msg={wrong:'账号或密码不正确，请检查后重新输入密码。',busy:'登录服务暂时忙，请稍后重新输入密码。',throttle:'尝试次数较多，请在 <b id="retryTime">8</b> 秒后重试。'}[issue];
 return `<section class="panel sign-card">
 <div class="welcome-strip">${teacher(true,false)}<div><h1>登录学习空间</h1><p>使用已分配的学生账号</p></div></div>
 <form id="loginForm" autocomplete="off" novalidate>
 <div class="login-field"><label for="loginId">学生账号</label><div>${glyph('account')}<input id="loginId" autocomplete="off" placeholder="请输入学生账号" maxlength="256" value="${esc(ui.name)}" spellcheck="false"></div><span id="userErr" role="alert"></span></div>
 <div class="login-field"><label for="loginPass">密码</label><div>${glyph('lock')}<input id="loginPass" autocomplete="new-password" type="password" maxlength="128" placeholder="请输入密码" value="${ui.prefilled?demo.pass:''}"><button type="button" data-do="visibility" aria-label="显示密码" aria-pressed="false">${glyph('open')}</button></div><span id="passErr" role="alert"></span></div>
 ${msg?message(msg):''}
 <button type="submit" id="loginSubmit" class="action primary" ${issue==='throttle'?'disabled':''}>登录 ${next}</button>
 </form></section>`;
}
function statusPanel(title,body,actions,art='story'){
 return `<section class="panel state-panel">${smallArt(art)}<h1>${title}</h1><p>${body}</p><div class="entry-actions">${actions}</div></section>`;
}
function consent(){
 const action=primary('readConditions',icon('rotate-ccw')+'重新检查');
 if(ui.pending)return requestView();
 if(ui.issue==='conditions')return statusPanel('暂时读不到使用条件','请检查网络，再重新读取。',action);
 if(ui.issue==='declined')return statusPanel('已选择暂不使用','现在不用进入学习空间。以后想参与测试，可以重新阅读条件再选择。',primary('readAgain','重新阅读使用条件'));
 if(['verifyGuardian','guardianNo'].includes(ui.issue)){
  const missing=ui.issue==='verifyGuardian';
  return statusPanel(missing?'还需要核实监护关系':'监护人还没有同意', (missing?'请联系管理员核实你和监护人的关系。':'现在还不能进入学习空间。可以先和监护人商量。')+(ui.checked?'刚刚检查过，情况还没有变化。':''),action,'date-art');
 }
 if(ui.issue==='guardian')return statusPanel('你的选择已记录','还需要监护人确认。完成后，点下方按钮再检查一次。'+(ui.checked?'上次检查时还没有补齐。':''),action,'date-art');
 return `<section class="panel consent-card">
 <div class="entry-title">${smallArt('story')}<div><h1>使用确认</h1><p>合成账号测试</p></div></div>
 ${ui.issue==='revised'?message('使用条件已更新，请重新阅读后选择。'):''}
 <div class="terms">${terms.map(t=>'<p>'+t+'</p>').join('')}</div>
 ${ui.needGuardian?message('即使你同意参与，也要等管理员补齐监护确认。','info'):''}
 <div class="entry-actions">${linkTo('decline','暂不使用')}${primary('accept','我愿意参与测试')}</div></section>`;
}

// 按段展示当前测试告知原文。
const terms=["这是合成账号的功能测试，不是正式学生服务。请勿填写真实姓名、联系方式、身份证件、学习记录或其他个人资料。", "系统会保存测试账号、监护核实、使用确认、登录及密码重置的记录；密码只保存散列，不写入事件或日志。本轮不调用模型处理这些确认，记录可由获准的管理和维护人员查看。", "正式告知和数据保留规则尚未确定，本测试不承诺自动删除。你可以选择暂不使用；没有本人确认和监护确认，不能进入测试功能。"];

const available=()=>scene==='onlySpaces'?[]:ui.goals.filter(g=>g.course===ui.course&&!ui.has.includes(g.id)&&g.id!==1);
function version(g){return `采用版本 v${g.edition} · 目标修订 v${g.target}`}
function labelFor(g){return g.name+' · '+version(g)}
function requestView(){
 const r=ui.pending,notice={accept:'参与测试',decline:'暂不使用',create:'创建空间',open:'进入空间'}[r.kind];
 const canRetry=r.state==='missing'||(r.id==null&&r.state==='network');
 const hint=r.state==='missing'?'暂时没查到结果，可能还在处理。可以再次查询，或用原请求重试。':r.state==='network'?'暂时查不到结果，请稍后再查。': '刚才没有收到回复。请先查询这次操作的结果。';
 return statusPanel(notice+'的结果待确认',(r.id==null?'':`<strong>${labelFor(ui.goals[r.id])}</strong>`)+hint,
  (canRetry?linkTo('repeat','用原请求重试'):'')+primary('receipt','查询本次结果'),'date-art');
}
function book(g){
 const ink=['#385dc6','#147e71','#8a581b'][g.course];
 return `<svg width="50" height="60" viewBox="0 0 50 60" aria-hidden="true" class="goal-book">
 <rect x="3" y="3" width="44" height="54" rx="5" fill="${ink}"/><rect x="5" y="49" width="40" height="6" rx="3" fill="#fff"/><rect x="3" y="1" width="44" height="49" rx="5" fill="${['#678bf4','#48b7a1','#f3b456'][g.course]}"/>
 <path d="M10 1v49M12 2v47" fill="none" stroke="${ink}" opacity=".65"/><path d="M16 50l.2 9 4-3 4 3v-9" fill="#ffcb60"/>
 <circle cx="29" cy="25" r="12" fill="#fff" opacity=".96"/><path d="M22 25h14" stroke="${ink}" stroke-width="2.4" stroke-linecap="round"/>
 ${g.course===0?`<g fill="${ink}"><circle cx="29" cy="20" r="1.9"/><circle cx="29" cy="30" r="1.9"/></g>`:`<path d="M29 19v12" stroke="${ink}" stroke-width="2.5" stroke-linecap="round"/>`}</svg>`;
}
function goalRow(g,existing){
 const here=g.id===ui.current;
 return `<div class="goal-item ${here?'current':''}">${book(g)}
 <div><h3>${g.name}${here?'<span class="current-tag">当前</span>':''}</h3>
 <div class="editions">${existing?'六年级上册 · '+courses[g.course]+'　':''}${version(g)}</div></div>
 <button type="button" class="action ${here?'primary':''}" data-do="${here?'dismiss':(existing?'go:':'create:')+g.id}" aria-label="${here?'继续学习':existing?'进入空间':'创建空间'}，${labelFor(g)}">${here?'继续学习':existing?'进入空间':'创建空间'}${here?next:existing?right:icon('plus',18)}</button></div>`;
}
function entryFooter(shown,total,rooms,state=ui.issue==='moreError'?'error':'idle'){
 return listFooter({shown,total,step:entryBatch,more:rooms?'moreRooms':'moreGoals',top:'entryTop',
  unit:rooms?'个':'项',state});
}
function pickGoals(){
 if(ui.pending)return requestView();
 if(ui.issue==='loading')return statusPanel('正在读取学习目标…','请稍等。','','story');
 if(ui.issue==='loadError')return statusPanel('学习目标没有加载成功','检查连接后重新读取。',primary('reloadGoals','重新读取学习目标'));
 if(ui.issue==='noGoals')return statusPanel('暂时没有可选的学习目标','老师发布学习目标后，就可以在这里创建学习空间。',primary('reloadGoals',icon('rotate-ccw')+'刷新学习目标'));
 const list=available(),show=list.slice(0,ui.goalLimit);
 return `<div class="choose-panel ${ui.modal?'':'panel'}">
 ${!ui.modal&&ui.fromList?linkTo('spaceList',icon('chevron-left')+'我的学习空间'):''}
 ${!ui.modal?`<div class="entry-title">${smallArt('flag-art')}<div><h1>选择学习目标</h1><p>选好目标，创建自己的学习空间。</p></div></div>`:''}
 ${scene==='onlySpaces'?'':`<div class="select-row"><label for="course">课程</label><div><select id="course">${courses.map((c,i)=>`<option value="${i}" ${i===ui.course?'selected':''}>六年级上册 · ${c}</option>`).join('')}</select>${icon('chevron-down')}</div></div>`}
 ${ui.issue==='versionUpdated'?message('学习目标的采用版本已更新。请核对后重新选择。'):''}
 <div class="entries-title">可选的学习目标</div>
 ${show.length?show.map(g=>goalRow(g,false)).join(''):`<div class="no-options">暂时没有可创建空间的新目标。${linkTo('reloadGoals','刷新学习目标')}</div>`}
 ${entryFooter(show.length,list.length,false)}
 </div>`;
}
function roomList(){
 if(ui.pending)return requestView();
 if(ui.issue==='spaceWait')return statusPanel('正在读取学习空间…','请稍等。','');
 if(ui.issue==='spaceError')return statusPanel('学习空间没有加载成功','请稍后重新读取。',primary('reloadSpaces','重新读取'));
 const items=ui.has.slice(0,ui.spaceLimit);
 return `<div class="space-list">
 ${activeSpace()?'':'<h1>我的学习空间</h1>'}
 ${ui.issue==='hidden'?message('原来的空间已无法打开，请选择一个可用的空间。'):''}
 <p>每个空间单独保存学习记录，切换后会回到所选空间的首页。</p>
 ${items.map(id=>goalRow(ui.goals[id],true)).join('')}
 ${entryFooter(items.length,ui.has.length,true)}
 <div class="list-bottom">${scene==='onlySpaces'?'<span>所有可用目标都已创建空间。</span>':''}${linkTo('seeGoals',icon('plus')+'查看可选目标')}</div>
 </div>`;
}
function topSpace(){
 const g=ui.goals[ui.current];
 return studentNav.account(g.name+' · '+version(g));
}
function logoutStatus(){
 if(ui.issue==='leaving')return statusPanel('正在退出…','请稍等。','');
 const active=ui.issue==='stillHere';
 return statusPanel(active?'这个账号仍然在线':'正在核对退出结果',active?'没有退出成功。请再试一次。':'暂时无法确认是否已退出，学习内容已收起。',active?primary('exitNow','重新退出'):primary('verifyExit','核对退出结果'),'date-art');
}

