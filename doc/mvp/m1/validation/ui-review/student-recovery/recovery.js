// 仅在评审画布中模拟响应。归档图片与已确认的布局、控件共用。
const scenes=[
 ['学习室','保留原来的请求','题单准备失败后可以继续。处理期间只保留查看已有内容等本地操作。',[
  ['problem','题单未就绪'],['prep','准备中','problem'],['ready','范围确认'],['failed','消息未发出','lesson'],['uncertain','消息待核对','lesson'],['delivered','消息已送达','lesson'],['offline','网络中断','lesson']]],
 ['随堂练习','收到作答和完成讲评分别提示','同一张随堂练习。核对只读结果，重新提交沿用同一份作答，继续讲评不会重交。',[
  ['sent','等待讲评'],['check','提交待核对','sent'],['unknown','暂时查不到','sent'],['retry','可以重交','sent'],['paused','讲评中断','sent'],['explain','讲评完成']]],
 ['正式检测','保住已经写下的内容','试着取消结束、填写第二问，再切换设备。原页面刷新和另开页面的处理不同。',[
  ['leave','中断确认'],['work','继续作答'],['resume','原页刷新','work'],['partial','仅恢复一问','work'],['other','另开页面','work'],['ended','已中断'],['report','检测讲评'],['mixed','不同结果','report']]],
 ['错题收录','把问题放回原图旁边','试着重新框选、核对题面，再勾选收录。沿用验收样本，框选和识别为预置结果。',[
  ['scanError','配图不完整'],['crop','重新框选','picked'],['picked','确认题目'],['changed','识别有变','picked'],['expired','上传已过期','picked'],['pending','待审核','listed'],['listed','已收录']]],
 ['学习概况','上次结果和本次评价分开','原图记录了评价未完成和恢复后的首页。数量及个人足迹为示例，更新只读取已有结果。',[
  ['late','评价未完成'],['blank','已学未评','late'],['inconclusive','暂无法判断','updated'],['fetch','读取失败','late'],['updated','更新完成']]],
 ['学习记录','找不到、没读到、只读到一部分','保留日期和筛选条件。试试加载余下记录、重新读取或清除条件。历史截图是正常列表。',[
  ['more','后续加载失败','records'],['none','筛选无结果','records'],['error','读取失败','records'],['records','读取完成']]]
];
const fileNames={"problem":"qt-detect1-r398-confirmProgress","ready":"qt-detect1-r398-recheckPlan","work":"qt-detect1-r398-fixedQuestion","leave":"qt-detect1-r398-interruptDialog","ended":"qt-detect1-r398-interrupted","sent":"qt-a-fill-result","explain":"qt-a-fill-returned","late":"qt-detect1-beforeRetry","updated":"qt-detect1-afterRetry","report":"qt-detect1-reportDetail"};
function asset(id,w=''){
 if(window.photos)return window.photos[id+w];
 const p='../../../../../../output/playwright/',q=p+'qt-handoff/';
 if(id==='scanError')return q+'notebook-live-pictures/figure-error-1798325352542.png';
 if(id==='rope')return q+'notebook-samples-408/diagram.png';
 if(id==='records')return p+'m1-student-layout/History'+w+'.png';
 if(id==='lesson')return p+'m1-student-foundations/Study'+w+'.png';
 if(id==='picked'||id==='listed')return q+'notebook-live-pictures-412/figure-'+(id==='picked'?'selected':'result')+'-'+w+'-1798326122291.png';
 return p+'question-types-live/'+fileNames[id]+'-'+w+'.png';
}
const go=(key,name,style='primary')=>action(key,name,'action '+style);
const esc=s=>s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
function note(kind,title,body,buttons=''){
 const i={ok:'circle-check-big',wait:'clock-3',warn:'flag',tip:'lightbulb'}[kind];
 return `<div class="notice ${kind}" tabindex="-1"><div class="nsymbol">${icon(i,22)}</div><div class="nsay"><b>${title}</b>${body?`<p>${body}</p>`:''}</div>${buttons?`<div class="nact">${buttons}</div>`:''}</div>`;
}
function bubble(who,s){
 return `<div class="speak ${who?'kid':''}">${who?'':`<div class="coach">${stamp('deer',38,32)}小鹿老师</div>`}<div class="words">${s}</div></div>`;
}
function room(title,main,foot){
 return masthead(1)+`<div class="rlane panel"><div class="line rtitle">${icon('messages-square',21)}<h3>${title}</h3></div><div class="rtalk">${main}</div><div class="rfoot">${foot}</div></div>`;
}
function messages(s){
 const draft=['failed','uncertain','delivered','offline','online'].includes(s),editing=['offline','online','failed'].includes(s);
 if(draft){
  const quote=`<div class="cite">${icon('book-open',18)}教材第 2 页 · 方法二</div>`;
  const msg=bubble(0,`把 ${f(4,5)} 平均分成 2 份，取其中的 1 份。<div class="rbarfig"><span></span><span></span><i></i><i></i><i></i></div>每份是 ${f(4,5)} 的 ${f(1,2)}，也就是 ${f(2,5)}。`);
  const preview=editing?'':bubble(1,quote+esc(st.message));
  const tip=s==='offline'?'':s==='online'?note('ok','网络已恢复','你写的内容还在，准备好再发送。'):editing?note('warn','消息没有发出去','文字和教材引用都还在，可以改好再发。'):s==='uncertain'?note('wait','还不确定老师有没有收到','先查一下，避免同一句话发两次。',go('checkmsg','查看发送结果')):note('ok','消息已送达','等老师回复时，可以回看上面的讲解。');
  const compose=`<div class="write">${quote}<textarea aria-label="给小鹿老师的消息" id="draft">${esc(st.message)}</textarea><div class="line">${go('sendmsg',icon('send',18)+(s==='failed'?'重新发送':'发送'),'primary far')}</div></div>`;
  const content=room('分数除以整数的意义',msg+preview+tip,editing?compose:'<span>可以回看已收到的消息</span>');
  if(s!=='offline')return content;
  const x=node(content);
  x.querySelector('.mast').insertAdjacentHTML('afterend','<div class="netstatus">'+icon('clock-3',20)+'网络断开了。可以继续写，连上后再发。'+go('reconnect','重新连接','')+'</div>');
  return x.innerHTML;
 }
 const q='为生活情境选择分数除法算式并计算';
 const main=bubble(1,'我想测一测「'+q+'」，只出 1 道题。')+
  bubble(0,`这次测「${q}」，共 1 道题。<br>按这个范围准备题目吗？`)+bubble(1,'确认，请按这个范围准备题单。');
 const info=s==='problem'?note('warn','题目还没准备好','检测还没开始。你选的范围和题量都保留着。',go('prepare',icon('rotate-ccw',18)+'继续准备')):
 s==='prep'?note('wait','正在准备 1 道检测题','准备好后会在这里告诉你。可以先回看上面的内容。'):
 note('tip','请再确认一次检测范围',q+' · 1 道题。确认后再准备题目。',go('confirm','确认范围'));
 return room('准备检测',main+info,'<span>'+ (s==='prep'?'准备期间暂时不能发送新消息':'本次检测 · 1 道题')+'</span>');
}
function practice(s){
 const info={
  sent:['wait','作答已提交，正在等讲评','答案已经收到了，不用再交。',go('progress','查看进度','')],
  check:['wait','还不确定有没有交上','答案留在这张卡里，先查一下提交结果。',go('lookup','核对提交结果')],
  unknown:['warn','暂时没查到结果','原答还在，等网络恢复后再查一次。',go('lookup','再查一次')],
  retry:['warn','已确认没有交上','原答都还在，重新提交这份答案就好。',go('resubmit','重新提交原答')],
  paused:['warn','答案已收到，讲评还没出来','只需继续讲评，不用再答一遍。',go('feedback','继续讲评')],
  explain:['ok','三个数都填对了',`第二个空可以这样检查。${keep(f(5,18)+' × 2 = '+f(10,18)+' = '+f(5,9))}，正好等于右边的数。`]
 }[s];
 const rows=[[f(1,10),'5',f(1,2)],[f(5,18),'2',f(5,9)],['4','1/16',f(1,4)]];
 const card=`<div class="rpractice"><div class="line"><b>${icon('notebook-pen',20)}随堂练习</b><span class="far">只作练习</span></div>
 <p>在三个括号里分别填上合适的数，使每个乘法等式都成立。</p>
 <div class="reqs">${rows.map(([a,b,c])=>`<div>${a} × <b>${b==='1/16'?f(1,16):b}</b> = ${c}</div>`).join('')}</div>
 ${note(...info)}</div>`;
 return room('分数乘法与除法',bubble(0,'先想一想，哪个数乘上前面的数，会得到等号右边的结果？')+card,
 `<span>${icon('pencil-line',18)}你的原答　·　3 个空已填写</span>`);
}
function separate(title,desc,extra=''){
 return `<div class="stop panel" tabindex="-1">${stamp('story',100,88)}<h2>${title}</h2><p>${desc}</p>${extra}</div>`;
}
function countDraft(){return st.answers.filter(s=>s.trim()).length}
function finished(s){
 const detail=s==='report';
 const first=detail?'三问都答对了。算式、结果和单位都写清楚了。':'第 1 问已收到，正在等反馈。第 2 问未作答。';
 const rows=detail?
  [['分数除法解决生活问题','正确',first],['说明 4 ÷ 2 = 4 × ½ 的道理','有误',`你写出了 ${keep('x × 2 = 4')}。下一步要让左边只剩下 x，可以把等式两边同时乘 ${f(1,2)}，这样就得到 ${keep('x = 4 × '+f(1,2))}。`]]:
  [['三道除法题，计数单位怎么分？','等待反馈',first],['分数平均分的画法','证据不足','第 1 问的照片看不清，暂时没法判断这一步。'],['分数除法的意义','已跳过','你选择了跳过这道题。'],['比较商和被除数的大小','系统未测','这次没能提供这道题，不算答错。']];
 return room('本次检测报告',`<div class="rdone"><h3>共 ${rows.length} 题 · 已提交 2 题</h3>${rows.map(([name,status,msg],i)=>`<div class="reportrow"><div class="line"><b>第 ${i+1} 题　${name}</b><strong class="far">${status}</strong></div><p>${msg}</p></div>`).join('')}</div>`,detail?'想了解能力的变化，可以去学习档案看「掌握情况」。':'等讲评出来，会补在原题下方。');
}
function testPage(s){
 if(s==='report'||s==='mixed')return finished(s);
 if(s==='skipped')return masthead(1)+separate('这道题已跳过','这是最后一道题。本次检测已结束，跳过的题不会算成答错。');
 if(s==='ended')return masthead(1)+separate('这次检测已中断','这道题没有提交，不会算成答错。可以在学习记录里回顾这次检测。');
 if(s==='other')return separate('检测还在原来的页面','请回到原页面继续作答。原页面已经关闭的话，可以中断这次检测。',go('leave','中断这次检测',''));
 if(s==='submitted')return masthead(1)+separate('作答已提交','已收到这道题的作答。检测结束，正在准备本次报告。');
 const prompts=['分别算出这三道题的商，并写出每道题的被除数里含有多少个计数单位，平均分成相应的份数后每份含有多少个这样的计数单位。','比较这三道题，说一说它们的计数单位有什么不同，处理方式有什么相同。'];
 const banner=s==='partial'?note('warn','找回了第 1 问的草稿','第 2 问没找到草稿，请检查后再交。',go('focus2','去第 2 问','')):s==='resume'?note('ok','已找回两问的草稿','这道题还没提交，可以接着写。'):'';
 return `<div class="exam"><div class="exam-head"><div class="line">${icon('clipboard-check',24)}<h3>分数除法 · 正式检测</h3><span>第 1 题 / 共 1 题</span>${action('leave','中断检测','far link')}</div></div>
 <div class="exam-body panel"><section><small>题目</small><h3>三道除法题，计数单位怎么分？</h3><div class="rmath">60 ÷ 3　　0.6 ÷ 4　　${f(6,7)} ÷ 4</div></section>
 <article><div class="line"><h3>我的作答</h3><span class="far" id="amount">已填 ${countDraft()} / 2 问</span></div>
 <div class="answers">${banner}${prompts.map((p,i)=>`<div class="ra"><b>第 ${i+1} 问</b><p>${p}</p><textarea data-index="${i}" aria-label="第 ${i+1} 问" rows="2" placeholder="写下你的想法…">${esc(st.answers[i])}</textarea></div>`).join('')}</div></article></div>
 <div class="exam-foot"><div class="line"><span>提交后不能修改</span>${action('skip','跳过本题','link far')}${go('submit','提交作答').replace('<button',countDraft()?'<button':'<button disabled')}</div></div></div>`;
}
function warning(){
 if(!st.dialog)return '';
 const withdraw=st.dialog==='withdraw',skip=st.dialog==='skip',leave=st.dialog==='leave',away=st.key==='other',n=st.answers.findIndex(a=>!a.trim())+1;
 const title=withdraw?'撤回这道题的收录申请吗？':skip?'跳过这道题吗？':leave?'中断这次检测吗？':`第 ${n} 问还没答`;
 const detail=withdraw?'撤回后，这次申请就结束了。想再收录这道题时，需要重新上传。':skip?'跳过后不能补答。这是最后一道题，跳过后检测会结束。':leave?'中断后不能再继续。'+(away?'原页面还没提交的内容会丢失。':'这道题没有提交，写下的内容会丢失。'):'提交后不能修改。没有作答的部分不会算成答错。';
 return `<div class="veil shield"><aside class="panel" role="dialog" aria-modal="true" aria-labelledby="warning-title" aria-describedby="warning-detail"><h3 id="warning-title">${title}</h3><p id="warning-detail">${detail}</p><div class="line">${go('cancel',withdraw?'保留申请':skip?'继续答题':leave?(away?'先不中断':'继续答题'):'返回补答')}${go('commit',withdraw?'确认撤回':skip?'确认跳过':leave?'确认中断':'仍然提交',leave||skip||withdraw?'risk':'')}</div></aside></div>`;
}
function upload(s){
 if(st.withdrawn)return masthead(2)+separate('已撤回','这道题没有收录，也不会因为这次上传记为见过。');
 const crop=s==='crop',selected=s==='picked'||s==='changed';
 const info={
  scanError:['warn','题面或配图还没认全','还没有收录。请把题目和整张线段图一起框进去。',go('crop',icon('scan',18)+'重新框选')],
  crop:['tip','看看蓝框里是否完整','把题目、线段和标注都框进去。',go('recognize','重新识别')+go('backscan','取消','')],
  changed:['warn','识别的题目有变化','已清除上次的勾选。请重新对照原图，确认要收录的题。'],
  expired:['warn','这次上传已过期','还没有收录。请重新选择照片。',go('reselect','重新选图')],
  pending:['wait','这道题还在审核','通过审核后才会收录，并记为见过的题。',go('checkbook','查看进度','')+go('withdraw','撤回','')],
  listed:['ok','已收录 1 道错题','这道题已经在错题本里了，不用再上传。']
 };
 const label='看图列式计算。这条绳子全长多少米？';
 const preview=`<div class="readq"><b>第 1 题 · 简答题</b><p>${label}</p><div class="rope"><span>14 米</span><div></div>？米</div></div>`;
 const choice=`<label class="pickone"><input type="checkbox" id="pick" ${st.picked?'checked':''}>收录这道题</label><div class="line"><span class="numselected">已选 ${st.picked?1:0} 题</span>${go('savebook','确认收录').replace('<button',st.picked?'<button':'<button disabled')}${go('crop','重新框选','')}</div>`;
 return masthead(2)+`<div class="rscan"><h2>确认错题</h2><div class="scanarea panel">
 <div class="samplephoto"><div><img src="${asset('rope')}" alt="验收样本，绳子分为三等份，其中两份长 14 米">${crop?'<span class="borders"></span>':''}</div></div>
 <div class="decision"><h3>${selected?'对照原图，选出要收录的题':'收录进度'}</h3>${info[s]?note(...info[s]):''}${selected?`<label for="pick">${preview}</label>`:s==='pending'||s==='listed'?preview:''}${selected?choice:''}</div></div></div>`;
}
function summaryView(s){
 if(st.showGoals){
  const x=node(goals());
  x.querySelector('[data-do="unratedToggle"]').outerHTML=action('backstats',icon('chevron-left',16)+'返回首页','link far');
  x.querySelectorAll('.item-link').forEach(el=>{el.outerHTML='<span>'+el.textContent+'</span>'});
  return masthead(3)+'<div class="files"><div class="archive-heading"><h2>学习目标</h2></div><div class="archive-scroll">'+x.innerHTML+'</div></div>';
 }
 const x=node(home(1)),box=x.querySelector('.overview'),hello=x.querySelector('.hello h2');
 hello.textContent='欢迎回来，一起看看学习情况吧。';
 x.querySelector('.home-body').querySelectorAll('.guide,.guides').forEach(el=>el.remove());
 const count=box.querySelectorAll('.count b');
 const fixture={late:[1,0,1,0],inconclusive:[2,0,1,1],updated:[2,0,2,0]}[s];
 const info={
  late:['wait','本次评价还没完成','下面是上次的结果。这次检测不用重做。',go('read','查看更新','')],
  blank:['tip','已经学过，还没有评价','你看过分数除法的讲解。等有了评价，这里就能看到掌握情况了。',go('goals','看看能学什么','')],
  inconclusive:['tip','有 1 项暂时看不出来','已有评价，但还没有足够的信息判断这项能力。'],
  fetch:['warn','暂时没能读到学习概况','这次没拿到统计数据，稍后可以再试。',go('read','重新读取')],
  updated:['ok','本次评价已更新','下面的结果已经包含这次检测。']
 };
 if(!fixture)box.querySelectorAll('.stats,.more,.summary').forEach(el=>el.remove());
 else{
  count.forEach((v,i)=>v.textContent=fixture[i]);
  box.querySelector('.more').firstChild.textContent=`另有 ${30-fixture[0]} 项还没在这里评过`;
 }
 box.querySelector('.line').insertAdjacentHTML('afterend',note(...info[s]));
 return masthead(0)+'<div class="home-scroll">'+x.querySelector('.home-body').outerHTML+'</div>';
}
function journal(s){
 const x=node(historyPage()),list=x.querySelector('.history-list');
 const cut=s==='more'||s==='error';
 x.querySelector('.footnote').remove();
 if(cut){
  list.querySelectorAll('.record').forEach((el,i)=>{if(i>=3||s==='error')el.remove()});
  list.insertAdjacentHTML('beforeend',note('warn',s==='more'?'后面的记录没加载出来':'暂时没能读到记录',s==='more'?'上面 3 条还在，可以接着加载。':'日期和筛选条件都保留着。',go('reload',s==='more'?'继续加载':'重新读取','')));
 }
 const empty=x.querySelector('.noresult');
 if(empty)empty.outerHTML=note('tip','没有找到符合条件的记录','可以换个日期、改改关键词，或清除上面的筛选。');
 return masthead(3)+`<div class="files"><div class="archive-heading"><h2>学习档案</h2><div class="subnav">${['学习目标','掌握情况','学习记录','我的成就'].map((n,i)=>'<button disabled aria-pressed="'+(i===2)+'">'+n+'</button>').join('')}</div></div><div class="archive-scroll">${x.innerHTML}</div></div>`;
}
