document.body.insertAdjacentHTML('afterbegin',symbols);
const el=id=>document.getElementById(id),$one=s=>document.querySelector(s);
const frame=$one('.frame'),params=new URLSearchParams(location.search);
const esc=value=>String(value??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const btn=(cmd,label,cls='action',disabled=false)=>`<button type="button" class="${cls}" data-do="${cmd}" ${disabled?'disabled':''}>${label}</button>`;
const speak=text=>el('spoken').textContent=text;
const sizes={pc:[1366,768],land:[1024,768],port:[768,1024]};
const groups={
 '正式检测':{
 milk:['解答题 · 多问作答','三问分别填答，试试只答一问再提交。每题只交一次，收件后点「继续下一题」。'],
 select:['选择题 · 单选与多选','单选可以改选，多选可以取消。Tab 到选项后试方向键和空格。'],
 judge:['判断题 · 已选错误','第一问选择了「错误」，也算已经作答。'],
 blank:['填空题 · 0 和分数','试填 0，第三空只填分子再提交，返回补答应定位分母。'],
 mixed:['混合 · 判断加理由','单个小问两项作答。先判断，再写理由、画线或附图。最后一题提交后检测结束。'],
 partial:['漏答 · 返回补答','检查漏答确认、定位第一处缺项与保留第 1 问原答。'],
 last:['末题 · 跳过确认','确认前还能继续作答，确认后不能补答，直接进入讲评。'],
 leave:['中断 · 已有提交','取消后原答还在。确认中断后只保留已交的作答，不能回退续答。'],
 accepted:['已收到 · 继续下一题','本题原答锁定。检测没有结束前，不提前显示对错。']},
 '从哪里开始':{
 home:['从首页测一测','点「测一测」。可以只选一个章节、选多项能力，或自己说想测什么。'],
 room:['从能力卡发起','试测整项能力，再只选「理解」。先预填，发送后才准备题单。'],
 draft:['学习室 · 已有草稿','点测一测，取消后原话还在。也可先保留原话，单独发送检测请求。'],
 whole:['整项能力 · 老师选方面','请老师选择适用方面，再与指定理解对照。'],
 subset:['目标只含第一节','只能选择目标内的两项能力。自己说也不扩大范围。'],
 scopeLong:['检测范围 · 45 项能力','先选一项，再加载更多，试搜「余量」。已选项跨批保留，此样例中五项有题。模拟断网可验证重试。'],
 scope:['首页 · 选择范围','本空间只含五项能力。试试按章选两节、按能力搜「计算」，或自己说「平均分」。'],
 plan:['确认题单 · 五题全程','检查范围和实际检测方面。确认后依次试做五题，最后回看。'],
 target:['学习室 · 只测理解','核对题单只含选定能力的理解。取消不会直接开始。'],
 due:['首页 · 到期复测','仅独立到期，确认复测不会增加其他方面。'],
 part:['题单 · 部分缺题','保留所选内容，调整范围或确认只测有题的部分。'],
 none:['指定理解 · 全部缺题','不能擅自改测独立。重试模拟恢复供题。'],
 failed:['准备失败 · 重试','检测未开始，保留范围后重新准备。'],
 expired:['题单过期','旧题单不能直接开始。'],
 pending:['原题单待确认','找回原题单，或放弃后重新选范围。']},
 '照片与题图':{
 camera:['相机不可用','点第一问的拍照，再选照片。可以直接使用本地样图。'],
 upload:['照片上传失败','添加照片后模拟首次上传失败。重试、调整范围、给另一问复用。'],
 photo:['照片 · 多问共用','在第 1 问移除照片，检查第 2 问仍保留。'],
 image:['必要图 · 加载失败','恢复题图后再作答，原选项不变。'],
 limit:['长文本 · 接近上限','查看剩余字数，打开数学键盘再收起。']},
 '提交与恢复':{
 firstStop:['首题中断','第一题还没有提交。取消中断保留草稿，结束后核对已交数。'],
 lastMiss:['末题 · 系统未测','题单末题没有成功提供。结束后查看报告，不补题、不计错。'],
 lateReceipt:['重交前收到迟到回执','先核对，再点重新提交原答。此时收到上次回执，只登记一次。'],
 refreshOffline:['刷新时断网','恢复网络后重新检查当前题。只恢复匹配的内容。'],
 mismatch:['刷新时题目已变化','上一题已收到，本题没有草稿。旧答不得自动填入下一题。'],
 window:['对照两个真实标签页','在顶部点「另开一页」。新页可检查、确认中断，不能接管。关闭原页后再检查。'],
 
 offline:['断网 · 尚未发出','可继续写。点「恢复网络」后自行提交，系统不会自动发送。'],
 unknown:['回执不明 · 已收','先核对，第一次仍未知，再核对确认已收。'],
 rejected:['回执不明 · 未收','核对后才允许重交原答。'],
 race:['提交时中断','点结束检测，先处理尚未核实的提交。'],
 invalid:['原题失效 · 无法补交','不能重交，也不能把这份答案算作已确认。'],
 restore:['原页刷新 · 核对草稿','可直接刷新此页。核对同页草稿后再继续，不可跨场景恢复。'],
 lost:['部分恢复 · 照片丢失','只恢复第 1 问，定位到缺少照片的第 2 问。'],
 other:['另一窗口占用','新窗口不接管答题。可以核对状态，或确认结束。'],
 closed:['关闭后重进','先核对状态，原页已关闭后不能恢复旧检测。'],
 unserved:['下一题 · 系统未测','系统没能提供原题。跳至下一题，不给这道题记错。']},
 '结束与回看':{
 record:['学习记录 · 回看中断的检测','查看原检测、逐题回看，返回时仍在学习记录。'],
 report:['讲评 · 多种结果','按回执数已交题。逐题查看已跳过、未作答、系统未测与反馈中的区别。'],
 existingMistake:['讲评 · 错题本已有','回看第 2 题的原题和原检测，已有题不重复收录。'],
 pendingMistake:['讲评 · 收录未确认','第 2 题有误，但尚未收到收录回执。只显示作答结果。'],
 savedQuestion:['错题本 · 找出相等的算式','查看同一题的原检测，原答保留空白。'],
 delayed:['讲评 · 迟到反馈','继续讲评，只补原题的反馈，能力评价另行更新。'],
 stopped:['中断记录 · 回看','已提交的题仍能查看。不能从记录续答，未交的内容不进入报告。'],
 skipped:['全部跳过','本次没有可评价作答，不能把跳过记为答错。'],
 mistake:['从错题查看原检测','只读核对原答，点「返回原题」回同一题。']}
};
const cases=Object.assign({},...Object.values(groups));
const storageKey='deermind-exam-preview-v01:'+location.pathname;
let D,scene,layer='',originFocus,manual=false,timer,guarded=false;
const isOffline=()=>D.offline;
const sourceName=()=>['target','none','whole','room','draft'].includes(D.source)?'学习室':'首页';
function guard(){
 if(guarded)return;
 try{history.pushState({s35:true},'',location.href);guarded=true}catch{}
}
function save(){
 try{
  if(D.view==='reload'||D.observer)return;
  const data=structuredClone(D);
  for(const a of [data.answer,...data.records.map(r=>r.answer)]){
   a.photos=a.photos.map(p=>p.sample?p:{...p,src:'',lost:true});
  }
  data.scroll=$one('.answers')?.scrollTop;
  data.question=currentId();
  sessionStorage.setItem(storageKey,JSON.stringify({scene,data}));
 }catch{try{sessionStorage.removeItem(storageKey)}catch{}}
}
function config(key){
 scene=key;el('scene').value=key;el('preview').href='?pure&scene='+key;
 el('tips').textContent=cases[key][1]+'　离线样板，切换场景会重置本次演示。';
}
function reset(key){
 clearTimeout(timer);Scope.stop();closeLayer(false);manual=false;activeKey='';config(key);
 releaseOwner();
 D={ids:allIds,aspect:normal,source:'scope',at:0,view:'paper',phase:'write',records:[],answer:emptyAnswer()};
 if(key==='mismatch'){D.question='milk';D.answer.values.m1='我算出 8 盒。'}
 if(key in groups['从哪里开始']){
  D.view='source';D.source=key;D.chat=key==='draft'?'为什么每一份占整张纸的五分之二？':'';
  D.selected=key==='target'||key==='none'?'理解':'';
  render();if(!['room','home','draft'].includes(key))Scope.start(key);return;
 }
 const at={select:1,judge:2,blank:3,mixed:4,partial:0,last:4,image:4,leave:2,restore:0,unserved:1,invalid:1,lastMiss:4,mismatch:1};
 D.at=at[key]||0;
 D.records=allIds.slice(0,D.at).map(id=>({id,kind:'answer',answer:exampleFor(id)}));
 if(['mixed','image','last','target'].includes(key))D.answer.values.v='1';
 if(['judge','leave'].includes(key))D.answer.values.j='1';
 if(['partial','camera','lost','race','restore','refreshOffline','firstStop','offline','upload'].includes(key))D.answer.values.m1=sampleAnswers.milk.m1;
 if(key==='limit')D.answer.values.m1='我先看清楚每盒的量，再用总量除以每盒的量。'.repeat(222).slice(0,4078);
 D.cameraBlock=key==='camera';D.failUpload=key==='upload';D.noImage=key==='image';
 D.recovered=key==='lost';D.offline=['offline','refreshOffline'].includes(key);D.delay=key==='delayed';
 if(key==='photo')D.answer.photos.push({src:samplePhoto(),sample:true,keys:['m1','m2']});
 if(['unknown','rejected','race','lateReceipt'].includes(key)){D.sends=1;D.phase='unknown';D.answer=exampleFor('milk')}
 if(key==='invalid')D.phase='invalid';
 if(key==='accepted'){D.phase='received';D.answer=exampleFor('milk');D.records.push({id:'milk',kind:'answer',answer:D.answer})}
 if(['unserved','lastMiss'].includes(key))D.view='unserved';
 if(['closed','other'].includes(key))D.view=key;
 if(key in groups['结束与回看']){
  D.view='report';D.ended=['stopped','record'].includes(key);
  const types=D.ended?['answer','stopped']:key==='skipped'?allIds.map(()=>'skip'):['answer','answer','skip','unserved','answer'];
  D.records=types.map((kind,i)=>({id:allIds[i],kind,answer:kind==='answer'?exampleFor(allIds[i]):emptyAnswer()}));
  if(key!=='skipped'){
   const milk=D.records[0];milk.blurred=true;delete milk.answer.values.m2;delete milk.answer.values.m3;
   milk.answer.photos.push({src:samplePhoto(),keys:['m3'],sample:true});
   if(!D.ended){
    const select=D.records[1];
    select.answer.values.s='0';D.records[4].waiting=true;
    if(['report','existingMistake','pendingMistake','savedQuestion'].includes(key))delete select.answer.values.t;
    // 固定讲评样例的收录回执，手工作答没有模拟写入结果。
    if(['report','savedQuestion','mistake'].includes(key))select.receipt='added';
    if(key==='existingMistake')select.receipt='existing';
   }
  }
  if(key==='delayed')D.records[0].waiting='m1';
  if(key==='record')D.view='records';
  if(key==='mistake'||key==='savedQuestion'){D.fromMistake=true;D.view=key==='mistake'?'review':'mistake';D.review=1}
 }
 render();
 if(key==='partial')submit();
 if(key==='last')askSkip();
 if(['leave','race','firstStop'].includes(key))askLeave();
 if(['restore','refreshOffline','mismatch'].includes(key))checkReload();
}
function startExam(ids,aspectMap){
 closeLayer(false);if(D.source==='pending')D.source=scene==='scopeLong'?'scopeLong':'scope';D.ids=ids;D.aspect=aspectMap;D.at=0;D.records=[];D.ended=false;D.fromRecord=false;D.probed=false;D.delay=false;D.updating=false;
 newQuestion();
}
function newQuestion(){
 D.view='paper';D.sends=0;D.answer=emptyAnswer();D.lostFile=false;D.noImage=false;D.lostReceipt=false;D.phase='write';D.conditions=D.flagged=D.checked=D.recovered=false;
 activeKey='';manual=false;render();speak('第 '+(D.at+1)+' 题。'+current().title);
}
function finishQuestion(kind){
 if(D.view!=='paper'||D.records.length!==D.at)return;
 closeLayer(false);manual=false;
 const answer=kind==='answer'?D.answer:emptyAnswer();
 D.records.push({id:currentId(),kind,answer});
 D.answer=answer;D.recovered=D.flagged=D.lostFile=D.draftMismatch=D.noImage=false;
 D.phase=kind==='answer'?'received':'skipped';D.lostReceipt=false;
 if(isLast()){D.view='report';render();speak('检测已结束，可以查看逐题讲评。');return}
 render();$one('[data-do=next]')?.focus();speak(kind==='answer'?'本题已收到。':'本题已跳过。');
}
function submit(){
 if(!canSubmit())return;
 const {missing}=tally();
 if(missing.length){
  dialog('missing','还有内容没填',`<p>${missing.map(m=>m.label).join('、')}还没填。提交后不能再补答。${isLast()?'这是最后一题，提交后本次检测会结束。':''}</p>`,
    btn('anyway','仍然提交','link')+btn('find','返回补答','action primary'),'[data-do=find]');return;
 }
 send();
}
function send(){
 if(D.offline||!['write','rejected'].includes(D.phase)||D.view!=='paper'||D.phase==='write'&&!canSubmit())return;
 D.lostReceipt=false;
 const late=D.phase==='rejected'&&scene==='lateReceipt';
 if(!late)D.sends=(D.sends||0)+1;
 closeLayer(false);manual=false;D.phase=late?'checking':'sending';D.flagged=D.recovered=false;
 repaint();speak('正在提交本题。');
 timer=setTimeout(()=>{
  if(D.phase!==(late?'checking':'sending'))return;
  if(D.offline||D.lostReceipt){D.phase='unknown';repaint();return}
  finishQuestion('answer');
 },650);
}
function checkReceipt(){
 if(D.offline||D.phase!=='unknown')return;
 D.phase='checking';repaint();
 timer=setTimeout(()=>{
  closeLayer(false);
  if(D.offline){D.phase='unknown';repaint();return}
  if(['rejected','lateReceipt'].includes(scene)){D.phase='rejected';repaint();return}
  if(scene==='unknown'&&!D.checked){D.phase='unknown';D.checked=true;repaint();return}
  finishQuestion('answer');
 },550);
}
function askSkip(){
 dialog('skip','跳过这道题吗？','本题不会提交，跳过后不能补答，也不会算作答错。'+(isLast()?'这是最后一题，跳过后本次检测会结束。':''),
 btn('skipSure','确认跳过','action')+btn('dismiss','继续答题','action primary'),'[data-do=dismiss]');
}
function askLeave(){
 if(['unknown','sending','checking'].includes(D.phase)&&D.view==='paper'){
  dialog('wait','先核对本题的提交结果','还不确定这道题有没有交上。核对完成后再决定是否结束检测。',btn('dismiss','返回本题','action primary'));return;
 }
 const other=D.view==='other'||D.view==='closed';
 const unconfirmed=['rejected','invalid'].includes(D.phase);
 const copy=other?'结束后，原页面也不能再作答。':D.view==='unserved'?'本题系统未测。':unconfirmed?'本题没有确认收到。':locked()?'':'这一题的草稿不会提交。';
 dialog('leave','要中断这次检测吗？',copy+'已提交的作答会保留。中断后不能继续这次检测。',
 btn('end','确认中断','danger',D.offline)+btn('dismiss',other?'暂不结束':'继续答题','action primary'),'[data-do=dismiss]');
}
function endExam(){
 if(D.offline)return;
 if(D.observer){if(originalState()==='busy'){checkOriginal();return}stopOriginal()}
 closeLayer(false);D.ended=true;manual=false;
 if(D.view==='other'||D.view==='closed'){D.closedDone=true;D.view='source';D.source=scene==='scopeLong'?'scopeLong':'scope'}
 else{
  if(D.records.length===D.at&&D.view!=='unserved')D.records.push({id:currentId(),kind:D.phase==='invalid'?'unknown':'stopped',answer:emptyAnswer()});
  if(D.view==='unserved')D.records.push({id:currentId(),kind:'unserved',answer:emptyAnswer()});
  D.view='report';
 }
 D.answer=emptyAnswer();render();
}
function backSource(){
 Scope.stop();closeLayer(false);D.view='source';render();$one('[data-do=enter],[data-do=askTest]')?.focus();
}
function stateScreen(){
 const notes={
  unserved:['本题系统未测','系统没能提供第 '+(D.at+1)+' 题，不会把它当作答错。',btn('unserved',isLast()?'结束并查看讲评':'继续下一题','action primary',D.offline)],
  other:['检测正在另一个页面进行',D.windowBusy?'原页面正在核对提交结果。请先回到原页面处理。':D.probed?'原页面仍在作答，请回到原页面继续。':'请回到原页面作答。这里不能接着答题。',btn('leave','结束检测','link',D.offline||D.windowBusy)+btn('probe','重新检查','action primary',D.offline)],
  closed:[D.probed?'原来的答题页已关闭':'正在核对原页面',D.probed?'已提交的作答会保留，不能从这里继续检测。':'先核对原页面的状态，避免重复开始检测。',D.probed?btn('leave','结束检测并回首页','action primary',D.offline):btn('probe','核对状态','action primary',D.offline)],
  reload:['正在核对本题状态','先确认是不是原来的题目，以及有没有收到你的作答。',D.offline?btn('reloadNow','重新检查','action',true):''],
  mistake:['找出相等的算式','第一单元 · 分数除法　/　正式检测',btn('original','查看原检测','action primary')+(D.backToReport?btn('reportBack','返回讲评','link'):'')]
 };
 const [title,copy,actions]=notes[D.view];
 return `<div class="arrival">${offlineBar()}<div class="panel"><div class="line type">${icon('clipboard-check')}${D.view==='mistake'?'错题本':'学习检测'}</div><h2>${title}</h2><p>${copy}</p>
 ${D.view==='mistake'?cards.select.stem+cards.select.qs.map(q=>'<p>'+q.text+'</p>'+options(q,emptyAnswer(),true)).join(''):''}
 <div class="actions">${actions}</div></div></div>`;
}
function checkReload(){
 D.view='reload';render();
 timer=setTimeout(()=>{
  if(D.offline||D.view!=='reload')return;
  D.view='paper';
  if(D.question&&D.question!==currentId()&&!locked()){D.answer=emptyAnswer();D.draftMismatch=true}
  delete D.question;
  if(['sending','checking'].includes(D.phase))D.phase='unknown';
  if(!locked()&&D.answer.photos.some(p=>p.lost)){
   D.missingKeys=D.answer.photos.filter(p=>p.lost).flatMap(p=>p.keys);
   D.answer.photos=D.answer.photos.filter(p=>!p.lost);D.lostFile=true;
  }
  render();
  if($one('.answers'))$one('.answers').scrollTop=D.scroll||0;
  speak('已核对当前题目。');
 },750);
}
function offlineBar(){
 return D.offline?`<div class="offline" role="status">网络断开了。${D.view==='paper'&&!locked()?'可以继续写，连上后再交。':'已保留当前内容，连上后再试。'}</div>`:'';
}
function render(){
 const view={source:sourceView,records:recordsView,paper:renderPaper,report:reportView,review:reviewView}[D.view]||stateScreen;
 el('app').innerHTML=view();el('app').classList.toggle('offline-mode',D.offline);
 el('network').textContent=D.offline?'恢复网络':'模拟断网';el('network').setAttribute('aria-pressed',D.offline);
 if(['paper','review','unserved','other','closed','report','mistake'].includes(D.view))guard();
 syncWindow();
 if(D.view==='paper')updatePaper()
 if(D.view!=='reload')save();
 fit();
}
function repaint(){
 const pos=['.answers','.exam-body section','.report-scroll'].map(k=>$one(k)?.scrollTop);
 closeLayer(false);render();
 ['.answers','.exam-body section','.report-scroll'].forEach((k,i)=>{if($one(k))$one(k).scrollTop=pos[i]||0});
}
function showScope(selector){
 openLayer('scope',Scope.body(),selector);
}
function dialog(kind,title,content,actions,selector){
 openLayer(kind,`<h3>${title}</h3><div class="body-copy">${content}</div><div class="actions">${actions}</div>`,selector);
}
function openLayer(kind,html,selector){
 if(!layer)originFocus=document.activeElement;
 layer=kind;
 el('app').inert=true;el('keyboardDemo').inert=true;
 el('layer').innerHTML=`<div class="sheet panel ${kind}-sheet" role="dialog" aria-modal="true" aria-labelledby="popTitle">${html}</div>`;
 const title=$one('.sheet h3');title.id='popTitle';title.tabIndex=-1;
 const first=selector?$one(selector):null;
 (first||title).focus({preventScroll:true});
 if(first)first.scrollIntoView({block:'nearest'});
}
function closeLayer(focus=true){
 if(!layer)return;
 el('app').inert=false;el('keyboardDemo').inert=false;el('layer').innerHTML='';layer='';
 if(focus&&originFocus?.isConnected)originFocus.focus({preventScroll:true});
}
function cancelDialog(){
 if(layer==='scope')backSource();
 else closeLayer();
}
function fit(){
 const {clientWidth:w,clientHeight:h}=el('viewport');
 const [width,height]=sizes[el('device').value]||[Math.max(w,740),h];
 const scale=Math.min(1,w/width,h/height);
 Object.assign(el('screen').style,{width:width*scale+'px',height:height*scale+'px'});
 Object.assign(frame.style,{width:width+'px',height:height+'px',transform:`scale(${scale})`});
 const available=D.view==='paper'&&!locked();
 const cut=manual&&available?Math.max(0,Math.min(height-390,width<960?340:300)):0;
 el('app').style.height=`calc(100% - ${cut}px)`;
 el('app').classList.toggle('typing',available&&(cut>0||height<530));
 el('keyboardDemo').hidden=!cut;el('keyboardDemo').style.height=cut+'px';
 el('keyboard').disabled=!available;el('keyboard').setAttribute('aria-pressed',!!cut);
 el('keyboard').textContent=cut?'收起键盘':'模拟键盘';
 if(activeKey&&available&&!layer){
  const field=$one(`[data-key="${activeKey}"]:focus`);
  if(field&&cut&&width>=960&&currentId()==='milk'){
   const i=Number(field.closest('.item').dataset.part);
   document.querySelectorAll('.situation')[i]?.scrollIntoView({block:'nearest'});
  }
  (field?.closest('.field')||field)?.scrollIntoView({block:'nearest'});
 }
}
function toggleNetwork(){
 D.offline=!D.offline;
 if(D.phase==='sending'&&D.offline)D.lostReceipt=true;
 if(layer==='scope'){const y=el('scope-results')?.scrollTop;showScope();if(y&&el('scope-results'))el('scope-results').scrollTop=y;el('network').textContent=D.offline?'恢复网络':'模拟断网';el('network').setAttribute('aria-pressed',D.offline);return}
 if(D.view==='reload'){clearTimeout(timer);checkReload();return}
 if(!D.offline&&D.phase==='unknown'&&D.view==='paper'){D.lostReceipt=false;repaint();checkReceipt();return}
 repaint();
}
function act(button){
 const [cmd,arg,other]=button.dataset.do.split(':');
 if(['source','records'].includes(D.view)){
  if(cmd==='switch'){
   closeLayer();
   if(arg!=='0')location.assign(studentNav.page('entry','few'));
   return;
  }
  if(studentNav.actions(cmd,arg,(title,content,style)=>{
   openLayer('account','<div class="sheet-head line"><h3>'+title+'</h3>'+btn('dismiss','关闭','link far')+'</div>'+content,style==='nav-confirm'?'.account-sheet .primary':'[data-do=dismiss]');
   el('layer').firstChild.classList.add(style);
  }))return;
 }
 switch(cmd){
  case 'enter':case 'pickAspect':case 'askTest':case 'sendTest':case 'keepDraft':case 'cancelTest':case 'openRecord':case 'records':case 'fromRecords':originAction(cmd,arg);break;
  case 'return':if(D.fromMistake){D.view='mistake';render()}else if(D.fromRecord){D.view='records';render()}else backSource();break;
  case 'savedQuestion':D.review=+arg;D.fromMistake=true;D.backToReport=true;D.view='mistake';render();break;
  case 'reportBack':D.fromMistake=false;D.backToReport=false;D.view='report';render();$one('[data-do^="savedQuestion:"]')?.focus();break;
  case 'original':D.view='review';render();break;
  case 'submit':submit();break;
  case 'anyway':case 'resend':send();break;
  case 'next':
   if(D.offline||isLast()||!['received','skipped'].includes(D.phase))return;
   D.at++;D.draftMismatch=false;newQuestion();break;
  case 'unserved':D.records.push({id:currentId(),kind:'unserved',answer:emptyAnswer()});if(isLast()){D.view='report';render()}else{D.at++;newQuestion()}break;
  case 'check':checkReceipt();break;
  case 'find':closeLayer(false);D.flagged=true;goKey(tally().missing[0].key);break;
  case 'goto':goKey(arg);break;
  case 'dismissLost':D.lostFile=false;repaint();break;
  case 'reloadPic':D.noImage=false;repaint();break;
  case 'helpPaper':dialog('help','作答时有疑问？','检测结束后再一起讲题。现在可以先写下会做的部分，也可以跳过这一整题。跳过后不能补答。',
    btn('leave','结束检测','link',D.offline)+btn('skip','跳过本题','action',D.offline)+btn('dismiss','继续答题','action primary'),'[data-do=dismiss]');break;
  case 'skip':askSkip();break;
  case 'skipSure':if(!D.offline&&!locked())finishQuestion('skip');break;
  case 'leave':askLeave();break;
  case 'end':endExam();break;
  case 'probe':if(D.observer)checkOriginal();else{D.probed=true;render()}break;
  case 'dismiss':closeLayer();break;
  case 'reveal':{
   D.conditions=!D.conditions;$one('.exam-body').classList.toggle('conditions',D.conditions);
   button.textContent=D.conditions?'收起题干':'查看题干';
   if(activeKey){
    const field=$one(`[data-key="${activeKey}"]`);
    if(!D.conditions)field?.focus({preventScroll:true});
    (field?.closest('.field')||field)?.scrollIntoView({block:'nearest'});
   }
   break;
  }
  case 'review':case 'following':case 'previous':case 'report':case 'progress':case 'resumeFeedback':case 'ability':case 'explain':handleReport(cmd,arg);break;
  default:handleInputTool(cmd,arg,other);
 }
}
frame.addEventListener('click',event=>{
 const menu=event.target.closest('.mast .links [data-do]');
 if(menu){
  const pages={'首页':['archive','all'],'学习室':['study','learn'],'错题本':['notebook','list'],'学习档案':['archive','mastery']};
  if(!menu.hasAttribute('aria-current'))window.open(studentNav.page(...pages[menu.textContent]),'_blank','noopener');
  return;
 }
 const b=event.target.closest('button');
 if(!b||b.disabled||!b.isConnected)return;
 if(b.dataset.scope)Scope.click(b);
 if(b.dataset.do)act(b);
});
frame.addEventListener('focusin',({target})=>{if(target.dataset.key)activeKey=target.dataset.key});
frame.addEventListener('input',({target})=>{
 if(target.id==='questionDraft'){D.chat=target.value;save();return}
 if(layer==='scope')Scope.input(target);
 else if(target.dataset.key)writeField(target);
 if(layer==='range')$one('[data-do=usePhoto]').disabled=!$one('.check-one input:checked');
});
frame.addEventListener('change',({target})=>{if(target.id==='upload')chooseFile(target.files[0])});
document.addEventListener('keydown',event=>{
 if(event.isComposing||el('bench').contains(event.target))return;
 if(!layer){
  if(event.target.matches('.mast [role=button]')&&['Enter',' '].includes(event.key)){event.preventDefault();event.target.click()}
  return;
 }
 if(event.key==='Escape'){event.preventDefault();cancelDialog()}
 if(event.key!=='Tab')return;
 const focusable=[...el('layer').querySelectorAll('button:enabled,input:enabled,textarea:enabled,select:enabled,[tabindex="0"]')].filter(n=>n.offsetWidth>0);
 const from=focusable.indexOf(document.activeElement),end=focusable.length-1;
 if(from<0||(event.shiftKey?from===0:from===end)){
  event.preventDefault();focusable[event.shiftKey?end:0]?.focus();
 }
});
window.addEventListener('popstate',()=>{
 guarded=false;
 if(D.view==='paper'||D.view==='unserved'||D.view==='reload'){
  guard();if(layer)cancelDialog();
  else if(D.offline)dialog('lostNetwork','网络断开了','请在恢复网络后再结束检测，当前作答已保留。',btn('dismiss','返回本题','action primary'));
  else if(D.view!=='reload')askLeave();
 }else if(layer)cancelDialog();
 else if(D.view==='report'){if(D.fromRecord){D.view='records';render()}else backSource()}
 else if(D.view==='mistake'&&D.backToReport)act($one('[data-do=reportBack]'));
 else if(D.view==='review'){
  if(D.fromMistake){D.view='mistake';render()}else handleReport('report');
 }
});
window.addEventListener('resize',fit);
window.addEventListener('pagehide',save);
if(sizes[params.get('device')])el('device').value=params.get('device');
el('bench').hidden=params.has('pure');
el('scene').innerHTML=Object.entries(groups).map(([name,group])=>`<optgroup label="${name}">${Object.entries(group).map(([key,[label]])=>`<option value="${key}">${label}</option>`).join('')}</optgroup>`).join('');
el('scene').onchange=()=>reset(el('scene').value);
el('reset').onclick=()=>reset(scene);
el('device').onchange=fit;
el('network').onclick=toggleNetwork;
el('keyboard').onclick=el('fold').onclick=()=>{
 manual=!manual;
 if(activeKey&&!layer)$one(`[data-key="${activeKey}"]`)?.focus({preventScroll:true});
 fit();
};
el('help').onclick=()=>{el('tips').hidden=!el('tips').hidden;el('help').setAttribute('aria-expanded',!el('tips').hidden);fit()};
let stored;
try{if(performance.getEntriesByType('navigation')[0]?.type==='reload')stored=JSON.parse(sessionStorage.getItem(storageKey))}catch{}
if(attempt()&&!(stored?.data?.view==='paper'&&stored.scene==='window'&&originalState()!=='ended'))observeOriginal();
else if(stored?.data){
 D=stored.data;config(stored.scene);guarded=!!history.state?.s35;
 if(D.view==='paper')checkReload();else render();
}
else reset(cases[params.get('scene')]?params.get('scene'):'milk');
