// 全局布局评审。页面只在内存中保留当前演示状态。
const statusText=['已达标','待加强','暂无法判断','未评价','不适用'];
const sections=['分数除法（一）','分数除法（二）','分数除法（三）','整理与复习'];
// 名称、节、整体、独立、理解、迁移、建议复测。沿用 D2 的数量示例。
const skills=[
 ['把分数平均分给几个人',0,0,0,0,0],
 ['说明分数除以整数的意义',0,1,1,4,3],
 ['按分数单位的个数平均分',0,1,1,0,1],
 ['画图表示分数平均分的过程',0,0,0,4,0],
 ['用乘倒数法计算分数除法',1,0,0,0,0,true],
 ['解释除以分数时商的含义',1,0,0,4,0],
 ['说明乘倒数法的推导依据',1,0,0,4,4],
 ['辨认乘倒数时的错误',1,2,2,3,3],
 ['已知部分量和分率求整体',2,0,0,0,1],
 ['用线段图表示部分与整体',2,0,0,4,0],
 ['根据连续两组分率关系逐步求整体',2,1,1,3,3],
 ['比较商与被除数的大小',3,0,0,0,4]
];
const records=[
 ['把 4/7 平均分成 5 份','21:40',1],
 ['把一张纸的 4/5 平均分成 3 份','21:36',1],
 ['说明 4÷2＝4×1/2 的道理','21:30',1],
 ['讲解检测第 1 题 · 连续两组分率关系求整体','21:25',0,true],
 ['连续两组分率关系求整体','21:24',1],
 ['分数除以整数 · 4/5÷2 的算理','21:23',0]
];
const mistakes=[
 ['5. 算一算，结合下图说一说。','填空题',0,'1/2 ÷ 1/4、1/2 ÷ 1/8、1/2 ÷ 1/16'],
 ['一只长颈鹿早晨喝了 2 L 水，大约是全天饮水量的 2/5。','解答题',0,'这只长颈鹿一天喝多少升水？'],
 ['计算下面各题。','解答题',1,'3 ÷ 1/4、3/7 ÷ 5/6、7/15 ÷ 14 …']
];
const action=(name,label,cls='',pressed)=>`<button type="button" class="${cls}" data-do="${name}" ${pressed===undefined?'':'aria-pressed="'+pressed+'"'}>${label}</button>`;
const flag=(i)=>`<span class="state t${i}">${statusText[i]}</span>`;
const itemLink=(i,label)=>action('detail:'+i,label+icon('chevron-right',16),'item-link');
const node=html=>{const x=document.createElement('div');x.innerHTML=html;return x};
function activate(el,what,label){
 el.dataset.do=what;el.setAttribute('role','button');el.tabIndex=0;
 if(label)el.setAttribute('aria-label',label);
}
function header(i){
 const x=node(masthead(i));
 x.querySelectorAll('.links span').forEach((el,j)=>{
  activate(el,'nav:'+j);if(j===i)el.setAttribute('aria-current','page');
 });
 const space=x.querySelector('.course');
 space.querySelector('span').innerHTML='<span>第一单元 · </span>分数除法';
 activate(space,'popover:space','我的学习空间');
 const face=x.querySelector('.mast>svg');
 face.replaceWith(node(action('popover:user',face.outerHTML+'<span class="sr">账号</span>','avatar-button')).firstChild);
 return x.innerHTML;
}
function input(name,hint){
 return `<textarea rows="1" aria-label="${hint}" data-draft="${name}" placeholder="${hint}"></textarea>`;
}
function homepage(){
 const v=st.homeMode;
 const x=node(home(v===0?0:v===1?2:1));
 x.querySelector('.mast').remove();
 if(v===2){
   x.querySelector('.overview').outerHTML=node(home(2)).querySelector('.overview').outerHTML;
   x.querySelectorAll('.g1,.g2').forEach(el=>el.remove());
   x.querySelector('.guides').className='guides solo';
   x.querySelector('.hello h2').textContent='上次，我们一起把一张纸分成了几份。';
 }
 if(v===3){
   x.querySelector('.g0').remove();
   x.querySelector('.guides').className='guides solo';
   x.querySelector('.g1 .actions').innerHTML=`<b class="done">${icon('circle-check-big')}今日挑战已完成</b>`;
   x.querySelector('.g1 .inv').remove();
 }
 if(v===4){
   x.querySelector('.guides').remove();x.querySelector('.achievement').remove();
   x.querySelector('.hello').innerHTML='<h2>欢迎回来！</h2><div>今天想从哪里开始？</div>';
   x.querySelector('.summary').textContent='分数除法';
   x.querySelector('.more').remove();
   x.querySelectorAll('.count b').forEach((el,i)=>el.textContent=[1,0,1,0][i]);
 }
 x.querySelectorAll('.column').forEach((el,i)=>activate(el,'summary:'+i));
 const targets={'.days':'archive:2','.achievement':'archive:3','.more .link':'unrated','.empty .link':'archive:0','.g0 .action':'nav:1','.ask .tools span':'openbook'};
 for(const [sel,id] of Object.entries(targets))if(x.querySelector(sel))activate(x.querySelector(sel),id);
 x.querySelector('.ask .line').firstChild.replaceWith(node(input('home','今天想学什么？或者有什么问题想问小鹿老师？')).firstChild);
 const visible=st.homeMode===0&&st.more;
 if(v===0){
   x.querySelector('.g0 .actions').insertAdjacentHTML('beforeend',action('more','还有 2 个'+icon(visible?'chevron-left':'chevron-down',16),'see-more',visible));
   if(visible)x.querySelector('.guides').insertAdjacentHTML('afterend',`<div class="panel also">${['分数除法的计算法则','由部分量求整体'].map((title,i)=>`<div><b>${title}</b><span>${i?'前天 · 列出数量关系':'昨天 · 理解除数的倒数'}</span><span class="link">继续学习 ${icon('arrow-right',16)}</span></div>`).join('')}</div>`);
 }
 return header(0)+`<div class="home-scroll" data-scroll="home">${x.innerHTML}</div>`;
}

