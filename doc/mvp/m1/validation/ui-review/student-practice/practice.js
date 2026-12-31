// 同一张题按提问、作答、讲评分开保留。受控响应只用于本地评审。
const practiceCases={
 height:['S24 · 身高问题','分问写答案，试试只交第 1 问。妈妈身高 160 厘米，爸爸身高 180 厘米。'],
 request:['F11 · 从讲解请求练习','点「我想试一试」，可改写后发送。提交后查看讲评、解法、追问或再练。'],
 talk:['S24 · 前后都有发言','原卡已有作答，老师还回答了另一个问题。回到题目继续写，两处输入互不影响。'],
 wrong:['S24 · 重做错题','在左侧或上方找到聪聪的身高题，点「重做」，确认预填后发送。'],
 noTask:['S24 · 暂时无题','发送请求，本次没有合适的题。先看原例，或稍后再试一次。'],
 daily:['S24 · 从首页开始挑战','可略过，或开始后输入 3/7。返回首页可继续同一题，评审栏可模拟次日。'],
 dailyOpen:['S24 · 当天继续挑战','点继续挑战。也可从学习档案恢复分纸的讲解，再从首页回来。'],
 dailyDone:['S24 · 答错也算完成','打开学习记录回看挑战。当天不再加题，也不更新掌握情况。'],
 yesterday:['S24 · 昨天未完成','从记录回看昨天的草稿。昨日挑战不再续做，也不补交。'],
 missing:['S31 · 第二问漏答','仅第 1 问写了 160。返回补答第 2 问，或保留空白提交。'],
 offline:['S31 · 离线继续写','保留两问草稿。联网后由你决定是否提交。'],
 disconnect:['S31 · 交卷时断线','提交后连接中断，重连后先核对原请求。'],
 uncertain:['S31 · 查不到回执','第一次查询失败只能再查。再次核对确认已收到，等待老师讲评。'],
 retry:['S31 · 明确未收到','先核对，确认未收到后再交原答。核对是否重复出现练习或讲评。'],
 late:['S31 · 重试时收到回执','补交时查到原答已收，沿用原请求查看结果。'],
 expired:['S31 · 题目已失效','核对后保留原答，不再发送。回看原练习。'],
 pending:['S32 · 已交待讲评','作答已收到。查看讲评进度，核对原题只读。'],
 interrupted:['S32 · 讲评中断','只继续处理原答，不重交。'],
 feedback:['S32 · 对照反馈','点击回看原题，查看解法，追问第 2 问，或重新练习。'],
 partial:['S32 · 部分未作答','未作答不标错。从讲评回看第一问与第二问。'],
 unsure:['S32 · 暂无法判断','不完整的回答不能直接判错。查看提示和解法。'],
 history:['S32 · 只读回看','在学习记录中查看这道题的原答与解法。关闭的学习不能继续发言。']
};
const writtenPart=(key,text,note)=>({text,note,fields:[{key,label:'你的回答',kind:'text'}]});
const heightDef={title:'由聪聪的身高求妈妈和爸爸的身高',type:'解答题',
 stem:`聪聪身高 150 厘米，是妈妈身高的 ${f(15,16)}。妈妈的身高是爸爸身高的 ${f(8,9)}。`,
 parts:[writtenPart('h1','妈妈的身高是多少厘米？',`先找出妈妈的身高。${keep('150 ÷ '+f(15,16)+' ＝ 160')}（厘米）。`),
 writtenPart('h2','爸爸的身高是多少厘米？',`把爸爸的身高看作整体。${keep('160 ÷ '+f(8,9)+' ＝ 180')}（厘米）。`)]};
