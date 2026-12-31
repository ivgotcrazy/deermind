// S17 仅供本地评审。章节清单和材料标识都属于当前学习空间。
const excerptCases={
 adopted:['已采用章节 · 图表改用数据表','图表无法绘制时，同一组数据直接显示在表里。引用此处，切换章节，再点输入框中的引用。'],
 chapterChart:['已采用章节 · 查看原始数据','用「查看图表数据」对照图和表。引用整节或其中一处，确认后再发送。'],
 chapterOnly:['已采用章节 · 只有一节','只有本节可以阅读。可以引用整节，也可以只引用一种方法。'],
 chapterEmpty:['已采用章节 · 暂无章节','这里没有选入教材章节。仍可给老师发消息。'],
 chapterMissing:['已采用章节 · 本节还没有内容','本节暂时没有可读材料。可以切换到第二节，不能引用空白内容。'],
 chapterFailure:['已采用章节 · 读取失败','点重新读取或直接切到另一节。重试时换节，确认先前的结果不会替换当前章节。'],
 chartMissing:['已采用章节 · 数据表也缺失','不补造数据。仍能看下一段，但不能引用缺失的图表。'],
 chapterSource:['已采用章节 · 段落出处暂缺','可以阅读，暂不能单独引用第一段。章节本身有来源，仍能引用整节。'],
 chapterClosed:['已采用章节 · 回顾','点老师消息中的引用回到对应材料，可以查看图表原始数据，不能追加引用。']
};
const excerptChapters=[
 {name:'分数除法（一）',id:'divide-paper',sections:['把涂色部分平均分给两人','如果平均分给三人呢？'],pages:[2,2],
  answers:['把涂色的 4 格平均分给两人，每人分到 2 格。整张纸是 5 格，所以每人分到整张纸的五分之二。','把每格再平均分成 3 份。整张纸变成 15 小格，涂色的 12 小格可以平均分成 3 份。','先找一找，被平均分的是整张纸还是涂色部分？']},
 {name:'分数除法（二）',id:'divide-rule',sections:['乘法和除法有什么联系？','把除法改写成乘法'],pages:[5,5],
  answers:['商乘除数等于被除数。把商写成方框，就能用乘法表示原来的关系。','等式两边同时乘四分之三的倒数，等式仍然成立。左边只剩下方框。','可以先把商记成方框，再想想怎样用乘法表示原来的关系。']}
];
function setupExcerpt(w,key){
 if(!Object.hasOwn(excerptCases,key))return;
 w.adopted=true;
 const count=key==='chapterEmpty'?0:key==='chapterOnly'?1:2;
 const blocks=excerptChapters.slice(0,count);
 w.excerpt={blocks,index:0,opened:false,mode:key,focus:null};
 Object.assign(w.mat,{tab:0,screen:'adopted',drawing:false,box:null});
 const a=w.rooms.teach;
 w.started=['teach'];w.active='teach';
 a.title='和小鹿老师读教材';
 a.closed=key==='chapterClosed';
 const invite=!count?'暂时没有可读的章节。你可以直接告诉我，想一起学点什么？':'想先看看哪一段？遇到不明白的地方，可以把那一处和问题一起发给我。';
 a.turns=[teacherNote(a.closed?blocks[0].answers[0]:invite,a.closed?excerptRef(w,0):null)];
 a.turns[0].replies=[];
}
function excerptRef(w,n){
 const x=w.excerpt,chapter=x.blocks[x.index];
 if(!chapter||![-1,0,1].includes(n))return;
 if(x.index===0&&(['chapterFailure','chapterMissing','reading'].includes(x.mode)||n===0&&['chartMissing','chapterSource'].includes(x.mode)))return;
 const name=n===-1?chapter.name:chapter.name+' · '+(x.index===0&&n===0?'平均分图表':chapter.sections[n]);
 return {type:0,table:true,name,chapter:chapter.id,revision:1,section:n,answer:chapter.answers[n===-1?2:n]};
}
function excerptChart(x){
 if(x.mode==='chartMissing')return '<p class="x-gap" role="status">数据表暂时缺失，没法显示这张图。可以先看下一段。</p>';
 const data=[['整张纸',5],['涂色部分',4],['每人分得',2]];
 const table=`<table aria-label="平均分的格数"><thead><tr>${data.map(([k])=>'<th scope="col">'+k+'</th>').join('')}</tr></thead>
 <tbody><tr>${data.map(([,v])=>'<td>'+v+' 格</td>').join('')}</tr></tbody></table>`;
 if(x.mode==='adopted')return '<p class="x-note">图表暂时打不开，可以看下面的数据表。</p>'+table;
 const chart=`<div class="x-chart" role="img" aria-label="整张纸有五格。四格涂色，每人分得两格。">${data.map(([k,v])=>`<div><span>${k}</span><div class="x-track"><i style="width:${v*20}%"></i></div><b>${v} 格</b></div>`).join('')}</div>`;
 return chart+control('excerptData',(x.opened?'收起':'查看')+'图表数据'+icon(x.opened?'chevron-up':'chevron-down',16)).replace('<button','<button aria-expanded="'+x.opened+'"')+(x.opened?table:'');
}
function excerptPart(x,chapter,n){
 const part=x.index===0?
 [`<p>把一张纸平均分成 5 格，涂出其中的 4 格。把涂色部分平均分给两人，每人分得整张纸的几分之几？</p>${excerptChart(x)}`,
  `<p>还是这张纸。把每格再平均分成 3 份，一共就有 15 小格，涂色部分占 12 小格。每人分到 4 小格。</p><div class="worked">${keep(f(4,5)+' ÷ 3 ＝ '+f(12,15)+' ÷ 3 ＝ '+f(4,15))}</div>`]:
 [`<p>用 □ 表示商。商乘除数等于被除数。</p><div class="worked">${keep(f(2,5)+' ÷ '+f(3,4)+' ＝ □')}<br>${keep('□ × '+f(3,4)+' ＝ '+f(2,5))}</div>`,
  `<p>等式两边同时乘 ${f(4,3)}，左边两个分数的乘积就是 1。</p><div class="worked">${keep('□ × '+f(3,4)+' × '+f(4,3)+' ＝ '+f(2,5)+' × '+f(4,3))}<br>${keep('□ ＝ '+f(2,5)+' × '+f(4,3))}</div>`];
 const canQuote=!!excerptRef(W,n);
 const missingSource=x.index===0&&n===0&&x.mode==='chapterSource';
 return `<article data-part="${n}" tabindex="-1" class="x-part${x.focus===n?' x-located':''}">
 <div class="x-line"><h3>${chapter.sections[n]}</h3>${canQuote&&!currentRoom().closed?control('citeSection:'+n,'引用此处','link',locked()).replace('<button','<button aria-label="引用此处，'+chapter.sections[n]+'"'):''}</div>
 ${part[n]}<div class="x-source">${missingSource?'这一段的出处暂时缺失，可以引用本节。':'教材第 '+chapter.pages[n]+' 页'}</div></article>`;
}
function excerpt(){
 const x=W.excerpt,chapter=x.blocks[x.index];
 if(!chapter)return `<div class="panel-scroll x-empty">${icon('book-open',36)}<h3>这个空间还没有教材章节</h3><p>你可以先和小鹿老师聊一聊。</p></div>`;
 const title=x.blocks.length===1?`<b>${chapter.name}</b>`:`<nav aria-label="可阅读的章节">${x.blocks.map((v,i)=>control('excerptSwitch:'+i,v.name,'plain').replace('<button','<button aria-pressed="'+(x.index===i)+'"')).join('')}</nav>`;
 const cite=excerptRef(W,-1)&&!currentRoom().closed?control('citeSection:-1','引用本节','action',locked()):'';
 const header=`<div class="x-nav${x.focus===-1?' x-located':''}" tabindex="-1">${title}${cite}</div>`;
 const state=x.index===0&&x.mode;
 const status=state==='reading'?'<div role="status" class="x-empty">正在读取本节…</div>':
  state==='chapterFailure'?info('这一节暂时打不开','可以重新读取，或先看另一节。','excerptRetry','重新读取'):
  state==='chapterMissing'?'<div class="x-empty"><h3>这一节还没有可读内容</h3><p>可以先切到另一节。</p></div>':'';
 return header+`<div class="panel-scroll x-lesson" data-scroll="excerpt${x.index}" aria-label="${chapter.name}">${status||chapter.sections.map((_,i)=>excerptPart(x,chapter,i)).join('')}</div>`;
}
function excerptNotice(text){
 showLayer('材料暂时无法查看','<p>'+text+'</p>'+control('dismiss','知道了','action'));
}
function locateExcerpt(r){
 if(!W.adopted||!r?.table)return excerptNotice('这份材料不在当前学习空间里。');
 const x=W.excerpt,index=x.blocks.findIndex(v=>v.id===r.chapter);
 if(index<0||r.revision!==1)return excerptNotice('这份材料暂时不能查看。');
 const ref=excerptRef({...W,excerpt:{...x,index}},r.section);
 if(!ref)return excerptNotice('这一处的内容暂时无法查看。');
 closeLayer();
 if(W.view!==1)visit(1);
 W.panel='both';W.mat.tab=0;W.mat.screen='adopted';
 x.index=index;x.focus=r.section;
 if(r.section===-1)W.mat.positions['excerpt'+index]=0;
 refreshMaterial();
 const item=document.querySelector('#materials .x-located');
 if(!item)return;
 item.focus({preventScroll:true});
 if(r.section>=0)item.scrollIntoView({block:'start'});
 announce('已定位到'+ref.name);
}
function excerptAction(cmd,arg,extra,el){
 if(!W.adopted)return false;
 const x=W.excerpt,n=Number(arg);
 switch(cmd){
 case 'excerptSwitch':
  if(!x.blocks[n])return true;
  x.index=n;x.focus=null;refreshMaterial();return true;
 case 'excerptData':
  x.opened=!x.opened;refreshMaterial();
  if(x.opened)document.querySelector('.x-part table')?.scrollIntoView({block:'nearest'});
  return true;
 case 'excerptRetry':{
  if(offlineNow||x.mode!=='chapterFailure')return true;
  x.mode='reading';refreshMaterial();
  setTimeout(()=>{
   x.mode='chapterChart';
   if(W.excerpt===x&&x.index===0&&W.mat.tab===0)refreshMaterial();
  },950);
  return true;
 }
 case 'citeSection':{
  const ref=excerptRef(W,n);
  if(ref&&!locked())attach(ref);
  return true;
 }
 case 'material':if(n===0)return false;excerptNotice('这个空间只有已选入的章节。');return true;
 case 'openBook':W.mat.tab=0;W.mat.screen='adopted';W.panel='both';visit(1);return true;
 case 'directory':case 'pages':case 'draw':case 'page':case 'spotLink':case 'chapter':case 'back-page':case 'citeBook':case 'citeExcerpt':
  excerptNotice('这个学习空间只能阅读选入的章节。');return true;
 default:return false;
 }
}
