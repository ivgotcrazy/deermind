// 评审用章节关联。同一能力的多处教材出处共用一个版本。
const topicIDs=[
 [0,1,2,3,4,12,15],
 [4,5,6,7,11,13,14,16,17,18,19,20,21,29],
 [8,9,10,22,23,24],
 [11,25,26,27,28]
];
const chapterPages=[[2,3],[4,6],[7,8],[9,10]];
const chapterSummaries=[
 '用图理解分数除以整数的算法。',
 '为什么要乘除数的倒数？',
 '已知部分量和分率，求整体量。',
 '比较三种除法，观察商的变化。'
];
const chapterOf=p=>chapterPages.findIndex(([start,end])=>p>=start&&p<=end);
const names=goalRows.map(x=>x[0]);
Object.assign(names,{13:'用图表示包含关系',14:'根据每份量判断有几份',16:'比较商与除数的变化',18:'用图说明总量里有几个每份量',21:'用等式性质推导乘倒数法',24:'根据分率找出对应的量',25:'用除法解决实际问题'});
const sampleEdges=topicIDs.flatMap((ids,section)=>ids.map(id=>({section,id,version:1})));
function courseIndex(edges){
 const all=new Map();
 for(const {section,id,version} of edges){
   const key=`${id}-v${version}`;
   if(!all.has(key))all.set(key,{key,id,version,chapters:new Set()});
   all.get(key).chapters.add(section);
 }
 return [...all.values()].sort((a,b)=>a.id-b.id||a.version-b.version);
}
const unit=courseIndex([...sampleEdges,sampleEdges[0],sampleEdges[9]]);
const chapterItems=k=>unit.filter(t=>k<0||t.chapters.has(k));
const bookSrc=p=>window.photos?.[p]||`../../../../../../.tmp/bnu-books-nov27/6a/${String(p+3).padStart(3,'0')}.jpg`;
const spots={
 2:[['方法一',.066,.313,.720,.12],['方法二',.068,.436,.712,.146],['平均分成 3 份',.07,.588,.816,.327]],
 3:[['先画一画，涂一涂',.128,.41,.79,.155]],
 5:[['等式两边同乘',.28,.448,.524,.221],['智慧老人的方法',.25,.76,.279,.151]],
 6:[['结合图形说一说',.073,.711,.548,.208]],
 7:[['跳绳人数与总人数',.554,.445,.344,.127]],
 8:[['聪聪一家人的身高',.07,.663,.8,.187],['长颈鹿的饮水量',.07,.851,.809,.068]],
 10:[['商和除数的变化',.074,.097,.763,.10]]
};
const wrongItems=[
 {name:'由聪聪的身高求爸爸的身高',type:'解答题',part:2,page:8,spot:0,hint:'先用聪聪的身高求出妈妈的身高。第二问里，妈妈的身高是爸爸身高的九分之八，要从部分求整体。',words:'聪聪的身高是 150 厘米，是妈妈身高的 15/16。妈妈的身高是爸爸身高的 8/9。'},
 {name:'算一算，结合下图说一说',type:'填空题',part:1,page:6,spot:0,hint:'先在图上看二分之一里有几个四分之一，再试着把四分之一换成八分之一。',words:'方格图 分数 1/2 1/4'},
 {name:'一只长颈鹿全天喝多少水',type:'解答题',part:2,page:8,spot:1,hint:'全天的饮水量才是整体。已知它的五分之二是 2 升，要倒过来求整体。',words:'长颈鹿早晨喝了 2 L 水，是全天饮水量的 2/5。'}
];
const svgBtn=(id,symbol,label,disabled=false)=>control(id,icon(symbol,20)+`<span class="sr">${label}</span>`,'iconbtn',disabled).replace('<button',`<button title="${label}"`);
const control=(id,text,cls='link',disabled=false)=>action(id,text,cls).replace('<button',disabled?'<button disabled':'<button');
const refIcon=r=>icon(['book-open','target','notebook-pen'][r.type],18);
const rectStyle=box=>box.slice(1).map((v,i)=>['left','top','width','height'][i]+':'+v*100+'%').join(';');
function bookRef(page,box){
 return {type:0,page,box,name:`教材第 ${page} 页${box?' · '+box[0]:''}`};
}
const skillRef=id=>({type:1,id,name:names[id]});
function wrongRef(id){
 const item=roomErrors()[id];
 return {type:2,id,name:item.name,page:item.page,box:spots[item.page]?.[item.spot]};
}
function crop(r){
 if(!r.box)return '<p class="prose">'+illustrated(roomErrors()[r.id].words)+'</p>';
 const [,x,y,w,h]=r.box;
 return `<div role="img" aria-label="${r.name}" class="pageclip" style="aspect-ratio:${1087*w}/${1536*h};background-image:url('${bookSrc(r.page)}');background-size:${100/w}% auto;background-position:${x/(1-w)*100}% ${y/(1-h)*100}%"></div>`;
}
const tabNames=['教材','能力项','错题本'];
function bookTools(){
 const m=W.mat;
 return `<div class="book-options">${control('directory',icon('list')+'<span class="sr">教材目录，</span>'+sections[chapterOf(m.page)],'plain')}
 ${m.bad?'' :m.drawing?control('draw','取消框选','far link'):control('draw',icon('scan')+'框选','far link')}</div>`;
}
function materials(){
 const m=W.mat;
 const top=tabNames.map((name,i)=>action('material:'+i,name,'mtab',i===m.tab)).join('');
 const isBook=!m.tab&&m.screen==='page';
 return `<div class="mtoolbar"><div class="mtabs">${top}<div class="far">${svgBtn('maximize',W.panel==='full'?'shrink':'expand',W.panel==='full'?'还原双面板':'最大化阅读')}${svgBtn('hide','panel-left-close','收起材料')}</div></div>${isBook?bookTools():''}</div>
 ${m.tab===1?abilityList():m.tab===2?mistakeList():m.screen==='directory'?directory():m.screen==='adopted'?excerpt():reader()}`;
}
function reader(){
 const m=W.mat,p=m.page;
 const navigation=`${svgBtn('prev','chevron-left','上一页',p===2)}${control('pages',`第 ${p} 页`+icon('chevron-down',16),'plain page-no')}${svgBtn('next','chevron-right','下一页',p===10)}`;
 if(m.bad)return `<div class="panel-scroll localized">${info('教材原页暂时打不开','第 '+p+' 页还在，可以先看目录或继续提问。','reloadBook','重新加载')}</div><div class="pagefoot">${navigation}</div>`;
 const areas=(spots[p]||[]).map((box,i)=>`<button aria-label="选中${box[0]}" data-do="spot:${i}" class="region" style="${rectStyle(box)}"></button>`).join('');
 const ref=m.box?'引用选区':'引用本页';
 return `<div class="paperrail${m.drawing?' drawmode':''}" tabindex="0" aria-label="教材原页">
 <div class="paperpage"><img draggable="false" src="${bookSrc(p)}" alt="分数除法教材第 ${p} 页">${areas}
 <div id="outline" style="${m.box?rectStyle(m.box):'display:none'}"></div></div></div>
 <div class="pagefoot">${navigation}<div class="far zoom">${svgBtn('less','minus','缩小',m.zoom<=.65)}${control('fit',m.fit&&(!vertical()||m.forceFit||W.panel==='full')?'整页':Math.round(m.zoom*100)+'%','plain fit').replace('<button','<button title="适应整页" aria-label="适应整页"')}${svgBtn('plus','plus','放大',m.zoom>=3)}</div>
 ${control('citeBook',m.drawing?'拖动选区':ref,'action',m.drawing||locked())}</div>`;
}
function sizePaper(){
 const rail=document.querySelector('.paperrail');if(!rail||!rail.clientWidth)return;
 const m=W.mat,box=rail.firstElementChild;
 const available=rail.clientWidth-20;
 const width=m.fit&&(!vertical()||m.forceFit||W.panel==='full')?Math.min(available,(rail.clientHeight-20)*1087/1536):
    (vertical()?Math.min(available,470):Math.min(available,690))*m.zoom;
 box.style.width=Math.round(width)+'px';
 const center=m.center||[.5,0];
 rail.scrollLeft=center[0]*box.clientWidth-rail.clientWidth/2;
 rail.scrollTop=center[1]*box.clientHeight-rail.clientHeight/2;
}
function savePaper(){
 const el=document.querySelector('.paperrail');if(!el?.clientWidth)return;
 const box=el.firstElementChild;
 W.mat.center=[box.clientWidth<=el.clientWidth ? .5:(el.scrollLeft+el.clientWidth/2)/box.clientWidth,
   box.clientHeight<=el.clientHeight?W.mat.center?.[1]||0:(el.scrollTop+el.clientHeight/2)/box.clientHeight];
}
function jumpPage(page,box=null){
 const m=W.mat;Object.assign(m,{page,box,bad:false,tab:0,screen:'page',drawing:false,center:box?[box[1]+box[3]/2,box[2]+box[4]/2]:[.5,0]});
 W.panel=W.panel==='full'?'full':'both';refreshMaterial();
}
function pageDrag(e){
 const el=e.target.closest('.paperpage');if(!el||!W.mat.drawing||e.button!==0)return;
 el.setPointerCapture(e.pointerId);
 const b=el.getBoundingClientRect();
 const position=event=>[Math.min(1,Math.max(0,(event.clientX-b.left)/b.width)),Math.min(1,Math.max(0,(event.clientY-b.top)/b.height))];
 const [x,y]=position(e);
 let rect;
 el.onpointermove=ev=>{
  const [u,v]=position(ev);rect=['我的选区',Math.min(x,u),Math.min(y,v),Math.abs(u-x),Math.abs(v-y)];
  $('outline').style.cssText=rectStyle(rect);
 };
 el.onpointerup=ev=>{
   el.onpointermove(ev);
   el.onpointermove=el.onpointerup=el.onpointercancel=null;
   if(rect&&rect[3]*b.width>12&&rect[4]*b.height>12){
    // 保留触摸起点直到浏览器完成 touchend，避免下一次轻触被吞掉。
    W.mat.box=rect;W.mat.drawing=false;
    el.parentElement.classList.remove('drawmode');
    const cite=document.querySelector('[data-do=citeBook]');
    cite.textContent='引用选区';cite.disabled=locked();
    document.querySelector('[data-do=draw]').innerHTML=icon('scan')+'框选';
   }else{
    $('outline').style.cssText=W.mat.box?rectStyle(W.mat.box):'display:none';
    announce('请拖出一个稍大些的范围。');
   }
 };
 el.onpointercancel=()=>{el.onpointermove=null;refreshMaterial()};
}
function directory(){
 const {page}=W.mat;
 const head=`<div class="directory-head"><h3>第一单元&ensp;分数除法</h3>
   ${control('unitSkills','全部 '+unit.length+' 项能力 '+right,'link unit-abilities')}
   ${control('back-page',icon('book-open',18)+'继续阅读 · 第 '+page+' 页','action continue-page')}</div>`;
 const chapters=sections.map((name,k)=>{
   const [first,last]=chapterPages[k],current=chapterOf(page)===k;
   const progress=current?`<small class="reading-mark">正在阅读 · 第 ${page} 页</small>`:'';
   const locations=W.mat.expanded&&Object.entries(spots).filter(([p])=>p>=first&&p<=last)
    .flatMap(([p,items])=>items.map(([title],j)=>control('spotLink:'+p+':'+j,`<span>${title}</span><small>第 ${p} 页</small>`,'location-link')));
   const card=`
    <button type="button" class="chapter-read" data-do="chapter:${k}" ${current?'aria-current="location"':''}>
      <span class="chapter-cover"><img src="${bookSrc(first)}" alt="" draggable="false"></span>
      <span class="chapter-heading"><b>${name}</b>${progress}</span>
      <span class="chapter-summary">${chapterSummaries[k]}</span>
      <small class="chapter-pages">第 ${first}–${last} 页</small>
      <span class="sr">从第 ${first} 页开始阅读</span>
    </button>
    <button type="button" class="link chapter-skills" data-do="chapterSkills:${k}"><span class="sr">${name}，查看</span>${chapterItems(k).length} 项能力 ${right}</button>
   `;
   if(!locations?.length)return `<li class="chapter-card">${card}</li>`;
   return `<li><div class="chapter-card">${card}</div><div class="location-set">
    <button data-do="toggleSpots:${k}" aria-expanded="${W.mat.expanded[k]}" aria-controls="spots${k}" class="link location-toggle">${icon('chevron-right',16)}本节内容 · ${locations.length} 处</button>
    <div id="spots${k}" ${W.mat.expanded[k]?'':'hidden'}>${locations.join('')}</div></div></li>`;
 }).join('');
 return `${head}<ol class="chapter-list" aria-label="教材目录" data-scroll="directory">${chapters}</ol>`;
}
function excerpt(){
 return `<div class="panel-scroll prose" data-scroll="excerpt"><h3>分数除法（一）</h3><p>把整张纸平均分成 5 份，取出其中 4 份，再把这部分平均分给两人。</p>
 <div class="worked">图示暂时不可用，可以先读下表。</div><table><tr><th>整张纸</th><th>涂色部分</th><th>每人分得</th></tr><tr><td>5 格</td><td>4 格</td><td>2 格</td></tr></table>
 ${control('citeExcerpt','引用这张表','action',locked())}${control('directory','查看章节目录')}</div>`;
}
function subjectSelect(value,mode,items){
 return `<select data-filter="${mode}" aria-label="${mode==='chapter'?'按章节筛选':mode==='kind'?'按题型筛选':'按状态筛选'}">${items.map((x,i)=>`<option value="${i-1}" ${value===i-1?'selected':''}>${x}</option>`).join('')}</select>`;
}
function abilityInfo(i){
const pages=[...unit[i].chapters].map(t=>control('page:'+chapterPages[t][0],sections[t]+' · 第 '+chapterPages[t][0]+' 页 '+right));
 const rows=aspectRows(i);
 const state=s.abilities[i].status;
 return `<div><b class="color${state}">${statusText[state]}</b><p>${illustrated(examples[i].goal)}</p>
 <h4>需要先会</h4><p>${i===4?'求一个非零数的倒数':i===8?'理解分率表示的含义':'从题目中找出已知条件'}</p>
 <h4>教材出处</h4>${pages.join('')}
 <h4>评价依据</h4>${rows.map(r=>`<p class="color${r.state}">${dimensions[r.k]} · ${r.value}${r.state<=1?' · '+statusText[r.state]:''}</p>`).join('')}
 <p>保持 · ${retentionSummary(rows)}</p></div>`;
}
function locate(r){
 if(!r)return;
 closeLayer();
 const m=W.mat;
 if(W.view!==1)visit(1);
 W.panel='both';m.drawing=false;
 if(r.table){m.tab=0;m.screen='adopted';refreshMaterial()}
 else if(!r.type){jumpPage(r.page,r.box)}
 else locateCard(r);
}
function skillDrawer(n){showLayer(names[n],abilityInfo(n),'side')}
function materialAction(cmd,n){
 const m=W.mat;
 switch(cmd){
 case 'material':m.tab=n;m.drawing=false;break;
 case 'hide':W.panel='hidden';break;
 case 'open':W.panel='both';break;
 case 'maximize':W.panel=W.panel==='full'?'both':'full';break;
 case 'draw':m.drawing=!m.drawing;break;
 case 'spot':m.box=spots[m.page][n];break;
 case 'prev':case 'next':jumpPage(m.page+(cmd==='prev'?-1:1));return;
 case 'page':case 'chapter':closeLayer();if(W.view!==1)visit(1);jumpPage(cmd==='chapter'?chapterPages[n][0]:n);return;
 case 'back-page':m.tab=0;m.screen='page';break;
 case 'pages':showLayer('选择书页',`<div class="pagegrid">${Array.from({length:9},(_,i)=>action('page:'+(i+2),'第 '+(i+2)+' 页','action',i+2===m.page)).join('')}</div>`);return;
 case 'fit':m.fit=true;m.forceFit=true;m.zoom=1;break;
 case 'less':case 'plus':
   savePaper();m.zoom=m.fit?(cmd==='plus' ? 1.25:.75):Math.max(.65,Math.min(3,m.zoom+(cmd==='plus' ? .25:-.25)));
   m.fit=false;break;
 case 'reloadBook':if(!offlineNow)m.bad=false;break;
 case 'citeBook':attach(bookRef(m.page,m.box));return;
 case 'directory':{
   const reading=m.screen==='page'&&m.tab===0;
   if(reading)savePaper();
   m.tab=0;m.screen='directory';m.drawing=false;refreshMaterial();
   if(reading)document.querySelector('.chapter-read[aria-current]')?.scrollIntoView({block:'nearest'});
   return;
 }
 case 'chapterSkills':case 'unitSkills':m.tab=1;m.chapter=cmd==='unitSkills'?-1:n;m.status=-1;m.openSkill=-1;m.aspect=-1;m.positions.abilities=0;break;
 case 'ability':skillDrawer(n);return;
 case 'clearSearch':m.kind=-1;m.query='';m.positions.wrongs=0;break;
 case 'enlarge':showLayer(roomErrors()[n].page?'教材第 '+roomErrors()[n].page+' 页 · 原题':roomErrors()[n].name,crop(wrongRef(n)),'wide');return;
 case 'citeExcerpt':attach({type:0,name:'分数除法（一） · 平均分数据表',table:true});return;
 default:return;
 }
 refreshMaterial();
}
