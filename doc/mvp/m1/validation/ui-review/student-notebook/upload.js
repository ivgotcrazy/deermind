// 本地交互样板。图片留在浏览器，识别、查重及课程范围使用固定样例。
window.Upload=(()=>{
 const cases={
  photo:['拍照或选图','试拍一页，或选一张本机图片。识别结果使用样例，不会上传。'],
  picked:['检查照片','先放大照片，再开始识别。试试重新选图或取消。'],
  cameraDenied:['相机未打开','改选本地文件，也可以重新尝试模拟拍照。'],
  tooLarge:['照片太大','试试换图或重拍。错题照片上限 8 MB、2400 万像素。'],
  uploadTimeout:['上传未完成','保留照片，重试传图或换图。'],
  recognitionTimeout:['识别进度未读到','先查询原批次，查看是否识别成功。'],
  choose:['勾选整题','已选大米题。定位另一题只移动框，点题面才改变勾选。'],
  unknownCommit:['收录回执未到','先查进度，不能重复收录。试试查询时断网。'],
  changed:['核对时题目变化','第 2 题已经更新。其他题保持原选择。'],
  expired:['上传已过期','已收录的第 1 题保留，重新选照片处理其他题。'],
  mixture:['分次确认与申请审核','第 2 题已在错题本。先收录第 1、2 题，再选第 3 题提交审核。'],
  receipt:['逐题收录结果','四题分别演示新增、已有、需要审核、超出范围。查看进度。'],
  edit:['更正第 2 题','把 17 改回 12，再次核对后勾选。试试取消。'],
  blanks:['空位和选项','尝试删除填空处，或更正另一道题的选项。'],
  crop:['框选补识别','漏掉第 2 题，拖动框选或用方向键移动，Shift 加方向键调大小。'],
  needsFigure:['必要图不全','重新框选包含 14 米的完整原图，或补拍。'],
  noMatch:['未识别出题','框选一道题，试试框得太小或只框笔迹，再框完整题面。'],
  supplement:['为本题补图','使用补图后核对图中的数量和分段。也可以取消补图。']
 };
 const photos={
  multi:{src:'../../../../../../output/playwright/qt-handoff/notebook-samples-408/multi.png',ratio:1122/1402},
  rope:{src:'../../../../../../output/playwright/qt-handoff/notebook-samples-408/diagram.png',ratio:1199/1312}
 };
 const byId=id=>document.getElementById(id);
 const button=(key,text,cls='link',off=false)=>`<button type="button" data-up="${key}" class="${cls}" ${off?'disabled':''}>${text}</button>`;
 const math=t=>esc(t).replace(/(\d+)\/(\d+)/g,(_,a,b)=>f(a,b)).replaceAll('＿','<span class="up-blank">　</span>');
 const rope=`<div class="up-rope" role="img" aria-label="绳子分成三等份，前两份共长 14 米，求全长"><span>14 米</span><div></div>？米</div>`;
 function questions(key){
  const rice={id:'u2',title:'一袋大米原来有多少千克',stem:'一袋大米，吃了 12 千克，正好是这袋米的 3/8。',ask:'这袋大米原来有多少千克？',results:['32'],notes:['用吃掉的质量除以它占整袋的分率。'],box:[3,48,97,78],area:[9,54,86,62]};
  const ribbon={id:'u1',title:'平均分一条彩带',stem:'把 3/4 米长的彩带平均分成 5 段，',ask:'每段长多少米？',results:['3/20'],notes:['把彩带的总长度平均分成 5 份。'],box:[3,8,97,33],area:[9,14,85,18]};
  if(key==='rope')return [{id:'u3',title:'看图求绳长',ask:'看图列式计算。这条绳子全长多少米？',figure:rope,box:[4,7,96,72],area:[11,14,84,60],results:['21'],notes:['图中两份长 14 米，求出一份再乘 3。']}];
  if(key==='blanks')return [
   {id:'u4',title:'算一算，填一填',type:'填空题',ask:'5/8 ÷ 2 = ＿，3/4 ÷ 1/2 = ＿。',box:[3,9,97,32],area:[10,14,81,30],results:['5/16','3/2']},
   {id:'u5',title:'判断相等的算式',type:'选择题',ask:'哪个算式的结果等于 2/3 ÷ 4？',options:['2/3 × 4','2/3 × 1/4','4 ÷ 2/3'],box:[3,43,97,84],area:[10,45,84,76],results:['B']}];
  if(key==='summary')return [ribbon,rice,{id:'u6',title:'果汁的体积',ask:'3/4 升果汁重 0.9 千克，每升重多少千克？',review:true},{id:'u7',title:'三角形的内角',ask:'已知三角形的两个角分别是 45° 和 60°，第三个角是多少度？',outside:true}].map((q,i)=>({...q,box:[2,3+i*24,98,25+i*24],area:[9,6+i*24,90,20+i*24]}));
  return [ribbon,rice];
 }
 function worksheet(key){
  const lines=key==='blanks'?[[118,'1.  填空。'],[182,'5/8 ÷ 2 = ＿＿，3/4 ÷ 1/2 = ＿＿。'],[316,'2.  哪个算式的结果等于 2/3 ÷ 4？'],[374,'A.  2/3 × 4'],[427,'B.  2/3 × 1/4'],[480,'C.  4 ÷ 2/3']]:
   [[50,'1.  把 3/4 米长的彩带平均分成 5 段，'],[98,'每段长多少米？'],[202,'2.  一袋大米，吃了 12 千克，正好是这'],[250,'袋米的 3/8。这袋大米原来有多少千克？'],[356,'3.  3/4 升果汁重 0.9 千克，'],[404,'每升重多少千克？'],[516,'4.  已知三角形的两个角分别是 45° 和'],[564,'60°，第三个角是多少度？']];
  const svg=`<svg xmlns="http://www.w3.org/2000/svg" width="540" height="640"><rect width="540" height="640" fill="#fffef9"/><g font-family="Microsoft YaHei" font-size="25" fill="#2e3c50">${lines.map(([y,t])=>`<text x="32" y="${y}">${t}</text>`).join('')}</g></svg>`;
  return {src:'data:image/svg+xml,'+encodeURIComponent(svg),ratio:540/640};
 }
 let u;
 const selected=()=>u.rows.filter(r=>r.chosen&&!r.done&&!r.outside&&!r.gap);
 const blocked=()=>!!(u.wait||u.query||u.expired);
 const active=()=>byId('upBoard')&&N.view==='upload';
 function asBook(q){
  const item={id:q.id,title:q.title,type:q.type||'解答题',stem:math(q.stem||''),asks:[math(q.ask)]};
  if(q.options)item.options=[q.options.map(math)];
  if(q.id==='u4')item.parts=['5/8 ÷ 2 = □','3/4 ÷ 1/2 = □'];
  if(q.figure)item.figure=q.figure;
  if(q.results)item.results=q.results;
  if(q.notes)item.notes=q.notes;
  item.kind=q.options?'select':q.type==='填空题'?'blank':q.id;
  return item;
 }
 function store(q){
  if(q.done||q.gap||q.outside)return;
  q.chosen=false;
  if(q.review){
   if(!isPending(q.id))pendingBook(asBook(q));
   q.done='待审核';
   if(q.id==='u6'&&typeof rememberSample==='function')rememberSample('待审核');
  }else{
   q.done=isInBook(q.id)?'原来已有':'已收录';
   addBook(asBook(q));
  }
 }
 function start(key){
  const group=['needsFigure','supplement'].includes(key)?'rope':['mixture','receipt'].includes(key)?'summary':key==='blanks'?'blanks':'multi';
  const paper=photos[group]||worksheet(group);
  u={group,paper,rows:questions(group),at:-1,edit:-1,target:-1,step:'list',note:'',scroll:0};
  if(['photo','picked','cameraDenied','tooLarge','uploadTimeout'].includes(key)){
   u.step='picker';
   if(['picked','uploadTimeout'].includes(key))u.preview=paper;
   u.error=({cameraDenied:'相机没有打开。请允许使用相机，或改用图片。',tooLarge:'照片超过 8 MB，请压缩、重拍或重新选择。',uploadTimeout:'上传超时，照片还在这里。请重新上传。'})[key];
   u.uploadRetry=key==='uploadTimeout';
  }
  if(key==='choose'||key==='unknownCommit'){u.at=1;u.rows[1].chosen=true}
  if(key==='unknownCommit')u.query='commit';
  if(key==='recognitionTimeout'){u.rows=[];u.query='recognition'}
  if(key==='changed'){u.rows[0].chosen=true;u.rows[1].notice='第 2 题的数字已更新，请重新核对后勾选。';u.at=1}
  if(key==='expired'){store(u.rows[0]);u.expired=true}
  if(key==='noMatch')u.rows=[];
  if(group==='summary')addBook(asBook(u.rows[1]));
  if(key==='receipt'){
   u.rows.slice(0,3).forEach(store);
  }
  if(key==='edit'){u.rows[1].stem=u.rows[1].stem.replace('12','17');u.rows[0].chosen=true;edit(1)}
  if(key==='crop'){u.rows.pop();u.rows[0].chosen=true;crop(-1)}
  if(group==='rope'){u.rows[0].gap=true;u.at=0;if(key==='supplement'){u.target=0;u.step='picker';u.preview=paper}}
  draw(key==='crop'?'area':key==='edit'?'field':null);
 }
 function picker(){
  const supplement=u.target>=0;
  const title=supplement?'给第 '+(u.target+1)+' 题补图':'添加错题';
  const image=u.shooting?photos[u.group]:u.preview;
  return `<div class="up-picker panel">
    <div class="line"><h2>${title}</h2><span class="far">第一单元　分数除法</span></div>
    <div class="up-drop">
     ${image?`<div class="up-picture">${u.shooting?`<img src="${image.src}" alt="模拟相机取景">`:button('zoom',`<img src="${image.src}" alt="本机照片，点按放大">`,'up-open')}</div>`:icon('image',62)}
     <h3>${u.shooting?'对准题目，别漏掉小问和配图':supplement?'拍清缺少的部分和原题条件':image?'题目和配图都拍全了吗？':'一张照片可以拍多道题'}</h3>
     <p>${u.shooting?'相机预览使用演示照片。':'请先裁去姓名、学校和批注。只收录你勾选的原题。'}</p>
     <small>JPG 或 PNG，每张不超过 8 MB 和 2400 万像素。</small>
    </div>
    ${u.error?`<p class="up-err" role="alert">${u.error}</p>`:''}
    <div class="up-row">
     ${u.shooting?button('uncam','取消拍照')+button('capture',icon('camera')+'拍下照片','action primary'):button('cancel',supplement?'取消补图':'取消','link',u.wait)+
      button('cam',icon('camera')+(image?'重拍':'拍照'),image?'action':'action primary',u.wait)+
      button('files',icon('image')+(image?'重新选图':'选择图片'),'action',u.wait)+
      (image?button('start',u.wait|| (u.uploadRetry?'重新上传':supplement?'使用补图':'开始识别'),'action primary',u.wait||N.offline):'')}
    </div>
    <input id="upFile" type="file" accept="image/jpeg,image/png" hidden>
   </div>`;
 }

 function edit(i){
  const q=u.rows[i];
  u.at=u.edit=i;
  u.fields=[...(q.stem?[['题干',q.stem]]:[]),['设问',q.ask],...(q.options||[]).map((x,i)=>['选项 '+String.fromCharCode(65+i),x])]
   .map(([label,text])=>({label,text,initial:text}));
 }
 function checkEdits(){
  return u.fields.map(x=>{
   if(!x.text.trim())return x.label+'不能为空。';
   if(x.text.includes('{{')||x.text.split('＿').length!==x.initial.split('＿').length)return x.label+'要保留原有的 '+(x.initial.split('＿').length-1)+' 个空位「＿」。';
   return '';
  }).find(Boolean);
 }
 const canSave=()=>!checkEdits()&&u.fields.some(x=>x.text.trim()!==x.initial)&&!N.offline&&!u.wait;
 function editView(i){
  return `<h3>更正第 ${i+1} 题</h3><p>按原图修改文字、数字或公式。保留原来的空位，不用填写答案。</p>
   ${u.fields.map((x,k)=>`<label class="up-field">${x.label}<textarea rows="${x.text.length>22?2:1}" maxlength="4000" data-field="${k}" ${u.wait?'disabled':''}>${esc(x.text)}</textarea></label>`).join('')}
   <p id="upWarning" role="alert">${checkEdits()||''}</p>`;
 }
 function card(q,i){
  const warning=q.gap?'缺少标有长度的线段图。请补上完整配图。':q.outside?'这道角度题超出当前课程范围，暂不收录。':q.review?'需要确认课程归属。通过审核后再收录。':'';
  const lock=blocked()||q.done||q.outside||q.gap;
  return `<article class="up-card ${q.chosen?'up-check':''}" id="upRow${i}">
   <label>
    <input type="checkbox" data-pick="${i}" aria-label="勾选第 ${i+1} 题" ${q.chosen?'checked':''} ${lock?'disabled':''}>
    <b>第 ${i+1} 题</b><span class="up-type">${q.type||'解答题'}</span>
    ${q.done?`<b class="up-state far">${q.done}</b>`:''}
    <span class="up-prompt">${math((q.stem||'')+q.ask)}${(q.options||[]).map((x,j)=>`<span>${String.fromCharCode(65+j)}. ${math(x)}</span>`).join('')}</span>
    ${!q.gap&&q.figure?q.figure:''}
   </label>
   ${!q.done&&warning?`<p class="up-warning">${warning}</p>`:''}
   ${!q.done&&q.notice?`<p class="up-note">${q.notice}</p>`:''}
   <div class="up-row">
    ${button('locate:'+i,icon('scan')+'对照原图','link',u.wait)}
    ${q.done||u.expired?'':button('edit:'+i,icon('pencil-line')+'更正','link far',blocked())+
      button('crop:'+i,'重新框选','link',blocked())+button('supplement:'+i,'补图','link',blocked())}
   </div>
  </article>`;
 }
 function boxStyle([l,t,r,b]){return `left:${l}%;top:${t}%;width:${r-l}%;height:${b-t}%`}
 function imageArea(){
  const crop=u.step==='crop',photo=u.paper,box=crop?u.box:u.rows[u.at]?.box;
  return `<section class="up-original">
   <div class="up-row"><h3>${u.paper.added?'补图':'原图'}</h3>
     ${button('zoom',icon('expand')+'放大','link',u.wait)}
     ${crop||u.expired||u.edit>=0?'':button('crop:-1',icon('scan')+'框选补识别','link far',blocked())+button('retake',icon('camera')+'重拍','link',u.wait||u.query)}
   </div>
   <div class="up-stage">
    <div id="upImage" style="--ratio:${photo.ratio}" ${crop?'tabindex="0" role="group" aria-label="框选题目，用方向键移动，Shift 加方向键调大小"':''}>
     <img src="${photo.src}" alt="核对照片" draggable="false">
     ${box?`<i class="up-region" style="${boxStyle(box)}"></i>`:''}
    </div>
   </div>
  </section>`;
 }
 function summary(){
  const list=['已收录','原来已有','待审核','已撤回','超出范围'].map(label=>{
   const n=u.rows.filter(q=>q.done===label||label==='超出范围'&&q.outside).length;
   return n?label+' '+n+' 题':'';
  });
  return list.filter(Boolean).join('，');
 }
 function footer(){
  const primary=(id,label,off=false)=>button(id,u.wait||label,'action primary',off||u.wait||N.offline);
  const n=selected().length, pending=selected().filter(q=>q.review).length;
  if(u.step==='crop')return `<span id="upCropError" role="alert">${u.cropError||''}</span>${button('back','取消框选','link far',u.wait)}${primary('rescan','重新识别',u.cropError)}`;
  if(u.edit>=0)return button('back','取消更正','link far',u.wait)+primary('save','保存更正',!canSave());
  if(u.expired)return '<span>这次识别已过期。已提交的题仍会保留。</span>'+button('cancel','完成','link far')+button('retake','重新选图','action primary');
  if(u.query)return '<span role="status">'+(u.query==='recognition'?'没能读到识别进度，请再查一次。':'还不确定是否已收录，请先查进度。')+'</span>'+button('cancel','关闭','link far',u.wait)+primary('check','查询进度');
  const done=u.rows.some(q=>q.done),finished=done&&!u.rows.some(q=>!q.done&&!q.outside);
  if(finished)return `<span role="status">${summary()}</span><div class="up-row far">${u.rows.some(q=>q.done==='待审核')?button('progress','收录进度','action'):''}${button('backToBook','回错题本','action primary')}</div>`;
  return `<div class="up-count" role="status">${done?`<span>${summary()}</span>`:''}
     <b>已选 ${n} 题${pending?'，其中 '+pending+' 题需审核':''}</b></div>
    ${u.rows.some(q=>q.done==='待审核')?button('progress','收录进度','action',u.wait):''}
    ${button('cancel',done?'完成':'取消','link far',u.wait)}
    ${primary('commit',pending&&pending===n?'提交审核':'确认收录',!n)}`;
 }
 function review(){
  const region=u.step==='crop',editing=u.edit>=0;
  const title=region?(u.target>=0?'重新框选第 '+(u.target+1)+' 题':'框选补识别'):'核对题目';
  const message=region?'框住一道题，包括小问和必要的配图。':u.paper.local?'本地演示仅预览所选图片，识别内容使用固定样例。':'只勾选你做错的题。原来的作答和批注不会收录。';
  return `<div class="up-screen ${region?'up-cropping':''}">
   <div class="up-title"><h2>${title}</h2><span>${message}</span></div>
   <div class="up-panel panel">${imageArea()}
    ${region?`<p class="up-hint">拖动重新框选。也可用方向键移动，按住 Shift 加方向键调整大小。</p>`:
    `<section class="up-list">${editing?`<div class="up-rows">${editView(u.edit)}</div>`:`<h3>识别出 ${u.rows.length} 道题</h3>
     <div class="up-rows">${u.rows.map(card).join('')||`<p class="up-warning">${u.query?'正在等待识别结果。':'没有识别出完整题目。请框选一道题重新识别，或重新拍照。'}</p>`}</div>`}</section>`}
   </div>
   <div class="up-foot up-row">${footer()}</div>
  </div>`;
 }
 function overlay(){
  const zoom=u.dialog==='zoom',retake=u.dialog==='retake';
  const title=zoom?'查看原图':retake?'重新选择照片吗？':'要离开核对吗？';
  const info=u.query==='commit'?'收录结果还没确认。离开后请先核对错题本和收录进度。':'未提交的题和修改将丢失。已提交的题不会受影响。';
  return `<div class="up-shade"><div class="panel up-dialog ${zoom?'up-large':''}" role="dialog" aria-labelledby="upDialogTitle" aria-modal="true">
   <div class="up-row"><h3 id="upDialogTitle">${title}</h3>${zoom?button('dismiss','返回核对','action far'):''}</div>
   ${zoom?`<div class="up-zoom"><img src="${(u.preview||u.paper).src}" alt="放大照片"></div>`:
    `<p>${info}</p><div class="up-row">${button('discard',retake?'重新选图':'确认离开','link far')+button('dismiss','继续核对','action primary')}</div>`}
   </div></div>`;
 }
 const find=k=>document.querySelector('#upBoard [data-up="'+k+'"]');
 function draw(focus){
  const last=document.activeElement,field=last.dataset.field;
  const position=field!=null?[last.selectionStart,last.selectionEnd]:null;
  if(active()&&last.dataset.up&&focus==null)focus=last.dataset.up;
  byId('body').innerHTML=`<div id="upBoard"><div class="up-surface" ${u.dialog?'inert':''}>${u.step==='picker'?picker():review()}</div>${u.dialog?overlay():''}</div>`;
  const list=document.querySelector('#upBoard .up-rows');
  if(list&&u.edit<0)list.scrollTop=u.scroll;
  const desired=u.dialog?find('dismiss'):focus==='area'?byId('upImage'):focus==='field'||position?document.querySelector('[data-field="'+(field||0)+'"]'):find(focus);
  if(desired&&!desired.disabled){desired.focus({preventScroll:true});if(position&&desired.setSelectionRange)desired.setSelectionRange(...position)}
  if(u.dialog==='zoom'&&u.at>=0&&!u.preview){
   const area=document.querySelector('.up-zoom'),img=area.querySelector('img'),at=u.rows[u.at]?.box[1]||0;
   const scroll=()=>{area.scrollTop=at/100*img.height};
   if(img.complete)scroll();else img.onload=scroll;
  }

 }

 function delayed(label,fn){
  const current=u;
  u.wait=label;
  draw();
  setTimeout(()=>{
   if(!active()||u!==current)return;
   u.wait='';
   fn();
  },480);
 }
 function pointAt(i){
  u.at=i;
  const row=byId('upRow'+i);
  if(!row)return;
  const list=row.parentNode;
  list.scrollTop+=row.getBoundingClientRect().top-list.getBoundingClientRect().top-4;
 }
 function resetPicker(){
  start('photo');find('cam').focus();
 }
 function leave(){
  if(u.wait)return;
  if(u.dialog){u.dialog='';draw(u.trigger);return}
  if(u.step==='crop'||u.edit>=0||u.step==='picker'&&u.target>=0){
   const field=u.edit>=0?'edit:':u.step==='picker'?'supplement:':'crop:';
   const i=u.edit>=0?u.edit:u.target;
   u.edit=u.target=-1;u.step='list';u.preview=null;u.error=null;u.shooting=false;u.uploadRetry=false;
   draw(field+i);return;
  }
  if(u.step==='picker'||u.expired||(!u.query&&!u.rows.some(r=>!r.outside&&!r.done))){goBook();return}
  u.dialog='cancel';draw();
 }
 function crop(i){
  u.step='crop';u.target=i;u.cropError='';
  u.box=(i<0?questions(u.group).find(q=>!u.rows.some(r=>r.id===q.id))?.box:u.rows[i].box)?.slice()||[8,10,92,86];
 }
 function scanBox(){
  const [l,t,r,b]=u.box;
  const matches=questions(u.group).filter(q=>l<=q.area[0]&&t<=q.area[1]&&r>=q.area[2]&&b>=q.area[3]);
  const q=matches[0],i=u.target;
  let error='';
  if(!q)error='没框到完整题目，请把条件、小问和配图都框进去。';
  else if(matches.length>1)error='框住了多道题。请一次只框一道。';
  else if(i>=0&&q.id!==(u.rows[i].origin||u.rows[i].id))error='这里是另一道题，请框选当前题目。';
  else if(i<0&&u.rows.some(row=>row.id===q.id))error='这道题已识别，试试选它的「重新框选」。';
  if(error){byId('upCropError').textContent=error;return}
  delayed('正在识别…',()=>{
   q.notice='已经重新识别，请核对后勾选。';
   if(i>=0)u.rows[i]=q;else u.rows.push(q);
   u.at=i>=0?i:u.rows.length-1;u.target=-1;u.step='list';
   draw();pointAt(u.at);
  });
 }
 const shape=q=>JSON.stringify([q.stem,q.ask,q.options]);
 function save(){
  if(!canSave())return;
  const q=u.rows[u.edit];
  const fields=u.fields.map(x=>x.text.trim()),ref=questions(u.group).find(x=>x.id===(q.origin||q.id));
  if(q.stem)q.stem=fields.shift();
  q.ask=fields.shift();
  if(q.options)q.options=fields;
  q.chosen=false;
  if(shape(ref)===shape(q))Object.assign(q,ref,{review:ref.review});
  else{
   q.origin=ref.id;q.review=!q.outside;
   q.id=q.origin+'-'+shape(q).split('').reduce((n,c)=>(n*31+c.charCodeAt(0))>>>0,0);
   delete q.results;delete q.notes;
  }
  q.notice='已按新题目核对课程范围，请再次勾选。';
  const i=u.edit;u.edit=-1;draw('edit:'+i);pointAt(i);
 }
 function finish(){
  const chosen=selected();
  if(!chosen.length)return;
  delayed('正在确认…',()=>{
   if(N.offline){u.query='commit';draw();return}
   chosen.forEach(store);u.query='';draw();pointAt(u.rows.indexOf(chosen[0]));
  });
 }
 function startScan(){
  if(!u.preview)return;
  delayed(u.uploadRetry?'正在上传…':'正在识别…',()=>{
   if(N.offline){u.uploadRetry=true;u.error='上传未完成，请联网后再试。';draw();return}
   const image=u.preview,i=u.target;
   u.paper=image;u.step='list';u.preview=null;u.error=null;u.target=-1;u.uploadRetry=false;
   if(i<0)u.rows=questions(u.group);
   else{
    const r=u.rows[i];
    r.chosen=false;r.gap=false;r.notice='补图已识别，请重新核对题目和配图。';
    u.at=i;
   }
   draw();if(i>=0)pointAt(i);
  });
 }
 function click(key){
  if(u.wait)return;
  const [name,k]=key.split(':'),i=+k;
  u.trigger=name==='dismiss'?u.trigger:key;u.read=null;
  if(name==='cancel'||name==='back'||name==='dismiss')return leave();
  if(name==='backToBook')return goBook(u.rows.find(q=>q.done==='已收录')?.id);
  if(name==='zoom')u.dialog='zoom';
  if(name==='retake'){
   if(u.expired||!u.rows.some(r=>!r.done&&!r.outside))return resetPicker();
   u.dialog='retake';
  }
  if(name==='discard')return u.dialog==='retake'?resetPicker():goBook();
  if(name==='files')return byId('upFile').click();
  if(name==='cam'){u.error='';u.shooting=true}
  if(name==='uncam')u.shooting=false;
  if(name==='capture'){u.shooting=false;u.preview=photos[u.group]||worksheet(u.group);u.uploadRetry=false}
  if(name==='start')return startScan();
  if(name==='edit'){edit(i);draw('field');return}
  if(name==='save')return save();
  if(name==='crop'){crop(i);draw('area');return}
  if(name==='rescan')return scanBox();
  if(name==='supplement'){u.step='picker';u.target=i;u.preview=null;u.at=i}
  if(name==='locate')u.at=i;
  if(name==='check'){
   if(u.query==='commit')return finish();
   return delayed('正在查询…',()=>{if(!N.offline){u.rows=questions(u.group);u.query=''}draw()});
  }
  if(name==='commit'&&!blocked())return finish();
  if(name==='progress'){
   if(!u.rows.some(q=>!q.done&&!q.outside))goBook();
   N.filter='all';N.scroll=0;N.shown=20;N.msg='';N.expanded='';N.progressError=N.offline;
   return showProgress();
  }
  draw(({cam:'capture',uncam:'cam',capture:'start',supplement:'cam'})[name]||key);
 }
 function updateBox(box){
  const [l,t,r,b]=box;
  u.box=box;u.cropError=r-l<8||b-t<5?'框太小了，请框住完整题目。':'';
  byId('upCropError').textContent=u.cropError;
  find('rescan').disabled=!!(u.cropError||N.offline||u.wait);
  byId('upImage').querySelector('i').style.cssText=boxStyle(box);
 }
 const clamp=(v,max=100)=>Math.min(max,Math.max(0,v));
 function pointer(e){
  const photo=byId('upImage');
  if(!active()||u.dialog||u.step!=='crop'||u.wait||!photo?.contains(e.target)||!e.isPrimary)return;
  const bounds=photo.getBoundingClientRect();
  const x=clamp((e.clientX-bounds.left)*100/bounds.width),y=clamp((e.clientY-bounds.top)*100/bounds.height);
  if(e.type==='pointerdown'){
   if(e.button!==0)return;
   photo.focus({preventScroll:true});photo.setPointerCapture(e.pointerId);u.drag={x,y,box:u.box};return;
  }
  if(!u.drag)return;
  const a=u.drag;
  updateBox(e.type==='pointercancel'?a.box:[Math.min(x,a.x),Math.min(y,a.y),Math.max(x,a.x),Math.max(y,a.y)]);
  if(e.type!=='pointermove')u.drag=null;
 }
 for(const evt of ['pointerdown','pointermove','pointerup','pointercancel'])document.addEventListener(evt,pointer);
 document.addEventListener('keydown',e=>{
  if(!active()||layer||e.target.closest('#bench'))return;
  if(e.key==='Escape'){e.preventDefault();leave();return}
  if(u.dialog&&e.key==='Tab'){
   e.preventDefault();const buttons=Array.from(document.querySelectorAll('.up-dialog button'));
   buttons[(buttons.indexOf(e.target)+(e.shiftKey?-1:1)+buttons.length)%buttons.length].focus();return;
  }
  if(e.target.id!=='upImage'||u.step!=='crop'||u.wait||!e.key.startsWith('Arrow'))return;
  e.preventDefault();
  const [l,t,r,b]=u.box,dx=(e.key==='ArrowRight')-(e.key==='ArrowLeft'),dy=(e.key==='ArrowDown')-(e.key==='ArrowUp');
  const a=clamp(l+dx,100-(r-l)),c=clamp(t+dy,100-(b-t));
  updateBox(e.shiftKey?[l,t,Math.max(l+1,clamp(r+dx)),Math.max(t+1,clamp(b+dy))]:[a,c,a+r-l,c+b-t]);
 });
 document.addEventListener('click',e=>{
  const target=e.target.closest('[data-up]');
  if(!target||!active()||target.disabled)return;
  click(target.dataset.up);
 });
 document.addEventListener('scroll',e=>{
  if(active()&&e.target.classList?.contains('up-rows')&&u.edit<0)u.scroll=e.target.scrollTop;
 },true);
 document.addEventListener('input',e=>{
  if(!active()||!e.target.matches('#upBoard [data-field]'))return;
  u.fields[e.target.dataset.field].text=e.target.value;
  byId('upWarning').textContent=checkEdits()||'';
  find('save').disabled=!canSave();
 });
 document.addEventListener('change',async e=>{
  if(!active()||!e.target.closest('#upBoard'))return;
  if(e.target.matches('[data-pick]')){
   const q=u.rows[e.target.dataset.pick];
   q.chosen=e.target.checked;
   e.target.closest('article').classList.toggle('up-check',q.chosen);
   document.querySelector('.up-foot').innerHTML=footer();return;
  }
  if(e.target.id!=='upFile')return;
  const file=e.target.files[0];
  if(!file)return;
  const current=u,token=Symbol();u.read=token;
  let err='';
  if(!['image/jpeg','image/png'].includes(file.type)||!file.size)err='请选择完整的 JPG 或 PNG 图片。';
  else if(file.size>8*1024*1024)err='照片超过 8 MB，请压缩、重拍或重新选择。';
  else{
   const reader=new FileReader();
   try{
    const img=new Image();
    img.src=await new Promise((resolve,reject)=>{reader.onload=()=>resolve(reader.result);reader.onerror=reject;reader.readAsDataURL(file)});
    await img.decode();
    if(!active()||u!==current||u.read!==token)return;
    if(img.naturalWidth*img.naturalHeight>24000000)err='照片超过 2400 万像素，请缩小后重新选择。';
    else{u.preview={src:img.src,ratio:img.naturalWidth/img.naturalHeight,local:true};u.uploadRetry=false}
   }catch{err='图片无法打开，请重新选择。'}
  }
  if(!active()||u!==current||u.read!==token)return;
  u.error=err+(err&&u.preview?' 当前仍是上一张照片。':'');draw(err?'files':'start');
 });
 function withdrawn(id){
  const q=u.rows.find(row=>row.id===id);
  if(q)q.done='已撤回';
  draw();
  lastFocus=find('progress')||find('cancel');
 }
 return {cases,start,draw:()=>draw(),leave,withdrawn,reviewItem:id=>({id,q:asBook(u.rows.find(q=>q.id===id)),status:'pending',date:'今天'}),inBatch:id=>u.rows.some(q=>q.id===id&&q.done)};
})();

