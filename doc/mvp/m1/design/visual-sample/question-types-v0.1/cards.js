// Standalone interaction samples. No service calls or student records.
const artwork=/* artwork */{};
const choice=(opts,right,how='one')=>({how,opts,right,name:how==='judge'?'判断':'选择'}),
      blank=(name,right)=>({how:'blank',name,right}),
      free=(name='解答')=>({how:'free',name}),
      part=(title,fields,why,form='')=>({title,fields,why,form});
const oil='一桶油，取出 24 升后，还剩原来的 2/5。', oils=['24 ÷ (1 − 2/5)','24 ÷ 2/5'];
const oilHint='把原来的油量看成一个整体。取出的 24 升对应哪一部分？',
      whyOil='取出的 24 升占原来的 1 − 2/5，也就是 3/5。所以原来有 24 ÷ 3/5 = 40（升）。';
const examples=[
 {title:'一桶油原来有多少升？',tag:'单选',page:8,pic:'oil',stem:oil,hint:oilHint,
  parts:[part('哪道算式能求出这桶油原来的升数？',[choice([...oils,'24 × (1 − 2/5)','24 × 2/5'],0)],whyOil)]},
 {title:'商比 6 大吗？',tag:'多选',page:6,highlight:2,pic:'paper',stem:'小禾写了四道除法算式。它们的被除数都是 6。',hint:'观察每一个除数，把它和 1 比一比。',
  parts:[part('哪些算式的商比 6 大？选出所有符合的算式。',[choice(['6 ÷ 1/2','6 ÷ 3/2','6 ÷ 3/4','6 ÷ 1'],[0,2],'many')],'A 和 C 的除数都在 0 和 1 之间，商分别为 12 和 8。B 的商是 4，D 的商是 6。')]},
 {title:'小禾算得对吗？',tag:'逐问判断',page:2,pic:'paper',stem:'把一张纸的 4/5 平均分给 2 个人。',hint:'每个人拿到的都是原来这部分的一半。想一想，一份比原来多还是少？',
  parts:[part('每人得到整张纸的 8/5。',[choice(['正确','错误'],false,'judge')],'一份比 4/5 少。4/5 ÷ 2 = 4/5 × 1/2 = 2/5，所以这句话是错的。'),
         part('每人得到原来这部分纸的 1/2。',[choice(['正确','错误'],true,'judge')],'两份一样大，每一份就是原来这部分的 1/2。注意这里的整体变了。')]},
 {title:'相等的分数',tag:'一问多空',page:3,pic:'paper',stem:'小禾想用三种分数表示同样长的一段纸带。',hint:'分子和分母要同时乘相同的非零数。先看第一个分母变成了几倍。',
  parts:[part('填一填，让下面的等式成立。',[blank('第 1 空','6'),blank('第 2 空','15')],'3/5 的分子和分母同时乘 2 得到 6/10，同时乘 3 得到 9/15。','fraction')]},
 {title:'聪聪一家有多高？',tag:'两问解答',page:8,highlight:3,pic:'height',stem:'聪聪的身高是 150 厘米。',hint:'先找出每一问里的整体。第二问用到的已知量，可以从第一问的结果里找到。',
  parts:[part('聪聪的身高是妈妈身高的 15/16，妈妈的身高是多少厘米？',[free()],'妈妈的身高 × 15/16 = 150 厘米，所以妈妈身高 150 ÷ 15/16 = 160（厘米）。'),
  part('妈妈的身高是爸爸身高的 8/9，爸爸的身高是多少厘米？',[free()],'爸爸身高 160 ÷ 8/9 = 180（厘米）。也可以算 150 ÷ (15/16 × 8/9)。')]},
 {title:'选择算式并说明理由',tag:'一问 · 选择和理由',page:8,pic:'oil',stem:oil,hint:oilHint,
  parts:[part('求这桶油原来有多少升，应该选哪道算式？请说明理由。',[choice(oils,0),free('理由')],whyOil)]},
 {title:'取出的油占几分之几？',tag:'两问 · 先选再解释',page:8,pic:'oil',stem:oil,hint:oilHint,
  parts:[part('哪道算式可以求出原来的油量？',[choice(oils,0)],whyOil),part('为什么要用取出的油量除以它对应的分率？',[free('理由')],'原来的油量 × 取出部分的分率 = 取出的油量。已知部分量和它对应的分率，求整体用除法。')]},
 {title:'读一读数轴',tag:'图中两空',page:7,highlight:1,stem:'数轴上相邻刻度间的距离相等，红旗在原点。',hint:'从 0 到 1 平均分成了 5 份。蓝旗前面有几份？',
  parts:[part('两面旗各表示哪个数？',[blank('① 红旗','0'),blank('② 蓝旗','3/5')],'起点是 0。每段长 1/5，从起点走过 3 段就是 3/5。','axis')]},
 {title:'画一画，分一分',tag:'在底图上作答',page:3,highlight:1,pic:'paper',stem:'下图表示一张纸，涂色部分占整张纸的 4/5。',hint:'试着把蓝色部分分成大小相同的两块。分法可以不同。',
  parts:[part('把涂色部分平均分成 2 份，画出分法，写出每份是整张纸的几分之几。',[free()],'可以沿中间的竖线把 4 个蓝格分成 2 组，也可以横着平分。每一份都是整张纸的 2/5。','draw')]}
];
function category(q){
 const types=new Set(q.parts.flatMap(p=>p.fields.map(f=>({one:'选择题',many:'选择题',judge:'判断题',blank:'填空题',free:'解答题'})[f.how])));
 return types.size===1?[...types][0]:'解答题';
}
// Keep the two oil examples comparable in practice without repeating the same item in a test.
const testCases={
 0:{...examples[0],title:'一桶油能装几瓶？',stem:'有 6 升油，每瓶装 3/4 升。',parts:[part('把油全部分装好，一共需要几个瓶子？',[choice(['8 个','6 个','4 个','9 个'],0)],'6 升里有几个 3/4 升，就能装几瓶。6 ÷ 3/4 = 8（个）。')]},
 2:{...examples[2],title:'算式的转化正确吗？',stem:'小禾把两道分数除法算式改写成了乘法。',parts:[
 part('5/6 ÷ 3/4 = 6/5 × 3/4。',[choice(['正确','错误'],false,'judge')],'被除数保持不变，除数要换成它的倒数。正确的算式是 5/6 × 4/3。'),
 part('3/7 ÷ 5 = 3/7 × 1/5。',[choice(['正确','错误'],true,'judge')],'5 的倒数是 1/5，所以这一步转化正确。')]},
 6:{...examples[6],title:'纸带有多长？',pic:'paper',stem:'一段纸带长 3/5 米，正好是另一段纸带长度的 3/4。',parts:[
 part('求另一段纸带的长度，应选哪道算式？',[choice(['3/5 ÷ 3/4','3/5 × 3/4'],0)],'已知 3/4 对应的长度，求整体用除法。3/5 ÷ 3/4 = 4/5（米）。'),
 part('哪一段纸带的长度是单位“1”？说明理由。',[free('理由')],'另一段纸带的长度是单位“1”，因为第一段的长度是拿它作标准来比较的。')]}
};
const testItem=k=>testCases[k]||examples[k],forRecord=r=>r.quiz?testItem(r.idx):examples[r.idx];
const num=n=>String.fromCharCode(65+n), address=(q,n)=>q.parts.length===1?'':'第 '+(n+1)+' 问',
      empty=q=>q.parts.map(p=>({values:p.fields.map(()=>null),raw:'',text:'',pics:[],targets:[],strokes:[]})),
      answers=()=>work, item=()=>mode==='test'?testItem(pos):mode==='report'&&reportRows[openRecord]?forRecord(reportRows[openRecord]):examples[pos], locked=()=>!!(received||pending||busy||mode==='report');
