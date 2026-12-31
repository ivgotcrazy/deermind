// 页面外的按钮负责换样本。画布内只操作当前组件，不建立学习记录。
const questions=[
 {label:'判断＋理由',kind:'解答题',keys:['判断','理由'],orig:'qt-c2-answer',review:'qt-c2-result',
  title:`“6 除以 ${f(3,4)} 所得的商大于 6” 这个说法正确吗？先判断正确或错误，再写出理由。`,
  options:['正确','错误'],answer:['0','因为 6 ÷ 3/4 = 6 × 4/3 = 8，8 大于 6。'],
  note:`你用算式算出了商，又比较了 8 和 6 的大小。`},
 {label:'填空',kind:'填空题',keys:['第 1 空的算式','第 2 空的词语'],orig:'qt-a2-answer',review:'qt-a2-result',
  title:'把下面的除法算式改写成等价的乘法算式，并补全规律。',answer:['5/6 × 1/4','倒数'],
  note:'你保留了被除数，把除数 4 换成了它的倒数。'},
 {label:'单选',kind:'选择题',keys:['选择'],orig:'qt-b-single',review:'qt-b-single-done',
  title:`聪聪的身高是 150 cm。聪聪的身高是妈妈身高的 ${f(15,16)}，妈妈的身高是爸爸身高的 ${f(8,9)}。爸爸的身高是多少厘米？`,
  options:['150 厘米','160 厘米','180 厘米','192 厘米'],answer:['2'],note:'可以先求出妈妈身高 160 厘米，再求出爸爸身高 180 厘米。'},
 {label:'多选',kind:'选择题',keys:['选择'],orig:'qt-b-answered',review:'qt-b-outcome',
  title:'下列算式中，哪些算式的得数大于 6？请选择所有符合条件的算式。',many:true,
  options:[f(3,5),f(3,4),'1',f(3,2),f(5,3)].map(v=>'6 ÷ '+v),answer:['01'],note:'前两个算式的除数都比 1 小。6 除以 1 还是 6。'},
 {label:'判断',kind:'判断题',keys:['判断'],orig:'qt-c-answered',review:'qt-c-outcome',
  title:`把一张纸的 ${f(4,5)} 平均分成 2 份。每份是这张纸的 ${f(2,5)}。这个说法正确吗？`,
  options:['正确','错误'],answer:['1'],note:`涂色的 4 格平均分成 2 份，每份有 2 格。每格是整张纸的 ${f(1,5)}，所以每份是 ${keep(f(2,5)+'。')}`},
 {label:'分数填空',kind:'填空题',keys:['第 1 空','第 2 空','第 3 空'],orig:'qt-a-filled',review:'qt-a-fill-result',
  title:'在三个括号里分别填上合适的数，使每个乘法等式都成立。',answer:['1/10','5/18','1/16'],note:'把三个数分别代回去，等号两边的数都相等。'}
];
const current=()=>questions[st.q];
const active=()=>scene===2?st.test:st.attempts[st.q];
const labels=()=>scene===2?['第 1 问','第 2 问','第 3 问']:current().keys;
const missing=()=>labels().flatMap((s,i)=>(scene===1&&st.q===5?active().values[i].split('/').length===2&&active().values[i].split('/').every(s=>s.trim()):active().values[i].trim())||active().pics.includes(i)?[]:[i]);
const filled=()=>labels().length-missing().length;
const btn=(k,l,c='link',locked=false)=>action(k,l,c).replace('<button',locked?'<button disabled':'<button');
const esc=s=>s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const refName='教材第 2 页 · 方法二';
const author=()=>`<div class="line author"><span>${stamp('deer',39,30)}</span>小鹿老师 <small>21:23</small></div>`;
function compose(lesson){
 const draft=lesson?st.chat:st.ask;
 return `<div class="compose talk">
 ${lesson&&st.ref?`<div class="line ref">${btn('showref',icon('book-open')+refName)}${btn('remove','移除引用','far link')}</div>`:''}
 <textarea aria-label="给小鹿老师的消息" rows="1" data-field="${lesson?'chat':'ask'}" placeholder="${lesson?'你的想法，或想问的问题…':'有疑问？问问小鹿老师…'}">${esc(draft)}</textarea>
 <div class="line">${btn('symbols:msg',icon('calculator')+'数学符号')}${btn('send','发送'+icon('arrow-up',17),'far action primary',!draft.trim())}</div></div>`;
}
function lessonView(){
 const x=node(study());
 const room=x.querySelector('.learning');
 room.style.setProperty('--ratio','42%');
 room.classList.toggle('hidden',!st.paper);
 const book=x.querySelector('.materials');
 if(st.paper)book.insertAdjacentHTML('afterend','<div></div>');
 book.querySelector('.tabs .far').innerHTML=btn('hide',icon('panel-left-close')+'<span class="sr">收起教材</span>');
 book.querySelector('.booktools').innerHTML='<span>'+icon('list')+' 分数除法（一）</span>'+btn('cite',icon('scan')+(st.ref?'已引用选区':'引用选区'),'far link',st.ref);
 book.querySelector('.highlight').outerHTML=btn('cite','<span class="sr">引用教材第 2 页方法二</span>','highlight',st.ref);
 book.querySelector('.pagebar').innerHTML='第 2 页<small class="far">已选中方法二</small>';
 const step=st.step;
 const steps=[`每小格是整张纸的 ${f(1,5)}。`,`涂出其中的 4 格，表示 ${f(4,5)}。`,`每份有 2 格，占整张纸的 ${keep(f(2,5)+'。')}`];
 const aside=x.querySelector('.dialog');
 aside.querySelector('.lesson').innerHTML=`${author().replace('</div>',btn('showref',icon('book-open')+'查看'+refName,'far link')+'</div>')}<h4>先看被分的是什么</h4>
  <p>${f(4,5)} 是 4 个 ${f(1,5)}。把这 4 个小格平均分成 2 份，每份有几个小格？</p>
  <div class="diagram steps"><div class="line"><b>${['把整张纸平均分成 5 份','取其中的 4 份','把涂色部分平均分成 2 份'][step]}</b>
  <div class="far line">${btn('prev',icon('chevron-left')+'<span class="sr">上一步</span>','round',!step)}<span aria-live="polite">${step+1} / 3</span>${btn('next',icon('chevron-right')+'<span class="sr">下一步</span>','round',step===2)}</div></div>
  <div class="strip s${step}" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></div><p>${steps[step]}</p></div>
  
  ${st.msg?`<div class="my-message">${st.sentRef?'<small>'+refName+'</small>':''}${esc(st.msg)}</div>`:''}`;
 aside.querySelector('.lesson').dataset.scroll='talk';
 if(!st.paper)aside.querySelector('.topic').insertAdjacentHTML('afterbegin',btn('showref','教材','action'));
 aside.querySelector('.answerbar').innerHTML=`<div class="shortcuts">${['换一种方法','我想试一试','还有疑问'].map((t,i)=>btn('suggest:'+i,t,'action')).join('')}</div>`+compose(true);
 return x.innerHTML;
}
function tools(i,math=true){
 const a=active(),pics=a.pics;
 const attachment=(scene===2?pics.includes(i):pics.length&&i===0)?`<div class="line attachment">${btn('zoomPic:'+i,icon('image')+'作答图片 · '+(scene===2?labels()[i]:pics.length===labels().length?'本问全部':pics.map(k=>labels()[k]).join('、')))}
 ${a.sent?'':btn('drop:'+i,'移除','link far')}</div>`:'';
 return attachment+(a.sent?'':`<div class="line toolkit">${math?btn('symbols:'+i,icon('calculator')+'数学键盘'):''}${btn('photo:'+i,icon('camera')+'拍照')}${btn('photo:'+i,icon('image')+'传图')}</div>`);
}
function entry(i,tip){
 const a=active(),v=a.values[i];
 return a.sent?`<div class="locked">${mathText(v.trim())|| (a.pics.includes(i)?'见作答图片':'未作答')}</div>`:
 `<textarea data-field="${i}" aria-label="${labels()[i]}" rows="2" placeholder="${tip}">${esc(v)}</textarea>`;
}
function choice(q,a){
 const lettered=q.kind==='选择题',lead=lettered?q.label:'判断';
 return `<fieldset><legend>${lead}</legend><div class="option-grid">${q.options.map((item,i)=>{
 const on=a.values[0].includes(String(i));
 return `<label class="option ${on?'marked':''}"><input type="${q.many?'checkbox':'radio'}" name="choices" value="${i}" ${on?'checked':''} ${a.sent?'disabled':''}>
 ${lettered?'<b>'+'ABCDE'[i]+'</b>':''}<span>${item}</span></label>`;
 }).join('')}</div></fieldset>`;
}
function blank(i){
 const a=active(),v=esc(a.values[i]);
 return a.sent?`<b class="inplace">${mathText(a.values[i])||(a.pics.includes(i)?'见图':'未填')}</b>`:`<input class="slot" data-field="${i}" aria-label="${labels()[i]}" value="${v}" autocomplete="off">`;
}
function fractions(){
 const rows=[`× 5 = ${f(1,2)}`,`× 2 = ${f(5,9)}`,`= ${f(1,4)}`];
 return `<div class="fraction-row">${rows.map((t,i)=>{
 const a=active(),v=a.values[i],pair=v.split('/');
 return `<span class="line">${i===2?'4 × ':''}`+(a.sent?(v.includes('/')?f(esc(pair[0]),esc(pair[1])):esc(v)||'未填'):
 `<span class="fraction-field">${['分子','分母'].map((s,j)=>`<input inputmode="numeric" aria-label="第 ${i+1} 空的${s}" data-field="${i}" data-half="${j}" value="${esc(pair[j]||'')}">`).join('')}</span>`)+t+'</span>';
 }).join('')}</div>`;
}
function submitBtn(){
 return btn('submit','提交作答'+icon('arrow-right',18),'action primary',!filled());
}
const progress=()=>`<span class="meter" aria-live="polite">已填写 ${filled()} / ${labels().length} 项</span>`;
function practice(){
 const q=current(),a=active(),hasReason=st.q===0,showFeedback=a.review;
 const inputs=q.options?choice(q,a)+(hasReason?`<div class="line reason">理由</div><div class="field">${entry(1,'写下判断的理由，或拍照作答…')}${tools(0)}</div>`:tools(0,false)):
 (st.q===1?`<div class="equations"><div>${f(5,6)} ÷ 4 = ${blank(0)}</div><div>除以一个不为零的整数，等于乘这个整数的 ${blank(1)}。</div></div>`:fractions())+tools(0);
 const feedback=showFeedback?`<div class="teacher-note ${st.q===4?'revise':''}"><div class="line">${stamp('deer',36,28)}<b>${st.q===4?'你选了「错误」。这句话其实是对的。':'小鹿老师 · 这次答对了'}</b></div>${st.q===4?'<div class="strip s2"><i></i><i></i><i></i><i></i><i></i></div>':''}<p>${q.note}</p></div>`:'';
 return masthead(1)+`<div class="learning hidden"><div class="dialog panel">
  <div class="line topic">${stamp('deer',38,30)}<h3>分数除法随堂练习</h3><span class="far">稍后继续</span><span>结束</span></div>
  <div class="lesson drill" data-scroll="drill${st.q}"><div class="line practice-meta">${icon('notebook-pen')} 随堂练习 <span>仅练习，不计入掌握情况</span><b class="far">${q.kind}</b></div>
  <div class="stem">${q.title}</div>${inputs}
  ${feedback}${a.sent?`<div class="line received">${showFeedback?'我的作答 · 只读回看':'已模拟提交，本次不判题'}${btn('edit','返回试填','far link')}</div>`:`<div class="line commit">${progress()}<span class="far"></span>${submitBtn()}</div>`}
  ${st.help?'<div class="cue">已把问题放到下方，写好后点「发送」。</div>':''}${st.askSent?`<div class="my-message">${esc(st.askSent)}</div>`:''}
  </div>
  <div class="answerbar"><div class="shortcuts">${a.sent?'':btn('hint',icon('lightbulb')+'给我一点提示','action')}${btn('ask','我有疑问','action')}</div>${compose(false)}</div></div></div>`;
}
function examView(){
 const x=node(exam());
 x.querySelectorAll('.field').forEach((el,i)=>{
  el.innerHTML=entry(i,'写下你的想法，或拍照作答…')+tools(i);
 });
 x.querySelector('.answers').dataset.scroll='answers';
 x.querySelector('section').dataset.scroll='situations';
 x.querySelector('article>.line').innerHTML='<h3>我的作答</h3><span class="far"></span>'+progress();
 x.querySelector('.exam-head .far').innerHTML=st.test.sent?'本题已提交':btn('end','结束检测');
 x.querySelector('.exam-foot .line').innerHTML=st.test.sent?`<b class="received">${icon('check-check')}已收到本题作答</b><span>检测结束后再看讲评</span>${btn('edit','返回试填','far link')}`:
 `${btn('question','我有疑问')}<span class="far"></span>${btn('skip','跳过本题','action')}${submitBtn()}`;
 return x.innerHTML;
}
const scans=['把 3/4 米长的彩带平均分成 5 段，每段长多少米？','一袋大米，吃了 12 千克，正好是这袋米的 3/8。这袋大米原来有多少千克？'];
const mathText=value=>esc(value).replace(/(\d+)\/(\d+)/g,(_,a,b)=>f(a,b));
function scanView(){
 const count=st.selected.length;
 const rows=st.scans.map((q,i)=>`<div class="candidate ${st.selected.includes(i)?'picked':''}">
 <label><input type="checkbox" data-pick="${i}" ${st.selected.includes(i)?'checked':''}><span>第 ${i+1} 题</span><span class="kind">解答题</span>
 <span class="detected">${mathText(q)}</span></label>
 <div class="line">${btn('locate:'+i,icon('scan')+'对照原图')}<span class="far"></span>${btn('adjust:'+i,icon('pencil-line',17)+'更正')}</div></div>`).join('');
 const a=st.location;
 return masthead(2)+`<div class="scan-stage">
 <div class="line"><h2>核对题目</h2><span>只勾选你做错的题。原来的作答和批注不会收录。</span></div>
 <div class="scan-panel panel"><section>
 <div class="line"><h3>原图</h3>${btn('zoom',icon('expand')+'放大','far link')}</div>
 <div class="sheet-img"><div><img src="${asset('photo')}" alt="批改后的两道分数题，第二道标有错误"><i class="locator region${a}"></i></div></div>
 <div class="line scan-actions">${btn('rescan',icon('scan')+'框选补识别')}${btn('retake',icon('camera')+'重拍','far link')}</div>
 </section><article><h3>识别出 2 道题</h3><div class="candidates" data-scroll="scan">${rows}</div></article></div>
 <div class="line bottom-line"><b>已选 ${count} 题</b><span class="far"></span>${btn('undoScan','取消选择','link',!count)}${btn('collect','确认收录','action primary',!count)}</div>
 </div>`;
}
function results(){
 const x=node(archive());
 x.querySelector('.mast').outerHTML=masthead(3);
 // 非当前样例的页签仅作位置参照。
 x.querySelectorAll('.subnav button').forEach((el,i)=>{if(i>1)el.outerHTML='<span>'+el.textContent+'</span>'});
 return x.innerHTML;
}
// 独立、理解、迁移的演示读数。仅用于画面排版，不从达标状态换算概率。
const examples=[[95,92,91],[57],[58,94,65],[98,,93],[95,93,91],[96,,91],[97],[72],[97,93,68],[94,,93],[62],[91]];
function inspector(){
 const x=node(overlay());
 const i=st.detail;
 if(goalState(i)!==3)x.querySelectorAll('.aspect').forEach((el,j)=>{
  if(j===3||goalRows[i][3+j]>2)return;
  const p=examples[i]?.[j];
  if(p==null)return;
  el.insertAdjacentHTML('beforeend',`<span class="probability">掌握概率 ${p}%</span>`);
 });
 if(x.querySelector('.probability'))x.querySelector('.drawer p').textContent='掌握概率为示例数据。';
 return x.innerHTML;
}
const symbolsFor=k=>scene===1&&st.q===5&&k!=='msg'?[...'1234567890']:['＋','−','×','÷','=','/','(',')','<','>','≠','≈'];
function modal(){
 if(st.detail!==null)return inspector();
 const {type,k}=st.modal;
 const close=btn('close','取消');
 const box=(title,body,footer,cls='')=>`<div class="veil"><aside class="panel pop ${cls}" role="dialog" aria-modal="true" aria-labelledby="pophead"><h3 id="pophead">${title}</h3>${body}<div class="line foot">${footer}</div></aside></div>`;
 if(type==='miss')return box(`还有 ${missing().length} 处没答完`,`<p>${missing().map(i=>labels()[i]).join('、')}还没填。要回去补上吗？</p>`,btn('back','返回补答','action primary')+btn('confirm','仍然提交','action'));
 if(type==='photo'){
  const scopes=scene===2?`<p>这张图片只回答${labels()[k]}。</p>`:labels().length>1?`<p>这张图片回答了哪些内容？</p><div class="ranges">${labels().map((s,i)=>`<label><input type="checkbox" value="${i}" checked>${s}</label>`).join('')}</div>`:'<p>图片会和这道题一起提交。</p>';
  return box('添加作答图片',`<div class="mockpic">${icon('image',32)}模拟作答图片</div>${scopes}<small>这里用示意图体验绑定，不读取相机和相册。</small>`,close+btn('attach','添加图片','action primary'));
 }
 if(type==='zoomPic')return box('作答图片',`<div class="mockpic">${icon('image',42)}模拟作答图片</div><p>${scene===2?labels()[k]:active().pics.map(i=>labels()[i]).join('、')}</p>`,btn('close','返回作答','action'));
 if(type==='symbols')return box('数学键盘',`<div class="mathkeys">${symbolsFor(k).map((s,i)=>btn('insert:'+i,esc(s),'action')).join('')}</div>`,btn('close','返回'));
 if(type==='zoom')return box('原图',`<div class="large-photo"><img src="${asset('photo')}" alt="核对上传原图"></div>`,btn('close','返回核对','action'),'photo-modal');
 if(type==='adjust')return box('更正第 '+(+k+1)+' 题',`<div class="field"><textarea aria-label="更正题目" id="revision" rows="3">${esc(st.revision)}</textarea></div><div class="line">${btn('rescan','重新框选')}${btn('addpic','补图')}</div><small>更正预览</small><p id="revised">${mathText(st.revision)}</p>`,close+btn('save','保存更正','action primary',!st.revision.trim()));
 if(type==='collect')return box('已选 '+st.selected.length+' 题',`<p>下面是这次选择的原题。评审样例不实际收录。</p>${st.scans.map((q,i)=>st.selected.includes(i)?`<div class="collected">${mathText(q)}</div>`:'').join('')}`,btn('close','返回核对','action primary'));
 const [title,desc]={
  rescan:['框选题目','框选时需要看到整道题及其配图。这里只展示入口，不执行识别。'],
  retake:['重新拍照','这里只展示入口，不会打开摄像头或替换当前图片。'],
  addpic:['补充题图','补图属于当前题目。这里只展示入口，不上传图片。'],
  skip:['跳过本题？','跳过后不能回到这道题。'],
  end:['结束这次检测？','结束后不能回来继续作答。'],
  question:['我有疑问','检测期间不能查看解法。这里只演示入口，不发出求助。'],
  over:['本次演示已结束','没有提交作答或生成评价记录。']
 }[type];
 return box(title,`<p>${desc}</p>`,btn('close',type==='over'?'返回样例':scene===2?'继续作答':'返回核对','action primary')+(['end','skip'].includes(type)?btn('over',type==='end'?'结束检测':'跳过本题'):''));
}