const ribbonDef={title:'平均分一条彩带',type:'解答题',stem:'',parts:[writtenPart('ribbon',`把 ${f(4,5)} 米长的彩带平均分成 2 段。每段长多少米？`,`4 个五分之一分成 2 份。每段长 ${f(2,5)} 米。`)]};
const challengeDef={title:'平均分一张纸',type:'解答题',stem:'',parts:[writtenPart('paper',`把一张纸的 ${f(6,7)} 平均分成 2 份。每份占整张纸的几分之几？`,`把 6 个七分之一分成 2 份，每份有 3 个，所以每份占整张纸的 ${f(3,7)}。`)]};
function addCard(a,kind,key=kind){
 const def=itemDefs[kind]||({challenge:challengeDef,single:ribbonDef}[kind])||heightDef;
 const c={kind,def,values:{},turn:a.turns.length,stage:'open',solution:false,scenario:key,sends:0,revision:0};
 if(Object.hasOwn(itemDefs,key))setupItem(c,key);
 setupMedia(c,key);
 a.card=c;
 const lead=kind==='challenge'?'今天只练一道，看看你还记得吗？':c.def.parts.length>1?'按顺序想一想，写好后一起提交。':'换你来试一试。';
 a.turns.push({...teacherNote(lead),item:c});
 return c;
}
function setupPractice(w,key){
 const a=w.rooms.teach;
 w.started=['teach'];
 w.daily=['daily','dailyOpen','dailyDone','yesterday'].includes(key);
 if(w.daily){
   w.view=0;
   const d=w.rooms.challenge;
   if(key!=='daily'){w.started.unshift('challenge');w.active='challenge';d.card.values.paper='3/'}
   if(key==='dailyDone'){d.card.values.paper='3/14';postReview(d,d.card)}
   if(key==='yesterday'){endDay(w);w.view=3;w.arch=2}
   return;
 }
 if(key==='request'||key==='noTask'){if(key==='noTask')a.draft='我想试一试';return}
 if(key==='wrong'){w.mat.tab=2;return}
 const kind=Object.hasOwn(practiceCases,key)?'height':key;
 a.turns=[{type:'ask',text:'我想试一试。'}];
 const c=addCard(a,kind,key);
 a.title=c.def===heightDef?'已知部分量和分率求整体':({judge:'除数和商的关系',select:'分数除法的计算',blank:'分数除法的计算',mixed:'分数除以整数的意义',longText:'商的变化规律',derivation:'为什么能乘倒数'})[kind]||'分数除以整数的意义';
 if(c.def===heightDef)Object.assign(w.mat,{page:8,box:spots[8][0],center:[.48,.73]});
 if(kind!=='height')w.panel='hidden';
 a.anchor={key:'turn-'+c.turn,dy:8,bottom:false};
 if(key==='talk'){
   c.values.h1='160 厘米';
   a.turns.push({type:'ask',text:'第二问也要写单位吗？'},teacherNote('对，两问的身高都用厘米表示。'));
   a.anchor=null;
 }
 if(key==='missing')c.values.h1='160 厘米';
 if(['offline','disconnect','uncertain','retry','late','expired','pending','interrupted','feedback','partial','unsure','history'].includes(key)){
   c.values={h1:'160 厘米',h2:key==='partial'?'':key==='unsure'?'160 ÷':key==='feedback'||key==='history'?'160 × 8/9':'180 厘米'};
   if(!['offline','disconnect'].includes(key)){
     a.anchor=null;c.sends=1;
     c.stage=key==='pending'?'saved':key==='interrupted'?'paused':'unknown';
     if(['feedback','partial','unsure','history'].includes(key)){postReview(a,c);a.closed=key==='history'}
   }
 }
}
function practiceTitle(c){return c.content?.title||c.def.title}
const practiceBusy=c=>!!c&&!['open','done','expired'].includes(c.stage);
const accepted=c=>['saved','paused','reviewing','done'].includes(c.stage);
function fieldList(c){
 return c.def.parts.flatMap((p,i)=>p.fields.map(field=>{
   const {key,label,kind}=field;
   const val=c.values[key];
   const missing=kind==='fraction'?[key+'Num',key+'Den'].find(k=>!String(c.values[k]??'').trim()):null;
   const typed=kind==='fraction'?!missing:Array.isArray(val)?val.length>0:!!String(val??'').trim();
   const covered=mediaCovered(c,key);
   const title=(c.def.parts.length>1?'第 '+(i+1)+' 问':'')+(label==='你的回答'&&c.def.parts.length>1?'':' '+label);
   return {key,part:i,title:title.trim()+(missing&&(c.values[key+'Num']||c.values[key+'Den'])?(missing.endsWith('Num')?'的分子':'的分母'):''),kind,typed,covered,filled:typed||covered,focus:missing||key};
 }));
}
function canSubmit(c,fields){
 return c.stage==='open'&&!currentRoom().pending&&!currentRoom().closed&&!offlineNow&&fields.some(x=>x.filled)&&!mediaBlock(c);
}
function filledLabel(fields){return '已填写 '+fields.filter(x=>x.filled).length+' / '+fields.length+' 项'}
function syncPractice(){
 const c=currentRoom().card,submit=document.querySelector('[data-do="submit"]');
 if(!c||!submit)return;
 const fields=fieldList(c);
 submit.disabled=!canSubmit(c,fields);
 $('writtenCount').textContent=filledLabel(fields);
 $('blockReason').textContent=mediaBlock(c);
}
function refreshPractice(){
 if(!$('feed'))return;
 rememberFeed();updateFeed();
}
function taskCard(a,c){
 const read=a.closed||c.stage!=='open'||a.card!==c;
 const fields=fieldList(c),def=c.def;
 const tag=c.kind==='challenge'?'每日挑战':c.original!=null?'错题重做':'随堂练习';
 const parts=def.parts.map((part,i)=>`<section class="part" data-part="${i}" data-anchor="part-${c.turn}-${i}">
  <div class="prompt-row">${def.parts.length>1?`<span class="number">${i+1}</span>`:''}<div>${part.text}</div></div>
  ${mediaFigure(c,part,i,read)}
  ${renderFields(c,part,i,read)}
  ${mediaPanel(c,part,i,read)}
 </section>`).join('');
 const bottom=read?`<small>${accepted(c)?'已提交 · 作答已保留':c.stage==='expired'?'本题已失效 · 只读回看':a.closed?'已结束 · 只读回看':'已保留原答 · 暂时只读'}</small>`:`<span id="writtenCount">${filledLabel(fields)}</span>${control('submit','提交作答','action primary',!canSubmit(c,fields))}`;
 return `<div class="embedded exercise" data-card="${c.turn}">
  <div class="practice-label">${icon('book-open',18)}${tag} · 只练习，不计入能力评价<span class="item-type">${def.type}</span></div>
  <h3>${esc(practiceTitle(c))}</h3>
  ${c.content?materialPractice(c):def.stem?`<div class="practice-stem">${def.stem}</div>`:''}
  ${mediaStem(c,read)}
  ${parts}
  ${read?'':`<div id="blockReason" role="status">${mediaBlock(c)}</div>`}
  <div class="submit-row">${bottom}</div></div>`;
}
function verdict(c,part,i,fields){
 const flds=fields.filter(f=>f.part===i);
 const missing=flds.filter(f=>!f.filled);
 if(missing.length===flds.length)return {status:'未作答',text:'这次没有填写，可以先看看解法。'};
 if(missing.length)return {status:'未答全',text:'还缺'+missing.map(x=>esc(x.title)).join('、')+'。这次先保留你写下的部分。'};
 if(flds.some(f=>f.covered))return {status:'待确认',text:'你的图片或笔迹已保留。仅凭这份记录还不能确定答案，可以对照解法再想一想。'};
 if(Object.hasOwn(itemDefs,c.kind))return itemVerdict(c,part,i);
 const key=flds[0].key;
 const value=String(c.values[key]??'').replace(/[\s。()（）]/g,'');
 const val=c.def===heightDef?value.replace(/(厘米|cm)$/i,''):key==='ribbon'?value.replace(/(?<!厘)米$/,''):value;
 const result={h1:'160',h2:'180',ribbon:'2/5',paper:'3/7',d1:'2/5',d2:'1/5'}[key];
 const last=val.split(/[=＝]/).pop();
 if(result&&last===result)return {status:'对了',text:part.note};
 if(c.def===heightDef&&i===1&&['160×8/9','160*8/9'].includes(last))return {status:'再想想',text:'妈妈比爸爸矮。这里用乘法会得到一个比妈妈还小的数，想想谁是整体。'};
 if(result&&/^\d+(?:\.\d+)?(?:\/\d+)?$/.test(last)){
   const num=s=>{const [n,d=1]=s.split('/');return +n/+d};
   if(!Number.isFinite(num(last)))return {status:'再想想',text:'分母不能是零。请检查你的分数。'};
   if(num(last)===num(result))return {status:'对了',text:part.note};
   return {status:'再想想',text:c.def===heightDef?(i===0?'聪聪比妈妈矮，求妈妈的身高应该用哪个数除以分率？':'爸爸比妈妈高。要从妈妈的身高求爸爸的身高，想想谁是整体。'):'先数清分到的份数。平均分时，整张纸或 1 米的大小有没有变？'};
 }
 return {status:'待确认',text:'这一步还不能确定。可以对照解法，检查最后的算式和结果。'};
}
function solutionText(c){
 return c.def.parts.map((p,i)=>`<p>${c.def.parts.length>1?`<b>第 ${i+1} 问</b>　`:''}${p.note}</p>`).join('');
}
function reviewText(c,i){
 const a=currentRoom(),again=!a.closed&&a.card===c&&a.key!=='challenge';
 return `<div class="review-result"><b>${c.kind==='challenge'?'今日挑战已完成':'看看你的作答'}</b>
  ${c.feedback.map((v,j)=>`<div class="feedback-item"><strong>${c.feedback.length>1?'第 '+(j+1)+' 问 · ':''}${v.status}</strong><div>${v.text}</div></div>`).join('')}
  <div class="feedback-actions">${control('solution:'+i,(c.solution?'收起':'查看')+'解法','action')}
  ${again?control('again:'+i,'再练一次','action',offlineNow||locked()):''}</div>
  ${c.solution?`<div class="review-solution">${solutionText(c)}</div>`:''}
  <small>这次只练习，不计入能力评价。</small></div>`;
}
function postReview(a,c){
 if(a.card!==c||c.stage==='done')return;
 const fields=fieldList(c);
 if(c===a.challenge)a.closed=true;
 c.stage='done';c.feedback=c.def.parts.map((p,i)=>verdict(c,p,i,fields));
 a.turns.push({...teacherNote(''),review:c,replies:['我还有疑问']});
}
const receipts={
 sending:['正在提交作答','原答已保留，请稍等。'],
 unknown:['还不确定有没有交上','先核对这一次提交。','核对提交结果'],
 querying:['正在核对提交结果','不用再交一次。'],
 unavailable:['暂时查不到结果','原答仍在，先等一下再查。','再查一次'],
 retryable:['已确认没有交上','可以用上次的作答再交一次。','重新提交原答'],
 saved:['作答已提交','正在等小鹿老师讲评。','查看讲评进度'],
 paused:['作答已提交，讲评中断了','只需继续讲评，不用重新交题。','继续讲评'],
 reviewing:['作答已提交','小鹿老师正在看你的回答。'],
 expired:['这道练习已失效','本页保留你的原答，不能再提交。']
};
function submissionStatus(c){
 const status=receipts[c.stage];
 return status?`<div class="receipt ${accepted(c)?'sent':''}" role="status"><div><b>${status[0]}</b><div>${status[1]}</div></div>${status[2]?control('receipt',status[2],'action',offlineNow):''}</div>`:'';
}
function scheduleStatus(a,c,to,ms=580){
 const from=c.stage,version=++c.revision;
 setTimeout(()=>{
   if(c!==a.card||from!==c.stage||c.revision!==version||offlineNow||!workspaces.some(w=>Object.values(w.rooms).includes(a)))return;
   if(to==='done')postReview(a,c);else c.stage=to;
   if(to==='reviewing')scheduleStatus(a,c,'done',720);
   if(currentRoom()===a&&W.view===1){
     updateFeed(false,true);
     announce(to==='done'?'小鹿老师发来了讲评':receipts[to][0]);
   }else{
     a.unread=true;
     if(W.rooms.challenge===a&&[0,3].includes(W.view)&&accepted(c))renderApp();
   }
 },ms);
}
function submitAnswer(bypass=false){
 const a=currentRoom(),c=a.card;
 if(!c)return;
 const fields=fieldList(c);
 if(!canSubmit(c,fields))return;
 const missed=fields.filter(f=>!f.filled);
 if(!bypass&&missed.length){
   const names=missed.map(f=>f.title).join('、');
   showLayer('还有 '+missed.length+' 项没答',`<p>${esc(names)}还没填。现在提交会保留空白。</p><div class="actions">${control('anyway','仍然提交')}${control('fill','返回补答','action primary')}</div>`,'','fill');
   return;
 }
 closeLayer();c.stage='sending';c.sends++;updateFeed(true);
 if(c.scenario==='disconnect'){c.stage='unknown';changeNetwork();return}
 scheduleStatus(a,c,'reviewing',380);
}
function handleReceipt(a,c){
 if(offlineNow)return;
 const scenario=c.scenario;
 if(c.stage==='unknown'||c.stage==='unavailable'){
   const failed=c.stage==='unknown'&&scenario==='uncertain';
   const to=failed?'unavailable':scenario==='expired'?'expired':['retry','late'].includes(scenario)?'retryable':'saved';
   c.stage='querying';updateFeed(true);scheduleStatus(a,c,to);
 }else if(c.stage==='retryable'){
   const late=scenario==='late';
   if(!late)c.sends++;
   c.stage=late?'querying':'sending';updateFeed(true);scheduleStatus(a,c,'reviewing');
 }else if(['saved','paused'].includes(c.stage)){
   c.stage='reviewing';updateFeed(true);scheduleStatus(a,c,'done',750);
 }
}
function practiceReply(a,t,reply,space){
 const c=a.card;
 if(c?.stage==='open'&&c.def===heightDef&&!t.ref&&/身高|第二问|第 2 问|爸爸/.test(t.text)){
   reply('第二问求爸爸的身高。想一想，妈妈的身高是爸爸的几分之几？',null,[]);
   return true;
 }
 if(c?.stage==='done'&&/疑问|为什么|第二问|第 2 问/.test(t.text)&&!t.ref){
   reply(c.def===heightDef?'第二问里，爸爸的身高是整体。已知妈妈的身高，为什么要除以九分之八？':'可以对照这次的原答，告诉我哪一步不清楚。',null,[]);
   return true;
 }
 if(t.ref)return false;
 if(!/练一练|试一试|再练|来一道/.test(t.text))return false;
 if(a.key==='challenge'){reply('今天只有这一道挑战。你可以回看自己的解题过程。');return true}
 if(c&&c.stage==='open'){reply('这道题还没交，你的回答还在上面。');return true}
 if(space.caseName==='noTask'&&!a.askedOnce){
   a.askedOnce=true;
   reply('暂时没找到合适的练习。可以先看看这道分纸题，或者再试一次。',bookRef(2,spots[2][1]),['再试一试']);return true;
 }
 addCard(a,space.caseName==='request'?'height':'single');return true;
}
function challengeButton(a){
 if(challengeAccepted(a))return '<strong class="daily-success">今日挑战已完成 ✓</strong>';
 return control('resume:challenge',(W.started.includes('challenge')?'继续挑战':'开始挑战')+next,'action');
}
function endDay(w){
 w.yesterday=true;
 const d=w.rooms.challenge;
 d.closed=true;d.title='昨日挑战 · 分数除以整数';
}
function practiceTools(){
 return W.daily&&!W.yesterday?control('dayForward','模拟次日','',practiceBusy(W.rooms.challenge.card)):'';
}
function practiceAction(cmd,arg,extra,el){
 const a=currentRoom(),c=a.card;
 switch(cmd){
 case 'dayForward':
   if(!practiceBusy(W.rooms.challenge.card)){saveLocation();closeLayer();endDay(W);renderApp()}return true;
 case 'submit':submitAnswer();return true;
 case 'anyway':submitAnswer(true);return true;
 case 'fill':{
   closeLayer();
   const field=fieldList(c).find(f=>!f.filled);
   if(!field)return true;
   const input=document.querySelector(`[data-card="${c.turn}"] [data-field="${field.focus}"]`);
   const node=input?.matches('input,textarea,button')?input:input?.querySelector('input,textarea,button');
   if(node){node.focus({preventScroll:true});node.scrollIntoView({block:'center'})}
   return true;
 }
 case 'receipt':handleReceipt(a,c);return true;
 case 'again':
   if(c?.stage==='done'&&!locked()&&!offlineNow&&a.turns[+arg]?.review===c){
     addCard(a,c.kind);
     a.card.original=c.original;
     if(c.content){a.card.content=c.content;a.card.def=c.def}
     a.anchor={key:'turn-'+a.card.turn,dy:8,bottom:false};
     updateFeed();announce('新的一次练习已经准备好');
   }return true;
 case 'online':
   if(!offlineNow){
     for(const w of workspaces)for(const room of Object.values(w.rooms)){
       const item=room.card;
       if(!item)continue;
       if(['sending','querying'].includes(item.stage))item.stage='unknown';
       if(item.stage==='reviewing')item.stage='saved';
     }
   }
   changeNetwork();return true;
 }
 return false;
}
