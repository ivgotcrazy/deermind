// 评审数据仅在当前窗口中生效。保留原版内容树，另用副本演示可核对的差异。
const $=s=>document.querySelector(s), board=$('#board'), appRoot=$('.appShell'), layer=$('#layer');
const params=new URLSearchParams(location.search);
const esc=v=>String(v??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const button=(action,html,cls='link',attrs='')=>`<button type="button" class="${cls}" data-act="${action}" ${attrs}>${html}</button>`;
const opt=(id,title,v)=>`<option value="${esc(id)}" ${String(v)===String(id)?'selected':''}>${esc(title)}</option>`;
const select=(id,label,html,extra='')=>`<select id="${id}" class="field" aria-label="${label}" ${extra}>${html}</select>`;
const photo=p=>window.photos?.[p]||`../../../../../../.tmp/bnu-books-nov27/6a/${String(+p+3).padStart(3,'0')}.jpg`;
const bookPages=[2,3,4,5,6,7,8,9,10];
const book='小学数学 · 分数除法';
const scenarios={
 '原页与核对':{label:'第 8 页 · 标注被截断',decor:'第 5 页 · 仅缺装饰',missing:'第 9 页 · 补录内容',unlocated:'第 5 页 · 未定位',multi:'跨页栏目',done:'已核对 · 重新核对',clear:'全部核对完成',published:'已发布 · 只读',outline:'仅有目录',blank:'空内容树'},
 '编辑与恢复':{crop:'调整原图选区',dirty:'未保存修改 · 首次保存失败',saveFail:'保存失败 · 保留修改',offline:'编辑时连接中断',imageFail:'原页加载失败',invalid:'新增节点 · 待补全',protected:'受引用 · 不可删除',deleteFail:'删除失败 · 可重试'},
 '解析与版本':{versions:'教材内容 · 版本列表',unbound:'未绑定教材',empty:'尚未解析',confirm:'创建解析草稿',submitting:'提交中',unknown:'回执未知',queryFail:'核对原请求失败',retryable:'确认可重试原请求',queued:'排队中',parsing:'解析中',disconnected:'进度中断',failed:'解析失败',finished:'草稿生成完成'}
};
const jobs={
 submitting:['正在提交解析请求','正在登记本次请求，请勿重复提交。'],
 unknown:['提交结果待核对','没有收到提交回执。请先核对原请求，以免重复生成和扣费。'],
 queryFail:['暂时无法核对提交结果','查询原请求失败。提交结果仍未知，恢复连接后请继续核对。'],
 retryable:['原请求可重试','已确认请求未被受理，允许沿用原请求重试。已有版本不受影响。'],
 queued:['等待解析','请求已受理，正在等待可用的解析资源。'],
 parsing:['正在解析教材','已完成 5 页，共 9 页。正在识别第 7 页的内容和配图。'],
 disconnected:['解析进度暂时不可用','连接已中断。上次已确认完成 5 页，重新连接只查询本次进度。'],
 failed:['教材解析失败','模型额度不足，未生成完整草稿。请先补充额度，再重新解析。'],
 finished:['教材内容草稿已生成','9 页原件已解析完成。核对后可在教材内容中发布。']
};
let failOnce,jobSerial,jobVersion,carriedCrop,originalPage;
let current,versions,ctx,editing,original,adjusting,cropTool,priorBox,requestTimer,saveTimer,toastTimer;
let scene,focused,collapsed,tab,selected,zoom,page,filter,records,expanded,evidence,connected,broken,busy,saveError,deleteError,view;
let scrolls={},width=1366,height=768;
const tall=()=>width<960, compact=()=>width<1200;
const jobTask=()=>['failed','unknown','queryFail','retryable','disconnected'].includes(job);
const pending=(v=ctx)=>v.checks.filter(c=>!c.result);
const find=id=>ctx.nodes.find(n=>n.id===+id);
const kids=id=>ctx.nodes.filter(n=>n.parent===id).sort((a,b)=>a.seq-b.seq);
const picked=()=>find(selected);
const referenceForPage=()=>(!editing||['edit','supplement'].includes(editing.mode))&&review()?.refPage===page?review()?.reference:null;
const review=(id=selected)=>ctx.checks.find(c=>c.id===id);
const name=n=>n.name||n.text?.slice(0,26)||'教材目录';
const pages=n=>'第 '+n.pages[0]+(n.pages.length>1?'–'+n.pages.at(-1):'')+' 页';
const active=()=>editing||picked();
const dirty=()=>!!editing && JSON.stringify(editing)!==JSON.stringify(original);
function newVersion(num,published=false){
 const nodes=structuredClone(sourceNodes);
 const checks=[
  {id:7,type:'截图边缘',issue:'右侧问题可能少了最后几个字。',advice:'请核对“每份是多少？”能否完整读到。',reference:[54,44.8,31,8.2]},
  {id:72,type:'截图边缘',issue:'纸板左侧的男孩没有出现在节点截图里。',advice:'核对纸板上的等式是否完整。如果男孩只作装饰，可以保留原截图。',reference:[13.7,74.8,39.1,17.9]},
  {id:57,type:'原文核对',issue:'未能定位这道例题在原页上的具体位置。',advice:'请在第 5 页下方比对题干中的等式，确认除数与乘数。'},
  {id:37,type:'截图边缘',issue:'右侧的身高标注可能被截断。',advice:'请对照原页，确认截图包含聪聪头顶的“150 cm”。',reference:[56.8,66.6,30.5,18.6]},
  {id:86,type:'内容缺漏',missing:true,issue:'计数单位图中可能少了 0.4 ÷ 2 这一组。',advice:'请核对中间的长条图和上下标注。确有遗漏时，在本题下补录。',reference:[34,29.4,25,13]}
 ];
 checks.forEach(c=>c.refPage=nodes[c.id].pages[0]);
 if(!published){
  nodes[37].box=[57.8,67.2,20.2,17.6];nodes[72].box=[24.4,75,28.9,17.7];
  nodes[7].box=[55.5,45.2,23.3,7.1];
  nodes.splice(111,1);
 }else checks.forEach(c=>{c.result='已核对';c.missing=false;});
 return {num,nodes,checks,published};
}
function chooseVersion(v,id=37){
 ctx=v;current=v.num;expanded=new Set([0,38]);records=false;filter=false;
 scrolls={};editing=null;adjusting=false;saveError=false;zoom=100;tab='tree';page=2;selected=null;
 if(!v.nodes.length)return;
 locate(find(id)?id:v.nodes.at(-1).id);
}
function locate(id){
 selected=id;evidence=false;
 const n=find(id);page=n.clipPage||n.pages[0];
 let up=n.parent;while(up!=null){expanded.add(up);up=find(up).parent;}
 if(kids(id).length)expanded.add(id);
}
function reset(key){
 clearTimeout(requestTimer);clearTimeout(saveTimer);clearTimeout(toastTimer);
 $('#toast').hidden=true;dismiss(false);scene=key;$('#scene').value=key;
 failOnce=key==='dirty';carriedCrop=null;jobSerial=jobs[key]?4:3;jobVersion=key==='finished'?4:null;job=jobs[key]?key:null;versionPage=1;pageSize=10;
 view=key==='versions'||key==='confirm'?'versions':jobs[key]||['empty','unbound'].includes(key)?key:'parse';
 focused=collapsed=busy=saveError=false;broken=scene==='imageFail';connected=scene!=='offline';deleteError=scene==='deleteFail';
 const base=newVersion(3,true),draft=newVersion(4);
 if(key==='blank'){draft.nodes=[];draft.checks=[];}
 if(key==='outline'){draft.nodes=draft.nodes.filter(n=>[0,38,120,121,122,123].includes(n.id));draft.checks=[];}
 if(key==='clear'){draft.nodes=structuredClone(base.nodes);draft.checks=structuredClone(base.checks);}
 if(key==='done'){draft.checks.find(c=>c.id===72).result='原内容正确';}
 versions=key==='empty'||key==='unbound'?[]:jobs[key]&&key!=='finished'?[base]:[draft,base];
 chooseVersion(key==='published'||versions.length===1?base:draft,({decor:72,missing:86,unlocated:57,multi:126,done:72,outline:120,protected:84,deleteFail:73})[key]??37);
 records=['done','clear'].includes(key);
 if(['dirty','offline','saveFail','crop','invalid'].includes(key)){
  begin(key==='invalid'?'sibling':'edit',false);
  if(key==='crop'){adjusting=true;priorBox=editing.box;tab='page';}
  else if(key!=='invalid'){editing.name='妈妈和聪聪的身高对比图';editing.box=[57.8,67.2,28.6,17.6];}
  saveError=key==='saveFail';
 }
 render(true);
 if(key==='invalid')saveNode();
 if(key==='confirm')createDialog();
 if(key==='protected'||key==='deleteFail')removeNode();
}
function side(){
 const entries=items=>items.map(([glyph,label])=>{
  const active=(view==='versions'?'教材内容':'教材解析')===label;
  return button('nav:'+label,icon(glyph)+label,'item'+(active?' active':''),active?'aria-current="page"':'');
 }).join('');
 return `<div class="brand">${brand}DeerMind</div><div class="course">${icon('book-marked',19)}${book}</div>${entries(courseItems)}<hr>${entries(globalItems)}`;
}
function header(){
 const trail=[button('nav:领域管理','领域管理'),button('nav:小学数学','小学数学'),book,view==='versions'?'教材内容':'教材解析'];
 const fold=collapsed||compact(),cnt=versions.reduce((a,v)=>a+pending(v).length,jobTask()?1:0);
 return `<div class="top">${button('menu',icon(fold?'panel-left':'panel-left-close'),'toggleNav',`aria-label="${fold?'打开':'收起'}导航" aria-expanded="${!fold}"`)}
 <nav class="path" aria-label="当前位置">${trail.map(x=>'<span>'+x+'</span>').join(icon('chevron-right',14))}</nav>
 <div class="admin">${button('inbox',icon('list-checks',17)+'待处理'+(cnt?' <b>'+cnt+'</b>':''),'inbox')}${icon('user-round',17)}管理员</div></div>`;
}
function bar(){
 const count=pending().length;
 return `<div class="parseBar">
 <div class="edition">${select('edition','教材内容版本',versions.map(v=>opt(v.num,'教材内容 v'+v.num,current)).join(''))}
 ${ctx.published?tag('已发布 · 只读','positive'):tag('草稿','neutral')}
 ${!ctx.published?(count?tag('待核对 '+count,'warning'):ctx.nodes.length?tag('已全部核对','positive'):''):''}</div>
 <div class="controls">${count?button('next','下一处核对'+icon('chevron-right',15),'aux'):button('versions','版本列表','aux')}
 ${button('focus',icon('panels-top-left',16)+(focused?'退出专注':'专注核对'),'aux',`aria-pressed="${focused}"`)}</div></div>`;
}
function remember(){
 for(const [key,selector] of Object.entries({page:'.paperScroll',tree:'.treeBody',edit:'.editBody',side:'aside',versions:'.versionBody'})){
  const el=$(selector);if(!el?.clientWidth)continue;
  scrolls[key]=[el.scrollLeft,el.scrollTop,el.clientWidth,el.clientHeight,key==='page'?$('#paper').offsetWidth:0];
 }
}
function restore(){
 for(const [key,selector] of Object.entries({tree:'.treeBody',edit:'.editBody',side:'aside',versions:'.versionBody'})){
  const el=$(selector);if(el && scrolls[key])el.scrollTop=scrolls[key][1];
 }
}
function fit(){
 const preset=+$('#device').value,frame=$('#frame');
 width=preset||Math.max(768,frame.clientWidth);height=preset?(width===768?1024:768):Math.max(620,frame.clientHeight);
 const factor=Math.min(1,frame.clientWidth/width,frame.clientHeight/height);
 Object.assign(board.style,{width:width+'px',height:height+'px',transform:'scale('+factor+')',left:(frame.clientWidth-width*factor)/2+'px',top:(frame.clientHeight-height*factor)/2+'px'});
 board.className='sample layout'+(compact()?' tablet':'')+(tall()?' tall':'')+(focused?' focused':'')+(collapsed?' closed':'');
}
function render(center=false){
 fit();
 if(!adjusting)carriedCrop=null;
 const parsing=view==='parse';
 appRoot.innerHTML=`<aside>${side()}</aside><div class="space">${header()}<section class="workArea ${parsing?'parse':''}">
 ${parsing?bar()+(!connected?`<div role="status" class="notice warn">连接中断，修改仍在本页。${button('online','重新连接')}</div>`:'')+
 `<div class="flip">${button('pageTab','教材原页 · 第 '+page+' 页','','aria-pressed="'+(tab==='page')+'"')}${button('treeTab',editing?'返回节点编辑':'内容树 · '+ctx.nodes.length,'','aria-pressed="'+(tab==='tree')+'"')}</div>
 <div class="panes" data-part="${tab}"><section class="sheet scan">${paper()}</section><section class="sheet outline">${editing?form():outline()}</section></div>`:otherPage()}
 </section></div>`;
 restore();
 if(parsing){
  if(busy&&editing){$('.editBody').inert=true;const b=$('[data-act="save"]');b.disabled=true;b.textContent='正在保存…';}
  mountPage(center);
  if(center)delete scrolls.tree;
  if(center||!scrolls.tree)centerTree();
 }
}
function centerTree(){
 const item=$('.line.picked'),body=$('.treeBody');
 if(item&&body.clientWidth)body.scrollTop=item.offsetTop-(review()?80:120);
}
function paper(){
 const n=active(),locked=!!adjusting;
 return `<div class="panelTop"><b>教材原页</b>${n&&n.pages.length>1?'<small>'+pages(n)+'</small>':''}<div class="scaleCtrl">
 ${button('minus','−','','aria-label="缩小原页" '+(zoom<=50?'disabled':''))}${button('resetZoom',zoom+'%','','aria-label="恢复到 100%"')}${button('plus','+','','aria-label="放大原页" '+(zoom>=250?'disabled':''))}</div></div>
 <div class="pageBar">${button('prevPage',icon('chevron-left',16),'aux',page===2||locked?'aria-label="上一页" disabled':'aria-label="上一页"')}
 ${select('sheetPage','书页',bookPages.map(p=>opt(p,'第 '+p+' 页　·　'+String(p+3).padStart(3,'0')+'.jpg',page)).join(''),locked?'disabled':'')}
 ${button('nextPage',icon('chevron-right',16),'aux',page===10||locked?'aria-label="下一页" disabled':'aria-label="下一页"')}</div>
 <div class="paperScroll" tabindex="0" aria-label="教材原页滚动区"><div id="paper" style="width:${zoom}%"></div></div>
 <div class="keys"><span class="${n?.box||adjusting?'crop-key':'noClip'}" id="key">${adjusting?'当前选区（可调整）':n?.box?'节点截图':n?'此节点无截图':'当前未选择节点'}</span>${referenceForPage()?'<span class="crop-key is-reference">核对参考（只读）</span>':''}
 ${!editing&&n?.box?button('locate','定位截图'):''}</div>
 ${adjusting?`<div class="cropActions">${button('draw','重画')}${button('undo','撤销')}${button('clearBox','清除')}<span></span>${button('cancelBox','取消','aux')}${button('acceptBox','确认选区','primary')}</div>`:''}`;
}
function mountPage(center){
 const node=active(),host=$('#paper'),wrap=$('.paperScroll');
 if(!wrap.clientWidth){if(center)delete scrolls.page;return;}
 const reference=referenceForPage();
 if(carriedCrop && adjusting){
  host.replaceChildren(carriedCrop);
  cropTool.refresh();
 }else{
 cropTool=Crop.mount(host,{src:photo(page),box:node?.box,reference,editable:adjusting,error:broken,
  onRetry(){broken=false;render(true);},
  onChange(box){editing.box=box;syncForm();},
  onState({drawing,canUndo}){
   $('[data-act="undo"]').disabled=!canUndo;
   $('[data-act="draw"]').textContent=drawing?'拖动以重画':'重画';
   $('#key').textContent=drawing?'在原页上框选':'当前选区（可调整）';
  }
 });
 if(adjusting&&!broken)carriedCrop=$('.crop-page');
 }
 const img=$('.crop-image');if(!img)return;
 img.alt='教材原页，第 '+page+' 页';
 function scroll(){
  if(!wrap.isConnected||!wrap.clientWidth)return;
  const prev=scrolls.page,box=node?.box||reference;
  if(!center&&prev){
   const scale=host.offsetWidth/(prev[4]||host.offsetWidth);
   wrap.scrollLeft=(prev[0]+prev[2]/2)*scale-wrap.clientWidth/2;
   wrap.scrollTop=(prev[1]+prev[3]/2)*scale-wrap.clientHeight/2;
  }else if(box){
   wrap.scrollTop=(box[1]+box[3]/2)/100*host.offsetHeight-wrap.clientHeight/2;
   wrap.scrollLeft=(box[0]+box[2]/2)/100*host.offsetWidth-wrap.clientWidth/2;
  }else wrap.scrollTop=0;
 }
 if(img.complete)scroll();else img.addEventListener('load',scroll,{once:true});
}
function preview(n){
 if(!n.box)return '<small>无节点截图</small>';
 const [x,y,w,h]=n.box;
 return `<div class="clipWindow" style="aspect-ratio:${w*1087}/${h*1536};max-width:${Math.min(340,w*1087*144/(h*1536))}px"><img alt="节点截图预览" src="${photo(n.clipPage||n.pages[0])}" style="width:${10000/w}%;left:${-100*x/w}%;top:${-100*y/h}%"></div>`;
}
function reviewBlock(n,c){
 const resolved=!!c?.result;
 if(!c||resolved&&!records)return `<div class="brief">
 ${n.text?`<p class="limit">${esc(n.text)}</p>`:''}
 ${n.pages.length>1?`<div class="pages">${n.pages.map(p=>button('goPage:'+p,'第 '+p+' 页',page===p?'on':'')).join('')}</div>`:''}
 <div class="rowActions">${button('detail','查看详情')}${!ctx.published?(n.id?button('edit','编辑节点'):'')+button('add','新增节点'):''}
 ${resolved?button('records','查看核对记录'):''}${button('compare','对照原页')}</div></div>`;
 return `<div class="card">
 <div class="issueHead">${tag(resolved?c.result:c.type,resolved?'positive':'warning')}<b>${resolved?'核对记录':'请核对'}</b><small>${pages(n)}</small>${button('detail','节点详情')}</div>
 <p>${esc(c.issue)}</p><p class="advice">${resolved?esc(c.note||'已对照教材原页核对。'):esc(c.advice)}</p>
 ${!c.reference&&!resolved?'<small>仅定位到书页，未标具体范围。</small>':''}
 <div class="rowActions proof">${button('evidence',icon(evidence?'chevron-down':'chevron-right',15)+(evidence?'收起':'展开')+'原页依据','link','aria-expanded="'+evidence+'"')}${button('compare','对照原页')}</div>
 ${evidence?`<div class="evidence"><div><b>节点原文</b><p>${esc(n.text||'暂无正文')}</p></div>${n.box?'<div><b>节点截图</b>'+preview(n)+'</div>':''}<small>${pages(n)} · ${String(n.pages[0]+3).padStart(3,'0')}.jpg${c.reference?'　虚线仅辅助定位，不写入截图。':''}</small></div>`:''}
 ${ctx.published?'':`<div class="rowActions decision">${resolved?button('reopen','重新核对','aux'):button(c.missing?'supplement':'edit',c.missing?'补内容节点':'编辑节点','primary')+button('approve',c.missing?'无需补录':'标记原内容正确','aux')}</div>`}
 </div>`;
}
function outline(){
 const path=new Set();
 if(filter)for(const check of pending()){
  let id=check.id;while(id!=null){path.add(id);id=find(id).parent;}
 }
 function row(n,depth){
  if(filter&&!path.has(n.id))return '';
  const children=kids(n.id).filter(k=>!filter||path.has(k.id)),open=expanded.has(n.id),c=review(n.id),sel=n.id===selected;
  const state=c&&(!c.result||records)?tag(c.result?'已核对':'待核对',c.result?'positive':'warning'):`<small>${n.kind==='book'?'':pages(n)}</small>`;
  return `<div data-node="${n.id}" class="line ${sel?'picked':''}" style="padding-left:${Math.min(5,depth)*16+4}px">
  ${children.length?button('fold:'+n.id,icon(open?'chevron-down':'chevron-right',15),'twisty',`aria-label="${open?'收起':'展开'}${esc(name(n))}" aria-expanded="${open}"`):'<i></i>'}
  ${button('node:'+n.id,`<small class="kind">${kindNames[n.kind]}</small><span>${esc(name(n))}</span>${state}`,'lineText '+(depth<3?'group':''),`aria-pressed="${sel}"`)}</div>
  ${sel?reviewBlock(n,c):''}${open?children.map(k=>row(k,depth+1)).join(''):''}`;
 }
 return `<div class="panelTop"><b>内容树</b><small>${ctx.nodes.length} 个节点</small><div class="filtersHere">${!ctx.published&&ctx.nodes.length?button('filter',filter?'显示全部节点':'只看待核对','link','aria-pressed="'+filter+'"'):''}${ctx.nodes.length&&!filter?button('records',records?'收起已核对记录':'显示已核对记录','link','aria-pressed="'+records+'"'):''}</div></div>
 <div class="treeBody" aria-label="教材内容树">${!ctx.nodes.length?`<div class="blank"><h2>暂无内容节点</h2><p>请检查教材原件，或在教材内容中重新生成草稿。</p>${button('versions','查看教材内容','aux')}</div>`:filter&&!path.size?`<div class="blank"><h2>没有待核对项</h2>${button('filter','显示全部节点')}</div>`:row(find(0),0)}</div>
 ${ctx.published?`<div class="nodeFoot">本版本已发布，复制为草稿后可编辑。${button('versions','管理版本')}</div>`:''}`;
}
function begin(mode,paint=true){
 const n=picked();
 remember();delete scrolls.edit;
 const adding=mode!=='edit';
 editing=adding?{id:Math.max(...ctx.nodes.map(n=>n.id))+1,kind:mode==='supplement'?'subquestion':'paragraph',name:'',text:'',pages:[page],clipPage:page,box:null,role:'',place:mode==='sibling'?'sibling':'child',mode}:
 {...structuredClone(n),name:name(n),text:n.text||'',role:n.role||'',mode};
 editing.data??='';originalPage=page;original=structuredClone(editing);adjusting=false;tab='tree';saveError=false;
 if(paint){render();$('#shortTitle').focus({preventScroll:true});}
}
function form(){
 const n=editing,adding=n.mode!=='edit',c=review(),correcting=c&&!c.result&&(n.mode==='supplement'||!adding&&!c.missing);
 const place=adding&&n.mode!=='supplement'?`<label>插入位置${select('place','插入位置',opt('child','下级节点',n.place)+(selected?opt('sibling','同级节点',n.place):''))}</label>`:'';
 return `<div class="panelTop"><b>${adding?n.mode==='supplement'?'补内容节点':'新增节点':'编辑节点'}</b><small id="changed">${dirty()?'修改未保存':pages(picked())}</small>${button('cancel','返回内容树')}</div>
 <div class="editBody">
 ${correcting?`<div class="notice warn">${esc(c.advice)}</div>`:''}
 ${adding?`<p>相对节点　<b>${esc(name(picked()))}</b></p>`:''}
 <div class="formGrid">${place}<label>类型${select('kind','节点类型',Object.entries(kindNames).filter(([k])=>!['book','unit'].includes(k)||k===n.kind).map(([k,v])=>opt(k,v,n.kind)).join(''))}</label>
 <label ${roleAllowed(n.kind)?'':'hidden'}>教学性质${select('role','教学性质',['','原理讲解','开放提问'].map(v=>opt(v,v||'沿用节点类型',n.role)).join(''))}</label>
 <label>来源页${select('origin','来源页',(n.pages.length>1?opt('all',pages(n),'all'):'')+bookPages.map(p=>opt(p,'第 '+p+' 页',n.pages.length===1?n.pages[0]:0)).join(''),n.pages.length>1||adjusting?'disabled':'')}</label></div>
 <label>目录短标题 <small>正文超过 26 字时必填</small><input id="shortTitle" class="field" value="${esc(n.name)}" placeholder="概括这段内容" maxlength="40"></label>
 <label>教材正文<textarea id="bodyText" rows="3" placeholder="按原页录入，公式可独立成行">${esc(n.text)}</textarea></label>
 <div class="clipHead"><b>节点截图</b>${adjusting?(tall()?button('pageTab','返回原页确认选区'):'<small>确认选区后再保存节点</small>'):button('adjust',n.box?'调整原图选区':'框选原图')}</div>
 <div id="thumbnail">${preview(n)}</div>
 ${adjusting?'<small>拖动边框或手柄调整。方向键移动，按住 Shift 微调。</small>':''}
 <details id="structurePanel"><summary>结构化内容</summary><div id="structured">${structure(n)}</div>
 <label>结构化数据 <small>选填，使用 JSON 对象</small><textarea id="dataField" rows="3" placeholder='例如 {"标注":"150 cm"}'>${esc(n.data)}</textarea></label></details>
 </div>
 <div class="editFoot"><div id="formError" role="alert" ${saveError?'':'hidden'}>${saveError?'保存失败，修改仍保留在本页。请重试。':''}</div>
 <div class="rowActions">${!adding?button('delete','删除节点','danger'):''}<span></span>${button('cancel','取消','aux')}${button('save',saveError?'重试保存':correcting?'保存并完成核对':'保存节点','primary',adjusting||!connected?'disabled':'')}</div></div>`;
}
function structure(n){
 return (n.text||'').split('\n').filter(Boolean).map((s,i)=>`<p><small>${i+1} · ${/^(图示|图中标注)/.test(s)?'图注':/^[\d\s□×÷+=/－.]+$/.test(s)?'算式':'正文'}</small>　${esc(s)}</p>`).join('')||'<small>暂无正文</small>';
}
function syncForm(){
 if(!editing)return;
 $('#changed').textContent=dirty()?'修改未保存':pages(picked());
 $('#thumbnail').innerHTML=preview(editing);
 $('#structured').innerHTML=structure(editing);
}
