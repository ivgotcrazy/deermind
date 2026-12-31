// 小问使用自己的作答项。上传与画线均保留在原题内，关闭预览不写入作答。
const mediaCases={
 drawing:['S28 · 在图上分一分','放大题图。两问分别画线，试试撤销、清除、取消和保存。整题交出后看原图。'],
 drawBlank:['S28 · 在白纸上画','没有作答底图时用白纸，也可以拍下纸上的做法。'],
 needPic:['S28 · 必要题图缺失','先写一部分作答。题图暂时打不开时不能提交，重新加载后继续。'],
 helpPic:['S28 · 辅助图没打开','文字已经给出完整条件，图没打开也能提交。'],
 camera:['S29 · 模拟拍照','这是本地模拟。允许拍照，拍下后重拍，选择回答的范围，或改为传图。'],
 cameraBlocked:['S29 · 相机权限被拒绝','点拍照，改用传图，核对文字仍在。'],
 cameraMissing:['S29 · 设备无摄像头','点拍照，选择本机图片或走查样图。'],
 uploadRetry:['S29 · 照片上传失败','第一张照片会上传失败。放大本页预览，再重试，同一张照片不会多一份。'],
 uploadSlow:['S29 · 上传时取消','添加照片后有几秒可以取消上传。取消后重新添加，其他答案仍在。'],
 shared:['S30 · 两问共用照片','先从第 2 问移除，再复用第 1 问的照片。调整范围后核对填了几问。'],
 photoMissing:['S30 · 已上传照片暂时打不开','已上传的范围保留。点重新加载查看原图，交出后仍可放大。'],
 photoOnly:['S30 · 只用照片作答','本题只用一张照片回答两问。提交后看原答，照片可查，不能改写。']
};
const mpKeys=part=>part.fields.map(f=>f.key);
const mpMatches=(photo,part)=>mpKeys(part).some(k=>photo.keys.includes(k));
function setupMedia(c,key){
 c.photos=[];c.ink={};
 if(['drawing','drawBlank','needPic','helpPic'].includes(key)){
   c.picture=key;
   c.missing=key==='needPic'||key==='helpPic';
   const free=key==='drawBlank';
   c.def={title:'平分涂色的纸',type:'解答题',
    stem:free||key==='helpPic'?'一张纸平均分成 5 格，涂了其中 4 格。':'一张纸平均分成 5 格，蓝色是涂色部分。',
    parts:[2,4].map((n,i)=>({text:'把涂色部分平均分给 '+n+' 人，每人分到整张纸的几分之几？可以画一画或写一写。',
     fields:[{key:'d'+(i+1),label:'回答',kind:'text'}],
     note:'把涂色的 4 格平均分给 '+n+' 人，每人分到 '+(4/n)+' 格，占整张纸的 '+(4/n)+'/5。'}))};
 }
 if(c.turn>1){c.missing=false;return}
 if(['shared','photoOnly','photoMissing'].includes(key)){
   c.photos.push({src:mpExample(c),keys:c.def.parts.flatMap(mpKeys),state:'ready',missing:key==='photoMissing'});
 }
 if(key==='uploadRetry')c.failOnce=true;
 if(key==='uploadSlow')c.slowOnce=true;
 if(key==='cameraBlocked'||key==='cameraMissing')c.camera=key;
}
function mediaCovered(c,key){
 return !!c.ink[key]?.length||c.photos.some(p=>p.state==='ready'&&p.keys.includes(key));
}
function mediaBlock(c){
 if(c.missing&&c.picture==='needPic')return '先重新加载题图，看清涂色部分后再交。';
 if(c.photos.some(p=>p.state==='failed'))return '还有照片没上传，请重试或移除后再交。';
 if(c.photos.some(p=>p.state==='uploading'))return '照片正在上传，请等上传完成后再交。';
 return '';
}
function mpDrawing(blank,lines=[]){
 return `<svg viewBox="0 0 400 140" role="img" aria-label="${blank?'白纸':'一张纸分成五格，前四格涂蓝'}${lines.length?'，有你的笔迹':''}">
 <rect width="400" height="140" fill="white"/>
 ${blank?'':'<rect x="20" y="20" width="288" height="100" fill="#aed2ff"/><path d="M20 20h360v100H20zM92 20v100M164 20v100M236 20v100M308 20v100" stroke="#345596" stroke-width="1.8" fill="none"/>'}
 <g stroke="#087360" stroke-width="3" stroke-linejoin="round" stroke-linecap="round" fill="none">${lines.map(v=>`<polyline points="${v}"/>`).join('')}</g></svg>`;
}
function mediaStem(c,read){
 if(!c.picture||c.picture==='drawBlank')return '';
 const needed=c.picture==='needPic';
 const ui=c.missing?info(needed?'题图暂时打不开':'辅助图暂时打不开',needed?'作答需要这张图，写下的内容仍在。':'题目里有全部条件，可以继续作答。','mpReload','重新加载',!needed):
  control('mpZoom',mpDrawing(false)+'<span>'+icon('zoom-in',18)+'放大题图</span>','mp-figure');
 return `<div data-mp-turn="${c.turn}">${ui}</div>`;
}
function mediaFigure(c,part,i,read){
 if(!c.picture||c.missing)return '';
 const lines=c.ink[mpKeys(part)[0]];
 if(!lines?.length)return '';
 return `<div data-mp-turn="${c.turn}">${control('mpZoom:'+i,mpDrawing(c.picture==='drawBlank',lines)+'<span>'+icon('zoom-in',18)+'查看我的图</span>','mp-figure')}</div>`;
}
function mpLabels(c,keys){
 return c.def.parts.flatMap((part,i)=>part.fields.filter(f=>keys.includes(f.key)).map(f=>{
   const prefix=c.def.parts.length>1?'第 '+(i+1)+' 问':'';
   return prefix&&part.fields.length===1?prefix:prefix+(prefix?' · ':'')+esc(f.label);
 })).join('、');
}
function mediaPanel(c,part,i,read){
 const rows=c.photos.map((p,n)=>{
   if(!mpMatches(p,part))return '';
   const id=':'+i+':'+n,ready=p.state==='ready',busy=p.state==='uploading';
   const image=p.missing?'':control('mpPhoto'+id,`<img src="${p.src}" alt="放大作答照片 ${n+1}">`,'mp-thumb');
   const status=p.missing?'照片已上传，暂时打不开':ready?'已上传':busy?'正在上传…':'上传失败，仍可在本页预览';
   const actions=(p.missing?control('mpLoad'+id,'重新加载','link',offlineNow):'')+
    (read?'':busy?control('mpStop'+id,'取消上传'):(
     ready?control('mpRange'+id,'调整范围'):control('mpRetry'+id,'重试上传','link',offlineNow))+
     control('mpRemove'+id,c.def.parts.length>1?'从本问移除':'移除'));
   return `<div class="mp-item" data-ready="${ready}">${image}<div class="mp-detail">照片 ${n+1} · ${mpLabels(c,p.keys)}<small role="status">${status}</small></div>${actions?'<div class="mp-actions">'+actions+'</div>':''}</div>`;
 }).join('');
 const tools=read?'':itemMathButton(part)+(c.picture&&!c.missing?control('mpInk:'+i,icon('pencil-line',18)+(c.ink[mpKeys(part)[0]]?'修改笔迹':c.picture==='drawBlank'?'在白纸上画':'图上作答')):'')+
  (c.photos.length<6?control('mpCamera:'+i,icon('camera',18)+'拍照')+control('mpFile:'+i,icon('image',18)+'传图'):'<small>最多添加 6 张照片</small>')+
  (c.photos.some(p=>p.state==='ready'&&!p.missing&&!mpMatches(p,part))?control('mpReuse:'+i,'复用照片'):'');
 return !rows&&!tools?'':`<div data-mp-turn="${c.turn}" class="mp-panel">${rows}${tools?'<div class="mp-tools">'+tools+'</div>':''}</div>`;
}