let work,mode='study',pg=8,pos=0,records=[],practice=[],past=[],received=false,busy=false,pending=false,fault='',toastTimer,quizId='',chats=[],readOnly=false,openRecord,canvasLine=null;
const originKey='deermind.question-demo.v1:',cacheKey=originKey+location.search;
const fieldPoint=(n,j)=>n+'-'+j;
const inputValue=(a,f,j)=>f.how==='free'?a.text.trim()||a.strokes.length:a.values[j];
const isSet=value=>Array.isArray(value)?value.length>0:typeof value==='string'?!!value.trim():value!==null&&value!==undefined;
function filled(a,f,j){
 return (f.how==='free'?!!(a.text.replaceAll('□/□','').trim()||a.strokes.length):isSet(a.values[j]))||a.pics.some((_,k)=>a.targets[k]==null||a.targets[k]===j)
}
function status(q,parts){
 const absent=[];let count=0,full=0;
 q.parts.forEach((p,n)=>{
  let missed=0;
  p.fields.forEach((f,j)=>{
   if(filled(parts[n],f,j))count++;
   else {missed++;absent.push({n,j,label:[address(q,n),p.fields.length===1&&q.parts.length>1?'':f.name].filter(Boolean).join(' · ')})}
  });
  if(!missed)full++;
 });
 return {absent,count,full}
}
function prolog(q,exam=false){
 const img=q.pic?'<img draggable="false" class="sceneArt" alt="" src="'+(artwork[q.pic]||'art/'+q.pic+'.svg')+'">':'';
 return exam?'<div class="stem">'+math(q.stem)+'</div>'+img:
 '<div class="intro"><div class="introText">'+math(q.stem)+'</div>'+img+'</div>';
}
function axis(){
 return '<svg class="axis" viewBox="0 0 460 116" role="img" aria-label="从红旗处开始等分 5 段，蓝旗在第 3 段终点，最后一段终点是 1"><path d="M19 81H446l-9-5m9 5-9 5" fill="none" stroke="#5a7197" stroke-width="2"/>'+
 [0,1,2,3,4,5].map(k=>'<path d="M'+(42+74*k)+' 75v12" stroke="#5a7197" stroke-width="2"/>').join('')+
 [42,264].map((x,n)=>'<g transform="translate('+x+' 0)" fill="'+(n?'#3564df':'#db6350')+'"><path d="M0 81V15" stroke="currentColor" stroke-width="2"/><path d="M1 15H38L29 26 38 37H1Z"/><text x="14" y="31" font-size="15" font-weight="bold" fill="white">'+(n+1)+'</text><circle cx="0" cy="81" r="4"/><text x="0" y="107" text-anchor="middle" font-size="20">'+(n?'②':'①')+'</text></g>').join('')+
 '<text x="412" y="107" text-anchor="middle" font-size="20" fill="#273d60">1</text></svg>'
}
function drawing(a,n,ro){
 return '<div class="paperTask"><div class="gridPaper">'+Array.from({length:5},()=>'<span></span>').join('')+
 '<svg role="img" aria-label="五格纸中前四格涂色" viewBox="0 0 400 116" preserveAspectRatio="none" class="ink" data-pad="'+n+'">'+ink(a)+'</svg></div>'+
 (ro?'':'<div class="row drawTools"><span>'+i('square-pen')+'直接在图上画线</span><div class="flex">'+b('undo:'+n,i('undo-2')+'撤销','link','撤销上一笔',!a.strokes.length)+b('wipe:'+n,'清空','link','清空笔迹',!a.strokes.length)+'</div></div>')+'</div>'
}
const ink=a=>a.strokes.map(line=>'<polyline points="'+line.map(p=>p.join(',')).join(' ')+'" fill="none" stroke="#b54a20" stroke-width="3.3" stroke-linecap="round" stroke-linejoin="round"/>').join('');
function selected(f,value,o){return f.how==='many'?value?.includes(o):f.how==='judge'?value===(o===0):value===o}
function selections(f,n,j,a,ro){
 const multi=f.how==='many',judge=f.how==='judge';
 return '<div class="pickGrid '+f.how+'" role="group" aria-label="'+(multi?'多选':judge?'判断':'单选')+'">'+f.opts.map((s,k)=>{
  const active=!!selected(f,a.values[j],k);
  const body=(judge?i(k?'x':'check'):'<span class="ab">'+num(k)+'</span>')+'<span>'+math(s)+'</span><span class="tick">'+(active?i('check'):'')+'</span>';
  return '<button type="button" data-do="pickAnswer:'+n+'-'+j+'-'+k+'" class="pickOption" aria-pressed="'+active+'" '+(ro?'disabled':'')+'>'+body+'</button>'
 }).join('')+'</div>'
}
function blanks(p,n,a,ro){
 const field=j=>{
  const title=p.fields[j].name,val=a.values[j];
  const l=filled(a,p.fields[j],j)?'看图':'未答';
  return ro?'<span class="slot saved '+(isSet(val)?'':'muted')+'" aria-label="'+title+'">'+(isSet(val)?math(val):l)+'</span>':
  '<span class="slotBox"><input class="slot" type="text" autocomplete="off" inputmode="'+(p.form==='axis'&&j===1?'text':'numeric')+'" data-slot="'+n+'-'+j+'" aria-label="'+title+'" placeholder=" " value="'+escape(val??'')+'"><span aria-hidden="true">'+(j?'②':'①')+'</span></span>'
 };
 if(p.form==='axis')return '<div class="lineTask">'+axis()+'<div class="axisFill">'+p.fields.map((f,j)=>'<label>'+f.name+field(j)+'</label>').join('')+'</div></div>';
 return '<div class="formula">'+fraction(3,5)+'<span>=</span>'+fraction(field(0),10)+'<span>=</span>'+fraction(9,field(1))+'</div>';
}
function photoTools(n,hasText){
 return '<div class="thumbs"></div><div class="aTools">'+(hasText?b('keys:'+n,i('calculator')+'数学键盘'):'')+b('shoot:'+n,i('camera')+'拍照')+b('file:'+n,i('image-up')+'传图')+b('reuse:'+n,i('images')+'选已有图片','reuse')+(hasText?'<small class="capacity"></small>':'')+'</div><div class="keypad"></div>'
}
function photos(a,n,ro){
 return a.pics.map((src,k)=>{
  const f=item().parts[n].fields;
  const label=f.length===1?'':a.targets[k]==null?'整问':f[a.targets[k]].name;
  const action='large:'+n+'-'+k;
  return '<div class="attachment">'+b(action,'<img src="'+src+'" alt="放大图片 '+(k+1)+'">')+(ro?'':icon('detach:'+n+'-'+k,'x','移除图片 '+(k+1)))+'</div>'+(label?(ro?'<small>'+label+'</small>':b('scope:'+n+'-'+k,label+i('chevron-down'),'scopeBtn','图片范围，'+label)):'')
 }).join('');
}
function freeEdit(n,f,a,ro){
 if(ro)return (a.text?'<div class="given">'+math(a.text)+'</div>':!a.pics.length&&!a.strokes.length?'<div class="given muted">未填写'+f.name+'</div>':'');
 return '<div class="entry"><div role="textbox" aria-multiline="true" aria-label="'+[address(item(),n),f.name].filter(Boolean).join(' ')+'" class="editor" contenteditable="true" spellcheck="false" data-hint="'+(f.name==='理由'?'说说你这样选的理由…':'写下你的想法，或拍照作答…')+'">'+a.raw+'</div>'+photoTools(n,true)+'</div>';
}
function units(q,parts,ro=false,graded=true){
 return q.parts.map((p,n)=>{
  const a=parts[n], title=address(q,n),multi=p.fields[0].how==='many';
  let body='<div class="askTitle">'+(title?'<em aria-label="'+title+'">'+(n+1)+'</em>':'')+'<span>'+math(p.title)+'</span></div>';
  if(p.form==='draw')body+=drawing(a,n,ro);
  if(p.fields[0].how==='blank')body+=blanks(p,n,a,ro);
  else body+=p.fields.map((f,j)=> f.how==='free'?freeEdit(n,f,a,ro):selections(f,n,j,a,ro)).join('');
  if(!ro&&!p.fields.some(f=>f.how==='free'))body+='<div class="photoOnly">'+photoTools(n,false)+'</div>';
  if(ro&&a.pics.length)body+='<div class="thumbs">'+photos(a,n,true)+'</div>';
  return '<div class="ask" data-index="'+n+'">'+body+(ro&&graded?outcome(q,n,a):'')+'</div>';
 }).join('');
}

