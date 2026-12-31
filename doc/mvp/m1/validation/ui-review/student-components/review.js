const $=id=>document.getElementById(id);
const all=(sel,scope=document)=>Array.from(scope.querySelectorAll(sel));
const params=new URLSearchParams(location.search),capture=params.has('capture');
const settings=[
 ['讲解引用','lesson','第 383 版','点教材选区，再移除引用。翻动讲解中的图，看看输入是否还在。','同页教材、相同选区。把两幅图合为一个可以逐步翻看的示意图。'],
 ['随堂练习','','题型验收','试着删掉一项再提交。切换「讲评样例」查看原答和反馈。','整题作答。上方可切换同一道题的填写与讲评画面，讲评只对应预置原答。'],
 ['正式检测','qt-detect1-r399-','第 399 版','点提交，返回补答第 2 问。也可试着将照片只放在其中一问。','同一道三情境题。调整后可刻意漏答第 2 问。未调用提交服务。'],
 ['错题收录','scan','错题本验收','点题目勾选，点「对照原图」只定位。可放大原图再返回。','用原验收的模拟试卷照片，已勾选第 2 题。识别结果沿用当时的页面。'],
 ['掌握情况','stats','第 385 版','点分布中的数字筛选，打开能力详情后再返回。','原截图只评价了 1 项。12 项示例用于比较状态、筛选和保持提醒。概率为示意值。']
];
function asset(id){
 if(window.photos)return window.photos[id];
 const path='../../../../../../output/playwright/';
 if(id==='book')return path+'m1-student-foundations/005.jpg';
 if(id==='photo')return path+'qt-handoff/notebook-samples-408/multi.png';
 if(id.startsWith('lesson'))return path+'m1-student-foundations/Study'+id.slice(6)+'.png';
 if(id.startsWith('stats'))return path+'m1-student-layout/Mastery'+id.slice(5)+'.png';
 if(id.startsWith('scan'))return path+'qt-handoff/notebook-live-pictures/multi-selected-'+id.slice(4)+'-1798325254416.png';
 return path+'question-types-live/'+id+'.png';
}
const sizes=[[1366,768],[1024,768],[768,1024]];
const num=(s,n,max)=>params.has(s)&&Number.isInteger(+params.get(s))&&+params.get(s)>=0&&+params.get(s)<=max?+params.get(s):n;
const autoDevice=()=>innerWidth>=1190?0:innerWidth>=960?1:2;
let manual=params.has('device')||capture;
const device=sizes[num('device',autoDevice(),2)];
let scene=num('scene',1,4),d=sizes.indexOf(device),mode=num('mode',1,2),zoom=false;
const custom=capture&&params.has('w')?[+params.get('w'),+params.get('h')]:null;
const dims=()=>custom||sizes[d];

