// 本地编辑副本，保存前不修改原题或答案键。
const BankEditor=(()=>{
 const kinds=['解答','填空','单选','多选','判断'];
 const roles=['必需图','辅助图','作答底图','仅核原文'];
 const origins=['教师编写','教材原解','系统补充'];
 const choice=k=>k==='单选'||k==='多选';
 const emptyInput=()=>({kind:'解答',answer:'',options:[]});
 const emptyPart=()=>({prompt:'',inputs:[emptyInput()],solutions:[],origins:[],rubric:'',draw:false});
 const letter=n=>String.fromCharCode(65+n);
 const btn=(a,t,c='link',extra='')=>`<button type="button" data-ed="${a}" class="${c}" ${extra}>${t}</button>`;
 const option=(x,v,t=x)=>`<option value="${esc(x)}" ${x===v?'selected':''}>${esc(t)}</option>`;
 const select=(id,title,arr,v,attr='')=>`<select class="field" id="${id}" aria-label="${esc(title)}" ${attr}>${arr.map(x=>option(x,v)).join('')}</select>`;
 const field=(id,label,val,placeholder='',rows=0,attr='')=>`<div class="beField"><label for="${id}">${label}</label>${rows?
   `<textarea id="${id}" class="field" rows="${rows}" placeholder="${esc(placeholder)}" ${attr}>${esc(val??'')}</textarea>`:
   `<input id="${id}" class="field" value="${esc(val??'')}" placeholder="${esc(placeholder)}" ${attr}>`}</div>`;
 const required='<span class="beRequired"> *</span>';
 const marker='___';
 function mount(host,{item,onSave,onCancel,onPage,initialTab}){
  const model=structuredClone(item||{});
  model.parts=model.parts?.length?model.parts:[emptyPart()];
  model.source??='手工录入';model.pages??=[];
  const incomplete=model.parts.findIndex(p=>!p.inputs?.length);
  model.parts.forEach(p=>{p.inputs=p.inputs?.length?p.inputs:[emptyInput()];p.solutions??=[];p.origins??=p.solutions.map(()=>model.source==='系统生成'?'系统补充':'教师编写');p.draw=!!p.draw;p.rubric??='';});
  model.pics??=[];model.note??='';model.missing??='';model.stem??='';model.title??='';
  const locked=!!model.locked,revision=!!model.id,base=JSON.stringify(model),disabled=locked?'disabled':'',ro=locked?'readonly':'';
  let tab=initialTab??(locked?1:0),pending=null,sheet=null,tool=null;
  const missing=model.missing?model.missing.split('\n'):[];
  const needsPic=()=>model.parts.some((_,i)=>missingFigure(model,i))||model.pics.some(pic=>!pic.confirmed&&['必需图','作答底图'].includes(pic.role));
  const positions=[0,0,0], keys=new WeakMap();
  const root=document.createElement('div');root.className='be';host.replaceChildren(root);
  const $=s=>root.querySelector(s);
  const dirty=()=>base!==JSON.stringify(model)||missing.join("\n")!==model.missing||missing.includes("")||!!sheet?.changed;
  const editorTitle=locked?'补充答案与解法':revision?'修订题目':'手工录题';
  const type=()=>model.parts.some(p=>!p.inputs.length)?'待补充作答项':questionType(model);
  const focus=()=>($(tab===0?(incomplete<0?'#beTitle':'#beKind'+incomplete+'-0'):tab===1?'#beAnswer0-0':'[data-ed="adjustPic"]')||$('.beNav [aria-pressed=true]'))?.focus({preventScroll:true});
  function paint(focusId=''){
   root.innerHTML=`<div class="beHead"><h2>${editorTitle}</h2>${revision?`<span class="beMeta">${esc(model.source)}</span>`:''}
    <span class="beSpace"></span>${(model.pages||[]).map(p=>btn('page',icon('book-open',15)+'原页 '+p,'link','data-i="'+p+'"')).join('')}${btn('cancel',icon('x'),'beClose','aria-label="关闭编辑"')}</div>
    <div class="beNav" role="group" aria-label="题目编辑分区">${['题面与作答','答案与解法','配图与材料'].map((s,i)=>btn('tab',s+(i===2&&(missing.length||needsPic())?' · 待补':''),'','data-i="'+i+'" aria-pressed="'+(i===tab)+'"')).join('')}
    <span class="beSpace"></span><small>题型自动判定</small><b>${esc(type())}</b></div>
    ${locked?'<p class="beNotice">题面已锁定。仅可补充各问的答案、解法和判定依据。</p>':''}
    <div class="beScroll">${[face,answers,materials][tab]()}</div>
    <div class="beFoot"><small aria-live="polite" class="beHint">${revision?'保存修订后需要重新核验。':'保存后需通过核验才能供选。'}</small>
    ${btn('cancel','取消','aux')}${btn('save',revision?'保存修订':'保存题目','primary',revision&&!dirty()?'disabled':'')}</div>`;
   $('.beScroll').scrollTop=positions[tab];
   if(focusId){const el=$(focusId);el?.scrollIntoView({block:'nearest'});el?.focus({preventScroll:true});}
  }
  function face(){
   return `${field('beTitle','题目名称'+required,model.title,'例如，根据身高关系求父母身高',0,ro)}
   ${field('beStem','公共题干 <small>选填</small>',model.stem,'只填写共用的背景和条件，设问放在各小问中',2,ro)}
   ${model.parts.map((p,i)=>`<section class="bePart" data-p="${i}">
     <div class="beLine"><h3>第 ${i+1} 问</h3><span class="beSpace"></span>
     ${!locked&&model.parts.length>1?btn('removePart','移除本问','danger'):''}</div>
     ${field('bePrompt'+i,'设问与作答要求'+required,p.prompt,'填写本问要学生完成的任务',2,ro)}
     ${incomplete===i?'<small class="beHelper">原题缺少作答项，请确认作答方式并补齐答案。</small>':''}
     ${p.inputs.some(r=>r.kind==='填空')?'<small class="beHelper">每个填空项对应一处 ___ ，请把三个下划线一起移到作答位置。</small>':''}
     ${p.inputs.map((r,j)=>response(r,i,j)).join('')}
     <div class="beLine">${locked?'':btn('addInput',icon('plus',15)+'增加作答项')}
     <span class="beSpace"></span>${model.source==='教材原题'?`<label class="beCheck"><input type="checkbox" id="beRequires${i}" ${p.requiresImage?'checked':''} ${disabled}>依赖必要配图</label>`:''}
     <label class="beCheck"><input type="checkbox" id="beDraw${i}" ${p.draw?'checked':''} ${disabled}>需要画图作答</label></div>
    </section>`).join('')}
    ${locked?'':btn('addPart',icon('plus',15)+'添加小问','aux')}`;
  }
  function response(r,i,j){
   const options=r.options||[];
   return `<div class="beResponse" data-r="${j}"><div class="beLine">
    <label for="beKind${i}-${j}">作答项 ${j+1}</label>${select('beKind'+i+'-'+j,'第 '+(i+1)+' 问作答项 '+(j+1)+' 方式',kinds,r.kind,disabled)}
    <input id="beLabel${i}-${j}" class="field beLabel" aria-label="作答项 ${j+1} 名称" placeholder="作答项名称（选填）" value="${esc(r.label||'')}" ${ro}>
    ${!locked&&model.parts[i].inputs.length>1?btn('removeInput','移除作答项','danger'):''}</div>
    ${choice(r.kind)?options.map((v,k)=>`<div class="beLine beOption" data-k="${k}"><label for="beOpt${i}-${j}-${k}">${letter(k)}</label>
      <input id="beOpt${i}-${j}-${k}" class="field" placeholder="填写选项内容" aria-label="选项 ${letter(k)}" value="${esc(v)}" ${ro}>
      ${locked?'':btn('move','上移','link',k===0?'disabled':'')+btn('down','下移','link',k===options.length-1?'disabled':'')+btn('removeOption','移除','danger',options.length<=2?'disabled':'')}</div>`).join('')+(!locked?btn('addOption','添加选项'):''):''}
   </div>`;
  }
  function selected(r){
   if(!keys.has(r)){
    const values=Array.isArray(r.answer)?r.answer:[r.answer];
    keys.set(r,(r.options||[]).map((v,k)=>v&&values.includes(v)?k:-1).filter(k=>k>=0));
   }
   return keys.get(r);
  }
  function setChoice(r,indexes){
   keys.set(r,indexes);
   const values=indexes.map(k=>r.options[k]).filter(Boolean);
   r.answer=r.kind==='多选'?values:values[0]||'';
  }
  function answer(r,i,j){
   const id='beAnswer'+i+'-'+j;
   const title=`${j+1} · ${r.kind}${r.label?' · '+esc(r.label):''}`;
   if(choice(r.kind)||r.kind==='判断'){
    const judgment=r.kind==='判断';
    const labels=judgment?['正确','错误']:r.options;
    return `<div data-r="${j}" class="beAnswer"><b>${title}</b><div class="beChoice">${labels.map((text,k)=>`<label class="beCheck"><input type="${r.kind==='多选'?'checkbox':'radio'}" name="${id}" id="${id}${k?'-'+k:''}" data-key="${k}" ${(judgment?r.answer===text:selected(r).includes(k))?'checked':''}>${judgment?'':letter(k)+'．'}${esc(text)||'未填写'}</label>`).join('')}</div></div>`;
   }
   return field(id,title+' · 参考答案',r.answer,'填写正确答案',r.kind==='解答'?2:1);
  }
  function answers(){
   return `<small class="beHelper">以下内容仅供核验和评价，不在学生题面中展示。</small>
    ${model.parts.map((p,i)=>`<section class="bePart" data-p="${i}"><h3>第 ${i+1} 问</h3><p class="beQuestion">${math(p.prompt||'尚未填写设问')}</p>
     ${p.inputs.map((r,j)=>answer(r,i,j)).join('')}
     ${p.inputs.every(a=>choice(a.kind)||a.kind==='判断')?field('beExplanation'+i,'补充说明 <small>选填</small>',p.explanation,'仅供核验，不展示给学生',2):''}
     ${field('beRubric'+i,'判定依据',p.rubric,'说明哪些回答可以判为正确，或应包含哪些关键步骤',2)}
     ${p.solutions.map((s,k)=>`<div class="beSolution" data-k="${k}"><div class="beLine"><label for="beSol${i}-${k}">参考解法 ${k+1}</label>${select('beSource'+i+'-'+k,'第 '+(i+1)+' 问解法 '+(k+1)+' 来源',origins,p.origins[k])}<span class="beSpace"></span>${btn('removeSolution','移除解法','danger')}</div>
       <textarea class="field" id="beSol${i}-${k}" rows="2" placeholder="填写解题过程">${esc(s)}</textarea></div>`).join('')}
     ${btn('addSolution',icon('plus',15)+'添加解法')}</section>`).join('')}`;
  }
  function materials(){
   return `<div class="beLine"><h3>题目配图 · ${model.pics.length}</h3><span class="beSpace"></span>${!locked&&model.source==='教材原题'?btn('addPic',icon('plus',15)+'添加配图','aux'):''}</div>
    ${model.pics.map((pic,k)=>`<div class="bePic" data-k="${k}"><div class="beThumb">${clipHTML(pic)}</div>
     <div><b>${esc(pic.name||'教材配图')}</b><p>${pic.scope?'第 '+pic.scope+' 问':'整题共用'} · ${esc(pic.role)} · ${pic.confirmed?'已确认':'<span class="beRequired">待确认</span>'}</p>
     <small>${pic.role==='仅核原文'?'仅管理员对照原文可见':pic.confirmed?'学生可见':'确认后在学生题面中展示'}</small></div>
     ${locked?'':`<div class="beLine">${btn('adjustPic',pic.confirmed?'调整配图':'核对配图')}${btn('removePic','移除','danger')}</div>`}</div>`).join('')||'<p class="beEmpty">本题暂无配图。</p>'}
    <div class="bePart"><div class="beLine"><h3>待补材料</h3><span class="beSpace"></span>${locked?'':btn('addGap','登记缺失材料')}</div>
    ${model.parts.map((p,i)=>missingFigure(model,i)&&!model.pics.some(pic=>!pic.confirmed&&['必需图','作答底图'].includes(pic.role)&&(!pic.scope||+pic.scope===i+1))?`<p class="beRequired">第 ${i+1} 问缺少必要配图，请核对用途与归属。</p>`:'').join('')}
    ${missing.map((m,k)=>`<div class="beSolution" data-k="${k}">${field('beMissing'+k,'缺失说明 '+(k+1)+required,m,'写明缺失的图、表或条件',2,ro)}${locked?'':btn('clearGap','已补齐，移除此项')} </div>`).join('')||'<small>尚未手工登记缺失材料。</small>'}</div>
    ${field('beNote','备注 <small>选填</small> <small id="beCount">'+model.note.length+' / 500</small>',model.note,'仅管理员可见',3,ro+' maxlength="500"')}`;
  }
  function drawPic(index){
   const pic=sheet=structuredClone(model.pics[index]||{page:model.pages?.[0]||2,name:'',scope:0,role:'必需图',box:null});
   pic.index=index;const before=JSON.stringify(pic);
   let loaded=false,zoom=100;
   const update=()=>{sheet.changed=JSON.stringify({...pic,changed:undefined})!==before;};
   root.innerHTML=`<div class="beHead"><h2>${index<0?'添加配图':'调整配图'}</h2><span class="beSpace"></span>${btn('closePic',icon('x'),'beClose','aria-label="取消配图调整"')}</div>
   <div class="beCrop"><div class="bePanel"><div class="beLine"><b>教材原页</b><span class="beSpace"></span>
    ${btn('zoomOut','−','link','aria-label="缩小原图" disabled')}${btn('actual','100%','link','aria-label="恢复原图比例"')}${btn('zoomIn','+','link','aria-label="放大原图"')}
    ${btn('redraw','重画')}${btn('undo','撤销')}${btn('clear','清除')}</div>
    <div class="beOriginal" tabindex="0" aria-label="教材原页选区"><div id="beFrame"></div></div></div>
    <div class="beSettings">
    <label>原页<select id="bePage" class="field">${(model.pages.length?model.pages:[pic.page]).map(p=>option(p,pic.page,'第 '+p+' 页')).join('')}</select></label>
    <label>图片用途${select('beRole','图片用途',roles,pic.role)}</label>
    <label>配图归属<select id="beScope" class="field">${option(0,pic.scope,'整题共用')}${model.parts.map((p,i)=>option(i+1,pic.scope,'第 '+(i+1)+' 问')).join('')}</select></label>
    ${field('beCaption','配图说明 <small>选填</small>',pic.name,'仅管理员可见')}<p id="beUse"></p>
    <div id="bePreview"></div></div></div>
    <div class="beFoot">${cropFooter()}</div>`;
   function refresh(){
    $('#bePreview').innerHTML=pic.box?clipHTML(pic):'<small>在教材原页框选需要的图片。</small>';
    const description={'仅核原文':'仅管理员可见，不进入学生题面。','必需图':'缺少这张图会影响学生作答。','辅助图':'学生可见，缺少此图也能作答。','作答底图':'需绑定到已勾选画图作答的小问。'};
    $('#beUse').textContent=description[pic.role];
    const bad=pic.role==='作答底图'&&!model.parts[pic.scope-1]?.draw;
    $('#beUse').className=bad?'beRequired':'';
    if(!$('[data-ed="acceptPic"]'))$('.beFoot').innerHTML=cropFooter();
    $('[data-ed="acceptPic"]').disabled=bad||!pic.box||!loaded;
    update();
   }
   const view=$('.beOriginal');
   function centerBox(){
    const image=$('.crop-image');
    if(!image||!loaded||!pic.box||sheet!==pic)return;
    const [x,y,w,h]=pic.box;
    view.scrollLeft=12+(x+w/2)*image.clientWidth/100-view.clientWidth/2;
    view.scrollTop=8+(y+h/2)*image.clientHeight/100-view.clientHeight/2;
   }
   const observer=new ResizeObserver(()=>{
    if(!view.isConnected)return observer.disconnect();
    centerBox();
   });
   observer.observe(view);
   function load(){
    loaded=false;zoom=100;
    view.scrollTop=view.scrollLeft=0;
    $('#beFrame').style.width='100%';
    $('[data-ed="actual"]').textContent='100%';
    $('[data-ed="zoomOut"]').disabled=true;
    $('[data-ed="zoomIn"]').disabled=false;
    tool=Crop.mount($('#beFrame'),{src:photo(pic.page),box:pic.box,editable:true,onChange(box){pic.box=box;refresh();},onRetry:load,onState({canUndo}){$('[data-ed="undo"]').disabled=!canUndo;}});
    const image=$('.crop-image');
    if(image)image.addEventListener('load',()=>{
     if(!image.isConnected||sheet!==pic)return;
     loaded=true;refresh();
     centerBox();
    },{once:true});
    refresh();
   }
   $('.bePanel .beLine').onclick=e=>{
    const op=e.target.closest('button')?.dataset.ed;
    if(!['zoomIn','zoomOut','actual'].includes(op))return;
    const frame=$('#beFrame');
    const x=(view.scrollLeft+view.clientWidth/2)/frame.clientWidth,y=(view.scrollTop+view.clientHeight/2)/frame.clientHeight;
    zoom=op==='actual'?100:zoom+(op==='zoomIn'?25:-25);
    frame.style.width=zoom+'%';
    if(pic.box)centerBox();
    else{
     view.scrollLeft=x*frame.clientWidth-view.clientWidth/2;
     view.scrollTop=y*frame.clientHeight-view.clientHeight/2;
    }
    $('[data-ed="actual"]').textContent=zoom+'%';
    $('[data-ed="zoomOut"]').disabled=zoom===100;
    $('[data-ed="zoomIn"]').disabled=zoom===225;
    if(e.target.disabled)$('[data-ed="actual"]').focus({preventScroll:true});
   };
   $('#bePage').onchange=e=>{pic.page=+e.target.value;pic.box=null;load();};
   $('#beRole').onchange=e=>{pic.role=e.target.value;refresh();};
   $('#beScope').onchange=e=>{pic.scope=+e.target.value;refresh();};
   $('#beCaption').oninput=e=>{pic.name=e.target.value;update();};
   load();
   $('#beRole').focus({preventScroll:true});
  }
  function cropFooter(){
   return `<small class="beHint" role="status">拖动选区或边缘调整范围，方向键可微调。</small>${btn('closePic','取消','aux')}${btn('acceptPic','确认配图','primary')}`;
  }
  function cancelPic(){
   if($('[data-ed="discardPic"]')){
    $('.beFoot').innerHTML=cropFooter();
    $('[data-ed="acceptPic"]').disabled=!sheet.box||!$('.crop-image')?.naturalWidth||$('.beSettings #beUse').classList.contains('beRequired');
    $('[data-ed="closePic"]').focus({preventScroll:true});
   }else if(sheet.changed){
    $('.beFoot').innerHTML=`<small class="beHint" role="alert">放弃本次配图调整？题目中的其他修改会保留。</small>${btn('keepPic','继续编辑','aux')}${btn('discardPic','放弃并离开','beRed')}`;
    $('[data-ed="keepPic"]').focus({preventScroll:true});
   }else leavePic(false);
  }
  function leavePic(save){
   if(save){
    const {index,changed,...pic}=sheet;
    pic.confirmed=true;
    pic.name=pic.name.trim()||'教材配图';
    model.pics.splice(index<0?model.pics.length:index,1,pic);
   }
   const idx=sheet.index;
   sheet=null;tool=null;
   paint(idx>=0?'.bePic[data-k="'+idx+'"] [data-ed="adjustPic"]':'[data-ed="addPic"]');
  }
  function clearError(){
   $('.beError')?.remove();
   const bad=$('[aria-invalid=true]');
   bad?.removeAttribute('aria-invalid');bad?.removeAttribute('aria-describedby');
  }
  function error(t,id,text){
   if(t!==tab){positions[tab]=$('.beScroll').scrollTop;tab=t;paint();}
   clearError();
   const el=$(id);
   el.setAttribute('aria-invalid','true');el.setAttribute('aria-describedby','beError');
   el.closest('.beField,.beLine,.bePart').insertAdjacentHTML('beforeend',`<span class="beError" id="beError" role="alert">${esc(text)}</span>`);
   el.closest('.beField,.beLine,.bePart').scrollIntoView({block:'nearest'});
   el.focus({preventScroll:true});
  }
  function save(){
   if(!locked&&!model.title.trim())return error(0,'#beTitle','请填写题目名称。');
   for(const [i,p] of model.parts.entries()){
    const prompt='#bePrompt'+i;
    if(!locked){
     if(!p.prompt.trim())return error(0,prompt,'请填写本问的设问与作答要求。');
     if(model.stem.includes(p.prompt.trim()))return error(0,'#beStem','请从公共题干中移除第 '+(i+1)+' 问的重复设问。');
     if(p.prompt.split(marker).length-1!==p.inputs.filter(x=>x.kind==='填空').length)return error(0,prompt,'每个填空项需要对应一处 ___ ，请核对数量。');
     if(p.draw&&!p.inputs.some(x=>x.kind==='解答'))return error(0,'#beDraw'+i,'需要画图时，请保留一个解答项。');
     if(!p.draw&&model.pics.some(pic=>pic.scope===i+1&&pic.role==='作答底图'))return error(0,'#beDraw'+i,'本问已有作答底图，请勾选画图或调整配图归属。');
     for(const [j,r] of p.inputs.entries())if(choice(r.kind)){
      const values=new Set();
      for(const [k,v] of r.options.entries()){
       const target='#beOpt'+i+'-'+j+'-'+k;
       if(!v.trim())return error(0,target,'请填写选项 '+letter(k)+' 的内容。');
       if(values.has(v.trim()))return error(0,target,'请修改重复的选项。');
       values.add(v.trim());
      }
     }
    }
    const k=p.solutions.findIndex(s=>!s.trim());
    if(k>=0)return error(1,'#beSol'+i+'-'+k,'请填写解题过程或移除空解法。');
   }
   const gap=missing.findIndex(m=>!m.trim());
   if(!locked&&gap!==-1)return error(2,'#beMissing'+gap,'请说明缺失的材料或移除空白项。');
   onSave(structuredClone({...model,missing:missing.map(s=>s.trim()).join('\n')}));
  }
  function kindChange(p,j,next){
   const r=p.inputs[j],n=p.inputs.slice(0,j).filter(x=>x.kind==='填空').length;
   const matches=[...p.prompt.matchAll(/___/g)];
   if(r.kind==='填空'&&matches[n])p.prompt=p.prompt.slice(0,matches[n].index)+p.prompt.slice(matches[n].index+3);
   if(!next){p.inputs.splice(j,1);return;}
   if(next==='填空'&&matches.length<=p.inputs.filter(x=>x.kind==='填空').length)p.prompt+=marker;
   r.options=choice(next)?(choice(r.kind)?r.options:['','']):[];
   r.kind=next;r.answer=next==='多选'?[]:'';
   keys.delete(r);
  }
  function indices(el){
   return [Number(el.closest('[data-p]')?.dataset.p),Number(el.closest('[data-r]')?.dataset.r),Number(el.closest('[data-k]')?.dataset.k)];
  }
  function refreshSave(){
   const saveButton=$('[data-ed="save"]');
   if(saveButton)saveButton.disabled=revision&&!dirty();
  }
  root.oninput=e=>{
   if(sheet)return;
   if(pending){pending=null;$('.beAsk')?.remove()}
   const el=e.target,id=el.id,value=el.value,[i,j,k]=indices(el),p=model.parts[i],r=p?.inputs[j];
   clearError();
   if(id==='beTitle')model.title=value;
   if(id==='beStem')model.stem=value;
   if(id==='beNote'){model.note=value;$('#beCount').textContent=value.length+' / 500';}
   if(id.startsWith('beMissing'))missing[k]=value;
   if(id.startsWith('bePrompt'))p.prompt=value;
   if(id.startsWith('beSource'))p.origins[k]=value;
   if(id.startsWith('beExplanation'))p.explanation=value;
   if(id.startsWith('beRequires')){
    p.requiresImage=el.checked;
    $('[data-ed="tab"][data-i="2"]').textContent='配图与材料'+(missing.length||needsPic()?' · 待补':'');
    $('.beHint').textContent=missingFigure(model,i)?'第 '+(i+1)+' 问还缺必要配图，保存后需补齐。':'保存修订后需要重新核验。';
   }
   if(id.startsWith('beRubric'))p.rubric=value;
   if(id.startsWith('beSol'))p.solutions[k]=value;
   if(id.startsWith('beDraw'))p.draw=el.checked;
   if(id.startsWith('beLabel'))r.label=value;
   if(id.startsWith('beOpt')){const indexes=selected(r);r.options[k]=value;setChoice(r,indexes);}
   if(id.startsWith('beAnswer')){
    if(el.dataset.key!==undefined){
     if(r.kind==='判断')r.answer=['正确','错误'][+el.dataset.key];
     else setChoice(r,[...el.closest('.beChoice').querySelectorAll(':checked')].map(o=>+o.dataset.key));
    }else{
     const [a,b]=id.slice('beAnswer'.length).split('-');
     model.parts[a].inputs[b].answer=value;
    }
   }
   refreshSave();
  };
  root.onchange=e=>{
   if(!e.target.id.startsWith('beKind'))return;
   positions[tab]=$('.beScroll').scrollTop;
   const [i,j]=indices(e.target),r=model.parts[i].inputs[j],next=e.target.value;
   cancelRemove();
   if(next===r.kind)return;
   if((r.answer?.length||r.options?.some(Boolean)&&!choice(next))){
    e.target.value=r.kind;
    confirmRemove(e.target,'切换作答方式将清除原答案及不适用的选项，是否继续？',()=>kindChange(model.parts[i],j,next),'确认切换');
    return;
   }
   kindChange(model.parts[i],j,next);paint('#'+e.target.id);
  };
  function cancelRemove(){
   if(!pending)return;
   const previous=pending.trigger;pending=null;$('.beAsk')?.remove();previous.focus({preventScroll:true});
  }
  function confirmRemove(el,text,fn,yes="确认移除"){
   pending={trigger:el,fn};
   el.closest('.beLine,.beSolution').insertAdjacentHTML('afterend',`<div class="beAsk"><span>${text}</span>${btn('back','取消','aux')}${btn('remove',yes,'beRed')}</div>`);
   $('[data-ed="back"]').focus();
  }
  root.onkeydown=e=>{
   if(e.key!=='Escape'||e.defaultPrevented||(!pending&&!sheet))return;
   e.preventDefault();e.stopPropagation();if(sheet)cancelPic();else cancelRemove();
  };
  root.onclick=e=>{
   const el=e.target.closest('[data-ed]');if(!el||el.disabled)return;
   const key=el.dataset.ed;
   if(sheet){
    if(key==='closePic'||key==='keepPic')cancelPic();
    if(key==='acceptPic'||key==='discardPic')leavePic(key==='acceptPic');
    if(['undo','redraw','clear'].includes(key)){
     tool[key]();
     $('.crop-page')?.focus({preventScroll:true});
    }
    return;
   }
   const [i,j,k]=indices(el),p=model.parts[i],r=p?.inputs[j];
   positions[tab]=$('.beScroll').scrollTop;
   if(key==='remove'){pending.fn();pending=null;paint();return;}
   cancelRemove();
   const idx=+el.dataset.i;
   switch(key){
    case 'cancel':onCancel();return;
    case 'save':save();return;
    case 'page':onPage(idx);return;
    case 'tab':tab=idx;paint('.beNav [aria-pressed="true"]');return;
    case 'addPart':model.parts.push(emptyPart());paint('#bePrompt'+(model.parts.length-1));return;
    case 'removePart':
     if(model.pics.some(pic=>pic.scope===i+1))return error(0,'#bePrompt'+i,'请先调整或移除本问的配图。');
     confirmRemove(el,'移除第 '+(i+1)+' 问及其答案、解法和判定依据？',()=>{
      model.parts.splice(i,1);model.pics.forEach(pic=>{if(pic.scope>i+1)pic.scope--;});
     });return;
    case 'addInput':p.inputs.push(emptyInput());paint('#beKind'+i+'-'+(p.inputs.length-1));return;
    case 'removeInput':confirmRemove(el,'移除本作答项及对应空位和答案？',()=>kindChange(p,j));return;
    case 'addOption':r.options.push('');paint('#beOpt'+i+'-'+j+'-'+(r.options.length-1));return;
    case 'move':case 'down':case 'removeOption':{
     const indexes=selected(r);
     if(key==='move'||key==='down'){
      const next=k+(key==='move'?-1:1);
      [r.options[k],r.options[next]]=[r.options[next],r.options[k]];
      setChoice(r,indexes.map(x=>x===k?next:x===next?k:x).sort((a,b)=>a-b));
      paint('#beOpt'+i+'-'+j+'-'+next);return;
     }else{
      const remove=()=>{r.options.splice(k,1);setChoice(r,indexes.filter(x=>x!==k).map(x=>x>k?x-1:x));};
      if(indexes.includes(k)){confirmRemove(el,'移除选项 '+letter(k)+' 会同时移除对应的正确答案。',remove);return;}
      remove();
     }
     paint('#beOpt'+i+'-'+j+'-'+Math.max(0,k-1));return;
    }
    case 'addSolution':p.origins.push('教师编写');p.solutions.push('');paint('#beSol'+i+'-'+(p.solutions.length-1));return;
    case 'removeSolution':confirmRemove(el,'移除本问的解法 '+(k+1)+'？',()=>{p.origins.splice(k,1);p.solutions.splice(k,1)});return;
    case 'addGap':missing.push('');paint('#beMissing'+(missing.length-1));return;
    case 'clearGap':missing.splice(k,1);break;
    case 'adjustPic':case 'addPic':drawPic(key==='addPic'?-1:k);return;
    case 'removePic':confirmRemove(el,'移除此图？教材原页会保留。',()=>model.pics.splice(k,1));return;
   }
   paint();
  };
  paint();
  return {dirty,focus};
 }
 return {mount};
})();