function matchesBook(i,source=st.source){
 const [name,type,origin,desc]=mistakes[i];
 return (!source||source===(origin?1:2))&&(!st.kind||type===['','填空题','解答题'][st.kind])&&(name+desc).includes(st.search.trim());
}
function previewMath(text){
 return text.replace(/(\d+)\/(\d+)/g,(_,a,b)=>f(a,b));
}
function bookList(mini=false){
 const items=mistakes.map(([name,type,origin,desc],i)=>{
  if(!mini&&!matchesBook(i))return '';
  return action((mini?'mini:':'pick:')+i,`<span class="rowmeta">${icon(origin?'clipboard-check':'notebook-pen',17)}${origin?'正式检测':'自己记录'}<small>12 月 27 日</small></span><b>${previewMath(name)}</b><span class="desc">${previewMath(desc)}</span>`,'pick',i===(mini?st.mini:st.pick));
 }).join('');
 return items||`<div class="noresult">没有符合条件的题目${action('clearbook','清除筛选','link')}</div>`;
}
const mathGrid=()=>`<div class="square" role="img" aria-label="正方形中的二分之一、四分之一、八分之一和十六分之一"><div>${f(1,2)}</div><div>${f(1,4)}</div><div>${f(1,8)}</div><div>${f(1,16)}</div></div>`;
function exercise(i){
 if(!i)return `<div class="statement"><b>${mistakes[i][0]}</b>${mathGrid()}</div><div class="blanks">${[4,8,16].map((n,j)=>`<div><span class="num">${j+1}</span>${f(1,2)} ÷ ${f(1,n)} = <span class="blank"></span></div>`).join('')}</div>`;
 if(i===1)return `<p>一只长颈鹿早晨喝了 2 L 水，大约是全天饮水量的 ${f(2,5)}。这只长颈鹿一天喝多少升水？</p>`;
 return `<h4>计算下面各题。</h4><div class="sums">${[[3,f(1,4)],[f(3,7),f(5,6)],[f(7,15),14],[f(5,6),f(2,3)],[f(9,10),f(3,5)],[f(6,5),3],[12,f(4,3)]].map(([a,b])=>`<span>${a} ÷ ${b}</span>`).join('')}</div><p>（1）把每个除法算式改写成等价的乘法算式，再算出结果。</p><p>（2）说说这种计算方法对除数有什么要求，怎样让计算更简便。</p>`;
}
function notebook(){
 const i=st.pick, detail=st.showBook&&i>=0;
 const page=`<div class="note-wrap ${detail?'chosen':''}">
   <div class="note-head line"><h2>我的错题本</h2><span class="far link">${icon('clock-3')}收录进度</span><span class="action primary">${icon('camera')}添加错题</span></div>
   <div class="notebook">
   <section class="panel qlist">
    <div class="searchline">
     <select aria-label="题型" id="kind">${['全部题型','填空题','解答题','选择题','判断题'].map((s,j)=>`<option value="${j}" ${st.kind===j?'selected':''}>${s}</option>`).join('')}</select>
     <input type="search" id="q" aria-label="搜索题目" placeholder="搜索题目">
    </div>
    <div class="subnav">${['全部','正式检测','自己记录'].map((k,j)=>action('source:'+j,k+' '+mistakes.filter((_,idx)=>matchesBook(idx,j)).length,'',st.source===j)).join('')}</div>
    <div class="queue" data-scroll="queue">${bookList()}</div>
   </section>
   <section class="panel qdetail">${i<0?'<div class="noresult">请从左侧选择一道错题</div>':`
     <div class="line qhead">${action('list',icon('chevron-left',17)+'错题列表','back-list')}<b>${mistakes[i][1]}</b><span>${i===2?'正式检测':'自己记录'}</span><small>12 月 27 日收录</small><span class="far">移出</span></div>
     <div class="qbody" data-scroll="question${i}">${exercise(i)}${i===2?action('original','查看原检测'+icon('chevron-right',16),'link'):''}</div>
     <div class="qfoot"><span class="action primary">${icon('messages-square')}请老师讲解</span><span class="action">重做原题</span><span class="action">练一道同构题</span></div>`}
   </section></div></div>`;
 return header(2)+(st.original?`<div class="original panel" data-scroll="original">${action('original',icon('chevron-left')+'返回原题','link')}<h3>原检测 · 计算下面各题</h3>${exercise(2)}<hr><h4>当时的作答</h4><p>第 1 问　0　<span class="state t1">有误</span></p><p>第 2 问　未作答</p></div>`:page);
}