const testAnswers=['6÷(3/4)=6×(4/3)=8（盒）。答：6 瓶牛奶可以装 8 盒。','(3/5)÷15=1/25。答：这台机器平均每分钟加工这批零件的 1/25。','1500÷(9/2)=1000/3（米/秒）。'];
const attempt=(values,review=false)=>({values:[...values],sent:review,pics:[],review});
const initial=()=>({
 q:num('q',0,5),attempts:questions.map(t=>attempt(t.answer)),test:attempt([testAnswers[0],'',testAnswers[2]]),
 step:2,chat:'',ask:'',ref:false,paper:true,location:1,selected:[1],scans:[...scans],view:0,filter:'all',archive:1,homeMode:0,detail:null,scroll:{}
});
let st=initial(),restoreKey='',lastInput='',lastHalf=0,savedRange=null;
function opts(){
 const opt=(k,t,on)=>action(k,t,'',on);
 if(!scene)return opt('showref','显示教材',st.paper)+opt('hide','收起教材',!st.paper)+opt('toggleRef','附上引用',st.ref);
 if(scene===1)return questions.map((t,i)=>opt('sample:'+i,t.label,i===st.q)).join('')+btn('clear','清空作答','')+opt('feedback','讲评样例',active().review);
 if(scene===2)return btn('clear','空白题卡','')+btn('partial','漏第 2 问','')+btn('full','答完三问','');
 if(scene===3)return btn('pickAll','全选','')+btn('only','仅第 2 题','')+btn('zoom','核对原图','');
 return opt('total:0','已评 12 项',!st.homeMode)+opt('total:4','已评 1 项',st.homeMode===4)+btn('view:2','按评价方面','');
}
function prior(w){
 if(scene===1)return asset((active().review?current().review:current().orig)+'-'+w);
 if(scene===2)return asset(settings[2][1]+(filled()?'filled-':'fixedQuestion-')+w);
 return asset(settings[scene][1]+w);
}
function setControls(){
 $('scenes').innerHTML=settings.map(([n],i)=>action('scene:'+i,n,'',i===scene)).join('');
 $('sizes').innerHTML=['电脑','平板横屏','平板竖屏'].map((s,i)=>action('size:'+i,icon(i?'tablet':'monitor',16)+s,'',i===d)).join('');
 $('modes').innerHTML=['调整前','调整后','并排'].map((s,i)=>action('mode:'+i,s,'',i===mode)).join('');
 $('variants').innerHTML=opts();
 if(!mode)all('#variants button').filter(el=>!(scene===1?/^(sample|feedback)/:/^(clear|full)/).test(el.dataset.do)).forEach(el=>el.remove());
 $('variants').hidden=!$('variants').children.length;
 $('help').textContent=mode?settings[scene][3]:'历史验收画面。切换状态查看对应原图。';
 $('reason').textContent=['引用要由学生确认','一问可有多项作答','按问填写，整题提交','选题和看原图分别操作','状态有文字，数量可筛选'][scene];
 $('fact').textContent=settings[scene][4]+(scene===2&&filled()===2?' 原图已答完三问。':'')+(scene===1&&st.q===5&&active().review?' 原图停在等待反馈，右侧补充了示例讲评。':'');
}
function fit(){
 const [w,h]=dims(),pair=mode===2;
 const box=$('stage');
 const scale=zoom||capture?1:Math.min(1,getComputedStyle(box).flexDirection==='row'&&pair?(box.clientWidth-16)/(2*w):box.clientWidth/w,Math.max(484,innerHeight-document.querySelector('.control').offsetHeight-56)/h);
 all('.screen').forEach(el=>{
  el.style.width=w*scale+'px';el.style.height=h*scale+'px';
  el.firstElementChild.style.transform='scale('+scale+')';
 });
 all('.scale').forEach(el=>el.textContent=w+' × '+h+' · '+Math.round(100*scale)+'%');
 $('zoom').textContent=zoom?'适应窗口':'原尺寸';
 $('zoom').setAttribute('aria-pressed',String(zoom));
}
const find=s=>s&&document.querySelector(s);
const target=key=>`[data-do="${key}"]`;
const field=k=>`[data-field="${k}"]`;
function render(focus=''){
 setControls();
 const [w,h]=dims(),[label,,version]=settings[scene];
 const view=()=>`<div class="workspace">${[lessonView,practice,examView,scanView,results][scene]()}</div>${st.detail!==null||st.modal?modal():''}`;
 $('stage').innerHTML=(mode===2?[0,1]:[mode]).map(n=>`<figure>
 <figcaption><b>${n?'调整后':'调整前'}</b> ${label} · ${n?'组件样例':version+'实测'}<span class="scale"></span></figcaption>
 <div class="screen"><div class="frame" style="width:${w}px;height:${h}px">${n?view():`<img class="before" src="${prior(w)}" alt="${label}历史验收截图">`}</div></div></figure>`).join('');
 fit();
 all('[data-scroll]').forEach(el=>{el.scrollTop=st.scroll[el.dataset.scroll]||0});
 const popup=find('.veil');
 if(popup){
  find('.workspace').inert=true;
  (popup.querySelector('#revision')||popup.querySelector('button')).focus({preventScroll:true});
  if(st.modal?.type==='photo'&&st.ranges)all('.ranges input').forEach(e=>e.checked=st.ranges.includes(e.value));
  if(find('.ranges'))find(target('attach')).disabled=!find('.ranges input:checked');
 }else if(focus){
   const el=find(focus);
   el?.focus({preventScroll:true});
   // 在画布内定位，不改变外层评审区的显示比例。
   const box=el?.closest('[data-scroll]');
   if(box){
    const a=el.getBoundingClientRect(),b=box.getBoundingClientRect();
    if(a.top<b.top+6||a.bottom>b.bottom-6)box.scrollTop+=(a.top-b.top)*box.offsetHeight/b.height-30;
   }
 }
 if(st.modal?.type==='zoom'){
  const large=find('.large-photo');if(large)large.scrollTop=st.location?large.scrollHeight:0;
 }
}
function freshStats(){
 st.filter='all';st.archive=1;st.unrated=false;st.scroll.archives1=0;
}
function questionFocus(i){
 if(scene===1&&i===0&&current().options)return '.option input';
 if(scene===1&&st.q===5)return field(i)+'[data-half="'+(active().values[i].split('/')[0]?1:0)+'"]';
 return field(i);
}
function handle(key){
 all('[data-scroll]').forEach(el=>st.scroll[el.dataset.scroll]=el.scrollTop);
 const [cmd,k]=key.split(':'),i=+k, m=st.modal;
 let focus=target(key);
 if(!['size','mode'].includes(cmd)){
   st.modal=null;st.detail=null;
 }else if(m?.type==='photo'&&find('.ranges'))st.ranges=all('.ranges input:checked').map(e=>e.value);
 switch(cmd){
 case 'scene':scene=i;lastInput='';savedRange=null;break;
 case 'mode':mode=i;break;
 case 'size':manual=true;d=i;break;
 case 'sample':st.q=i;lastInput='';lastHalf=0;savedRange=null;break;
 case 'clear':case 'full':case 'partial':case 'edit':case 'feedback':{
  lastInput='';lastHalf=0;savedRange=null;
  if(scene===2){
   st.test=attempt(cmd==='clear'?['','','']:cmd==='partial'?[testAnswers[0],'',testAnswers[2]]:cmd==='full'?testAnswers:st.test.values);
   if(cmd==='edit')st.test={...st.test,pics:st.testImages||[]};
   st.scroll.answers=0;
  }else{
   const a=active();
   if(cmd==='feedback'&&!a.review)st.attempts[st.q]={...attempt(current().answer,true),original:a};
   else if(cmd==='clear')st.attempts[st.q]=attempt(labels().map(()=>''));
   else st.attempts[st.q]=a.original||{...a,sent:false,review:false};
   st.scroll['drill'+st.q]=0;
  }
  break;
 }
 case 'next':case 'prev':st.step+=cmd==='next'?1:-1;break;
 case 'showref':st.paper=true;break;
 case 'hide':st.paper=false;break;
 case 'cite':case 'toggleRef':case 'remove':
  st.ref=cmd==='toggleRef'?!st.ref:cmd==='cite';focus=field('chat');break;
 case 'send':
  if(scene){st.askSent=st.ask;st.ask='';st.help=false;st.scroll['drill'+st.q]=99999}
  else{st.msg=st.chat;st.sentRef=st.ref;st.chat='';st.ref=false;st.scroll.talk=99999}
  focus=field(scene?'ask':'chat');break;
 case 'suggest':case 'hint':case 'ask':{
  const prop=scene?'ask':'chat';
  if(!st[prop])st[prop]=cmd==='hint'?'能给我一点提示吗？':cmd==='ask'?'我想问一下，':['能换一种方法吗？','我想试一试。','我还有个疑问，'][i];
  focus=field(prop);break;
 }
 case 'submit':
  if(!filled())break;
  if(missing().length){restoreKey=key;st.modal={type:'miss'};break}
  // 已填完整与确认漏答都只冻结当前稿。
 case 'confirm':
  active().sent=true;
  if(scene===2)st.testImages=st.test.pics;
  focus=target('edit');break;
 case 'back':focus=questionFocus(missing()[0]);break;
 case 'attach':{
   const a=active(),j=+m.k;
   a.pics=scene===2?[...new Set([...a.pics,j])]:labels().length===1?[0]:all('.ranges input:checked').map(e=>+e.value);
   focus=target('zoomPic:'+j);break;
 }
 case 'drop':active().pics=scene===1?[]:active().pics.filter(p=>p!==i);focus=target('photo:'+i);break;
 case 'insert':{
  const c=symbolsFor(m.k)[i];
  const key=m.k==='msg'?(scene?'ask':'chat'):scene===2?m.k:st.q===0?1:lastInput||0;
  if(scene===1&&st.q===5&&m.k!=='msg'){
   const pair=active().values[key].split('/');
   pair[lastHalf]=(pair[lastHalf]||'')+c;
   active().values[key]=pair.join('/');
   focus=field(key)+'[data-half="'+lastHalf+'"]';break;
  }
  const dst=typeof key==='string'&&isNaN(+key)?st:active().values;
  const v=dst[key],[a,b]=savedRange?.[0]===String(key)?savedRange.slice(1):[v.length,v.length];
  dst[key]=v.slice(0,a)+c+v.slice(b);
  focus=field(key);savedRange=[String(key),a+1,a+1];break;
 }
 case 'adjust':st.modal={type:cmd,k};st.revision=st.scans[i];restoreKey=key;break;
 case 'save':st.scans[+m.k]=st.revision.trim();focus=target(restoreKey);break;
 case 'locate':st.location=i;break;
 case 'undoScan':st.selected=[];break;
 case 'only':st.selected=[1];st.location=1;break;
 case 'pickAll':st.selected=[0,1];break;
 case 'total':st.homeMode=i;st.view=0;freshStats();break;
 case 'view':st.view=i;freshStats();break;
 case 'filter':st.filter=st.filter===k?'all':k;st.scroll.archives1=0;break;
 case 'archive':st.archive=i;st.unrated=false;break;
 case 'unrated':st.archive=0;st.unrated=true;focus=target('unratedToggle');break;
 case 'unratedToggle':st.unrated=!st.unrated;break;
 case 'detail':st.detail=i;restoreKey=key;break;
 case 'close':focus=target(restoreKey);break;
 default:
  if(!m)restoreKey=key;
  st.modal={type:cmd,k};st.ranges=null;
 }
 render(focus);
 if(cmd==='insert'&&savedRange&&find(focus)&&!find(focus).hasAttribute('data-half'))find(focus).setSelectionRange(savedRange[1],savedRange[1]);
}
document.addEventListener('click',e=>{
 const btn=e.target.closest('[data-do]');
 if(btn)handle(btn.dataset.do);
});
document.addEventListener('keydown',e=>{
 const pop=find('.veil');
 if(!pop)return;
 if(e.key==='Escape'){e.preventDefault();handle('close')}
 if(e.key==='Tab'&&pop.contains(e.target)){
  const list=all('button:not(:disabled),input,textarea',pop);
  if(e.target===(e.shiftKey?list[0]:list.at(-1))){
    e.preventDefault();list[e.shiftKey?list.length-1:0].focus();
  }
 }
});
document.addEventListener('focusout',e=>{
 const el=e.target,k=el.dataset?.field;
 if(k!=null){lastHalf=Number(el.dataset.half||0);savedRange=[k,el.selectionStart,el.selectionEnd];if(!isNaN(+k))lastInput=k}
});
document.addEventListener('input',e=>{
 const el=e.target,k=el.dataset.field;
 if(el.id==='revision'){
  st.revision=el.value;$('revised').innerHTML=mathText(st.revision);
  find(target('save')).disabled=!st.revision.trim();return;
 }
 if(k==null)return;
 if(isNaN(+k)){
  st[k]=el.value;find(target('send')).disabled=!el.value.trim();
 }else{
  const v=active().values;
  v[k]=el.hasAttribute('data-half')?all(field(k)).map(x=>x.value).join('/'):el.value;
  find('.meter').outerHTML=progress();
  find(target('submit')).disabled=!filled();
 }
});
document.addEventListener('change',e=>{
 const el=e.target;
 if(el.name==='choices'){
  active().values[0]=all('.option input:checked').map(x=>x.value).join('');
  // 保持原生单选和多选控件的键盘焦点。
  all('.option').forEach(o=>{
   const on=o.querySelector('input').checked;
   o.classList.toggle('marked',on);

  });
  find('.meter').outerHTML=progress();find(target('submit')).disabled=!filled();
 }else if(el.hasAttribute('data-pick')){
  st.selected=all('[data-pick]:checked').map(x=>+x.dataset.pick);
  st.location=+el.dataset.pick;st.scroll.scan=find('.candidates').scrollTop;
  render('[data-pick="'+el.dataset.pick+'"]');
 }else if(el.closest('.ranges'))find(target('attach')).disabled=!find('.ranges input:checked');
});
document.body.classList.toggle('capture',capture);
document.body.insertAdjacentHTML('afterbegin',symbols+illustrations);
$('zoom').onclick=()=>{zoom=!zoom;fit()};
$('reset').onclick=()=>{st=initial();lastInput='';lastHalf=0;savedRange=null;render()};
window.addEventListener('resize',()=>{
 if(!manual&&autoDevice()!==d){handle('size:'+autoDevice());manual=false}
 else fit();
});
render();