function result(q,n,a){
 const p=q.parts[n],miss=[],errors=[],uncertain=[],right=[];
 p.fields.forEach((f,j)=>{
  const v=a.values[j];
  if(!filled(a,f,j))return miss.push(f.name);
  if(a.pics.some((_,k)=>a.targets[k]==null||a.targets[k]===j)||f.how==='free')return uncertain.push(f.name);
  let ok=v===f.right;
  if(f.how==='many')ok=v.length===f.right.length&&v.every(x=>f.right.includes(x));
  if(f.how==='blank'){
   const s=v.replace(/\s/g,''),pair=s.match(/^(-?\d+)(?:\/(\d+))?$/);
   if(!pair&&!/^\-?\d+(\.\d+)?$/.test(s)||pair?.[2]&&+pair[2]===0)return uncertain.push(f.name);
   const value=pair?+pair[1]/(pair[2]||1):Number(s);
   ok=value===(f.right==='3/5'?.6:+f.right);
  }
  (ok?right:errors).push(f.name)
 });
 const kind=errors.length?'bad':uncertain.length?'wait':miss.length?'miss':'good';
 let msg=kind==='bad'?(p.fields.length>1?errors.join('、')+'有误':'再想一想'):kind==='wait'?'暂时无法判断':kind==='miss'?(right.length?'已答部分正确':'未作答'):'答对了';
 if(miss.length&&(right.length||errors.length||uncertain.length))msg+=' · '+miss.join('、')+'未答';
 if(uncertain.length&&right.length)msg=right.join('、')+'正确 · '+uncertain.join('、')+'待核对';
 if(uncertain.length&&errors.length)msg+=' · '+uncertain.join('、')+'待核对';
 return {kind,msg}
}
function outcome(q,n,a){
 const {kind,msg}=result(q,n,a),p=q.parts[n];
 return '<div class="verdict '+kind+'"><strong>'+i(({bad:'circle-x',good:'circle-check',wait:'circle-help',miss:'info'})[kind])+msg+'</strong>'+
 (kind==='wait'?'<div>原型保留了你的作答。可以展开参考思路，自己对照一下。</div>':'')+
 '<details '+(kind==='bad'?'open':'')+'><summary>参考思路'+i('chevron-down')+'</summary><div>'+math(p.why)+'</div></details></div>'
}
function present(q,parts,ro=false,feedback=true){
 return '<div class="exercise"><div class="practicePurpose">'+i('square-pen')+'随堂练习 · 不计入掌握情况<span class="kind">'+category(q)+(q.tag==='单选'||q.tag==='多选'?' · '+q.tag:'')+'</span></div>'+prolog(q)+units(q,parts,ro,feedback)+
 (ro?'':'<div class="row submitDock"><span id="qCount"></span>'+b('turnIn','提交作答'+arrow,'primary','',true)+'</div>')+'</div>'
}
function persist(){
 if(readOnly)return;
 try{sessionStorage.setItem(cacheKey,JSON.stringify({mode,pos,work,practice,records,past,received,pending,route:location.hash,quizId,returnTo}))}
 catch{notice('当前页面保留了作答，刷新前请先提交。')}
}
function stash(){if(mode==='study'&&!readOnly)practice[pos]={parts:work,received}}
function path(name){history.replaceState(null,'',location.pathname+location.search+'#'+name)}
function startPractice(k,reset=false){
 if(mode==='study'&&work)stash();
 if(reset)practice[k]=null;
 mode='study';readOnly=false;pending=busy=false;pos=k;work=practice[k]?.parts||empty(item());received=practice[k]?.received||false;
 chats=[];path('practice-'+(pos+1));mountPractice();persist()
}
function mountPractice(){
 const q=item();pg=q.page;zoom=1;drag=null;boxMode=false;
 const ref=q.highlight!=null?refAt(pg,q.highlight):null;
 room={title:q.title,pg,scroll:0,focus:ref,lessonRef:ref||{page:pg},ref:null};
 watcher?.disconnect();mountDesk();paintPractice();
 setLayout(innerWidth<920?2:layout===0?1:layout??1,true);drawPage();wirePage();
 watcher=new ResizeObserver(sizePage);watcher.observe($('.paperArea'));
}
function paintPractice(){
 const q=item(),host=$('.thread');
 $('.dialogue>.submitDock')?.remove();
 host.innerHTML='<article class="tutorMsg">'+present(q,work,!!received,!received?.late)+'</article>'+
 (received?'<div class="teacherName">小鹿老师</div><div class="reply">'+(received.late?'已经收到你的作答，反馈还在路上。'+b('fetchFeedback','查看最新反馈','link'):'作答已保存。可以展开每问的参考思路，也可以再试一次。')+'</div>':'')+
 '<div id="talk"></div>';
 $('.suggest').innerHTML=(received?b('redo',i('rotate-ccw')+'再做一次','nextHint'):b('hint',i('lightbulb')+'给我一点提示','nextHint'))+
 b('nextSample','下一题'+go,'nextHint')+b('begin',i('clipboard-check')+'开始检测','nextHint');
 if(!received){
  const dock=$('.submitDock'),photos=$('.photoOnly');
  if(photos&&q.parts.length===1&&q.parts[0].fields.length===1){
   photos.append(dock);dock.prepend(photos.querySelector('.aTools'))
  }else if(q.parts.length>1||q.parts[0].form==='draw')host.after(dock);
  checkAnswers()
 }
 if(pending)waitPanel();host.scrollTop=0;
}
function talk(text,question=''){
 const el=$('#talk');
 el.insertAdjacentHTML('beforeend',(question?'<div class="studentLine"><div>'+math(question)+'</div>'+art('avatar')+'</div>':'')+
  '<article class="tutorMsg"><div class="teacherName">小鹿老师</div><p>'+math(text)+'</p></article>');$('.thread').scrollTop=$('.thread').scrollHeight;
}
function submitLine(text){
 if(!text.trim())return;
 if(/选择题|判断题|填空题|解答题/.test(text)&&!room.ref){
  const k=examples.findIndex(q=>text.includes(category(q)));startPractice(k);return
 }
 const ref=room.ref;room.ref=null;room.focus=ref;$('#message').value='';$('[data-do=send]').disabled=true;paintFocus();
 talk(ref?.guide||item().hint,ref?'第 '+ref.page+' 页 · '+ref.label+'　'+text:text)
}
function gallery(){
 modal('题目练习','<div class="subtle">第一单元 · 分数除法</div><div class="gallery">'+examples.map((q,k)=>{
 const d=practice[k],saved=mode==='study'&&pos===k?received:d?.received;
 return option('sample:'+k,'<span class="order">'+String(k+1).padStart(2,'0')+'</span>'+q.title,category(q)+' · '+q.tag+(saved?' · 已提交':d&&status(q,d.parts).count?' · 已作答':''),'',mode==='study'&&pos===k)
 }).join('')+'</div><div class="galleryFoot">'+b('states',i('list-checks')+'查看交互状态','link')+b('begin','开始检测'+arrow,'primary')+'</div>',true)
}
function states(){
 modal('交互状态示例','<p class="hint">仅本地演示。文字、照片和笔迹不接入真实判题服务。</p>'+
 option('demo:partial','一问多空 · 已填一空','试试提交后返回补答，或确认留空。','square-pen')+
 option('demo:mix','选择已答，理由未写','检查一问多项的漏答提示。','list-checks')+
 option('demo:error','提交失败','保留草稿，可重新提交。','refresh-ccw')+
 option('demo:pending','提交结果待确认','先查询原提交，避免重复交卷。','circle-help')+
 option('demo:late','作答已收到，反馈暂未到','查看已交原答，再获取反馈。','clock-3')+
 option('demo:image','图片上传失败','重试或移除，其他输入保留。','file-image')+
 option('demo:review','检测报告与原题回看','正确、错误、留空、跳过和待核对。','clipboard-check')+
 option('gallery','返回全部例题','','arrow-left'),true)
}
function begin(){
 confirmBox('开始分数除法检测？','本次共 9 道题。检测中可以确认跳过，结束后一起看反馈。练习中写下的内容会保留。','startQuiz','开始检测','继续练习')
}
function startQuiz(k=0){
 if(mode==='study')returnTo=pos;
 stash();watcher?.disconnect();quizId=Date.now();readOnly=false;mode='test';pending=busy=received=false;
 records=Array.from({length:k},(_,n)=>({idx:n,parts:empty(testItem(n)),skip:true,quiz:quizId}));pos=k;work=empty(item());showQuiz()
}
function showQuiz(){
 const q=item(),last=pos===examples.length-1,skip=records[pos]?.skip;
 path('quiz-'+(pos+1));
 const receipt='<section class="receipt '+(skip?'skipped':'')+'">'+i(skip?'skip-forward':'check')+'<h1>第 '+(pos+1)+' 题'+(skip?'已跳过，未评价':'已收到')+'</h1><p>'+(last?'本次检测已结束，可以查看每道题的作答。':'还剩 '+(examples.length-pos-1)+' 题，检测结束后一起看结果。')+'</p>'+b('nextQ',(last?'查看结果':'继续下一题')+arrow,'primary')+'</section>';
 view.innerHTML=examHeader()+'<main class="quiz">'+(received?receipt:
 '<div class="spread"><section class="story '+(!q.pic?'noFig':'')+'"><div class="qidx">第 '+(pos+1)+' 题 · '+category(q)+(q.tag==='多选'||q.tag==='单选'?'（'+q.tag+'）':'')+'</div><h1>'+q.title+'</h1>'+prolog(q,true)+'</section>'+
 '<section class="answerPane"><div class="row"><h2>我的作答</h2><span id="qCount"></span></div>'+units(q,work)+'</section></div><footer class="qfoot">'+b('query',i('circle-help')+'我有疑问','hintBtn')+'<div class="flex">'+b('skip','跳过本题','secondary')+b('turnIn','提交作答'+arrow,'primary','',true)+'</div></footer>')+'</main>';
 if(last&&received)$('[data-do=quit]').remove();
 if(!received)checkAnswers();if(pending)waitPanel();window.scrollTo(0,0);persist();
}
function mockResults(){
 return examples.map((q,idx)=>{
  const parts=empty(q),f=parts[0];
  if(idx===0)f.values[0]=0;
  if(idx===1)f.values[0]=[0,1];
  if(idx===2){f.values[0]=false;parts[1].values[0]=false}
  if(idx===3)f.values=['6',null];
  if(idx===4){f.text='150 ÷ 15/16 = 160（厘米）';parts[1].text='160 ÷ 8/9 = 180（厘米）'}
  if(idx===5)f.values[0]=0;
  if(idx===6)f.values[0]=1;
  if(idx===7)f.values=['0','3/5'];
  return {idx,parts,skip:idx===8,quiz:'demo'}
 })
}
function verdict(r){
 if(r.skip)return ['miss','已跳过'];
 if(r.late)return ['wait','等待反馈'];
 const q=forRecord(r),kinds=q.parts.map((_,n)=>result(q,n,r.parts[n]).kind),gap=status(q,r.parts).absent.length;
 return kinds.includes('bad')?['bad',gap?'有误 · 有漏答':'再想一想']:gap?['miss','有漏答']:kinds.includes('wait')?['wait','待核对']:['good','答对了']
}
let reportRows=[],returnTo=0;
function inspect(k){
 const r=reportRows[k];pos=r.idx;work=r.parts;
 openRecord=k;
 const q=forRecord(r);
 modal(q.title,'<div class="recordSheet"><div class="row"><span class="subtle">'+category(q)+' · '+q.tag+'</span><b class="'+verdict(r)[0]+'">'+verdict(r)[1]+'</b></div>'+prolog(q)+units(q,work,true,!r.late)+
 '<div class="row recordFoot">'+b('close','返回列表','secondary')+(k<reportRows.length-1?b('inspect:'+(k+1),'下一题'+go,'primary'):'')+'</div></div>');
 panel.className='recordPanel'
}
function showReport(rows,demo=false,log=false,ended=false){
 stash();watcher?.disconnect();if(mode==='study')returnTo=pos;
 mode='report';reportRows=rows;readOnly=true;pending=busy=false;
 if(!demo&&!log){past=[...past.filter(r=>!r.quiz||r.quiz!==quizId),...rows.map(r=>({...r,quiz:quizId}))];try{sessionStorage.setItem(cacheKey,JSON.stringify({past,practice,route:'#report',records:rows,mode:'report',ended,returnTo,quizId}))}catch{}}
 path(demo?'review':log?'history':'report');
 const title=log?'学习记录':demo?'检测报告示例':ended?'检测已结束':'检测完成';
 view.innerHTML='<header class="bar qbar"><div class="flex">'+b('back',art('brand')+'DeerMind','logo')+'<span class="sep"></span><b>第一单元 · 分数除法</b></div>'+b('back',i('arrow-left')+'返回练习','secondary')+'</header>'+
 '<main class="reviewPage"><div class="report"><div class="row"><div><h1>'+title+'</h1><p class="subtle">'+(log?'本次浏览中的提交记录，点击可回看原答。':(ended?'仅保留结束前已处理的题。':'')+'共提交 '+rows.filter(r=>!r.skip).length+' 题，跳过 '+rows.filter(r=>r.skip).length+' 题。')+'</p></div>'+art('deer','deerBadge')+'</div>'+
 (rows.length?'': '<div class="empty">还没有作答记录，先选道题试试吧。</div>')+
 rows.map((r,k)=>{const q=forRecord(r),[cl,msg]=verdict(r);return b('inspect:'+k,'<span class="rank">'+(k+1)+'</span><span class="itemTitle">'+q.title+'<small>'+(log?(r.quiz?'检测':'练习')+' · ':'')+category(q)+' · '+q.tag+'</small></span><span class="'+cl+'">'+msg+'</span>'+go,'reportRow')}).join('')+
 '<div class="end">'+b('gallery','选择练习','secondary')+b('back','回到练习'+arrow,'primary')+'</div></div></main>';
 window.scrollTo(0,0)
}

