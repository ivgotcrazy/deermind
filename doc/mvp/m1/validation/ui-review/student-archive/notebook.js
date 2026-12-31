// S39 长列表专项场景，沿用布局稿的错题卡和阅读区。只展示找题、看题和返回。
const notebookRows=Array.from({length:26},(_,id)=>{
 const n=Math.floor(id/4)+2;
 const [kind,title,question]=[
  ['解答题','把彩带平均分成 '+(n+1)+' 段',`一条 4/5 米长的彩带，平均分成 ${n+1} 段，每段长多少米？${id===24?'还剩一段时，剩余的长度占原来的几分之几？':''}`],
  ['填空题','分纸条，求每份的长度',`把 ${n}/11 米长的纸条平均分成 ${n+1} 份。每份长（　）米。`],
  ['判断题','判断商与被除数的大小',`判断对错。一个正数除以 ${n}/${n+2}，商一定比这个正数大。`],
  ['选择题','找出相等的分数除法算式',`哪一个算式与 ${n}/9 ÷ 2/3 相等？
A　${n}/9 × 2/3
B　${n}/9 × 3/2
C　9/${n} × 2/3`]
 ][id%4];
 return {id,kind,title,question,source:id%5===0?3:id%2?2:1};
});
function bookModel(){
 return s.bookList??={q:'',kind:'',source:0,limit:10,current:0,opened:false,y:0,state:'idle'};
}
function notebookMatches(m,source=m.source){
 return notebookRows.filter(t=>(!source||(source&t.source))&&(!m.kind||m.kind===t.kind)&&(t.title+' '+t.question).includes(m.q.trim()));
}
const sourceText=id=>['全部','正式检测','自己记录','正式检测 · 自己记录'][id];
function listQueue(){
 const m=bookModel(),items=notebookMatches(m);
 if(!items.length)return '<div class="noresult">没有符合条件的错题。'+btn('nb:clear','清除筛选','link')+'</div>';
 const shown=items.slice(0,m.limit);
 return shown.map(t=>action('nb:open:'+t.id,`<span class="rowmeta">${icon(t.source===2?'notebook-pen':'clipboard-check',17)}${sourceText(t.source)} <small>${t.kind}</small></span><b>${t.title}</b><span class="desc">${previewMath(t.question.split('\n')[0])}</span>`,'pick',m.current===t.id)).join('')+
  listFooter({shown:shown.length,total:items.length,step:10,unit:'道',state:m.state,more:'nb:more',top:'nb:top'});
}
function nbDetail(){
 const t=notebookRows[bookModel().current];
 if(!t)return '<div class="noresult">从列表里选一道错题吧。</div>';
 return `<div class="line qhead">${btn('nb:back',icon('chevron-left',17)+'错题列表','back-list')}<b>${t.kind}</b><span>${sourceText(t.source)}</span></div>
 <div class="qbody"><h3>${t.title}</h3><p>${previewMath(t.question).replaceAll('\n','<br>')}</p>${t.id===0?btn('originalReview','查看当时的检测 '+right,'link'):''}</div>`;
}
function nbSources(){
 const m=bookModel();
 return [0,1,2].map(i=>action('nb:source:'+i,sourceText(i)+' '+notebookMatches(m,i).length,'',i===m.source)).join('');
}
function longNotebook(){
 const m=bookModel();
 return `<div class="note-wrap nb ${m.opened?'chosen':''}">
  <div class="note-head line"><h2>我的错题本</h2><span class="far quiet">共 ${notebookRows.length} 道</span></div>
  <div class="notebook">
   <section class="panel qlist">
    <div class="searchline"><select aria-label="按题型筛选" id="nbKind">${['','填空题','选择题','判断题','解答题'].map(k=>`<option value="${k}" ${k===m.kind?'selected':''}>${k||'全部题型'}</option>`).join('')}</select>
    <input type="search" id="nbFind" aria-label="搜索错题" placeholder="搜索题目" value="${esc(m.q).replaceAll('"','&quot;')}"></div>
    <div class="subnav">${nbSources()}</div>
    <div class="queue" aria-label="错题列表">${listQueue()}</div>
   </section>
   <section class="panel qdetail">${nbDetail()}</section>
  </div></div>`;
}
function nbRestore(focus=false){
 const q=document.querySelector('.nb .queue');
 if(!q||!q.clientHeight)return;
 const m=bookModel();
 q.scrollTop=m.y;
 const card=q.querySelector('[aria-pressed=true]');
 if(focus&&card){card.focus({preventScroll:true});card.scrollIntoView({block:'nearest'})}
}
function nbRefresh(reset=false){
 const m=bookModel();
 if(reset){
  m.limit=10;m.y=0;m.state='idle';m.opened=false;
  clearTimeout(m.pending);m.current=notebookMatches(m)[0]?.id;
 }
 const list=document.querySelector('.nb .queue');
 if(!list)return;
 if(reset){
  document.querySelector('.nb .subnav').innerHTML=nbSources();
  document.querySelector('.nb .qdetail').innerHTML=nbDetail();
 }
 list.innerHTML=listQueue();list.scrollTop=m.y;
}
function nbAction(code){
 const [,cmd,arg]=code.split(':'),m=bookModel(),q=document.querySelector('.nb .queue');
 if(cmd==='clear'){m.kind='';m.q='';m.source=0;nbRefresh(true);paint();$('nbFind').focus();return}
 if(cmd==='source'){m.source=+arg;nbRefresh(true);document.querySelector('[data-do="'+code+'"]').focus();return}
 if(cmd==='top'){q.scrollTop=0;m.y=0;q.querySelector('button').focus({preventScroll:true});return}
 if(cmd==='open'||cmd==='back'){
  if(cmd==='open'){m.current=+arg;m.y=q.scrollTop}
  m.opened=cmd==='open';paint();
  if(m.opened&&document.querySelector('.nb .back-list').offsetWidth)document.querySelector('.nb .back-list').focus();
  else nbRestore(true);
  return;
 }
 if(cmd!=='more'||m.state==='busy')return;
 m.state='busy';m.y=q.scrollTop;nbRefresh();
 m.pending=setTimeout(()=>{
  const n=m.limit;
  if(offlineNow||m.failOnce){m.state='error';m.failOnce=false}
  else{m.state='idle';m.limit+=10}
  if(s?.bookList!==m||!document.querySelector('.nb .queue'))return;
  nbRefresh();
  const button=document.querySelectorAll('.nb .pick')[n]||document.querySelector('.nb .dm-next');
  if(button?.offsetWidth)button.focus();
 },340);
}
board.addEventListener('input',e=>{
 const key={nbFind:'q',nbKind:'kind'}[e.target.id];
 if(key){bookModel()[key]=e.target.value;nbRefresh(true)}
});
board.addEventListener('scroll',e=>{
 if(e.target.matches?.('.nb .queue')&&e.target.clientHeight)bookModel().y=e.target.scrollTop;
},true);
new ResizeObserver(()=>{
 const q=document.querySelector('.nb .queue');
 if(!q||!q.clientHeight)return;
 nbRestore(bookModel().opened);
}).observe(document.querySelector('.frame'));