function materialContent(){
 if(st.material===1)return `<div class="mini" data-scroll="mini-1"><h4>分数除法（一）</h4>${skills.slice(0,4).map(([s],i)=>`<div class="mini-item">${itemLink(i,s)}<small>查看能力要求与教学出处</small></div>`).join('')}</div>`;
 if(st.material===2)return `<div class="mini" data-scroll="mini-2">${st.mini===-1?bookList(true):action('mini:-1',icon('chevron-left')+'错题列表','link')+exercise(st.mini)}<span class="action">引用到提问</span></div>`;
 return '';
}
function classroom(){
 const x=node(study());
 x.querySelector('.mast').remove();
 const mode=st.keyboard?'hidden':st.panel;
 const view=x.querySelector('.learning');view.classList.add(mode);
 view.style.setProperty('--ratio',st.ratio+'%');
 const material=x.querySelector('.materials'),tabs=material.querySelector('.tabs');
 tabs.innerHTML=['教材','能力项','错题本'].map((name,i)=>action('material:'+i,name,'',st.material===i)).join('')+
   `<span class="far">${action('panel:'+(mode==='full'?'both':'full'),icon(mode==='full'?'shrink':'expand')+'<span class="sr">'+(mode==='full'?'还原双面板':'放大材料')+'</span>')+action('panel:hidden',icon('panel-left-close')+'<span class="sr">收起材料</span>')}</span>`;
 if(st.material)material.replaceChildren(tabs,node(materialContent()).firstChild);
 else {
   if(mode==='full')x.querySelector('.booktools span:last-child').innerHTML='适合整页';
   x.querySelector('.reading').dataset.scroll='paper';
 }
 material.insertAdjacentHTML('afterend','<div class="divider-bar" aria-label="调整教材与对话宽度" role="separator" aria-orientation="vertical" tabindex="0" aria-valuemin="38" aria-valuemax="47" aria-valuenow="'+st.ratio+'"><i></i></div>');
 if(mode==='hidden'&&!st.keyboard)x.querySelector('.topic').insertAdjacentHTML('afterbegin',action('panel:both',icon('book-open')+'材料','action'));
 x.querySelector('.lesson').dataset.scroll='lesson';
 x.querySelector('.compose').firstChild.replaceWith(node(input('class','有什么想法，和小鹿老师说说…')).firstChild);
 return header(1)+x.innerHTML;
}
function testing(){
 const x=node(exam());
 const fields=x.querySelectorAll('.field');
 fields.forEach((el,i)=>el.firstChild.replaceWith(node(input('q'+i,'写下你的想法，或拍照作答…')).firstChild));
 x.querySelector('.answers').dataset.scroll='answers';
 x.querySelector('section').dataset.scroll='prompt';
 x.querySelector('article>.line .far').textContent='已填写 '+[0,1,2].filter(i=>st.drafts['q'+i]?.trim()).length+' / 3 项';
 x.querySelector('.exam-head .far').innerHTML=action('interrupt','结束检测');
 x.querySelector('article>.line').insertAdjacentHTML('afterbegin',action('conditions',icon('book-open')+(st.conditions?'收起题干':'查看题干'),'link reveal'));
 if(st.conditions)x.querySelector('.exam-body').classList.add('conditions');
 return x.innerHTML;
}