function addPic(n,url){
 if(locked())return;
 if(fault==='image'){
  fault='';retryPhoto={n,url};
  return modal('图片没有传成功','<p>其他作答已保留，可以重新上传或移除这张图片。</p><div class="end">'+b('close','移除图片','secondary')+b('retryPic','重新上传','primary')+'</div>');
 }
 const a=work[n],used=new Set(work.flatMap(x=>x.pics));
 if(!used.has(url)&&used.size>=6){modal('图片数量已达上限','每题最多可使用 6 张不同的图片。可复用已有图片。');return}
 if(!a.pics.includes(url)){a.pics.push(url);a.targets.push(null)}
 panel.close();checkAnswers()
}
function checkAnswers(){
 if(locked())return;
 const q=item(),all=[];
 work.forEach((a,n)=>{
  const el=box(n),ed=editor(n);
  if(ed){a.raw=ed.innerHTML;a.text=plain(ed);all.push(a.text)}
  if(a.strokes.length)all.push(ink(a));
  all.push(...a.values.filter(x=>typeof x==='string'));
  el.querySelector('.thumbs').innerHTML=photos(a,n,false);
  el.querySelector('.reuse').hidden=!otherPics(n).length;
  el.querySelectorAll('.pickOption').forEach(btn=>{
   const [,j,k]=btn.dataset.do.split(':')[1].split('-').map(Number);
   const on=!!selected(q.parts[n].fields[j],a.values[j],k);
   btn.setAttribute('aria-pressed',on);btn.querySelector('.tick').innerHTML=on?i('check'):''
  });
 });
 const left=4096-[...all.join('')].length;
 document.querySelectorAll('.capacity').forEach(e=>e.textContent=left<400?'还可写 '+Math.max(left,0)+' 字':'');
 const {count,full,absent}=status(q,work);
 const stat=$('#qCount');
 stat.classList.toggle('bad',left<0);
 stat.textContent=left<0?'超出 '+(-left)+' 字，请精简后提交':q.parts.length>1?'已填写 '+full+' / '+q.parts.length+' 问':(q.parts[0].fields.length>1?'已填写 '+count+' / '+(count+absent.length)+' 项':mode==='test'?'已填写 '+full+' / 1 问':'');
 if(mode==='study'&&q.parts[0].form==='draw'&&left>=0)stat.innerHTML=b('writeResult',i('square-pen')+'填写结果','link');
 $('[data-do=turnIn]').disabled=!count||left<0;
 stash();persist()
}
function focusMissing(){
 const m=status(item(),work).absent[0];if(!m)return;
 const a=box(m.n),f=item().parts[m.n].fields[m.j];
 const target=f.how==='free'?editor(m.n):f.how==='blank'?a.querySelectorAll('.slot')[m.j]:a.querySelector('.pickOption');
 target.focus({preventScroll:true});target.scrollIntoView({block:'center'});
}
function trySubmit(){
 const {absent,count}=status(item(),work);
 if(locked()||!count)return;
 if(absent.length){
  const description=absent.map(({label})=>'<li>'+label+'还没答</li>').join('');
  modal('还有 '+absent.length+' 处没答','<ul class="gapList">'+description+'</ul><p>要回去补上吗？也可以只提交已答的内容。</p><div class="end">'+b('confirm','仍然提交','secondary')+b('fill','返回补答','primary')+'</div>');
 }else sendAnswer()
}
function waitPanel(){
 modal('正在确认提交结果','<p>刚才的作答已经保留。先查看提交结果，无需重复提交。</p><div class="end">'+b('verify','查看提交结果','primary')+'</div>');
 panel.querySelector('[data-do=close]').hidden=true;
 panel.querySelector('[data-do=verify]').focus()
}
function sendAnswer(skip=false){
 if(locked())return;
 busy=true;panel.close();view.inert=true;
 const submit=$('[data-do=turnIn]');submit.textContent='提交中…';submit.disabled=true;
 setTimeout(()=>{
  if(fault==='error'||!navigator.onLine){
   busy=false;view.inert=false;fault='';submit.innerHTML='提交作答'+arrow;checkAnswers();
   return skip?confirmBox('跳过操作没有成功','请检查网络连接后再试。','doSkip','重新跳过'):confirmBox('作答没有提交成功','原来的回答都在。请检查网络连接后重试。','retry','重新提交','返回检查')
  }
  if(fault==='pending'){busy=false;pending=true;fault='';persist();waitPanel();return}
  saveAnswer(skip)
 },430);
}
function saveAnswer(skip=false){
 busy=pending=false;view.inert=false;panel.close();
 const saved={idx:pos,parts:structuredClone(skip?empty(item()):work),skip,late:fault==='late',id:Date.now()};fault='';
 received=saved;
 if(mode==='test'){saved.quiz=quizId;records.push(saved);showQuiz();return}
 past.push(saved);stash();persist();paintPractice();
 const target=$('.verdict.bad')||$('.verdict')||$('.reply');target?.scrollIntoView({block:'nearest'})
}
function stateDemo(which){
 if(which==='review'){showReport(mockResults(),true);return}
 const k=({partial:3,mix:5,error:0,pending:0,late:1,image:4})[which];startPractice(k,true);const a=work[0];
 if(which==='partial'){a.values[0]='6';$('.slot').value='6'}
 else if(which==='image'){
  editor(0).textContent='150 ÷ 15/16 = 160（厘米）';checkAnswers();
  const canvas=document.createElement('canvas');canvas.width=640;canvas.height=220;
  const ctx=canvas.getContext('2d');ctx.fillStyle='#fffdf4';ctx.fillRect(0,0,640,220);ctx.fillStyle='#285489';ctx.font='28px sans-serif';
  ['150 ÷ 15/16 = 160（厘米）','160 ÷ 8/9 = 180（厘米）'].forEach((line,k)=>ctx.fillText(line,40,80+k*65));
  fault=which;addPic(0,canvas.toDataURL());return
 }else a.values[0]=which==='late'?[2,0]:0;
 checkAnswers();
 if(['error','pending','late'].includes(which)){fault=which;sendAnswer()}
}
function drawStroke(e,el){
 const r=el.getBoundingClientRect();
 const point=[Math.round((e.clientX-r.left)*400/r.width),Math.round((e.clientY-r.top)*116/r.height)];
 const last=canvasLine.at(-1);if(last&&Math.hypot(point[0]-last[0],point[1]-last[1])<4)return;
 canvasLine.push(point);el.innerHTML=ink(work[+el.dataset.pad]);
}
document.addEventListener('pointerdown',e=>{
 const el=e.target.closest('.ink');if(locked()||!el||e.button!==0||!e.isPrimary)return;
 el.setPointerCapture(e.pointerId);canvasLine=[];work[+el.dataset.pad].strokes.push(canvasLine);drawStroke(e,el)
});
document.addEventListener('pointermove',e=>{
 const el=e.target.closest('.ink');if(el&&canvasLine&&el.hasPointerCapture(e.pointerId))drawStroke(e,el)
});
document.addEventListener('lostpointercapture',e=>{
 if(!e.target.matches('.ink')||!canvasLine||locked())return;
 const n=+e.target.dataset.pad;if(canvasLine.length<2)work[n].strokes.pop();canvasLine=null;refreshPad(n)
});
function refreshPad(n){
 box(n).querySelector('.ink').innerHTML=ink(work[n]);
 box(n).querySelectorAll('.drawTools button').forEach(btn=>btn.disabled=!work[n].strokes.length);checkAnswers()
}
document.addEventListener('input',e=>{
 if(e.target.id==='message')$('[data-do=send]').disabled=!e.target.value.trim();
 if(e.target.matches('.slot')&&!locked()){
  const [n,j]=e.target.dataset.slot.split('-').map(Number);work[n].values[j]=e.target.value;checkAnswers();
 }
});
document.addEventListener('keydown',e=>{
 if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){
  if(e.target.id==='message'){e.preventDefault();submitLine(e.target.value)}
  if(e.target.matches('.slot')){const slots=[...document.querySelectorAll('.slot')];slots[slots.indexOf(e.target)+1]?.focus()}
 }
});
panel.addEventListener('cancel',e=>{if(pending)e.preventDefault()});
panel.addEventListener('click',e=>{
 if(e.target!==panel||pending)return;
 const r=panel.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)panel.close()
});
document.addEventListener('click',e=>{
 const btn=e.target.closest('[data-do]');if(!btn||btn.disabled||busy)return;
 const [a,val='']=btn.dataset.do.split(':'),[n,j,k]=val.split('-').map(Number);
 if(pending&&a!=='verify')return;
 if(a==='close'){if($('#shot')&&mode==='report')inspect(openRecord);else panel.close();return}
 if(['sample','demo','startQuiz','verify','fill','confirm','retry','doSkip','finish','back','target','proceed'].includes(a))panel.close();
 if(toolCommand(a,val))return;
 if(mode==='study'&&studyCommand(a,val))return;
 switch(a){
  case 'home':case 'gallery':case 'progress':gallery();break;
  case 'profile':case 'states':states();break;
  case 'history':showReport(past.slice().reverse(),false,true);break;
  case 'sample':startPractice(n);break;
  case 'demo':stateDemo(val);break;
  case 'nextSample':startPractice((pos+1)%examples.length);break;
  case 'back':startPractice(returnTo);break;
  case 'redo':startPractice(pos,true);break;
  case 'hint':talk(item().hint,'给我一点提示');break;
  case 'writeResult':editor(0).focus({preventScroll:true});editor(0).scrollIntoView({block:'center'});break;
  case 'send':submitLine($('#message').value);break;
  case 'symbols':{
   const el=$('#symbols');el.innerHTML=el.textContent?'':['+','−','×','÷','=','/','(',')','<','>'].map(c=>b('sym:'+c,escape(c))).join('');break
  }
  case 'sym':{const m=$('#message');m.setRangeText(val,m.selectionStart,m.selectionEnd,'end');m.focus();m.dispatchEvent(new Event('input',{bubbles:true}));break}
  case 'pickAnswer':{
   if(locked())break;
   const f=item().parts[n].fields[j],a=work[n],v=a.values[j];
   if(f.how==='many')a.values[j]=v?.includes(k)?v.filter(x=>x!==k):[...(v||[]),k];
   else a.values[j]=f.how==='judge'?k===0:k;
   checkAnswers();break
  }
  case 'undo':work[n].strokes.pop();refreshPad(n);break;
  case 'wipe':work[n].strokes=[];refreshPad(n);break;
  case 'scope':{
   const fields=item().parts[n].fields;
   modal('这张图片回答了哪里？',['整问',...fields.map(f=>f.name)].map((s,k)=>option('target:'+n+'-'+j+'-'+k,s,'','',(work[n].targets[j]??-1)+1===k)).join(''));break
  }
  case 'target':work[n].targets[j]=k?k-1:null;checkAnswers();break;
  case 'turnIn':trySubmit();break;
  case 'fill':focusMissing();break;
  case 'confirm':case 'retry':sendAnswer();break;
  case 'verify':saveAnswer();break;
  case 'fetchFeedback':received.late=false;past.forEach(r=>{if(r.id===received.id)r.late=false});paintPractice();persist();break;
  case 'begin':begin();break;
  case 'startQuiz':startQuiz();break;
  case 'query':confirmBox('对这道题有疑问？','检测中暂不提供提示。可以先作答，也可以跳过本题，检测结束后再看参考思路。','proceed','继续作答','跳过本题','skip');break;
  case 'skip':confirmBox('跳过这道题？','本题将不参与评价，跳过后不能返回作答。','doSkip','确认跳过');break;
  case 'doSkip':sendAnswer(true);break;
  case 'quit':confirmBox('提前结束检测？','已提交的题会保留。未提交的答案不会计入，结束后不能继续本次检测。','finish','结束检测','继续检测');break;
  case 'finish':showReport(records,false,false,true);break;
  case 'nextQ':if(pos===examples.length-1)showReport(records);else{pos++;received=false;work=empty(item());showQuiz()}break;
  case 'inspect':inspect(n);break;
 }
});
function boot(){
 let saved;
 try{saved=JSON.parse(sessionStorage.getItem(cacheKey))}catch{}
 practice=saved?.practice||[];past=saved?.past||[];returnTo=saved?.returnTo??0;quizId=saved?.quizId||'';
 const route=location.hash.slice(1),k=Number(route.split('-')[1])-1;
 if(route==='review')return showReport(mockResults(),true);
 if(route==='history')return showReport(past.slice().reverse(),false,true);
 if(route==='report'&&saved?.records){mode='report';return showReport(saved.records,false,false,saved.ended)}
 if(saved&&saved.route===location.hash&&(saved.mode==='test'||saved.pending)){
  ({mode,work,pos,records,received,pending,quizId}=saved);
  if(pending)view.inert=true;
  if(mode==='test')showQuiz();else mountPractice();return
 }
 if(route.startsWith('quiz'))return startQuiz(examples[k]?k:0);
 startPractice(examples[k]?k:0);
 if(route==='states')states();if(route==='gallery')gallery()
}
window.addEventListener('hashchange',()=>location.reload());
boot();

