// S46–S47。只使用本次错题样例，学生的提问、答案和评价不离开本页。
window.Study = (()=>{
 const cases={
  explain:['讲讲这道题','选第 2 问，可补充「为什么用除法？」。开始后定位原问，再返回原题。'],
  explainRoom:['指定小问讲解','看原题第 2 问和小鹿的解释。收起材料、追问，再返回。'],
  similar:['照这道题练一练','留空拿一道同构新题，或写「换成选择题」「只练计算」。'],
  newCard:['同构新题','比较原题与两问新题。回答 36、45，查看反馈。'],
  newChoice:['指定选择题','按学生要求改成选择题。试试先答第一问，提交后再补答。'],
  redo:['重做原题','等待核对后整题作答，试试只填第一问，或回答 160、180。'],
  redoReady:['重做中途返回','修改第 1 问，返回原题并移出。再点学习室，核对两问和未交草稿。'],
  redoRetired:['重做时原题停用','原题版已停用，草稿可回看，不能继续提交。'],
  redoDone:['原题整题全对','看逐问反馈和错题攻克。回到原题核对收录，重复做对不重复计数。'],
  redoWait:['正在核对答案','等待返回，或立即返回原题。离开后不会自动发题。'],
  redoBlocked:['原题暂不能重做','无法确认判据时可以先问老师，不发半题，不改发其他题。'],
  redoFailed:['准备进度不明','点「重新检查」，核对同一请求，再进入重做。'],
  staleStudy:['题目有变化','未能打开要讲的原题。返回核对，不自动改用新题。'],
  studyNoMatch:['没有合适的新题','看看提问是否仍在。尝试改成「换成选择题」后再练。'],
  studyBusy:['暂时不能开始','只能返回原题或重新检查。恢复后先核对范围，不直接发送。']
 };
 let st,last;
 const body=()=>el('body'),root=()=>el('nb-study'),active=()=>st&&st.owner===N&&N.view==='study';
 const btn=(id,label,cls='action',attrs='')=>`<button type="button" data-study="${id}" class="${cls}" ${attrs}>${label}</button>`;
 const next=(id,text)=>btn(id,text,'action primary',N.offline?'disabled':'');
 const back=()=>btn('back',isInBook(st.q.id)?'返回原题':'返回错题本','link');
 const actions=html=>`<div class="actions st-actions">${html}</div>`;
 const type=q=>q.kind||(q.type==='判断题'?'judge':q.type==='填空题'?'blank':q.type==='选择题'?'select':'');
 const qOptions=(q,i)=>q.options?.[i]||[];
 const letters='ABCDEFGH';
 function plain(q,i){
  const choices=qOptions(q,i).map((x,j)=>`<div>${letters[j]}. ${x}</div>`).join('');
  return `${q.asks[i]}${choices}`;
 }
 function fresh(k){
  const cards={
   height:['三卷彩带','红彩带长 30 米，是黄彩带长度的 '+f(5,6)+'。黄彩带长是蓝彩带的 '+f(4,5)+'。',['黄彩带长多少米？','蓝彩带长多少米？'],['36','45'],['黄彩带长 30 ÷ '+f(5,6)+' ＝ 36（米）。','把蓝彩带长看成整体。36 ÷ '+f(4,5)+' ＝ 45（米）。']],
   milk:['分装果汁','有 9 升果汁，每 '+f(3,4)+' 升装一瓶。',['这些果汁能装满几瓶？请列式计算。','把这些果汁平均分给 6 人，每人分到多少升？'],['12','1.5'],['9 ÷ '+f(3,4)+' ＝ 12（瓶）。','9 ÷ 6 ＝ '+f(3,2)+'（升）。']],
   rope:['彩带一共有多长','看图回答问题。',['这条彩带一共有多长？'],['32'],['涂色部分占全长的 '+f(3,4)+'。24 ÷ '+f(3,4)+' ＝ 32（米）。']],
   judge:['商变大还是变小','判断下面的说法是否正确。',['8 ÷ '+f(4,7)+' 的商比 8 大。'],['正确'],['8 是正数，除数小于 1，商比 8 大。']],
   select:['找出相等的算式','选择正确答案。',['哪一项等于 '+f(3,8)+' ÷ '+f(2,7)+'？'],['B'],['被除数保持不变，乘除数的倒数。']],
   blank:['一共能装几瓶','有 10 升牛奶，每 '+f(5,7)+' 升装一瓶。',['可以装满 □ 瓶。'],['14'],['10 ÷ '+f(5,7)+' ＝ 14（瓶）。']],
   u1:['平均分铁丝','把 '+f(5,6)+' 米长的铁丝平均分成 4 段。',['每段长多少米？'],['5/24'],[f(5,6)+' ÷ 4 ＝ '+f(5,24)+'（米）。']],
   u2:['一箱苹果的质量','用掉了 18 千克苹果，正好是原来的 '+f(3,5)+'。',['这箱苹果原来有多少千克？'],['30'],['18 ÷ '+f(3,5)+' ＝ 30（千克）。']]
  };
  if(k==='u3')k='rope';
  if(!cards[k])return null;
  const [title,stem,asks,results,notes]=cards[k];
  const q={kind:k,type:({judge:'判断题',select:'选择题',blank:'填空题'})[k]||'解答题',title,stem,asks,results,notes};
  if(k==='select')q.options=[[f(3,8)+' × '+f(2,7),f(3,8)+' × '+f(7,2),f(8,3)+' × '+f(7,2)]];
  if(k==='rope')q.figure='<div class="st-bar" role="img" aria-label="彩带平均分成四段，前三段共长 24 米"><b>24 米</b><i></i><i></i><i></i><i></i></div>';
  return q;
 }
 function another(q,request){
  const choice=/^(请|我想|帮我|只想|想)?(换成|练|做|来|换|出|改成)?(一道|一题)?(单项)?选择题[。！!]?$/;
  if(!request){
   if(q.parts)return {kind:'blank',title:'算出两个商',type:'填空题',stem:'计算。',asks:['填入分数。'],parts:['3/8 ÷ 2 = □','5/6 ÷ 1/3 = □'],results:['3/16','5/2'],notes:['3/8 × 1/2 ＝ 3/16。','5/6 × 3 ＝ 5/2。']};
   return fresh(type(q));
  }
  if(type(q)!=='height')return null;
  if(choice.test(request)){
   const x=fresh('height');
   return {...x,kind:'select',type:'选择题',results:['B','C'],options:[['25 米','36 米','42 米'],['28 米','40 米','45 米']]};
  }
  if(/^(我想|我|请|想)?只练计算(题)?[。！!]?$/.test(request))
   return {kind:'calculation',type:'解答题',title:'练习分数除法',stem:'计算下面的算式。',asks:['30 ÷ '+f(5,6),'36 ÷ '+f(4,5)],results:['36','45'],notes:fresh('height').notes.map((_,i)=>i?'36 × '+f(5,4)+' ＝ 45。':'30 × '+f(6,5)+' ＝ 36。')};
  return null;
 }
 function start(key,q){
  st={owner:N,q,mode:key.startsWith('redo')?'redo':(['similar','newCard','newChoice','studyNoMatch'].includes(key)?'similar':'explain'),phase:'choose',index:-1,text:'',messages:[],chat:'',photos:[],panel:false,solution:false,submitted:false,ratio:42};
  if((key==='explain'&&scene==='explain')||key==='explainRoom')st.index=q.asks.length>1?1:-1;
  if(key==='explainRoom'){st.text='为什么这里用除法？';return enter()}
  if(key==='newChoice')st.text='换成选择题';
  if(key==='studyNoMatch'){st.text='我想换成多选题。';st.issue='没有找到合适的多选题。可以改一下要求，或稍后再来。'}
  if(key==='redoRetired'){q.retired=true;return enter('redoReady')}
  if(['newCard','newChoice','redoReady','redoDone'].includes(key))return enter(key);
  if(['redoBlocked','redoFailed','staleStudy','studyBusy'].includes(key))st.phase=key;
  if((key==='redo'||key==='redoWait')&&!q.results?.length){st.phase='redoBlocked';return draw()}
  if(key==='redo'||key==='redoWait')return prepare(key==='redoWait'?6200:1100);
  draw();
 }
 function prepare(delay){
  const old=st;
  st.phase='preparing';
  draw();
  setTimeout(()=>{
   if(st!==old||!active()||st.phase!=='preparing')return;
   if(N.offline){st.phase='redoFailed';draw()}else enter();
  },delay);
 }
 function blocked(){
  const state={
   preparing:['正在核对原题','小鹿老师在核对每一问的答案和解法。你可以先返回原题。'],
   redoBlocked:['暂时不能重做这道题','有一问的答案还不能确定。你可以先问老师，原题还在错题本里。',next('ask','讲讲这道题')],
   redoFailed:['暂时查不到准备进度','原题没有重复发送。连接恢复后，可以再查一次。',next('retry','重新检查')],
   staleStudy:['需要重新打开原题','这道题的信息有变化。请回到错题本核对，再开始。'],
   studyBusy:['暂时不能开始讲解','上一项学习请求还在处理中。等它处理完，再来选要讲的内容。',next('again','重新检查')]
  }[st.phase];
  return [state[0],`<p role="status">${state[1]}</p>${actions(back()+(state[2]||''))}`];
 }
 function form(){
  const {q,index,text,issue}=st,explain=st.mode==='explain',multi=explain&&q.asks.length>1;
  let html=`<b class="st-name">${q.title}</b>`;
  if(multi)html+=`<div role="group" class="st-pick" aria-label="要讲哪一问">${['整道题',...q.asks.map((_,i)=>'第 '+(i+1)+' 问')].map((x,i)=>btn('pick:'+i,x,'action','aria-pressed="'+(index===i-1)+'"')).join('')}</div>`;
  if(explain)html+=`<div class="st-context">${index<0?q.stem:plain(q,index)}${q.figure||''}</div>`;
  else html+='<div class="st-muted">不填要求，小鹿老师会出一道做法相近的新题。只做练习，不计入能力评价。</div>';
  const title=explain?'想问什么？':'想怎么练？',placeholder=explain?'比如，为什么要用除法？':'比如，换成选择题';
  html+=`<div><label class="line" for="st-request">${title}<small>选填</small><small id="st-length" class="far">${text.length} / 500</small></label>
   <textarea id="st-request" maxlength="500" rows="2" placeholder="${placeholder}">${esc(text)}</textarea></div>`;
  if(issue)html+=`<div class="st-alert" role="status">${issue}</div>`;
  html+=actions(back()+next('enter',explain?'开始讲解':'开始练习'));
  return [explain?'讲讲这道题':'照这道题练一练',html];
 }
 function dialog(title,html){
  const node=document.createElement('div');
  node.className='st-mask';node.id='st-dialog';
  node.innerHTML=`<section class="panel sheet" role="dialog" aria-modal="true" aria-labelledby="st-title" tabindex="-1"><h3 id="st-title">${title}</h3>${html}</section>`;
  if(N.offline)node.firstElementChild.insertAdjacentHTML('afterbegin','<div class="st-alert">暂时没有网络，填写的内容还在。'+btn('online','重新连接','link')+'</div>');
  el('app').inert=true;
  el('layer').append(node);
  node.firstElementChild.focus({preventScroll:true});
 }

 function enter(key){
  const {q,mode}=st;
  if(mode==='similar')st.card=another(q,st.text.trim());
  if(mode==='redo')st.card=q;
  if(mode!=='explain'&&!st.card){
   st.issue='暂时没找到符合要求的新题。可以调整要求，或稍后再试。';
   draw();return;
  }
  if(st.card){
   st.answers=(st.card.parts||st.card.asks).map(()=> '');
   if(key==='redoReady')st.answers=['160','160 ÷ '];
  }
  st.phase='room';st.panel=mode==='explain';
  last=st;
  if(key==='redoDone'){st.answers=q.results.slice();return sendPaper()}
  draw();
 }
 const label=(q,i)=>q.parts?'第 '+(i+1)+' 空':q.asks.length>1?'第 '+(i+1)+' 问':'这道题';
 const math=text=>String(text).replace(/(\d+)\/(\d+)/g,(_,a,b)=>f(a,b));
 function topic(q,i){
  const tasks={
   height:['聪聪的身高是妈妈的 '+f(15,16)+'。把妈妈的身高平均分成 16 份，聪聪的身高就占 15 份。','第一问算出妈妈的身高是 160 厘米。这一问，妈妈的身高是爸爸的 '+f(8,9)+'。把爸爸的身高平均分成 9 份，妈妈的身高占其中的 8 份。'],
   milk:['看 6 升里有多少份 '+f(3,4)+' 升。','现在知道总量和人数，要算每人分到多少。'],
   rope:['图上 3 段合起来长 12 米。先求出一段的长度，再想想 5 段有多长。']
  };
  const note=st.unverified?'':q.notes?.[i];
  return `<div>${q.asks.length>1?'<b>第 '+(i+1)+' 问</b>　':''}${tasks[type(q)]?.[i]||q.asks[i]}</div>${note?'<div class="st-work">'+math(note)+'</div>':'<p>可以先把已知条件和要求的量指出来，再一起想想第一步。</p>'}`;
 }
 function lesson(){
  const {q,index}=st,indices=index<0?q.asks.map((_,i)=>i):[index];
  if(st.unverified)return '<p>这道题的解法还需要核对。我们可以先看清楚题目的条件。</p><p>'+q.stem+'</p><p>你想先弄清楚哪一句？</p>';
  return indices.map(i=>topic(q,i)).join('')+
    (type(q)==='height'&&index===1?'<p>160 厘米对应 8 份。先算出每份 20 厘米，再乘 9。你能说说，为什么结果应比 160 大吗？</p>':'<p>还有哪一步想再听一遍？</p>');
 }
 function mark(i){
  const q=st.card,v=st.answers[i].trim();
  if(st.photos[i])return '待确认';
  if(!filled(i))return '未作答';
  const expected=q.results?.[i];
  if(expected==null)return '待确认';
  if(['judge','select'].includes(type(q)))return v===String(expected)?'对了':'再想想';
  const text=v.replace(/\s/g,'').replace(/[（(]?(千克|厘米|cm|盒|升|袋|瓶|米)[）)]?[。.]?$/i,'');
  const number=s=>{const [a,b='1']=s.split('/');return +a/+b};
  if(/^\d+\/0+$/.test(text))return '再想想';
  if(!/^\d+(?:\.\d+|\/\d+)?$/.test(text))return '待确认';
  if(/列式/.test(q.asks[i]))return '待确认';
  return number(text)===number(String(expected))?'对了':'再想想';
 }
 function sendPaper(){
  if(st.submitted)return;
  st.submitted=true;st.dialog='';
  const solved=st.answers.every((v,i)=>mark(i)==='对了');
  if(solved&&st.mode==='redo'){
   st.cheer=!st.q.solved;st.q.solved=true;
  }
  draw('feedback');
 }
 function review(){
  const {card,cheer,mode}=st;
  const hints=st.answers.map((v,i)=>{
   const status=mark(i);
   const note={'未作答':'这次留空了。','待确认':st.photos[i]?'照片需要进一步确认。':'这段作答还需要确认。','再想想':'对照下面的解法再试试。'}[status];
   return `<div class="feedback-item"><strong>${label(card,i)} · ${status}</strong><div>${note||''}${math(card.notes?.[i]||'')}</div></div>`;
  }).join('');
  const solved=st.answers.every((v,i)=>mark(i)==='对了');
  const status=isInBook(st.q.id)?'原题还在错题本里。':'原题已移出错题本。';
  let finish=status;
  if(cheer)finish='这道原题你完整做对了！「错题攻克」增加 1 道。'+status;
  else if(solved)finish=mode==='redo'?'这道原题你又做对了！同一道题只计一次。':'新题做对了！这次练习不计入「错题攻克」。';
  return `<div id="st-feedback" class="review-result" tabindex="-1"><b>看看你的作答</b>${hints}<div class="${solved?'daily-success':'st-muted'}">${finish}</div>${btn('paper','回看作答','link')}</div>`;
 }
 function answer(q,i){
  const v=st.answers[i],submitted=st.submitted||st.q.retired,kind=type(q),title=label(q,i),caption=q.asks[i],photo=st.photos[i];
  const titleTag=q.asks.length>1?`<span class="number">${i+1}</span>`:'';
  const opts=kind==='judge'?['正确','错误']:qOptions(q,i);
  let prompt=caption,input='';
  if(q.parts){
   prompt=q.parts.map((part,j)=>{
    const [top='',bottom='']=st.answers[j].split('/');
    const input=(v,n)=>`<input data-fraction="${j}" data-slot="${n}" value="${esc(v)}" aria-label="第 ${j+1} 空${n===0?'分子':'分母'}" inputmode="numeric" maxlength="10">`;
    const filled=submitted?`<b>${math(esc(st.answers[j]))||'未作答'}</b>`:`<span class="it-slot">${input(top,0)}<i></i>${input(bottom,1)}</span>`;
    return '<div class="it-blanks">'+math(part).replace('□',filled)+'</div>';
   }).join('');
  }else if(opts.length){
   input=`<span class="it-kind">${kind==='judge'?'判断':'单选'}</span><div class="it-choices" role="radiogroup" aria-label="${title}">${opts.map((x,j)=>{
    const code=kind==='judge'?x:letters[j];
    return `<label class="it-option"><input type="radio" name="st-option-${i}" data-answer="${i}" value="${code}" ${v===code?'checked':''} ${submitted?'disabled':''}><span>${kind==='judge'?'':code+'.　'}${x}</span></label>`;
   }).join('')}</div>`;
  }else if(kind==='blank'){
   const fill=submitted?`<b>${esc(v)||'未作答'}</b>`:`<span class="it-slot"><input data-answer="${i}" value="${esc(v)}" aria-label="${title}空格" inputmode="decimal" maxlength="80"></span>`;
   prompt=caption.includes('□')?caption.replace('□',fill):caption+fill;
  }else if(submitted){
   input=`<div class="it-written"><div>${esc(v)||(photo?'已传图':'未作答')}</div></div>`;
  }else{
   input=`<div class="it-text"><textarea data-answer="${i}" maxlength="4096" aria-label="${title}作答" rows="1" placeholder="写下你的答案或思路">${esc(v)}</textarea></div>
    <div class="line">${btn('math:'+i,icon('calculator')+'数学键盘','link')}${btn('camera:'+i,icon('camera')+'拍照','link')}${btn('file:'+i,icon('image')+'传图','link')}</div>`;
  }
  if(photo)input+=`<div class="line">${btn('zoom:'+i,`<img class="st-thumb" src="${photo}" alt="${title}的作答照片，点开查看">`,'link')}${submitted?'':btn('remove:'+i,'移除','link')}</div>`;
  return `<div class="part"><div class="prompt-row">${titleTag}<div>${prompt}</div></div><div class="it-inputs">${input}</div></div>`;
 }
 const filled=i=>st.card.parts?/^[^/\s]+\/[^/\s]+$/.test(st.answers[i]):!!st.answers[i].trim()||!!st.photos[i];
 const done=()=>st.answers.filter((_,i)=>filled(i)).length;
 const count=()=>`已填写 ${done()} / ${st.answers.length} 项`;
 function exercise(){
  const {card,mode,submitted}=st;
  return `<article id="st-paper" class="embedded exercise" tabindex="-1">
    <div class="practice-label">${mode==='redo'?'错题重做':'同类新题'} · 只练习，不计入能力评价<span class="item-type">${card.type}</span></div>
    <h3>${card.title}</h3><div class="practice-stem">${card.stem}${card.figure||''}</div>
    ${card.asks.map((_,i)=>answer(card,i)).join('')}
    <div class="submit-row">${submitted?'作答已提交':st.q.retired?'未提交 · 草稿只读':`<span id="st-count">${count()}</span>${btn('submit','提交作答','action primary',N.offline||!done()?'disabled':'')}`}</div></article>`;
 }
 function materials(){
  const {q,index}=st;
  return `<aside class="panel st-material"><div class="st-header"><b>错题本 · 原题</b>${btn('toggle',icon('panel-left-close')+'收起','link')}</div>
    <div class="st-read" tabindex="0"><h3>${q.title}</h3><p>${q.stem}${q.figure||''}</p>
    ${q.asks.map((x,i)=>`<div class="st-original ${index===i?'st-highlight':''}">${q.asks.length>1?'<b>'+label(q,i)+'</b>　':''}${plain(q,i)}</div>`).join('')}</div>
   </aside><div class="st-split" role="separator" tabindex="0" aria-label="调整原题面板宽度" aria-valuenow="${st.ratio}" aria-valuemin="38" aria-valuemax="47" aria-orientation="vertical"></div>`;
 }
 const mine=x=>`<div class="st-mine"><div>${x}</div>${stamp('avatar',36)}</div>`;
 const teacher=x=>`<article><div class="line st-byline">${stamp('deer',45,35)}小鹿老师 <small>10:30</small></div><div class="st-prose">${x}</div></article>`;
 function room(){
  const {q,index,mode,text,panel}=st;
  const target=mode==='explain'?(index<0?'整道题':'第 '+(index+1)+' 问'):'';
  const name=mode==='explain'?'讲讲'+target:mode==='redo'?'重做原题':'照这道题练一练';
  const cite=btn('show',icon('bookmark-check')+'原题 · '+q.title,'link st-cite');
  const prompt=mine(cite+name+'。'+esc(text));
  const reply=st.card?teacher(exercise())+(st.submitted?teacher(review()):''):teacher(lesson());
  const paper=st.card&&!st.submitted;
  return `<div id="nb-study" class="${panel?'st-compare':''}" style="--ratio:${st.ratio}%">
   ${panel?materials():''}
   <section class="panel st-coach"><div class="st-header"><h3>${name}</h3>
     ${panel?'':btn('show',icon('columns-2')+'对照原题','link')}${back()}</div>
    ${q.retired?'<p class="st-alert">这道题已停用。可以查看原题和草稿，不能继续作答。</p>':!isInBook(q.id)?'<p class="nb-message">原题已移出错题本，仍可继续本次学习。</p>':''}
    <div id="st-feed" tabindex="0">${prompt}${reply}${st.messages.map(m=>mine(esc(m))+teacher(st.card?'先看看题目里的已知条件。你想问哪一步？':lesson())).join('')}</div>
    <div class="st-editor" ${q.retired?'hidden':''}><div class="line"><textarea id="st-chat" aria-label="向小鹿老师提问" rows="1" placeholder="${paper?'有疑问？问问小鹿老师':'说说你的想法…'}">${esc(st.chat)}</textarea>
     ${btn('send',icon('arrow-up',22),'send','aria-label="发送" '+(N.offline||!st.chat.trim()?'disabled':''))}</div></div></section></div>`;
 }

 function draw(place){
  if(!active())return;
  const feed=el('st-feed');
  if(feed)st.top=feed.scrollTop;
  el('st-dialog')?.remove();
  el('app').inert=false;
  if(st.phase==='room'){
   setTab('学习室');body().innerHTML=room();
   const current=el('st-feed');
   current.scrollTop=st.top||0;
   if(place==='last')current.scrollTop=current.scrollHeight;
   if(place==='feedback'||place==='paper'){
    const target=el('st-'+place);
    target.focus({preventScroll:true});target.scrollIntoView({block:'start'});
   }
  }
  if(st.dialog==='partial'){
   const gaps=st.answers.map((_,i)=>filled(i)?'':label(st.card,i)).filter(Boolean);
   dialog('还有内容没填',`<p>${gaps.join('、')}还没回答。提交后就不能修改这次作答了。</p>${actions(btn('anyway','仍然提交','link',N.offline?'disabled':'')+btn('fill','返回补答','action primary'))}`);
   el('st-dialog').querySelector('[data-study=fill]').focus();
  }else if(st.dialog==='discard'){
   dialog('放弃这次填写吗？','<p>选好的小问和补充的内容都不会发给老师。</p>'+actions(btn('discard','放弃填写','link')+btn('close','继续填写','action primary')));
  }else if(st.dialog==='media'){
   dialog(st.photoTitle,st.photoHtml+actions(btn('close','返回作答','action primary')));
  }else if(st.dialog==='math'){
   dialog('数学键盘',`<textarea rows="2" id="st-math" maxlength="4096" aria-label="数学作答">${esc(st.equation)}</textarea><div class="it-pad it-symbols">${'123÷×456+-789=/0.()'.split('').map(x=>btn('symbol:'+x,x)).join('')}${btn('erase','删除')}</div>${actions(btn('close','取消','link')+btn('apply','写入答案','action primary'))}`);
   el('st-math').focus();el('st-math').selectionStart=el('st-math').value.length;
  }else if(st.phase!=='room')dialog(...(st.phase==='choose'?form():blocked()));
 }
 function leave(){
  if(!active())return;
  if(st.dialog){st.dialog='';return draw()}
  if(st.phase==='choose'&&(st.text.trim()||st.changed)){st.dialog='discard';return draw()}
  exit();
 }
 function exit(){
  const {q,phase}=st;
  if(phase==='room')st.top=el('st-feed').scrollTop;
  st=null;
  goBook(N.id===q.id?undefined:q.id);
 }
 function resume(){
  if(!last||last.owner!==N)return false;
  st=last;N.view='study';draw();return true;
 }
 function media(title,html){st.photoTitle=title;st.photoHtml=html;st.dialog='media';draw()}
 function choose(i){
  const picker=document.createElement('input'),old=st;
  picker.type='file';picker.accept='image/png,image/jpeg';
  picker.onchange=async()=>{
   if(!active()||st!==old||st.submitted)return;
   const file=picker.files[0];
   if(!file)return;
   if(file.size>32*1024*1024||!['image/png','image/jpeg'].includes(file.type))return media('没能添加照片','请选择不超过 32 MB 的 JPG 或 PNG。');
   const img=new Image();img.src=URL.createObjectURL(file);
   try{
    await img.decode();
    if(st!==old||!active()||st.submitted)return;
    if(st.photos[i])URL.revokeObjectURL(st.photos[i]);
    st.photos[i]=img.src;st.dialog='';draw();
   }catch{if(st===old&&active())media('照片打不开','请换一张能正常打开的照片。')}
   finally{if(old.photos[i]!==img.src)URL.revokeObjectURL(img.src)}
  };
  picker.click();
 }
 function click(b){
  const [key,val]=b.dataset.study.split(':'),i=Number(val);
  if(key==='online')return switchNetwork();
  if(key==='back')return leave();
  if(key==='discard')return exit();
  if(key==='close'){st.dialog='';return draw()}
  if(key==='pick'){st.changed=true;st.index=i-1;draw();return el('st-dialog').querySelector('[data-study="pick:'+i+'"]').focus()}
  if(key==='enter'&&!N.offline)return enter();
  if(key==='retry')return prepare(650);
  if(key==='again'||key==='ask'){st.unverified=key==='ask';st.mode='explain';st.phase='choose';draw();return}
  if(key==='toggle'||key==='show'){
   st.panel=key==='show';draw();el('st-feed').scrollTop=st.top;
   el('nb-study').querySelector('[data-study="'+(st.panel?'toggle':'show')+'"]').focus({preventScroll:true});return;
  }
  if(key==='send'&&st.chat.trim()&&!N.offline){st.messages.push(st.chat);st.chat='';return draw('last')}
  if(key==='paper')return draw('paper');
  if(key==='zoom')return media('查看作答照片',`<img class="st-large" alt="作答照片" src="${st.photos[i]}">`);
  if(st.submitted||st.q.retired)return;
  if(key==='remove'){URL.revokeObjectURL(st.photos[i]);st.photos[i]='';return draw()}
  if(key==='file')return choose(i);
  if(key==='camera')return media('当前无法打开相机','可以选择这台设备上的照片。'+btn('file:'+i,icon('image')+'传图','link'));
  if(key==='math'){st.focus=i;st.equation=st.answers[i];st.dialog='math';return draw()}
  if(key==='symbol'||key==='erase'){
   const input=el('st-math'),a=input.selectionStart,b=input.selectionEnd;
   if(key==='erase'||input.value.length-(b-a)<4096)input.setRangeText(key==='symbol'?val:'',a===b&&key==='erase'?Math.max(a-1,0):a,b,'end');
   st.equation=input.value;input.focus();return;
  }
  if(key==='apply'){st.answers[st.focus]=el('st-math').value;st.dialog='';return draw()}
  if(key==='submit'&&!N.offline&&done()){
   if(done()===st.answers.length)return sendPaper();
   st.dialog='partial';return draw();
  }
  if(key==='fill'){
   st.dialog='';draw();
   const index=st.answers.findIndex((_,j)=>!filled(j));
   if(st.card.parts){const slot=st.answers[index].split('/')[0]?1:0;root().querySelector('[data-fraction="'+index+'"][data-slot="'+slot+'"]').focus()}
   else root().querySelector('[data-answer="'+index+'"]').focus();return;
  }
  if(key==='anyway'&&!N.offline)return sendPaper();
 }
 document.addEventListener('click',e=>{
  const b=e.target.closest('[data-study]');
  if(active()&&b&&!b.disabled)click(b);
 });
 document.addEventListener('input',e=>{
  if(!active())return;
  const t=e.target;
  if(t.id==='st-math')st.equation=t.value;
  if(t.id==='st-request'){
   st.text=t.value;el('st-length').textContent=st.text.length+' / 500';
   st.issue='';el('st-dialog').querySelector('.st-alert')?.remove();
  }
  if(t.id==='st-chat'){st.chat=t.value;root().querySelector('[data-study=send]').disabled=N.offline||!st.chat.trim()}
  if(t.hasAttribute('data-answer')||t.hasAttribute('data-fraction')){
   if(t.hasAttribute('data-fraction')){
    const j=t.dataset.fraction;
    st.answers[j]=[...root().querySelectorAll('[data-fraction="'+j+'"]')].map(x=>x.value.trim()).join('/');
   }else st.answers[+t.dataset.answer]=t.value;
   el('st-count').textContent=count();
   root().querySelector('[data-study=submit]').disabled=N.offline||!done();
  }
 });
 function resize(n){
  st.ratio=Math.max(38,Math.min(47,Math.round(n)));
  root().style.setProperty('--ratio',st.ratio+'%');
  root().querySelector('.st-split').setAttribute('aria-valuenow',st.ratio);
 }
 document.addEventListener('pointerdown',e=>{
  if(!active()||!e.target.matches('.st-split'))return;
  const t=e.target,r=root().getBoundingClientRect();
  t.setPointerCapture(e.pointerId);
  t.onpointermove=ev=>resize((ev.clientX-r.left)/r.width*100);
  t.onlostpointercapture=()=>{t.onpointermove=null};
 });
 document.addEventListener('keydown',e=>{
  if(!active())return;
  if(e.target.matches('.st-split')&&['ArrowLeft','ArrowRight'].includes(e.key)){
   resize(st.ratio+(e.key==='ArrowLeft'?-1:1));e.preventDefault();
  }
  const dlg=el('st-dialog');
  if(!dlg)return;
  if(e.key==='Escape'){e.preventDefault();e.stopImmediatePropagation();return leave()}
  if(e.key==='Tab'&&!e.target.closest('#bench')){
   const tabs=dlg.querySelectorAll('button:not(:disabled),textarea'),first=tabs[0],last=tabs[tabs.length-1];
   if(e.target.matches('[role=dialog]')||e.target===(e.shiftKey?first:last)){
    e.preventDefault();(e.shiftKey?last:first).focus();
   }
  }
 });
 return {cases,start,draw,leave,resume};
})();
