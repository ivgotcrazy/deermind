const readingCases={
 read:['S12 · 继续读第 3 页','打开目录，试试继续阅读与点章节卡片。点页码可直达第 2 至 10 页。'],
 fromHome:['F06 · 从首页看教材','点首页的「看教材」，从第 3 页继续阅读。打开目录，试试第二节的 14 项能力。'],
 fromArchive:['F06 · 从档案查教材出处','在能力详情里点教材出处，返回时保留详情和原来的列表。'],
 aspectDetail:['S16 · 选择独立','把分数平均分给几个人。切换到理解，再点同一方面查看整项操作。'],
 first:['S12 · 第一页','检查第一页不能再往前，点页码直达末页。'],
 last:['S12 · 最后一页','末页不能再向后翻。点页码换页或查看目录。'],
 zoomed:['S12 · 放大阅读','拖动浏览长页，回目录继续阅读，再切换横竖屏。'],
 versionError:['S12 · 教材版本不符','本空间的目标需要另一版教材。先确认无法引用当前原页，然后重新核对。草稿会保留。'],
 changed:['S12 · 旧版教材引用','从历史消息打开引用，教材版本有变时只提示这次定位失效，不自动替换原引用。'],
 select:['S13 · 点题与框选','点原题或框选自己的范围，引用到输入框，翻页后提问，再点消息里的原出处。'],
 selectionDraft:['S13 · 引用和未交的作答','输入一部分作答，再框选书页、附到提问，检查还没交的答案。'],
 titleLong:['S14 · 章节标题较长','核对换行、书页和能力入口，无需打开章节就能查看能力。'],
 noLinks:['S14 · 本节未关联能力','第四节暂时没有能力，仍可阅读，其他章节可以查看能力。'],
 unavailable:['S14 · 暂时缺少原页','目录中有一节暂时没有书页，可以先看本节能力或查其他内容。']
};
function setupReading(w,key){
 const m=w.mat;
 if(['read','fromHome','zoomed','titleLong','noLinks','unavailable','spaceChapter'].includes(key))
   Object.assign(m,{page:3,box:null,center:[.51,.49]});
 if(key==='fromHome')w.view=0;
 if(key==='versionError'){m.wrongEdition=true;w.rooms.teach.draft='还想请你帮我看看'}
 if(key==='changed'){
   const a=w.rooms.teach;
   a.turns=[teacherNote('上次我们从这幅图开始，找一找哪部分代表整体。',{...bookRef(3,spots[3][0]),edition:'previous'})];
   a.draft='这道题里的整体是';
 }
 if(key==='fromArchive'){w.view=3;w.goal=1;w.entryAbility=4}
 if(key==='last')Object.assign(m,{page:10,box:null});
 if(key==='aspectDetail')Object.assign(m,{tab:1,chapter:0,openSkill:0,aspect:0});
 if(key==='first')m.box=null;
 if(key==='zoomed')Object.assign(m,{fit:false,zoom:1.75,box:spots[3][0]});
 if(key==='select')Object.assign(m,{page:8,box:null,center:[.5,.756]});
 if(['titleLong','noLinks','unavailable'].includes(key))m.screen='directory';
 if(key==='selectionDraft'){w.active='height';Object.assign(m,{page:8,box:spots[8][0],center:[.5,.76]})}
}
function openSource(id,page,box=null){
 const m=W.mat, list=document.querySelector('[data-scroll=abilities]');
 m.origin={id,page,archive:W.view===3,offset:list?.scrollTop||0};
 closeLayer();
 if(W.view!==1)visit(1);
 jumpPage(page,box);
}
function readingAction(cmd,arg,extra,el){
 if(cmd==='verifyBook'){
   const owner=W,m=W.mat;
   if(m.verifying||offlineNow)return true;
   m.verifying=true;refreshMaterial();
   setTimeout(()=>{
     m.verifying=false;
     if(!offlineNow)m.wrongEdition=false;
     if(W!==owner||W.view!==1)return;
     refreshMaterial();
     if(!m.wrongEdition)announce('已找到学习目标对应的教材。');
   },550);
   return true;
 }
 if(cmd==='newDirectory'){closeLayer();materialAction('directory');return true}
 if(cmd==='picks'){
   const p=W.mat.page;
   const items=spots[p].map((s,i)=>control('pickArea:'+i,esc(s[0])+right,'entry')).join('');
   showLayer('第 '+p+' 页 · 选一道题',items+'<p class="pick-hint">没有想找的内容？也可以自己框选。</p>'+control('beginDraw','自己框选','action'));
   return true;
 }
 if(cmd==='beginDraw'){closeLayer();materialAction('draw');return true}
 if(cmd==='pickArea'){
   closeLayer();materialAction('spot',+arg);
   document.querySelector('[data-do=citeBook]')?.focus({preventScroll:true});return true;
 }
 if(cmd==='archiveSource'){openSource(+arg,+extra);return true}
 if(cmd==='returnOrigin'){
   const m=W.mat,o=m.origin;delete m.origin;
   if(!o)return true;
   if(o.archive){visit(3);skillDrawer(o.id)}
   else{
     m.tab=1;m.positions.abilities=o.offset;
     refreshMaterial();
     const target=document.querySelector(`[data-do="skillSource:${o.id}:${o.page}"]`);
     if(target){
       target.focus({preventScroll:true});
       target.scrollIntoView({block:'nearest',inline:'nearest'});
     }
   }
   return true;
 }
 return false;
}
function pageReply(r){
 const hints={
  '平均分成 3 份':'这里要分成 3 份。先把每个五分之一再分成 3 小份，合起来是 12 个十五分之一。你能看出每人分到几个吗？',
  '圈出平均分的量':'先找出参加平均分的那一部分。',
  '等式两边同乘':'等式两边同时乘同一个数，等式仍然成立。你想问的是为什么选择这个数吗？',
  '聪聪一家人的身高':'第一问把妈妈的身高看作整体，第二问的整体又是谁的身高呢？',
  '长颈鹿的饮水量':'早晨喝的 2 升占全天的五分之二。先想想，全天的五分之一有多少升？'
 };
 const title=r.box?.[0];
 if(r.page===2&&['方法一','方法二'].includes(title))return '这里把涂色的 4 格分成两份，每份有 2 格。想一想，每份占整张纸的几分之几？';
 return hints[title]||(r.box?'我们一起看你圈出的部分。你想从哪一步开始？':'这一页里，你最想问的是哪一步？');
}
const boxCenter=box=>[box[1]+box[3]/2,box[2]+box[4]/2];
function retryPage(){
 const workspace=W,m=workspace.mat,p=m.page;
 if(m.pendingPage||offlineNow)return;
 const key=m.ticket=(m.ticket||0)+1;
 m.pendingPage=true;refreshMaterial();
 setTimeout(()=>{
   if(key!==m.ticket||!m.pendingPage||m.page!==p)return;
   m.pendingPage=false;
   if(!offlineNow){m.bad=false;m.recovered=true}
   if(workspace===W&&W.view===1&&m.tab===0&&m.screen==='page'){
     refreshMaterial();
     announce(m.bad?'请先重新连接，再试一次。':'已打开第 '+p+' 页。');
   }
 },500);
}
