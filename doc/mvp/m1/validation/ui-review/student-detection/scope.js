// S33–34 默认五项。长列表用扩展目标演示跨批选择，有配套题的仍为原五项。
const Scope=(()=>{
  const units=['分数除法（一）','分数除法（二）','分数除法（三）','整理与复习'];
  const skills={
    milk:{name:'分数除法解决生活情境问题',chapters:[2,3],words:'情境 应用题 生活'},
    select:{name:'找出相等的分数除法算式',chapters:[0],words:'相等 算式',label:'分数除法的计算'},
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
  let ids=supplied,limit,loading,continuation;
  function resetList(){
    clearTimeout(continuation);limit=20;loading='idle';
  }
  const btn=(key,label,css='link',disabled=false,attr='')=>
    `<button data-scope="${key}" class="${css}" ${disabled?'disabled':''} ${attr}>${label}</button>`;
  const group=chapter=>ids.filter(id=>skills[id].chapters.includes(chapter));
  const actions=content=>`<div class="scope-actions">${content}</div>`;
  const note=(text,warn=false)=>`<p class="scope-note${warn?' warn':''}" role="status">${text}</p>`;
  let step,mode,selected,aspect,tab,query,say,matches,timer;
  function stop(){resetList();clearTimeout(timer);step='closed'}
  function start(source){
    stop();
    ids=source==='scopeLong'?Object.keys(skills):supplied;
    mode=source==='scopeLong'?'scope':source;
    step=mode==='scope'?'pick':['target','due','part','none'].includes(mode)?'plan':mode;
    tab=source==='scopeLong'?'ability':'chapter';query='';say='';matches=null;
    aspect=mode==='target'||mode==='none'?'理解':'';
    selected=new Set(mode==='scope'?[]:aspect?['mixed']:mode==='due'?['blank']:ids);
    showScope();
  }
  function row(key,name,hint,choices){
    const count=choices.filter(id=>selected.has(id)).length;
    const checked=count===choices.length?'true':count?'mixed':'false';
    return btn(key,`<span class="scope-mark" aria-hidden="true">${count?checked==='mixed'?'−':icon('check',16):''}</span>
      <span>${name}<small>${hint}</small></span>`,'scope-row',false,`role="checkbox" aria-checked="${checked}"`);
  }
  function results(){
    if(tab==='chapter')return units.map((name,i)=>{
      const list=group(i);
      return row('chapter:'+i,name,list.length>5?'共 '+list.length+' 项能力':list.map(id=>skills[id].name).join('、'),list);
    }).join('');
    if(tab==='say'&&!matches)return note('可以说「我想测平均分」或「乘倒数法」。找到后，再勾选你想测的能力。');
    const list=tab==='say'?matches:ids.filter(id=>[skills[id].label,skills[id].name,skills[id].words,...skills[id].chapters.map(n=>units[n])].join(' ').includes(query.trim()));
    if(!list.length)return note('在这次的学习目标里没找到。换个说法试试，或按章节选。',true);
    const clarify=tab==='say'&&list.length>1?note('找到了几项相关能力，请勾选你想测的内容。'):'';
    const footer=listFooter({shown:Math.min(limit,list.length),total:list.length,unit:'项',state:loading,more:'more',top:'top'}).replaceAll('data-do=', 'data-scope=');
    return clarify+list.slice(0,limit).map(id=>{
      const skill=skills[id],chapter=skill.chapters.map(n=>units[n]).join('、');
      return row('id:'+id,skill.label||skill.name,chapter+(skill.label?' · '+skill.name:''),[id]);
    }).join('')+footer;
  }
  function picker(){
    const search=tab==='ability'? `<input id="scope-search" type="search" aria-label="搜索能力" placeholder="搜索能力" value="${esc(query)}">`:
      tab==='say'?`<div class="scope-query"><input id="scope-say" aria-label="说说想测什么" placeholder="我想测…" value="${esc(say)}">${btn('match','查找范围','action',!say.trim())}</div>`:'';
    const count=selected.size;
    const onlyMixed=count===1&&selected.has('mixed');
    return `<h3>想测什么？</h3>
      <div class="scope-top"><span>第一单元　分数除法 · 目标内共 ${ids.length} 项能力</span>
      ${btn('all',count===ids.length?'清空选择':'选择全部')}</div>
      <div class="scope-tabs">${[['chapter','按章节选'],['ability','按能力选'],['say','自己说']].map(([id,label])=>
        btn('tab:'+id,label,'',false,`aria-pressed="${tab===id}"`)).join('')}</div>
      ${search}<div id="scope-results">${results()}</div>
      ${onlyMixed?`<div class="scope-aspects">检测方面${['','独立','理解'].map(a=>btn('aspect:'+a,a||'老师选','',false,`aria-pressed="${a===aspect}"`)).join('')}</div>`:''}
      ${actions(`<span role="status">已选 ${count} 项能力${tab==='chapter'?'，跨节不重复':''}</span>`+btn('back','取消')+btn('prepare','准备题单','action primary',!canPrepare()))}`;
  }
  function canPrepare(){
    return !isOffline()&&selected.size&&(tab!=='say'||!say.trim()||matches?.some(id=>selected.has(id)));
  }
  function available(){return ids.filter(id=>selected.has(id)&&supplied.includes(id)&&!(mode==='none'&&id==='mixed'&&dimension(id)==='理解')&&!(mode==='part'&&id==='judge'))}
  const dimension=id=>id==='mixed'?aspect||'理解':'独立';
  function summary(list){
    return `<div class="scope-list">${list.map(id=>`<div><span>${skills[id].name}</span><b>${dimension(id)}</b></div>`).join('')}</div>`;
  }
  function plan(){
    const title=mode==='due'?'复测':'检测';
    const retry=btn('retry','重试原范围','action primary',isOffline());
    const back=btn('back','暂不开始');
    const edit=btn('edit','调整范围','link');
    if(step==='pending')return `<h3>还有一份题单待确认</h3><p>第一单元　分数除法 · 5 道题</p>
      <p>还没开始检测。想换个范围，可以先放弃这份题单。</p>
      ${actions(back+btn('discard','放弃原题单','action')+btn('retrieve','找回题单','action primary'))}`;
    if(step==='preparing')return `<h3>正在准备${title}题单…</h3>${summary([...selected])}
      ${note('还没有开始，题单准备好后再由你确认。')}${actions(btn('back','取消准备'))}`;
    if(step==='expired'||step==='failed')return `<h3>${step==='expired'?'这份题单已过期':'题单没准备好'}</h3>
      ${note('检测还没开始。已保留所选的 '+selected.size+' 项能力，每项准备 1 道题。',true)}${summary([...selected])}
      ${actions(back+edit+retry)}`;
    const list=available();
    const missing=ids.filter(id=>selected.has(id)&&!list.includes(id));
    const alert=missing.length>5?note('所选能力中有 '+missing.length+' 项暂时缺题。'+(list.length?'这次只测下面的内容。':'可以稍后重试，或调整范围。'),true):missing.length?note(missing.map(id=>`「${skills[id].name} · ${dimension(id)}」`).join('、')+'暂时缺题。'+(list.length?'这次只测下面的内容。':'可以稍后重试，或调整范围。'),true):'';
    return `<h3>${list.length?'确认'+title+'题单':'暂时没有合适的题'}</h3>
      ${alert}${list.length?`<p>第一单元　分数除法 · <b>${list.length} 道题</b></p>${summary(list)}
      ${note('结果计入能力评价。开始后，先完成或结束'+title+'，再做其他事。')}`:''}
      ${actions((mode==='due'?'':edit)+back+(list.length?
        btn('start',missing.length?'只测这 '+list.length+' 项':'开始'+title,'action primary',isOffline()):retry))}`;
  }
  function body(){return '<div class="scope-box">'+(step==='pick'?picker():plan())+'</div>'}
  function prepare(){
    if(isOffline()||!selected.size||step==='preparing')return;
    resetList();step='preparing';showScope();
    timer=setTimeout(()=>{
      if(step!=='preparing'||!document.querySelector('.scope-box'))return;
      step=isOffline()?'failed':'plan';showScope();
    },900);
  }
  function click(button){
    if(button.disabled||!button.isConnected||step==='closed')return;
    const [key,value]=button.dataset.scope.split(':');
    const box=document.getElementById('scope-results');
    if(key==='top'){
      box.scrollTop=0;box.querySelector('button')?.focus({preventScroll:true});return;
    }
    if(key==='more'){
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
      return;
    }
    if(key==='back'){stop();backSource();return}
    if(key==='start'){
      const list=available();
      if(!list.length||isOffline()||step!=='plan')return;
      stop();startExam(list,Object.fromEntries(list.map(id=>[id,dimension(id)])));return;
    }
    if(key==='discard'){start('scope');return}
    if(key==='retrieve'){start('plan');return}
    if(key==='edit'){resetList();step='pick';tab='ability';query='';showScope('#scope-search');return}
    if(key==='retry'||key==='prepare'){
      if(key==='retry')mode='plan';
      prepare();return;
    }
    if(key==='tab'||key==='match')resetList();
    if(key==='tab')tab=value;
    if(key==='match'){
      const text=say.trim();
      matches=ids.filter(id=>[skills[id].name,skills[id].label,...skills[id].words.split(' ')].some(word=>word&&text.includes(word)));
    }
    if(key==='aspect')aspect=value;
    if(['chapter','id','all'].includes(key)){
      const choices=key==='all'?ids:key==='chapter'?group(+value):[value];
      const remove=choices.every(id=>selected.has(id));
      choices.forEach(id=>remove?selected.delete(id):selected.add(id));
      if(selected.size!==1||!selected.has('mixed'))aspect='';
    }
    const y=box?.scrollTop;
    showScope(`[data-scope="${button.dataset.scope}"]`);
    if(y&&key!=='tab'&&key!=='match')document.getElementById('scope-results').scrollTop=y;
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