let mpDraft;
const mpCancel=()=>control('dismiss','取消');
const mpPrimary=(cmd,label,disabled=false)=>control(cmd,label,'action primary',disabled);
function mpExample(c){
 const shared=['shared','photoMissing','photoOnly'].includes(c.kind);
 const words=shared?['①  150 ÷ 15/16 = 160（厘米）','②  160 ÷ 8/9 = 180（厘米）']:['①  我的算式和答案','②  我的解题过程'];
 const rules=Array.from({length:7},(_,i)=>`<path d="M0 ${36+i*42}H640" stroke="#a4c0dd"/>`).join('');
 return 'data:image/svg+xml;charset=utf-8,'+encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 316"><rect width="640" height="316" fill="#fffcf0"/>${rules}<path d="M40 0V316" stroke="#e9a8a8"/>
 <g transform="rotate(-1 330 148)" font-family="KaiTi,Microsoft YaHei,sans-serif" font-size="33" fill="#263e63"><text x="67" y="112">${words[0]}</text><text x="67" y="198">${words[1]}</text></g><text x="488" y="276" fill="#546380" font-size="23">作答样图</text></svg>`);
}
function mpScope(){
 const {c,src,keys,snap,photo}=mpDraft;
 const labels=c.def.parts.flatMap(p=>p.fields.map(f=>`<label><input type="checkbox" data-coverage="${f.key}" ${keys.includes(f.key)?'checked':''}>${mpLabels(c,[f.key])}</label>`)).join('');
 showLayer('这张照片回答了哪些内容？',
  `<img class="mp-preview" alt="作答照片预览" src="${src}"><div class="mp-choices" role="group" aria-label="照片作答范围">${labels}</div>
  <div class="actions">${mpCancel()}${snap?control('mpRetake','重拍','action'):''}${mpPrimary('mpUse',photo?'保存范围':'使用照片')}</div>`,'mp-layer');
}
function mpFileDialog(){
 showLayer('传图作答',`<p>请选择 JPG 或 PNG 图片，每张最多 32 MB。</p>
 <label class="mp-picker">${icon('image',22)}从这台设备选择照片<input type="file" id="mpPick" aria-label="选择照片" accept="image/png,image/jpeg"></label>
 <div role="status" id="mpErr"></div><small>样板只在本页预览图片，不会传到服务器。</small>
 <div class="actions">${mpCancel()}${mpPrimary('mpSample','使用样图')}</div>`,'mp-layer');
}
function mediaEdit(el){
 if(el.hasAttribute('data-coverage')){
   $('layer').querySelector('[data-do=mpUse]').disabled=!$('layer').querySelector('[data-coverage]:checked');
   return true;
 }
 if(el.id!=='mpPick')return false;
 const file=el.files?.[0],msg=$('mpErr'),draft=mpDraft;
 if(!file)return true;
 el.value='';
 if(!file.size||file.size>33554432||!['image/jpeg','image/png'].includes(file.type)){
   msg.textContent='请选择不超过 32 MB 的 JPG 或 PNG 图片。';return true;
 }
 const reader=new FileReader();
 msg.textContent='正在打开照片…';el.disabled=true;
 reader.onerror=()=>{msg.textContent='这张照片打不开，请换一张。';el.disabled=false};
 reader.onload=async()=>{
   const img=new Image();img.src=reader.result;
   try{await img.decode()}catch{reader.onerror();return}
   if(el.isConnected&&mpDraft===draft){draft.src=reader.result;mpScope()}
 };
 reader.readAsDataURL(file);
 return true;
}
function mpCameraAccess(){
 const fallback=control('mpAlternate','改用传图','action');
 const error=mpDraft.c.camera;
 if(error){
   const title=error==='cameraBlocked'?'没有获得拍照权限':'这台设备没有可用的摄像头';
   showLayer(title,'<p>原来的作答还在，可以从设备选择照片。</p><div class="actions">'+mpCancel()+fallback+'</div>','mp-layer');return;
 }
 showLayer('用相机拍下作答','<p>把这道题的作答放在取景框里，尽量避开姓名和人脸。</p><small>模拟授权和取景，不会打开真实摄像头。</small><div class="actions">'+mpCancel()+fallback+mpPrimary('mpAllow','允许拍照')+'</div>','mp-layer');
}
function mpFinder(){
 showLayer('请把作答拍清楚',`<div class="mp-camera"><img alt="模拟取景" src="${mpExample(mpDraft.c)}"></div><small>模拟取景 · 和纸面保持平行</small><div class="actions">${mpCancel()}${mpPrimary('mpSnap',icon('camera',18)+'拍下')}</div>`,'mp-layer');
}
function mpInkDialog(){
 const {c,i,lines}=mpDraft;
 const title='第 '+(i+1)+' 问 · '+(c.picture==='drawBlank'?'在白纸上画':'图上作答');
 showLayer(title,`<p>${esc(c.def.parts[i].text)}</p>
  <div id="mpBoard">${mpDrawing(c.picture==='drawBlank',lines)}</div>
  <div class="actions">${control('mpUndo',icon('rotate-ccw',18)+'撤销','link',!lines.length)}
  ${control('mpClear','清除笔迹','link',!lines.length)}<span class="far"></span>${mpCancel()}${mpPrimary('mpKeep','保存笔迹',!lines.length&&!mpDraft.original)}</div>`,'wide mp-layer');
 const svg=$('mpBoard').querySelector('svg');
 svg.addEventListener('touchstart',e=>e.preventDefault(),{passive:false});
 let active=null,line;
 const point=e=>{
   const pt=new DOMPoint(e.clientX,e.clientY).matrixTransform(svg.getScreenCTM().inverse());
   const pair=Math.round(Math.max(0,Math.min(400,pt.x)))+','+Math.round(Math.max(0,Math.min(140,pt.y)));
   if(line.at(-1)!==pair){line.push(pair);active.setAttribute('points',line.join(' '))}
 };
 svg.onpointerdown=e=>{
   if(!e.isPrimary||e.button!==0||active)return;
   svg.setPointerCapture(e.pointerId);line=[];
   active=document.createElementNS('http://www.w3.org/2000/svg','polyline');
   svg.querySelector('g').append(active);point(e);
 };
 svg.onpointermove=e=>{if(active&&svg.hasPointerCapture(e.pointerId))point(e)};
 svg.onpointerup=e=>{
   if(!active||!svg.hasPointerCapture(e.pointerId))return;
   point(e);
   if(line.length>1){
     lines.push(line.join(' '));
     for(const id of ['mpUndo','mpClear','mpKeep'])$('layer').querySelector('[data-do='+id+']').disabled=false;
   }else active.remove();
   active=null;
 };
 svg.onlostpointercapture=()=>{active?.remove();active=null};
}
function mpRefresh(c,i,button){
 if(c!==currentRoom().card||!$('feed'))return;
 refreshPractice();
 if(button){
   const panel=document.querySelector(`[data-mp-turn="${c.turn}"] [data-do="mpCamera:${i}"]`)?.closest('.mp-panel');
   const target=panel?.querySelector('[data-do="'+button+'"]')||panel?.querySelector('button');
   target?.focus({preventScroll:true});target?.scrollIntoView({block:'nearest'});
 }
}
function mpUpload(c,p,i){
 const fail=c.failOnce||offlineNow;
 c.failOnce=false;
 const delay=c.slowOnce?4700:480;c.slowOnce=false;
 p.state='uploading';
 mpRefresh(c,i,'mpStop:'+i+':'+c.photos.indexOf(p));
 setTimeout(()=>{
   if(!c.photos.includes(p)||p.state!=='uploading')return;
   p.state=fail||offlineNow?'failed':'ready';
   mpRefresh(c,i);
 },delay);
}


function mediaAction(cmd,arg,extra,el){
 if(!cmd.startsWith('mp'))return false;
 const a=currentRoom(),origin=el.closest('[data-mp-turn]'),turn=origin?.dataset.mpTurn;
 const c=origin?a.turns[+turn]?.item:mpDraft?.c;
 if(!c)return true;
 const i=origin?+arg:mpDraft.i;
 const part=c.def.parts[i],photo=c.photos[+extra];
 if(cmd==='mpReload'){if(!offlineNow){c.missing=false;refreshPractice()}return true}
 if(cmd==='mpLoad'){if(!offlineNow){photo.missing=false;refreshPractice()}return true}
 if(cmd==='mpPhoto'){
   showLayer('作答照片 '+(+extra+1),`<img alt="作答照片" class="mp-preview" src="${photo.src}"><p>${mpLabels(c,photo.keys)}</p>`,'wide mp-layer');return true;
 }
 if(cmd==='mpZoom'){
   const lines=part?c.ink[mpKeys(part)[0]]:undefined;
   showLayer(lines?'第 '+(i+1)+' 问 · 我的图上作答':'题图',`<div class="mp-large">${mpDrawing(c.picture==='drawBlank',lines)}</div>`,'wide mp-layer');return true;
 }
 if(a.card!==c||c.stage!=='open'||a.closed)return true;
 if(origin)mpDraft={c,i,keys:mpKeys(part)};
 const d=mpDraft;
 switch(cmd){
  case 'mpInk':{
    d.key=d.keys[0];d.original=c.ink[d.key];d.lines=[...(d.original||[])];mpInkDialog();break;
  }
  case 'mpUndo':d.lines.pop();mpInkDialog();break;
  case 'mpClear':d.lines=[];mpInkDialog();break;
  case 'mpKeep':
   if(d.lines.length)c.ink[d.key]=d.lines;else delete c.ink[d.key];
   closeLayer();mpRefresh(c,i,'mpInk:'+i);break;
  case 'mpCamera':mpCameraAccess();break;
  case 'mpFile':case 'mpAlternate':mpFileDialog();break;
  case 'mpAllow':case 'mpRetake':mpFinder();break;
  case 'mpSnap':case 'mpSample':d.src=mpExample(c);d.snap=cmd==='mpSnap';mpScope();break;
  case 'mpReuse':
   showLayer('复用哪张照片？',c.photos.map((p,n)=>p.state==='ready'&&!p.missing&&!mpMatches(p,part)?
    control('mpCopy:'+n,`<img alt="" src="${p.src}">照片 ${n+1} · ${mpLabels(c,p.keys)}`,'mp-copy'):'').join('')+mpCancel(),'mp-layer');break;
  case 'mpRange':case 'mpCopy':
   d.photo=cmd==='mpCopy'?c.photos[+arg]:photo;
   d.src=d.photo.src;d.keys=cmd==='mpCopy'?[...d.photo.keys,...d.keys]:d.photo.keys;
   mpScope();break;
  case 'mpUse':{
    const keys=[...$('layer').querySelectorAll('[data-coverage]:checked')].map(input=>input.dataset.coverage);
    if(!keys.length)return true;
    closeLayer();
    if(d.photo){
      d.photo.keys=keys;
      mpRefresh(c,i,'mpRange:'+i+':'+c.photos.indexOf(d.photo));
    }else if(c.photos.length<6){
      const p={keys,src:d.src};c.photos.push(p);
      mpUpload(c,p,c.def.parts.findIndex(t=>mpMatches(p,t)));
    }
    break;
  }
  case 'mpStop':c.photos.splice(+extra,1);mpRefresh(c,i,'mpFile:'+i);break;
  case 'mpRetry':if(!offlineNow)mpUpload(c,photo,i);break;
  case 'mpRemove':
   photo.keys=photo.keys.filter(k=>!d.keys.includes(k));
   if(!photo.keys.length)c.photos.splice(+extra,1);
   mpRefresh(c,i,'mpFile:'+i);break;
 }
 return true;
}

