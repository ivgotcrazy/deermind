const baseDir='../../../../../../';
function asset(id){
  if (window.photos) return window.photos[id];
  if(id==='book')return baseDir+'output/playwright/m1-student-foundations/005.jpg';
  return baseDir+'output/playwright/'+(id.startsWith('Test')?
    'question-types-live/qt-detect1-r399-fixedQuestion-'+id.slice(4)+'.png':
    'm1-student-foundations/'+id+'.png');
}
const scenes=[
 {label:'首页',id:'DeerMind',draw:home,source:'首页 · 第 385 版',brief:'先感受到进步，再看看今天能做什么。',details:'自然景色收在问候区，学习概况用数量说明状态。下方的挑战、复测和提问入口各有自己的位置。历史截图与示例采用不同的学习记录。'},
 {label:'学习室',id:'Study',draw:study,source:'对照学习 · 第 383 版',brief:'同一页教材，看看分数、图示和讲解能否连起来读。',details:'沿用第 2 页的 4/5 ÷ 2，讲解文字略作顺句。小鹿缩为说话者头像，图示紧跟原理，正文与公式一起放大。竖屏聚焦教材选区，在讲解区向下滚动可查看下一步。'},
 {label:'正式检测',id:'Test',draw:exam,source:'正式检测 · 第 399 版',brief:'同一道三小问题，检查题目条件、填写位置和操作的轻重。',details:'沿用原题和作答要求。浅蓝区放公共题干，白底放小问和输入。作答中仅显示已填写数量，未作答时提交按钮置灰。向下滚动作答区查看第 3 问。'}
];
const dims=[[1366,768],[1024,768],[768,1024]];
const ids=['scene','device','mode','state','type'];
const options=[scenes.map(s=>s.label),['电脑','平板横屏','平板竖屏'],['调整前','调整后','并排'],['已评 12 项','只评 2 项','首次使用'],['正文 18 px','正文 16 px']];
const query=new URLSearchParams(location.search);
const selected=ids.map((k,i)=>options[i][+query.get(k)]&&query.has(k)?+query.get(k):[0,0,1,0,0][i]);
const el=id=>document.getElementById(id);
let actual=false;
const capture=query.has('capture');
document.body.classList.toggle('capture',capture);
document.body.insertAdjacentHTML('afterbegin',symbols+illustrations);
ids.forEach((id,i)=>{
 el(id).innerHTML=options[i].map((name,j)=>`<button type="button">${i===1?icon(['monitor','tablet','tablet'][j],16):''}${name}</button>`).join('');
 el(id).querySelectorAll('button').forEach((btn,j)=>btn.onclick=()=>{selected[i]=j;render()});
});
el('zoom').onclick=()=>{ actual=!actual; fit() };
el('palette').innerHTML=[['正文','1C2B45'],['辅助','526580'],['操作','315ED8'],['完成','106356'],['留意','755118'],['错误','973E39']].map(([s,c])=>`<span><i style="background:#${c}"></i>${s} #${c}</span>`).join('');
function fit(){
 const [w,h]=dims[selected[1]],pair=selected[2]===2;
 const l=el('stage');
 const scale=actual||capture?1:Math.min(1,(l.clientWidth-(pair&&l.clientWidth>=1000?18:0))/(pair&&l.clientWidth>=1000?2:1)/w,Math.max(500,innerHeight-166)/h);
 document.querySelectorAll('.screen').forEach(item=>{
   item.style.width=w*scale+'px';
   item.style.height=h*scale+'px';
   item.firstElementChild.style.transform='scale('+scale+')';
 });
 document.querySelectorAll('.size').forEach(x=>x.textContent=w+' × '+h+'  ·  '+Math.round(scale*100)+'%');
 el('zoom').textContent=actual?'适应窗口':'原尺寸';
 el('zoom').setAttribute('aria-pressed',String(actual));
 l.classList.toggle('natural',actual);
}
function render(){
 const [s,d,m,v,t]=selected,[w,h]=dims[d],scene=scenes[s];
 ids.forEach((id,i)=>el(id).querySelectorAll('button').forEach((btn,j)=>btn.setAttribute('aria-pressed',String(selected[i]===j))));
 el('state').hidden=s!==0||m===0;
 el('type').hidden=s===0||m===0;
 el('brief').textContent=scene.brief;
 el('description').textContent=scene.details;
 el('stage').innerHTML=(m===2?[0,1]:[m]).map(n=>`<figure>
    <figcaption><b>${n?'调整后':'调整前'}</b> ${n?scene.label+(s===0?' · 示例数据':' · '+(t?16:18)+' px'):scene.source+'实测'} <span class="size"></span></figcaption>
    <div class="screen"><div class="frame ${s&&n&&t?'small-text':''}" style="width:${w}px;height:${h}px">${n?scene.draw(v):`<img class="before" src="${asset(scene.id+w)}" alt="${scene.label}验收截图">`}</div></div>
  </figure>`).join('');
 el('stage').querySelectorAll('.before,.paper img').forEach(img=>img.onerror=()=>{
   img.replaceWith(document.createTextNode('缺少本地归档图片，请打开含原图的离线单文件。'));
 });
 fit();
}
window.addEventListener('resize',fit);
render();
