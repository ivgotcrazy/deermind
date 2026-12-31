const scenes = {
  bank: {
    title:'课程题库',
    desk:'08-bank',tall:'18-bank-port',
    cue:'看状态文字能否一眼读清，再看长题名、来源和操作是否容易分辨。',
    detail:'题名和状态优先，页码仍可辨认为链接。含图与普通题沿用原图标。竖屏把题型、章节、来源和页码并入题名下方，状态与操作一直可见。页码排序保留在表头。竖屏首屏可见 7 道完整题，原图为 9 道。'
  },
  target: {
    title:'学习目标',desk:'10-target',
    cue:'看搜索与新建是否在同一条动线上，筛选、表格和分页的边界是否整齐。',
    detail:'筛选项随宽度调整，为「新建学习目标」留出固定空间。桌面和平板横屏保持一行，竖屏按两组排列。表格连同分页使用同一块白底。'
  },
  knowledge: {
    title:'知识与任务',desk:'14-work',
    cue:'看选中的知识、知识含义、适用条件和直接考查之间是否有清楚的阅读顺序。',
    detail:'顶栏表示当前位置，正文突出当前知识名。左边清单按序号对齐，右边用标题、字重和留白区分正文及关联任务。原始知识表述和只读状态均保留。'
  }
};
const devices = {desk:[1366,768],wide:[1024,768],tall:[768,1024]};
const archive = '../../../../../../output/playwright/m1-ui1/';
const $ = id => document.getElementById(id);
const params = new URLSearchParams(location.search);
const raw = params.has('raw');
let scene='bank',view='desk',mode='after',full=false;

for (const el of document.querySelectorAll('[data-icon]')) el.outerHTML=icon(el.dataset.icon);
function readHash(){
  const [p,d,m]=location.hash.slice(1).split('/');
  scene=Object.hasOwn(scenes,p)?p:'bank';
  view=Object.hasOwn(devices,d)?d:'desk';
  mode=scenes[scene][view] && ['before','compare'].includes(m)?m:'after';
  render();
}
function choose(p,d,m){
  full=false;
  const next = [p,d,scenes[p][d]?m:'after'].join('/');
  if(location.hash==='#'+next) readHash();
  else location.hash=next;
}
function showSample(){
  return `<div class="sample ${view==='desk'?'':'tablet'} ${view}" style="width:${devices[view][0]}px;height:${devices[view][1]}px" aria-hidden="true">${shell(scene)}</div>`;
}
function fit(){
  if(raw) return;
  const [w,h]=devices[view];
  const compare=mode==='compare';
  const stage=$('stage');
  const pair=compare && getComputedStyle(stage).flexDirection==='row';
  const available=stage.clientWidth;
  const gap=parseFloat(getComputedStyle(stage).columnGap);
  const limit=pair?(available-gap)/2:available;
  const scale=full?1:Math.min(1,limit/w);
  stage.style.justifyContent=full && w>limit?'flex-start':'center';
  for(const box of stage.querySelectorAll('.board')){
    box.style.width=w*scale+'px';
    box.style.height=h*scale+'px';
    const sample=box.querySelector('.sample');
    if(sample)sample.style.transform=`scale(${scale})`;
  }
  $('scale').textContent=`${Math.round(scale*100)}%`;
  $('zoom').textContent=full?'适应宽度':'原尺寸';
  $('zoom').disabled=!full && limit>=w;
  $('zoom').setAttribute('aria-pressed',String(full));
}
function render(){
  const data=scenes[scene];
  if(raw){
    document.body.className='raw';
    document.querySelector('body > .sample')?.remove();
    document.body.insertAdjacentHTML('beforeend',showSample());
    return;
  }
  $('device').value=view;
  const source=data[view];
  $('device').previousElementSibling.outerHTML=icon(view==='desk'?'monitor':'tablet');
  document.querySelectorAll('[data-page]').forEach(el=>el.setAttribute('aria-pressed',el.dataset.page===scene));
  document.querySelectorAll('[data-mode]').forEach(el=>{
    el.setAttribute('aria-pressed',el.dataset.mode===mode);
    el.disabled=(!source && el.dataset.mode!=='after');
  });
  const label={before:'调整前 · 阶段 1 原始截图',after:'调整后 · 静态设计样例',compare:'左侧为原始截图，右侧为静态设计样例'};
  $('message').textContent=(!source?'本尺寸无原图，仅展示调整后静态样例':mode==='compare'?'原始截图与静态设计样例 · 同一比例':label[mode]);
  $('exampleTitle').textContent=data.title+' · 调整要点';
  $('detail').textContent=data.detail;
  $('takeaway').textContent=data.cue+(scene==='target'?'':' 仅对照截图可见内容。');
  const stage=$('stage');
  stage.classList.toggle('comparing',mode==='compare');
  stage.innerHTML=(mode==='compare'?['before','after']:[mode]).map(part=>`
    <figure class="view" aria-label="${data.title} · ${label[part]}">
      ${mode==='compare'?`<figcaption>${label[part]}</figcaption>`:''}
      <div class="board">${part==='before'?`<img src="${archive+source}.png" alt="${data.title}原始截图">`:showSample()}</div>
    </figure>`).join('');
  const sourceImage=stage.querySelector('img');
  if(sourceImage)sourceImage.onerror=()=>{
    sourceImage.outerHTML='<div class="missing">未找到本机的阶段 1 原始截图。请在原工作区查看，或使用含原图的单文件版。</div>';
  };
  stage.scrollLeft=0;
  fit();
}
$('pages').onclick=e=>{
  const tab=e.target.closest('[data-page]');
  if(tab) choose(tab.dataset.page,view,mode);
};
$('modes').onclick=e=>{
  const tab=e.target.closest('[data-mode]');
  if(tab) choose(scene,view,tab.dataset.mode);
};
$('device').onchange=e=>choose(scene,e.target.value,mode);
$('zoom').onclick=()=>{full=!full;fit()};
$('open').onclick=()=>$('note').showModal();
$('close').onclick=()=>$('note').close();
$('note').onclick=e=>{if(e.clientX<$('note').getBoundingClientRect().left && e.detail) $('note').close()};
window.addEventListener('hashchange',readHash);
window.addEventListener('resize',fit);
const colors=[['标题','17243B'],['正文','344663'],['辅助','576883'],['强调','2954DA'],['画布','F4F6FA'],['分隔','E7ECF3']];
document.querySelector('.swatches').innerHTML=colors.map(([k,v])=>`<div><b style="background:#${v}"></b>${k}<small>#${v}</small></div>`).join('');
$('statusExample').innerHTML=tag('待核验','warning')+tag('待完善','fix')+tag('已核验','positive')+tag('已停用','neutral');
$('rhythm').innerHTML=[4,8,12,16,20,24].map(n=>`<div><i style="width:${n}px"></i>${n}</div>`).join('');
readHash();