// 档案列表只展示排版样本。统计和筛选由同一数组得出。
const otherNames=['用分数表示纸张的一部分','在图上表示平均分','把分数改写为单位分数的和','用等值分数再平均分','根据商比较分数的大小','用乘法验算分数除法','用图说明商里有几个每份量','辨认除数是否为零','根据乘除关系填写未知数','用不同方法计算并比较','指出数量关系中的整体','在图上找出已知部分','用方程表示数量关系','根据比例求距离','检查答案的单位和含义','估计商的取值范围','用算式解释数量的变化','区分两种除法情境'];
const goalRows=[...skills,...otherNames.map((n,i)=>[n,Math.min(3,Math.floor(i/5)),3,3,3,3])];
function subset(){
 return st.homeMode===4?[10]:[1,2].includes(st.homeMode)?[]:st.homeMode===3?[0,1]:skills.map((_,i)=>i);
}
function goalState(i){return subset().includes(i)?goalRows[i][2]:3}
function counts(ids,index){return [0,1,2].map(k=>ids.filter(i=>skills[i][index]===k).length)}
function distribution(ns){
 return `<div class="distribution" aria-hidden="true">${ns.map((n,i)=>n?`<i class="seg${i}" style="flex:${n}"></i>`:'').join('')}</div>`;
}
function goals(){
 const ids=goalRows.map((_,i)=>i).filter(i=>!st.unrated||goalState(i)===3);
 return `<div class="goals panel"><div class="line"><h3>分数除法 · ${ids.length} 项${st.unrated?'未评价':''}能力</h3>${action('unratedToggle',st.unrated?'全部能力':'只看未评价','link far')}</div>
 ${sections.map((name,idx)=>{
   const sub=ids.filter(i=>goalRows[i][1]===idx);
   return sub.length?`<details ${idx===0?'open':''}><summary>${name}　<small>${sub.length} 项</small></summary>${sub.map(i=>`<div class="goal-row">${itemLink(i,goalRows[i][0])}${flag(goalState(i))}</div>`).join('')}</details>`:'';
 }).join('')}</div>`;
}
function mastery(){
 const ids=subset();
 if(!ids.length)return `<div class="panel noresult">这里还没有评价记录。${action('archive:0','看看能学什么','link')}</div>`;
 const stats=counts(ids,2);
 const totals=[ids.length,...stats];
 const groups=st.view===1?sections.map((s,j)=>[s,ids.filter(i=>skills[i][1]===j),2]):
 ['独立','理解','迁移'].map((s,j)=>[s,ids.filter(i=>skills[i][3+j]<3),3+j]);
 const changes=['+2','+3','−1','持平'];
 const tab=`<div class="line subtabs">${['整体','按章节','按评价方面'].map((name,i)=>action('view:'+i,name,'',st.view===i)).join('')}
 ${!st.view&&!st.homeMode?'<small class="far">与 7 天前相比</small>':''}</div>`;
 const baseline=st.homeMode===4;
 let text='全部已评价',list=ids,hi=-1;
 if(st.filter==='due'){
    list=ids.filter(i=>skills[i][6]);text='建议复测';
 }else if(st.filter!=='all'){
   const [row,col]=st.filter.split('.').map(Number);
   const [head,source,index]=st.view?groups[row]:['整体',ids,2];
   text=head+' · '+(col?statusText[col-1]:'已评价');
   list=source.filter(i=>!col||skills[i][index]===col-1);hi=index;
 }
 const aggregate=st.view?groups.map(([name,source,idx],j)=>{
   const ns=counts(source,idx);
   return `<div class="distrow">${action('filter:'+j+'.0',name+' · '+source.length,'',st.filter===j+'.0')}
    ${source.length?distribution(ns):'<small>暂无评价</small>'}
    ${ns.map((n,k)=>action('filter:'+j+'.'+(k+1),statusText[k]+' '+n,'t'+k,st.filter===j+'.'+(k+1))).join('')}</div>`;
 }).join('')+(st.view===2?action('filter:due','保持 · 建议复测 '+ids.filter(i=>skills[i][6]).length+' 项'+icon('chevron-right',16),'due',st.filter==='due'):''):
 `<div class="bigstats">${totals.map((n,j)=>action('filter:0.'+j,`<span class="name">${j?statusText[j-1]:'已评价'}</span><b>${n}</b> 项 ${st.homeMode?'':'<small>'+changes[j]+'</small>'}`,'a'+j,st.filter==='0.'+j)).join('')}</div>
  ${distribution(stats)}${baseline?'':`<div class="line unrated">另有 ${30-ids.length} 项还没在这里评过 ${action('unrated','看看有哪些'+icon('chevron-right',16),'link')}</div>`}`;
 return `<section class="panel overview-box">${tab}${aggregate}</section>
 <section class="panel sheet"><div class="line"><h4>${text} · ${list.length} 项</h4>${st.filter==='all'?'':action('filter:all','清除筛选','link far')}</div>
 <div class="matrix"><div class="matrix-row title">${['能力名称','整体','独立','理解','迁移','保持'].map((s,j)=>`<span class="${j===hi-1?'high':''}">${s}</span>`).join('')}</div>
 ${list.map(i=>`<div class="matrix-row">${itemLink(i,skills[i][0])}${[2,3,4,5].map(j=>`<span class="${hi===j?'high':''}">${flag(skills[i][j])}</span>`).join('')}<span>${skills[i][6]?'建议复测':'—'}</span></div>`).join('')}</div>
 ${list.length?'':'<div class="noresult">当前条件下没有能力项</div>'}</section>`;
}
function historyPage(){
 const [yy,mm]=[st.month.getFullYear(),st.month.getMonth()];
 const offset=(new Date(yy,mm,1).getDay()+6)%7;
 const count=new Date(yy,mm+1,0).getDate();
 const sampleMonth=yy===2026&&mm===11,lit=[1,3,4,7,8,10,12,15,16,19,21,22];
 const all=records.map((r,j)=>[...r.slice(0,3),!!r[3],22,j]);
 const filtered=all.filter(([s,t,test,open,d])=>(!st.date||st.date===d&&sampleMonth)&&(!st.pending||open)&&(!st.recordType||test===st.recordType-1)&&s.includes(st.keyword.trim()));
 return `<div class="history"><section class="panel month">
  <div class="line">${action('month:-1',icon('chevron-left')+'<span class="sr">上个月</span>')}<h4>${yy} 年 ${mm+1} 月</h4>${action('month:1',icon('chevron-right')+'<span class="sr">下个月</span>')}</div>
  <div class="days-grid">${[...'一二三四五六日'].map(s=>'<small>'+s+'</small>').join('')}${'<i></i>'.repeat(offset)}${Array.from({length:count},(_,i)=>action('day:'+(i+1),i+1,sampleMonth&&lit.includes(i+1)?'has-mark':'',st.date===i+1)).join('')}</div>
  <div class="legend">学习足迹</div></section>
  <section class="panel history-list"><div class="line"><h4>${st.date?mm+1+' 月 '+st.date+' 日':'全部日期'}</h4>${action('clearhistory','清除筛选','link far')}</div>
    <div class="line recordfilters"><input id="keyword" type="search" placeholder="搜索学习主题" aria-label="搜索学习主题"><select id="recordType" aria-label="学习类型">${['全部类型','教学','检测'].map((s,j)=>`<option value="${j}" ${st.recordType===j?'selected':''}>${s}</option>`).join('')}</select>${action('pending','只看待继续','',st.pending)}</div>
    ${filtered.map(([s,t,test,open,d])=>`<div class="record"><i>${icon(test?'clipboard-check':'book-open',20)}</i><div><b>${previewMath(s)}</b><small>12 月 ${d} 日 ${t}　${test?'检测':'教学'} · ${open?'待继续':'已结束'}</small></div><span class="far link">${open?'继续':'回顾'}${icon('chevron-right',16)}</span></div>`).join('')||'<div class="noresult">当前条件下没有示例记录</div>'}
    <small class="footnote">本页节选 12 月 22 日的学习记录。</small>
  </section></div>`;
}
function awards(){
 return `<div class="awards">${[['学习足迹','天',12,[1,5,10,30],'footprints'],['错题攻克','道',1,[1,3,5,10],'circle-check-big'],['本领达标','项',8,[1,3,5,10],'flag']].map(([s,u,n,steps,id],j)=>{
   const progress=[0,2,2,2,0][st.homeMode]??0;
   const earned=!st.homeMode?n:j===0?progress:j===2&&st.homeMode===3?1:0;
   return `<section class="panel rack"><div><h3>${s}</h3><small>已累计 ${earned} ${u}</small></div>${steps.map((v,i)=>`<div class="medal ${v<=earned?'':'locked'}"><div>${stamp('medal',62,62)}${icon(id,21)}</div><b>${v} ${u}</b><small>${v<=earned?'已获得 · 12 月 '+(j===1?22:[1,8,19,22][i])+' 日':v===steps.find(k=>k>earned)?'还差 '+(v-earned)+' '+u:'未获得'}</small></div>`).join('')}</section>`;
 }).join('')}</div>`;
}
function archive(){
 const j=st.archive;
 return header(3)+`<div class="files"><div class="archive-heading"><h2>学习档案</h2>
  <div class="subnav">${['学习目标','掌握情况','学习记录','我的成就'].map((s,i)=>action('archive:'+i,s,'',i===j)).join('')}</div>
  ${st.fromHome?action('backhome',icon('chevron-left',16)+'返回首页','link far'):''}</div>
  <div class="archive-scroll" data-scroll="archives${j}">${[goals,mastery,historyPage,awards][j]()}</div></div>`;
}
function overlay(){
 if(st.popover){
  const space=st.popover==='space',name=space?'我的学习空间':'账号';
  return `<div class="veil top-pop"><aside role="dialog" aria-modal="true" aria-label="${name}" class="panel flyout"><div class="line"><h4>${name}</h4>${action('close','关闭','link far')}</div>
  ${space?`<div class="exhibit">${icon('book-open')}第一单元 · 分数除法 <small class="far">当前空间</small></div><span class="link">查看可选目标</span>`:'<div class="exhibit">测试学生</div><span class="link">退出登录</span>'}
  </aside></div>`;
 }
 if(st.interrupt)return `<div class="veil"><aside role="dialog" aria-modal="true" aria-label="结束检测" class="panel alert"><h3>要结束这次检测吗？</h3><p>结束后不能再回来继续作答。</p><div class="line">${action('close','继续作答','action primary')}<span class="later">结束检测</span></div></aside></div>`;
 const i=st.detail, skill=goalRows[i],rated=goalState(i)!==3;
 return `<div class="veil"><aside class="drawer" role="dialog" aria-modal="true" aria-label="能力详情"><div class="line"><h3>能力详情</h3>${action('close','关闭','far link')}</div><small>${sections[skill[1]]}</small><h2>${skill[0]}</h2>${flag(goalState(i))}
   <div class="exhibit">${icon('book-open',23)}第一单元　分数除法</div>
   <h4>评价方面</h4>${rated?['独立','理解','迁移'].map((s,j)=>`<div class="aspect">${s}${flag(skill[3+j])}</div>`).join('')+`<div class="aspect">保持<span>${skill[6]?'建议复测':'暂无复测提醒'}</span></div>`:'<p>这项能力还没有评价记录。</p>'}
   <p>关闭后回到刚才的位置。</p></aside></div>`;
}

