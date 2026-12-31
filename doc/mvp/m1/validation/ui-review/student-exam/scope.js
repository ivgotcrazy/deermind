// S33–34 默认五项。长列表用扩展目标演示跨批选择，有配套题的仍为原五项。
const Scope=(()=>{
  const units=['分数除法（一）','分数除法（二）','分数除法（三）','整理与复习'];
  const skills={
    milk:{name:'分数除法解决生活情境问题',chapters:[2,3],words:'情境 应用题 生活'},
    select:{name:'找出相等的分数除法算式',chapters:[0],words:'相等 算式 计算',label:'分数除法的计算'},
    judge:{name:'判断商和被除数的大小',chapters:[1,3],words:'判断 比较 商 大小'},
    blank:{name:'用乘倒数法计算分数除法',chapters:[1],words:'倒数 计算',label:'分数除法的计算'},
    mixed:{name:'解释分数平均分的含义',chapters:[0],words:'解释 平均分 等分 分纸 含义'}
  };
  const supplied=Object.keys(skills);
  const extra=[
    ['按分数单位的个数平均分','画图表示分数平均分的过程','解释分数除以整数的意义','用等值分数进行平均分','把分数除以整数转化为乘法','检验平均分的结果','比较每份量与原量','用算式表示每份量','在图中标出一份','判断分子能否直接平均分'],
    ['解释分数除法中商的含义','推导乘倒数法则','辨认乘倒数时的错误','用乘法验算分数除法','用图说明有几个每份量','判断除数是否为零','根据乘除关系求未知数','计算整数除以分数','计算带分数除法','比较同被除数的商'],
    ['已知部分量和分率求整体','用线段图表示部分量和整体','根据两组分率关系求整体','指出数量关系中的整体','在图上找出已知部分','用方程表示数量关系','已知剩余量和用去的分率求整体','判别两个分率的单位“1”','检查答案的单位和含义','求比一个数多几分之几的量'],
    ['估计商的取值范围','解释除数变化时商的变化','区分两种除法情境','用不同方法求商','判断商是否为整数','找出乘除混合运算中的错误','由单位用量判断可分份数','根据图示列分数除法算式','检查所求整体的合理性','用余量检验分配结果']
  ];
  extra.forEach((names,i)=>names.forEach((name,j)=>skills['more'+i+j]={name,chapters:[i],words:name}));
  let ids,step,mode,selected,aspect,tab,query,say,matches,timer,limit,loading,continuation,position;
  function resetList(){
    clearTimeout(continuation);limit=20;loading='idle';
  }
  const btn=(key,label,css='link',disabled=false,attr='')=>
    `<button data-scope="${key}" class="${css}" ${disabled?'disabled':''} ${attr}>${label}</button>`;
  const group=chapter=>ids.filter(id=>skills[id].chapters.includes(chapter));
  const actions=content=>`<div class="scope-actions">${content}</div>`;
  const note=(text,warn=false)=>`<p class="scope-note${warn?' warn':''}" role="status">${text}</p>`;
  const scopeName=()=>mode==='subset'?'分数除法（一）':'第一单元　分数除法';
  const chapters=id=>skills[id].chapters.map(n=>units[n]).join('、');
  const ordered=()=>ids.filter(id=>selected.has(id));
  const detail=id=>chapters(id)+(skills[id].label?' · '+skills[id].name:'');
  function stop(){resetList();clearTimeout(timer);step='closed'}
  function start(source){
    stop();
    ids=source==='scopeLong'?Object.keys(skills):source==='subset'?['select','mixed']:supplied;
    mode=source;
    step=['scope','scopeLong','subset'].includes(mode)?'pick':['pending','failed','expired'].includes(mode)?mode:'plan';
    tab=source==='scopeLong'?'ability':'chapter';query='';say='';matches=null;position=null;
    aspect=mode==='independent'?'独立':mode==='target'||mode==='none'?'理解':'';
    selected=new Set(step==='pick'?[]:aspect||mode==='whole'?['mixed']:mode==='due'?['blank']:ids);
    showScope();
  }
  function row(key,name,hint,choices){
    const count=choices.filter(id=>selected.has(id)).length;
    const checked=count===choices.length?'true':count?'mixed':'false';
    return btn(key,`<span class="scope-mark" aria-hidden="true">${count?checked==='mixed'?'−':icon('check',16):''}</span>
      <span>${name}<small>${hint}</small></span>`,'scope-row',false,`role="checkbox" aria-checked="${checked}"`);
  }
  function results(){
    const empty=note('在当前学习目标里没找到。换个词试试，或看看其他章节。',true);
    if(tab==='chapter')return units.map((name,i)=>{
      const list=group(i);
      if(!list.length||!name.includes(query.trim()))return '';
      return row('chapter:'+i,name,list.length>5?'共 '+list.length+' 项能力':list.map(id=>skills[id].name).join('、'),list);
    }).join('')||empty;
    if(tab==='say'&&!matches)return note('可以说「我想测平均分」或「乘倒数法」。找到后，再勾选你想测的能力。');
    const list=tab==='say'?matches:ids.filter(id=>[skills[id].label,skills[id].name,skills[id].words,chapters(id)].join(' ').includes(query.trim()));
    if(!list.length)return empty;
    const clarify=tab==='say'&&list.length>1?note('找到了几项相关能力，请按章节和具体要求勾选。'):'';
    const footer=listFooter({shown:Math.min(limit,list.length),total:list.length,unit:'项',state:loading,more:'more',top:'top'}).replaceAll('data-do=', 'data-scope=');
    return clarify+list.slice(0,limit).map(id=>row('id:'+id,skills[id].label||skills[id].name,detail(id),[id])).join('')+footer;
  }
  function picker(){
    const label=tab==='ability'?'搜索能力或章节':'搜索章节';
    const search=tab==='say'?`<div class="scope-query"><input id="scope-say" maxlength="500" aria-label="说说想测什么" placeholder="我想测…" value="${esc(say)}">${btn('match','查找范围','action',!say.trim())}</div>`:
      `<input id="scope-search" type="search" aria-label="${label}" placeholder="${label}" value="${esc(query)}">`;
    const count=selected.size;
    const onlyMixed=count===1&&selected.has('mixed');
    const picked=count?btn('picked','已选 '+count+' 项能力'+icon('chevron-right',17)):'还没选择能力';
    return `<div class="scope-top"><h3>想测什么？</h3><span>${scopeName()} · 目标内共 ${ids.length} 项能力</span></div>
      <div class="scope-tabs">${[['chapter','按章节选'],['ability','按能力选'],['say','自己说']].map(([id,label])=>
        btn('tab:'+id,label,'',false,`aria-pressed="${tab===id}"`)).join('')}
      ${btn('all',count===ids.length?'清空选择':'全选目标内 '+ids.length+' 项','link far')}</div>
      ${search}<div id="scope-results">${results()}</div>
      ${onlyMixed?`<div class="scope-aspects">检测方面${['','独立','理解'].map(a=>btn('aspect:'+a,a||'老师选','',false,`aria-pressed="${a===aspect}"`)).join('')}</div>`:''}
      ${actions(`<span role="status">${picked}${count&&tab==='chapter'?'跨节不重复':''}</span>`+btn('back','取消')+btn('prepare','准备题单','action primary',!canPrepare()))}`;
  }
  function canPrepare(){
    return !isOffline()&&selected.size&&(tab!=='say'||!say.trim()||matches?.some(id=>selected.has(id)));
  }
  const dimension=id=>id==='mixed'&&aspect?aspect:normal[id]||'独立';
  function hasQuestion(id){
    return supplied.includes(id)&&normal[id]===dimension(id)&&!(mode==='none'&&id==='mixed')&&!(mode==='part'&&id==='judge');
  }
  function summary(list,ready=false){
    return `<div class="scope-list" role="region" aria-label="检测范围" tabindex="0">${list.map(id=>{
      const skill=skills[id],missing=ready&&!hasQuestion(id);
      const name=skill.label?skill.label+'<small>'+detail(id)+'</small>':skill.name;
      const requested=id==='mixed'&&aspect?aspect:mode==='due'?'独立':'老师选';
      return `<div data-skill="${id}"><span>${name}</span><b>${ready?dimension(id):requested}</b>
        ${ready?`<span class="${missing?'scope-gap':''}">${missing?'缺题':'1 题'}</span>`:''}</div>`;
    }).join('')}</div>`;
  }
  function plan(){
    const title=mode==='due'?'复测':'检测';
    const retry=btn('retry','重试原范围','action primary',isOffline());
    const back=btn('back','暂不开始');
    const edit=btn('edit','调整范围');
    const chosen=ordered(),list=chosen.filter(hasQuestion),missing=chosen.length-list.length;
    if(step==='picked')return `<h3>已选 ${chosen.length} 项能力</h3>${summary(chosen)}
      ${actions(btn('resume','返回选择')+btn('prepare','准备题单','action primary',!canPrepare()))}`;
    if(step==='pending')return `<h3>还有一份题单待确认</h3><div>${scopeName()} · ${list.length} 道题</div>
      ${summary(chosen,true)}${note('还没开始检测。想换个范围，可以先放弃这份题单。')}
      ${actions(back+btn('discard','放弃原题单','action')+btn('retrieve','找回题单','action primary'))}`;
    if(step==='preparing')return `<h3>正在准备${title}题单…</h3>${summary(chosen)}
      ${note('还没有开始，题单准备好后再由你确认。')}${actions(btn('back','取消准备'))}`;
    if(step==='expired'||step==='failed')return `<h3>${step==='expired'?'这份题单已过期':'题单没准备好'}</h3>
      ${note('检测还没开始。已保留所选的 '+selected.size+' 项能力，每项准备 1 道题。',true)}${summary(chosen)}
      ${actions(edit+back+retry)}`;
    const gap=missing?note(list.length?chosen.length+' 项中有 '+missing+' 项暂时缺题，可以先测其余 '+list.length+' 项。':'所选范围暂时缺题。可以稍后重试，或调整范围。',true):'';
    const origin=mode==='due'?'只复测到期的独立':chosen.length===1&&chosen[0]==='mixed'?aspect?'你指定了'+aspect:'老师为你选了理解':'';
    return `<div class="scope-top"><h3>${list.length?'确认'+title+'题单':'暂时没有合适的题'}</h3><span>${scopeName()}${origin?' · '+origin:''} · <b>${list.length} 道题</b></span></div>
      ${gap}${summary(chosen,true)}
      ${list.length?note('结果计入能力评价。请先完成或结束'+title+'，再去学习。关闭页面后不能续答。'):''}
      ${actions(step==='opening'?btn('start','正在开测…','action primary',true):(mode==='due'?'':edit)+back+(list.length?
        btn('start',missing?'只测这 '+list.length+' 项':'开始'+title,'action primary',isOffline()):retry))}`;
  }
  function body(){
    const offline=isOffline()?note('网络断开了。已保留所选范围，连上后再试。',true):'';
    return '<div class="scope-box">'+offline+(step==='pick'?picker():plan())+'</div>';
  }
  function prepare(){
    if(isOffline()||!selected.size||step==='preparing')return;
    if(loading==='busy'){clearTimeout(continuation);loading='idle'}
    step='preparing';showScope();
    timer=setTimeout(()=>{
      if(step!=='preparing'||!document.querySelector('.scope-box'))return;
      step=isOffline()?'failed':'plan';showScope();
    },900);
  }
  function more(box){
    if(loading==='busy')return;
    const count=box.querySelectorAll('.scope-row').length;
    loading='busy';box.innerHTML=results();
    continuation=setTimeout(()=>{
      const active=document.getElementById('scope-results');
      if(!active||step!=='pick')return;
      loading=isOffline()?'error':'idle';
      if(loading==='idle')limit+=20;
      active.innerHTML=results();
      (active.querySelectorAll('.scope-row')[count]||active.querySelector('[data-scope="more"]'))?.focus();
    },320);
  }
  function match(){
    const text=say.trim();
    const exact=ids.filter(id=>text.includes(skills[id].name));
    const related=exact.length?exact:ids.filter(id=>[skills[id].label,...skills[id].words.split(' ')].some(word=>word&&text.includes(word)));
    const requested=['独立','理解','迁移','保持'].filter(a=>text.includes(a));
    if(!requested.length)return related;
    // 只演示单项指定方面。无法核对的请求不自动改测别的方面。
    return requested.length===1?related.filter(id=>normal[id]===requested[0]||(id==='mixed'&&requested[0]==='独立')):[];
  }
  function click(button){
    if(button.disabled||!button.isConnected||step==='closed')return;
    const [key,value]=button.dataset.scope.split(':');
    const box=document.getElementById('scope-results');
    if(key==='top'){
      box.scrollTop=0;box.querySelector('button')?.focus({preventScroll:true});return;
    }
    if(key==='more'){more(box);return}
    if(key==='back'){backSource();return}
    if(key==='start'){
      const list=ordered().filter(hasQuestion);
      if(!list.length||isOffline()||step!=='plan')return;
      // 横屏时题单按钮和下一屏的传图同位置。开测确认期间留在原层，防止第二次点按穿透。
      step='opening';showScope();
      timer=setTimeout(()=>{
        if(step!=='opening')return;
        if(isOffline()){step='plan';showScope();return}
        stop();startExam(list,Object.fromEntries(list.map(id=>[id,dimension(id)])));
      },420);
      return;
    }
    if(key==='discard'){D.source='scope';start('scope');return}
    if(key==='retrieve'){step='plan';showScope();return}
    if(key==='edit'||key==='resume'){
      if(key==='edit'&&position===null){tab='ability';query='';resetList()}
      step='pick';showScope(key==='resume'?'[data-scope=picked]':tab==='say'?'#scope-say':'#scope-search');
      document.getElementById('scope-results').scrollTop=position;return;
    }
    if(box)position=box.scrollTop;
    if(key==='picked'){
      if(loading==='busy'){clearTimeout(continuation);loading='idle'}
      step='picked';showScope();return;
    }
    if(key==='retry'||key==='prepare'){
      if(key==='retry'&&mode==='none')mode='target';
      prepare();return;
    }
    if(key==='tab'||key==='match'){resetList();position=0}
    if(key==='tab'){tab=value;query=''}
    if(key==='match'){
      matches=match();
      if(selected.has('mixed')&&matches.includes('mixed'))aspect=say.match(/独立|理解/)?.[0]||aspect;
    }
    if(key==='aspect')aspect=value;
    if(['chapter','id','all'].includes(key)){
      const choices=key==='all'?ids:key==='chapter'?group(+value):[value];
      const remove=choices.every(id=>selected.has(id));
      choices.forEach(id=>remove?selected.delete(id):selected.add(id));
      if(!selected.has('mixed'))aspect='';
      else if(tab==='say'&&key==='id'&&value==='mixed')aspect=say.match(/独立|理解/)?.[0]||'';
    }
    showScope(`[data-scope="${button.dataset.scope}"]`);
    if(position)document.getElementById('scope-results').scrollTop=position;
  }
  function input(el){
    if(el.id==='scope-search')query=el.value;
    else if(el.id==='scope-say'){
      if(say===el.value)return;
      say=el.value;matches=null;
      document.querySelector('[data-scope="prepare"]').disabled=!canPrepare();
      document.querySelector('[data-scope="match"]').disabled=!say.trim();
    }else return;
    resetList();
    const box=document.getElementById('scope-results');box.innerHTML=results();box.scrollTop=0;
  }
  return {start,body,click,input,stop};
})();
