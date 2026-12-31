// 作答工具只操作当前题。取消选择、画图或拍照不改变原答。
let editPhoto,strokes,activeKey='',fieldSelect;
function math(i){
 const key=currentId()==='blank'?(activeKey||'b1'):current().qs[i].reason?'why':current().qs[i].key;
 const field=$one(`[data-key="${key}"]`);
 const before=field.value;
 fieldSelect=key;
 const numbers=['7','8','9','4','5','6','1','2','3','0','.','⌫'];
 const keys=currentId()==='blank'?numbers:[...numbers,'÷','×','＋','−','/','＝','(',')','＜','＞','%','□'];
 dialog('math','数学键盘',`<label>${field.getAttribute('aria-label')}<textarea rows="2" id="mathValue" inputmode="none" maxlength="${field.maxLength}">${esc(before)}</textarea></label>
 <div class="numpad">${keys.map(k=>btn('symbol:'+k,k,'action')).join('')}</div>`,btn('dismiss','取消','link')+btn('mathDone','写入作答','action primary'),'#mathValue');
 const value=el('mathValue');value.setSelectionRange(field.selectionStart??before.length,field.selectionEnd??before.length);
}
function insertKey(key){
 const v=el('mathValue'),i=v.selectionStart,j=v.selectionEnd;
 if(key==='⌫')v.setRangeText('',i===j?Math.max(0,i-1):i,j,'end');
 else if(v.value.length+i-j<v.maxLength)v.setRangeText(key,i,j,'end');
 v.focus();
}
function sketch(){
 dialog('sketch','在图上作答',`<div class="drawing" id="canvas">${graphic(strokes)}</div>
 <div class="line">${btn('undo','撤销','action',!strokes.length)}${btn('clear','清除笔迹','action',!strokes.length)}</div>`,btn('dismiss','取消','link')+btn('keepSketch','使用这张图','action primary'));
 const box=el('canvas'),svg=box.querySelector('svg');
 let line;
 function addPoint(e){
  const p=new DOMPoint(e.clientX,e.clientY).matrixTransform(svg.getScreenCTM().inverse());
  const points=line.getAttribute('points')||'';
  line.setAttribute('points',points+' '+Math.round(p.x)+','+Math.round(p.y));
 }
 svg.onpointerdown=e=>{
  if(line)return;
  svg.setPointerCapture(e.pointerId);
  line=document.createElementNS('http://www.w3.org/2000/svg','polyline');svg.querySelector('g').append(line);addPoint(e);
 };
 svg.onpointermove=e=>{if(line&&svg.hasPointerCapture(e.pointerId))addPoint(e)};
 svg.onpointerup=e=>{
  if(!line)return;addPoint(e);strokes.push(line.getAttribute('points'));line=null;
  $one('[data-do=undo]').disabled=$one('[data-do=clear]').disabled=false;
 };
 svg.onpointercancel=()=>{line?.remove();line=null};
}
function samplePhoto(){
 const lines=Array.from({length:6},(_,i)=>`<path d="M0 ${55+i*48}H600" stroke="#b0c4de" />`).join('');
 const drawing='<path stroke="#445572" fill="none" stroke-linecap="round" stroke-width="2.8" d="M44 97q26 -42 13 -4t18 -4l17 -16 -3 23m24 -5l18 -9 12 9 9 -5 15 8m38 -8l22 1m-22 7h22m18 2l12 -26 5 27m27 -19q-9 15 6 16t24 -10m15 11l10 -2M40 137l14 -20 -1 24m12 -7h45m11 -1h14m12 10l12 -25 17 17m11 -10l11 17 9 -21m17 13h28m-28 7h28m25 -8q27 -29 10 1t30 1" />';
 return 'data:image/svg+xml;charset=utf-8,'+encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 320"><rect width="600" height="320" fill="#fffdf3"/>${lines}${drawing}<text x="465" y="297" font-size="19" fill="#5b6a87">作答样图</text></svg>`);
}
function photoScreen(i,mode){
 editPhoto={i,keys:partKeys(current().qs[i])};
 if(mode==='reuse'){
  dialog('reuse','选一张已添加的照片',D.answer.photos.map((p,n)=>btn('copy:'+n,`<img alt="" src="${p.src}">照片 ${n+1}`,'reuse')).join(''),btn('dismiss','取消','link'));return;
 }
 if(mode==='file'){
  dialog('file','传图作答',`<label>选择 JPG 或 PNG，每张不超过 32 MB<input type="file" accept="image/jpeg,image/png" id="upload"></label><div id="fileError" role="status"></div><p>也可以用样图体验作答。图片仅在这个页面使用。</p>`,btn('dismiss','取消','link')+btn('useSample','选用样图','action primary'));return;
 }
 if(D.cameraBlock){
  dialog('camera','暂时无法拍照','没有打开摄像头。可以选择设备上的图片，原先写下的内容还在。',btn('dismiss','取消','link')+btn('file:'+i,'选择照片','action primary'));return;
 }
 dialog('camera','拍照作答',`<div class="camera"><img alt="模拟相机预览" src="${samplePhoto()}"></div><p>模拟取景，未启用摄像头。</p>`,btn('dismiss','取消','link')+btn('snap',icon('camera')+'拍下','action primary'));
}
function chooseFile(file){
 if(!file)return;
 const error=el('fileError'),ticket=editPhoto;
 if(!['image/jpeg','image/png'].includes(file.type)||file.size>32*1024*1024){
  error.textContent='请选择不超过 32 MB 的 JPG 或 PNG 图片。';return;
 }
 const reader=new FileReader();
 reader.onerror=()=>error.textContent='读不到这张图，请重新选择。';
 reader.onload=async()=>{
  const test=new Image();test.src=reader.result;
  try{await test.decode()}catch{reader.onerror();return}
  if(!error.isConnected||ticket!==editPhoto)return;
  editPhoto.src=reader.result;rangeDialog();
 };
 reader.readAsDataURL(file);
}
function rangeDialog(){
 const {src,keys,n,i,snap}=editPhoto;
 const fields=current().qs.flatMap(q=>partKeys(q));
 const choices=fields.map(k=>`<label class="check-one"><input type="checkbox" value="${k}" ${keys.includes(k)?'checked':''}>${k==='v'?'判断':k==='why'?'理由':'第 '+k.slice(1)+' 问'}</label>`).join('');
 dialog('range','这张照片回答了哪些内容？',`<img class="photo" src="${src}" alt="预览作答照片"><div class="line">${choices}</div>`,
 btn('dismiss','取消','link')+(snap?btn('camera:'+i,'重拍','action'):'')+btn('usePhoto',n==null?'使用照片':'保存范围','action primary'));
}
function handleInputTool(cmd,arg,other){
 const i=Number(arg),a=D.answer;
 if(cmd==='photo'||cmd==='large'){
  const answer=D.view==='review'?D.records[D.review].answer:a;
  dialog('zoom',cmd==='photo'?'作答照片':'题图',cmd==='photo'?`<img class="photo" src="${answer.photos[i].src}" alt="作答照片">`:graphic(answer.lines),btn('dismiss','关闭','action primary'));return;
 }
 if(locked()||D.view!=='paper')return;
 switch(cmd){
  case 'math':math(i);break;
  case 'symbol':insertKey(arg);break;
  case 'mathDone':{
   const field=$one(`[data-key="${fieldSelect}"]`);field.value=el('mathValue').value;closeLayer();writeField(field);goKey(field.dataset.key);break;
  }
  case 'sketch':strokes=[...a.lines];sketch();break;
  case 'undo':strokes.pop();sketch();break;
  case 'clear':strokes=[];sketch();break;
  case 'keepSketch':a.lines=strokes;repaint();break;
  case 'file':case 'camera':case 'reuse':photoScreen(i,cmd);break;
  case 'useSample':case 'snap':editPhoto.src=samplePhoto();editPhoto.snap=cmd==='snap';rangeDialog();break;
  case 'range':editPhoto={...a.photos[i],n:i};rangeDialog();break;
  case 'copy':editPhoto={...a.photos[i],n:i,keys:[...new Set([...a.photos[i].keys,...editPhoto.keys])]};rangeDialog();break;
  case 'usePhoto':{
   const {n,src,failed}=editPhoto;
   const keys=[...document.querySelectorAll('.check-one input:checked')].map(input=>input.value);
   if(!keys.length||n==null&&a.photos.length>=6)return;
   a.photos[n??a.photos.length]={keys,src,sample:src===samplePhoto(),failed:n!=null?failed:D.offline||D.failUpload};
   D.lostFile=false;D.failUpload=false;if(keys.includes('m2'))D.recovered=false;repaint();break;
  }
  case 'remove':{
   const q=current().qs.find(q=>q.key===other);
   const p=a.photos[i];p.keys=p.keys.filter(k=>!partKeys(q).includes(k));
   if(!p.keys.length)a.photos.splice(i,1);
   repaint();break;
  }
  case 'reupload':if(!D.offline){a.photos[i].failed=false;repaint()}else speak('连上后再重试');break;
 }
}
