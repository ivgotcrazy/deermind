"use strict";

const {items, rules, paths} = window.CATALOG;
const $ = sel => document.querySelector(sel);
const escapeText = s => String(s).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
const byId = new Map(items.map(x => [x.id, x]));
const states = ["待评审", "需调整", "已确认", "已实施", "已验收"];
const sides = ["学生端","管理端","跨端联动"];
const devices = [[1366,768,"电脑"], [1024,768,"横屏"], [768,1024,"竖屏"]];
const kind = x => x.steps ? "flows" : "pages";
const drawings = {
  menu:"M3 5h18M3 12h18M3 19h18", book:"M12 6a8 8 0 0 0-9-1v14a8 8 0 0 1 9 1 8 8 0 0 1 9-1V5a8 8 0 0 0-9 1v14",
  chart:"M3 3v18h18M8 16v-4m5 4V6m5 10V9", box:"M3 4h18v4H3zM5 8v12h14V8M10 12h4",
  search:"M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0Zm-2 5 6 6", left:"m15 5-7 7 7 7",right:"m9 5 7 7-7 7",
  pc:"M2 4h20v13H2zM8 21h8m-4 0v-4", wide:"M2 5h20v14H2zM18.5 12v.2",tall:"M5 2h14v20H5zM12 18h.2",
  yes:"m4 12 5 5L20 6",flag:"M6 21V4c5-4 8 4 14 0v10c-6 4-9-4-14 0",minus:"M5 12h14", close:"m6 6 12 12M18 6 6 18",
  photo:"M3 4h18v16H3zM3 16l5-5 4 4 3-3 6 6M15 9h.2", full:"M4 10V4h6M4 14v6h6m4-16h6v6m0 4v6h-6",
  upload:"M12 16V3m-5 5 5-5 5 5M3 16v5h18v-5", download:"M12 3v13m-5-5 5 5 5-5M3 16v5h18v-5",
  expand:"M5 9l7 7 7-7", reopen:"M3 10a9 9 0 1 1 2 8M3 4v6h6", add:"M12 4v16M4 12h16", back:"M20 12H4m7-7-7 7 7 7"
};
const icon = name => '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+drawings[name]+'"/></svg>';
document.querySelectorAll("[data-icon]").forEach(el => el.insertAdjacentHTML("afterbegin",icon(el.dataset.icon)));
const button = (action,symbol,label) => `<button class="icon" data-do="${action}" title="${label}" aria-label="${label}">${icon(symbol)}</button>`;
const idTag = id => `<span class="code">${id}</span>`;
const selections = n => states.map((s,i)=>`<option value="${i}" ${i===n?"selected":""}>${s}</option>`).join("");
const storageKey = "deermind.m1.ui.review.1";
let records = {}, canWrite = true;
const blank = () => ({status:0, checks:{}, draft:"", priority:"意见", notes:[]});
const status = x => records[x.id]?.status || 0;
const openCount = x => records[x.id]?.notes.filter(n=>!n.done).length || 0;
const currentRecord = () => records[current.id] ||= blank();
let current = byId.get(location.hash.slice(1)) || items[0];
let mode = kind(current), side = current.side, visible = [], device = 0, comparing = false, fromFlow = history.state?.origin || "", stepOrder = history.state?.order;
let photoTarget, timer;
const temporary = new Map();
const priorities = ["意见","P1 阻断","P2 重要","P3 细节"];
const marks = ["未查","通过","有问题","不适用"];

function notify(message) {
  clearTimeout(timer);
  $("#toast").textContent=message;
  timer=setTimeout(()=>$("#toast").textContent="",3400);
}
function decode(data) {
  const validNote = n => n && typeof n.text==="string" && priorities.includes(n.priority) &&
    typeof n.done==="boolean" && typeof n.date==="string" && devices.some(d=>d[2]===n.device);
  if (data?.format!==storageKey || !data.records || typeof data.records!=="object" || Array.isArray(data.records))
    throw Error("文件格式不匹配");
  for(const [id,r] of Object.entries(data.records)) {
    if(!byId.has(id) || !Number.isInteger(r?.status) || !states[r.status] ||
       !r.checks || typeof r.checks!=="object" || Array.isArray(r.checks) ||
       Object.entries(r.checks).some(([k,v])=>!rules.some(x=>x.id===k) || !Number.isInteger(v) || !marks[v]) ||
       typeof r.draft!=="string" || !priorities.includes(r.priority) || !Array.isArray(r.notes) || !r.notes.every(validNote))
      throw Error("记录无效，已保留原数据");
  }
  return data.records;
}
const encode = () => JSON.stringify({format:storageKey, date:new Date().toISOString(), records},null,2);
function save() {
  try {
    if(!canWrite) throw Error();
    localStorage.setItem(storageKey,encode());
    $("#saveState").textContent="已保存到本机";
  } catch { $("#saveState").textContent="未保存，请导出"; }
}
try {
  const data=localStorage.getItem(storageKey);
  if(data) records=decode(JSON.parse(data));
  $("#saveState").textContent="本机记录";
} catch {
  canWrite=false;
  $("#saveState").textContent="本地读取失败，请导出";
}

// 清单切换不改变已有意见。直接定位时解除不相符的筛选条件。
$("#filter").innerHTML='<option value="">全部状态</option>'+selections(-1)+'<option value="open">有未处理意见</option>';
function nav() {
  document.querySelectorAll("[data-kind]").forEach(el=>el.setAttribute("aria-pressed",el.dataset.kind===mode));
  $("#sides").innerHTML=sides.slice(0,mode==="flows"?3:2).map(s=>{
    const count=items.filter(x=>kind(x)===mode && x.side===s).length;
    return `<button data-side="${s}" aria-pressed="${s===side}">${s.replace("联动","")} <small>${count}</small></button>`;
  }).join("");
  const q=$("#find").value.trim().toLowerCase(), filter=$("#filter").value;
  const scope=items.filter(x=>kind(x)===mode && x.side===side);
  visible=scope.filter(x=>(!q || Object.values(x).join(" ").toLowerCase().includes(q)) &&
    (!filter || (filter==="open"?openCount(x)>0:status(x)===Number(filter))));
  $("#count").textContent=visible.length+" / "+scope.length;
  const list=$("#list"), y=list.scrollTop;
  let group="";
  list.innerHTML=visible.map(x=>{
    const heading=group===x.group?"":`<h3>${x.group}</h3>`;
    group=x.group;
    return heading+`<button class="item" data-go="${x.id}" aria-current="${x===current}" title="${x.name} · ${states[status(x)]}">${idTag(x.id)}<span>${x.name}</span>${openCount(x)?'<b class="bubble">'+openCount(x)+'</b>':'<i class="dot s'+status(x)+'"></i>'}</button>`;
  }).join("") || '<div class="empty">当前范围没有匹配项<button data-do="reset">清除筛选</button></div>';
  list.scrollTop=y;
  setJumps();
  const done=items.filter(x=>status(x)>=2).length;
  $("#progress").innerHTML=`<span class="row"><span>设计已确认</span><b>${done} / ${items.length}</b></span><progress max="${items.length}" value="${done}"></progress><span class="row muted">查看评审总览 ${icon("right")}</span>`;
}
function setJumps() {
  const jumps=document.querySelectorAll(".jumps button");
  if(!jumps.length)return;
  const i=visible.indexOf(current), count=visible.length;
  jumps.forEach(btn=>btn.disabled=count===0 || (count===1 && i===0));
  if(!count)return;
  jumps[0].dataset.go=visible[i<=0?count-1:i-1].id;
  jumps[1].dataset.go=visible[(i+1)%count].id;
}
function focusRow() {
  const el=$('.item[aria-current=true]');
  if(el) el.scrollIntoView({block:"nearest"});
  else $("#list").scrollTop=0;
}
function resetFilter(){ $("#find").value=""; $("#filter").value=""; }
function go(id,origin="",push=true,order) {
  const next=byId.get(id);
  if(!next) return;
  if(!visible.includes(next)) resetFilter();
  fromFlow=origin;
  stepOrder=order;
  current=next;
  mode=kind(current);
  side=current.side;
  if(push && location.hash!=="#"+id) history.pushState({origin,order},"","#"+id);
  document.body.classList.remove("showNav");
  nav();
  render();
  focusRow();
  $("main").scrollTop=0;
}
function followAddress(){
  const id=location.hash.slice(1);
  if(id==="global" || window.CATALOG.review.topics.some(t=>t.id===id))return showGlobal(id);
  $("#pop").close();
  go(id||"S01",history.state?.origin||"",false,history.state?.order);
}
window.onpopstate=followAddress;
function scope(m,s) {
  mode=m;
  side=m==="pages" && s===sides[2]?sides[0]:s;
  resetFilter();
  nav();
  go(visible[0].id);
}
$("#find").oninput=$("#filter").onchange=nav;
$("#toggle").onclick=()=>document.body.classList.toggle(matchMedia("(max-width:1100px)").matches?"showNav":"hideNav");
$("#shade").onclick=()=>document.body.classList.remove("showNav");
document.addEventListener("keydown",e=>{ if(e.key==="Escape")document.body.classList.remove("showNav"); });

// 按截图内容归类。路径仅用于读取当前工作区留档，不把验收资产复制进文档。
const photos = {
  "A45": "qt-handoff/notebook-stage234/admin-external-{w}-1798318441685.png",
  "A48": "qt-handoff/notebook-stage234/admin-answers-{w}-1798319177145.png",
  "A49": "qt-handoff/notebook-stage234/admin-preview-{w}-1798319177145.png",
  "A50": ".artifacts/question-types/admin-single-edit.png",
  "A54": "qt-handoff/notebook-stage234/admin-scope-queue-{w}-1798319177145.png",
  "S01": "m1-student-archive-v01/before/S01-{w}.png",
  "S02": "m1-student-entry-v01/before/S02-{w}.png",
  "S03": "m1-student-entry-v01/before/S03-{w}.png",
  "S04": "m1-student-entry-v01/before/S04-{w}.png",
  "S05": "m1-student-entry-v01/before/S05-{w}.png",
  "S06": "m1-student-entry-v01/before/S06-{w}.png",
  "S07": "m1-student-archive-v01/before/S07-{w}.png",
  "S08": "m1-student-archive-v01/before/S08-{w}.png",
  "S09": "m1-student-archive-v01/before/S09-{w}.png",
  "S10": "m1-student-archive-v01/before/S10-{w}.png",
  "S11": "m1-student-archive-v01/before/S11-{w}.png",
  "S12": "m1-student-reading-v01/before/S12-{w}.png",
  "S13": "m1-student-reading-v01/before/S13-{w}.png",
  "S14": "m1-student-reading-v01/before/S14-{w}.png",
  "S15": "m1-student-reading-v01/before/S15-{w}.png",
  "S16": "m1-student-reading-v01/before/S16-{w}.png",
  "S17": "m1-student-reading-v01/before/S17-{w}.png",
  "S18": "m1-student-study-v01/before/S18-{w}.png",
  "S19": "m1-student-study-v01/before/S19-{w}.png",
  "S20": "m1-student-study-v01/before/S20-{w}.png",
  "S21": "m1-student-study-v01/before/S21-{w}.png",
  "S22": "m1-student-study-v01/before/S22-{w}.png",
  "S23": "m1-student-study-v01/before/S23-{w}.png",
  "S24": "m1-student-practice-v01/before/S24-{w}.png",
  "S25": "m1-student-practice-v01/before/S25-{w}.png",
  "S26": "m1-student-practice-v01/before/S26-{w}.png",
  "S27": "m1-student-practice-v01/before/S27-{w}.png",
  "S28": "m1-student-practice-v01/before/S28-{w}.png",
  "S29": "m1-student-practice-v01/before/S29-{w}.png",
  "S30": "m1-student-practice-v01/before/S30-{w}.png",
  "S31": "m1-student-practice-v01/before/S31-{w}.png",
  "S32": "m1-student-practice-v01/before/S32-{w}.png",
  "S33": "m1-student-exam-v01/before/S33-{w}.png",
  "S34": "m1-student-exam-v01/before/S34-{w}.png",
  "S35": "m1-student-exam-v01/before/S35-{w}.png",
  "S36": "m1-student-exam-v01/before/S36-{w}.png",
  "S37": "m1-student-exam-v01/before/S37-{w}.png",
  "S38": "m1-student-exam-v01/before/S38-{w}.png",
  "S39": "m1-student-notebook-v01/before/S39-{w}.png",
  "S40": "m1-student-notebook-v01/before/S40-{w}.png",
  "S41": "m1-student-notebook-v01/before/S41-{w}.png",
  "S42": "m1-student-notebook-v01/before/S42-{w}.png",
  "S43": "m1-student-notebook-v01/before/S43-{w}.png",
  "S44": "m1-student-notebook-v01/before/S44-{w}.png",
  "S45": "m1-student-notebook-v01/before/S45-{w}.png",
  "S46": "m1-student-notebook-v01/before/S46-{w}.png",
  "S47": "m1-student-notebook-v01/before/S47-{w}.png",
  "S48": "m1-student-notebook-v01/before/S48-{w}.png"
};
const rootPath = "../../../../../";
const adminEntryPreview={A01:"login",A02:"navigation",A03:"copyDenied",A04:"domains",A05:"domainCreate",A06:"domainDelete",A07:"courses",A08:"courseEdit",A09:"courseDelete",A10:"courseNav"};
const adminEditionsPreview={"A16":"versions","A17":"confirm","A18":"parsing","A19":"label","A20":"pendingTree","A21":"proof","A22":"detail","A23":"edit","A24":"crop","A25":"deleteTree","A26":"publishBlocked"};
const adminModelsPreview={"A27":"models","A28":"generate","A29":"workspace","A30":"knowledge","A31":"evidence","A32":"sources","A33":"newKC","A34":"task","A35":"editTask","A36":"relations","A37":"remove","A38":"review","A39":"candidates","A40":"legacy"};
const adminQuestionsPreview={"A45": "list", "A46": "height", "A47": "original", "A48": "answers", "A49": "mixed", "A50": "revise", "A51": "editChoice", "A52": "editPics", "A53": "stop", "A54": "scope-queue", "A55": "scope-main"};
const adminTargetsPreview={"A56": "list", "A57": "course", "A58": "tasks", "A59": "preview", "A60": "ready", "A61": "publish", "A62": "remove"};
const adminSpacesPreview={A63:"list",A64:"book",A65:"goal",A66:"evidence",A67:"events",A68:"detail"};
const adminAiPreview={A69:"assign",A70:"choose",A71:"check",A72:"history",A73:"discard",A74:"models",A75:"providers",A76:"providerEdit",A77:"modelEdit",A78:"usage"};
const receiptScene={A54:'scope-studentQueue',A55:'scope-student',A46:'scope-studentItem'};
const flowScenes={F47:['chapter','height','original','chapter'],F48:['list','new','editChoice','editPics','revise'],F49:['height','answers','free','approve','list'],F50:['height','parse','answers','stop'],
  F51:['list','course','tasks','preview','ready','models','pinned','pinnedTasks'],
  F52:['list','ready','publish','publishedList','remove'],
  F53:['list','book','knowledge','task','evidence'],
  F54:['list','events','filtered','detail','references','eventSource','detail','filtered'],
  F55:['providers','providerEdit','models','modelEdit','usage'],
  F56:['assign','choose','check','history','restore'],
  F57:['choose','discard','usage','assign']};
// 同一流程有多个步骤会进入同一个页面。返回时保留原步骤指定的场景。
const stepScene=id=>byId.get(fromFlow)?.steps?.[stepOrder]?.[0]===id&&flowScenes[fromFlow]?.[stepOrder];
const questionScene=id=>fromFlow==='F61'&&receiptScene[id]||stepScene(id)||adminQuestionsPreview[id];
const targetScene=id=>fromFlow==='F51'&&id==='A27'?'models':adminTargetsPreview[id]&&(stepScene(id)||adminTargetsPreview[id]);
const spaceScene=id=>adminSpacesPreview[id]&&(stepScene(id)||adminSpacesPreview[id]);
const aiScene=id=>adminAiPreview[id]&&(stepScene(id)||adminAiPreview[id]);
const studentReceipt=id=>fromFlow==='F61'&&['S42','S45','S39'].includes(id);
const adminAnchorsPreview={A41:"queue",A42:"compare",A43:"exclude",A44:"edit"};
const adminOriginalPreview={A11:"bind",A12:"list",A13:"import",A14:"preview",A15:"remove"};
function archive(id,width) {
  if(adminEntryPreview[id])return {src:rootPath+"output/playwright/m1-admin-entry-v01/before/"+id+"-"+width+".png",label:"当前组件 · 模拟数据"};
  if(adminEditionsPreview[id])return {src:rootPath+"output/playwright/m1-admin-editions-v01/before/"+id+"-"+width+".png",label:"当前组件 · 模拟数据"};
  if(adminModelsPreview[id])return {src:rootPath+"output/playwright/m1-admin-models-v01/before/"+id+"-"+width+".png",label:"当前组件 · 模拟数据"};
  if(adminQuestionsPreview[id])return {src:rootPath+"output/playwright/m1-admin-questions-v01/before/"+id+"-"+width+".png",label:"当前组件 · 模拟数据"};
  if(adminTargetsPreview[id])return {src:rootPath+"output/playwright/m1-admin-targets-v01/before/"+id+"-"+width+".png",label:"当前组件 · 模拟数据"};
  if(adminSpacesPreview[id])return {src:rootPath+"output/playwright/m1-admin-spaces-v01/before/"+id+"-"+width+".png",label:"当前组件 · 模拟数据"};
  if(adminAiPreview[id])return {src:rootPath+"output/playwright/m1-admin-ai-v01/before/"+id+"-"+width+".png",label:"当前组件 · 模拟数据"};
  if(adminAnchorsPreview[id])return {src:rootPath+"output/playwright/m1-admin-anchors-v01/before/"+id+"-"+width+".png",label:"当前组件 · 模拟数据"};
  if(adminOriginalPreview[id])return {src:rootPath+"output/playwright/m1-admin-original-v01/before/"+id+"-"+width+".png",label:"当前组件 · 模拟数据"};
  let path=photos[id];
  if(!path || (width!==1366 && !path.includes("{w}"))) return;
  path=path.replace("{w}",width);
  const label=archivePreview[id]||readingPreview[id]||studyPreview[id]||practicePreview[id]||examPreview[id]||notebookPreview[id]?"当前组件 · 模拟数据":path.startsWith("m1-student-entry-v01/")?(id==="S06"?"当前组件 · 入空间前账号 · 模拟数据":"当前组件 · 模拟数据"):path.startsWith("student-v105")?"学生端 v105":path.startsWith("qt-client")?"题型组件":
    path.startsWith("qt-handoff/notebook-live")?"错题本 412":path.startsWith("qt-handoff")?"错题本联验":"题型联验";
  return {src:rootPath+(path.startsWith(".")?"":"output/playwright/")+path,label};
}
const entryPreview={S02:"start",S03:"assent",S04:"choose",S05:"firstSpace",S06:"choose"};
const archivePreview={S01:"all",S07:"goals",S08:"strengthen",S09:"ability",S10:"records",S11:"recordReview"};
const readingPreview={S12:"read",S13:"select",S14:"directory",S15:"skills",S16:"aspectDetail",S17:"adopted"};
const studyPreview={S18:"learn",S19:"draft",S20:"progress",S21:"supplement",S22:"received",S23:"retest"};
const practicePreview={S24:"height",S25:"select",S26:"blank",S27:"mixed",S28:"drawing",S29:"camera",S30:"shared",S31:"missing",S32:"feedback"};
const notebookPreview={S39:"list",S40:"detail",S41:"picked",S42:"choose",S43:"edit",S44:"crop",S45:"progress",S46:"explain",S47:"similar",S48:"remove"};
const examPreview={S33:"scope",S34:"plan",S35:"milk",S36:"leave",S37:"lost",S38:"report"};
function original(id) {
  if(adminEntryPreview[id])return ["阶段 4 第一批 v0.1","admin-entry/index.html?pure&scene="+adminEntryPreview[id]];
  if(adminEditionsPreview[id])return ["阶段 4 第三批 v0.1","admin-editions/index.html?pure&scene="+adminEditionsPreview[id]];
  if(targetScene(id))return ["阶段 4 第七批 v0.1","admin-targets/index.html?pure&scene="+targetScene(id)];
  if(spaceScene(id))return ["阶段 4 第八批 v0.1","admin-spaces/index.html?pure&scene="+spaceScene(id)];
  if(aiScene(id))return ["阶段 4 第九批 v0.1","admin-ai/index.html?pure&scene="+aiScene(id)];
  if(adminModelsPreview[id])return ["阶段 4 第四批 v0.1","admin-models/index.html?pure&scene="+adminModelsPreview[id]];
  if(fromFlow==="F60"&&id==="S40")return ["F60 · 第 2 题原题","student-exam/index.html?pure&scene=savedQuestion"];
  if(studentReceipt(id))return ["F61 · 果汁的体积 · 模拟交接","admin-questions/receipt.html?pure&scene=mixture&step="+id];
  if(adminQuestionsPreview[id])return ["阶段 4 第六批 v0.1","admin-questions/index.html?pure&scene="+questionScene(id)+(fromFlow==="F61"?"&joint=F61":"")];
  if(adminAnchorsPreview[id])return ["阶段 4 第五批 v0.1","admin-anchors/index.html?pure&scene="+adminAnchorsPreview[id]];
  if(adminOriginalPreview[id])return ["阶段 4 第二批 v0.1","admin-original/index.html?pure&scene="+adminOriginalPreview[id]];
  if(examPreview[id])return ["阶段 3 · 正式检测与讲评 v0.2","student-exam/index.html?pure&scene="+examPreview[id]];
  if(practicePreview[id])return ["阶段 3 · 随堂练习与作答 v0.2","student-practice/index.html?pure&show&scene="+practicePreview[id]];
  if(studyPreview[id])return ["阶段 3 · 学习室与复测 v0.2","student-study/index.html?pure&scene="+studyPreview[id]];
  if(readingPreview[id])return ["阶段 3 · 教材与能力 v0.2","student-reading/index.html?pure&scene="+readingPreview[id]];
  if(archivePreview[id])return ["阶段 3 · 首页与学习档案 v0.3","student-archive/index.html?pure&scene="+archivePreview[id]];
  if(entryPreview[id])return ["阶段 3 · "+(id==="S06"?"进入空间前的账号":"入口与空间")+" v0.3","student-entry/index.html?pure&scene="+entryPreview[id]];
  if(notebookPreview[id])return ["阶段 3 · 错题本 v0.2","student-notebook/index.html?pure&scene="+notebookPreview[id]];
}
function details(x) {
  const info = x.steps ? [["前提",x.entry],["另测分支",x.states],["预期结果",x.expect]]:
    [["入口",x.entry],["主要操作",x.actions],["核对状态",x.states],["预期结果",x.expect]];
  return `<dl>${info.map(([k,v])=>`<dt>${k}</dt><dd>${escapeText(v)}</dd>`).join("")}</dl>`;
}
// A26 同时用于教材和模型版本。F45 在模型版本上核对基准题发布条件。
const modelProgress=()=>current.id==="A18" && fromFlow==="F38";
const modelGate=()=>current.id==="A26" && fromFlow==="F45";
const imageKey = pane => [modelGate()?"A26-model":current.id,device,pane].join("-");
function pane(part) {
  const [width,height]=devices[device];
  const custom=temporary.get(imageKey(part));
  const gate=modelGate()||modelProgress();
  const pic=custom || (part==="left" && (gate?{...archive("A27",width),label:"模型版本列表 · 模拟数据"}:archive(current.id,width)));
  const proto=part==="right" && !custom && (gate?[modelProgress()?"模型提炼进度":"模型发布检查","admin-models/index.html?pure&scene="+(modelProgress()?"modelRunning":"modelAnchors")]:original(current.id));
  const entry=adminEntryPreview[current.id]||adminOriginalPreview[current.id]||adminEditionsPreview[current.id]||adminModelsPreview[current.id]||adminAnchorsPreview[current.id]||adminQuestionsPreview[current.id]||adminTargetsPreview[current.id]||adminSpacesPreview[current.id]||adminAiPreview[current.id]||entryPreview[current.id]||archivePreview[current.id]||readingPreview[current.id]||studyPreview[current.id]||practicePreview[current.id]||examPreview[current.id]||notebookPreview[current.id];
  const label=custom?"本次选图":pic?(entry?"":"历史留档 · ")+pic.label:proto?(entry?"交互样板 · ":"原有原型 · ")+proto[0]:part==="left"?"现状待补图":"新方案待设计";
  const hint=part==="left"?"选择当前页面截图":"选择拟议方案截图";
  const title=part==="left"?"现状":"对照";
  return `<section class="pane">
    <div class="row cap"><span title="${label}">${label}</span><div class="actions">
    ${custom?button("remove-"+part,"reopen","移除临时图，恢复内置参考"):""}
    ${proto&&adminEntryPreview[current.id]?'<a href="admin-entry/index.html?scene='+adminEntryPreview[current.id]+'&device='+width+'" target="_blank" rel="noopener">全部场景</a>':""}
    ${proto&&!gate&&adminEditionsPreview[current.id]?'<a href="admin-editions/index.html?scene='+adminEditionsPreview[current.id]+'&device='+width+'" target="_blank" rel="noopener">全部场景</a>':""}
    ${proto&&targetScene(current.id)?'<a href="admin-targets/index.html?scene='+targetScene(current.id)+'&device='+width+'" target="_blank" rel="noopener">全部场景</a>':""}
    ${proto&&spaceScene(current.id)?'<a href="admin-spaces/index.html?scene='+spaceScene(current.id)+'&device='+width+'" target="_blank" rel="noopener">全部场景</a>':""}
    ${proto&&aiScene(current.id)?'<a href="admin-ai/index.html?scene='+aiScene(current.id)+'&device='+width+'" target="_blank" rel="noopener">全部场景</a>':""}
    ${proto&&!targetScene(current.id)&&(gate||adminModelsPreview[current.id])?'<a href="admin-models/index.html?scene='+(modelProgress()?"modelRunning":gate?"modelAnchors":adminModelsPreview[current.id])+'&device='+width+'" target="_blank" rel="noopener">全部场景</a>':""}
    ${proto&&adminQuestionsPreview[current.id]?'<a href="admin-questions/index.html?scene='+questionScene(current.id)+'&device='+width+'" target="_blank" rel="noopener">全部场景</a>':""}
    ${proto&&adminAnchorsPreview[current.id]?'<a href="admin-anchors/index.html?scene='+adminAnchorsPreview[current.id]+'&device='+width+'" target="_blank" rel="noopener">全部场景</a>':""}
    ${proto&&adminOriginalPreview[current.id]?'<a href="admin-original/index.html?scene='+adminOriginalPreview[current.id]+'&device='+width+'" target="_blank" rel="noopener">全部场景</a>':""}
    ${proto&&readingPreview[current.id]?'<a href="student-reading/index.html?scene='+readingPreview[current.id]+'" target="_blank" rel="noopener">全部场景</a>':""}
    ${proto&&studyPreview[current.id]?'<a href="student-study/index.html?scene='+studyPreview[current.id]+'" target="_blank" rel="noopener">全部场景</a>':""}
    ${proto&&practicePreview[current.id]?'<a href="student-practice/index.html?scene='+practicePreview[current.id]+'" target="_blank" rel="noopener">全部场景</a>':""}
    ${proto&&examPreview[current.id]?'<a href="student-exam/index.html?scene='+examPreview[current.id]+'" target="_blank" rel="noopener">全部场景</a>':""}
    ${proto&&studentReceipt(current.id)?'<a href="'+proto[1]+'" target="_blank" rel="noopener">同题场景</a>':""}
    ${proto&&!studentReceipt(current.id)&&notebookPreview[current.id]?'<a href="student-notebook/index.html?scene='+notebookPreview[current.id]+'" target="_blank" rel="noopener">全部场景</a>':""}
    ${proto&&current.id==="S06"?'<a href="student-archive/index.html?scene=draft" target="_blank" rel="noopener">空间内菜单</a>':""}
    ${button("attach-"+part,"photo",hint)}
    ${pic?button("zoom-"+part,"full","放大截图"):proto?'<a class="icon" title="单独打开对照原型" aria-label="单独打开对照原型" href="'+proto[1]+'" target="_blank" rel="noopener">'+icon("full")+'</a>':""}
    </div></div>
    ${pic?`<button class="photo" data-do="zoom-${part}" title="放大查看"><img src="${escapeText(pic.src)}" alt="${current.name} · ${title}"><span class="size"></span></button>`:
    proto?`<div class="frame" style="aspect-ratio:${width}/${height}"><iframe title="${proto[0]} 原型" width="${width}" height="${height}" src="${proto[1]}"></iframe></div>`:
    `<button data-do="attach-${part}" class="placeholder">${icon("upload")}${hint}<small>仅本次浏览使用</small></button>`}
  </section>`;
}
const deviceButtons = () => '<div class="actions devices">'+devices.map(([w,h,name],i)=>
  `<button data-device="${i}" aria-pressed="${device===i}" title="${w} × ${h}">${icon(["pc","wide","tall"][i])}${name}</button>`
).join("")+'</div>';
const resizeFrames = new ResizeObserver(entries=>{
  for(const e of entries) {
    const frame=e.target.querySelector("iframe");
    if(frame)frame.style.transform="scale("+e.contentRect.width/Number(frame.width)+")";
  }
});
const listPreview={
  S01:"homeLong",S04:"long",S05:"longSpaces",S06:"spaceMore",S07:"goalsLong",S08:"maLong",S09:"maLong",S10:"recordLong",S11:"storyLong",
  S14:"directoryLong",S15:"skillsLong",S16:"skillsLong",S18:"wrongLong",S19:"chatLong",S33:"scopeLong",S34:"scopeLong",S39:"notebookLong",S40:"notebookMore"
};
function preview(){
  resizeFrames.disconnect();
  const host=$("#stage");
  if(!host) return;
  host.innerHTML=`<div class="row toolbar">
  <div class="switch"><button data-do="single" aria-pressed="${!comparing}">现状参考</button><button data-do="compare" aria-pressed="${comparing}">并排对照</button></div>
  ${deviceButtons()}</div>
  ${listPreview[current.id]?`<div class="legend"><a href="student-lists/index.html?scene=${listPreview[current.id]}&device=${["pc","wide","tall"][device]}" target="_blank" rel="noopener">查看本页长列表与异常演示 ↗</a></div>`:""}
  <div class="panes ${comparing?"two":""}">${pane("left")}${comparing?pane("right"):""}</div>
  ${comparing?'<div class="legend">'+(adminEntryPreview[current.id]||adminOriginalPreview[current.id]||adminEditionsPreview[current.id]||adminModelsPreview[current.id]||adminAnchorsPreview[current.id]||adminQuestionsPreview[current.id]||adminTargetsPreview[current.id]||adminSpacesPreview[current.id]||adminAiPreview[current.id]?'左侧为现状截图，右侧可操作。点「全部场景」切换异常分支。':'历史原型仅作参考。点图片图标可换入本次方案，临时图片不随记录导出。')+'</div>':""}`;
  host.querySelectorAll(".frame").forEach(v=>resizeFrames.observe(v));
  host.querySelectorAll("img").forEach(img=>{
    img.onload=()=>img.nextElementSibling.textContent=img.naturalWidth+" × "+img.naturalHeight;
    img.onerror=()=>{
      const btn=img.parentElement;
      const part=btn.dataset.do.split("-")[1];
      btn.className="placeholder";
      btn.title="补充图片";
      btn.dataset.do="attach-"+part;
      btn.previousElementSibling.querySelector("span").textContent="未找到留档";
      btn.previousElementSibling.querySelector('[data-do^="zoom"]').remove();
      btn.innerHTML=icon("upload")+"本机没有此图，选择截图";
    };
  });
}
function links(list) {
  return list.map(y=>`<button class="linkrow" data-go="${y.id}">${idTag(y.id)}<span>${y.name}</span><i class="dot s${status(y)}"></i>${icon("right")}</button>`).join("");
}
function render() {
  const x=current, f=x.steps;
  const related=items.filter(y=>y.steps?.some(step=>step[0]===x.id));
  const back=byId.get(fromFlow);
  const content=f?`<div class="panel"><h2>走查路径 <small>${f.length} 步</small></h2><div class="steps">${f.map(([id,action],n)=>`<button data-step="${id}" data-order="${n}"><b>${n+1}</b><span>${escapeText(action)}<small>${id}　${byId.get(id).side} · ${byId.get(id).name}</small></span>${icon("right")}</button>`).join("")}</div></div>`:'<div class="panel" id="stage"></div>';
  $("#target").innerHTML=`
    ${back?`<button class="return" data-go="${back.id}">${icon("back")} 返回 ${back.id} · ${back.name}</button>`:""}
    <div class="row crumb"><span>${f?"交互流程":side}　/　${x.group}　/　${x.id}</span>
    <div class="actions jumps"><button class="icon" title="上一项" aria-label="上一项">${icon("left")}</button>
    <button class="icon" title="下一项" aria-label="下一项">${icon("right")}</button></div></div>
    <div class="row heading"><h1>${x.name}</h1><span class="tag">${x.type||"流程"}</span>
      <select id="status" aria-label="当前评审状态" class="s${status(x)}">${selections(status(x))}</select></div>
    ${f?'<div class="panel intro"><div class="row"><h2>走查条件</h2>'+deviceButtons()+'</div>'+details(x)+'</div>':""}
    ${content}
    ${f?"":`<div class="panel fact"><h2>走查要点</h2>${details(x)}
    <details><summary>实现位置 · ${x.source.length}</summary>${x.source.map(k=>`<a href="${rootPath}src/m1/clients/src/${paths[k]}" target="_blank" rel="noopener">${paths[k]}</a>`).join("")}</details></div>
    <div class="panel related"><h2>关联流程 <small>${related.length}</small></h2>${links(related)}</div>`}`;
  setJumps();
  preview();
  renderReview();
  document.title=x.id+" "+x.name+" · DeerMind 设计评审";
}

function renderReview() {
  const r=records[current.id] || blank();
  $("#review").innerHTML=`<div class="panel checks">
    <div class="row"><h2>评审核对</h2><span class="muted">${Object.values(r.checks).filter(Boolean).length} / ${rules.length}</span></div>
    <div class="row markKey"><span>点击名称看标准</span><span>通过　问题　不适用</span></div>
    ${rules.map(rule=>`<div class="criterion"><button class="rule" data-rule="${rule.id}">${idTag(rule.id)} ${rule.name}</button>
    <div class="marks">${["yes","flag","minus"].map((s,i)=>`<button aria-label="${rule.name} · ${marks[i+1]}" title="${marks[i+1]}，再点取消" data-check="${rule.id}" data-value="${i+1}" aria-pressed="${r.checks[rule.id]===i+1}">${icon(s)}</button>`).join("")}</div></div>`).join("")}
    </div>
    <div class="panel comments">
      <div class="row"><h2>评审意见 <small>${r.notes.length}</small></h2><select id="priority" aria-label="意见级别">${priorities.map(p=>'<option '+(r.priority===p?"selected":"")+'>'+p+'</option>').join("")}</select></div>
      <textarea id="draft" aria-label="评审意见" rows="4" placeholder="在哪一步遇到什么问题？&#10;记录实际表现、期望与证据位置…"></textarea>
      <div class="row"><span class="muted">${current.id} · ${devices[device][2]}</span><button class="primary" data-do="add">${icon("add")}记录意见</button></div>
      ${r.notes.map((n,i)=>`<article class="${n.done?"done":""}"><div class="row"><b>${current.id}-${String(r.notes.length-i).padStart(2,"0")} · ${n.priority}</b><button data-note="${i}">${n.done?"重新打开":"标记处理"}</button></div>
      <p>${escapeText(n.text)}</p><small>${n.device} · ${escapeText(n.date)} · ${n.done?"已处理":"未处理"}</small></article>`).join("")}
    </div>`;
  $("#draft").value=r.draft;
  $("#draft").oninput=e=>{currentRecord().draft=e.target.value;save();};
  $("#priority").onchange=e=>{currentRecord().priority=e.target.value;save();};
}
function dialog(title,html,cls=""){
  const pop=$("#pop");
  pop.className=cls;
  pop.innerHTML=`<div class="row modalHead"><h2 id="dialogTitle">${title}</h2>${button("close","close","关闭")}</div><div class="inner">${html}</div>`;
  if(!pop.open)pop.showModal();
}
// 专项的现场证据与个人评审记录分开，浏览不签收任何页面。
function showGlobal(id) {
  const {topics,findings}=window.CATALOG.review;
  const topic=topics.find(t=>t.id===id) || topics[0];
  const tabs=topics.map(t=>`<button data-topic="${t.id}" aria-pressed="${t===topic}">${t.id} ${escapeText(t.title)}</button>`).join("");
  const evidence=findings.filter(f=>f.topic===topic.id).map(f=>{
    const photos=f.photos.map(([name,file])=>
      `<a target="_blank" rel="noopener" href="${rootPath}output/playwright/m1-ui1/${file}">
        <img src="${rootPath}output/playwright/m1-ui1/${file}" alt="${escapeText(name)}截图"><span>${escapeText(name)} ↗</span></a>`).join("");
    return `<section class="case"><h3>${f.id}　${escapeText(f.path)} · ${escapeText(f.result)}</h3>
      <p>${escapeText(f.evidence)}</p><div class="gallery">${photos}</div>
      <p>${escapeText(f.suggestion)}</p>
      <div class="actions"><small>定位清单</small>${f.refs.map(ref=>`<button data-go="${ref}" title="${byId.get(ref).name}">${ref}</button>`).join("")}</div>
    </section>`;
  }).join("");
  dialog("M1 · 阶段 1　全局评审",`<nav aria-label="讨论议题" class="topics">${tabs}</nav>
    <section class="decision"><small>${escapeText(topic.state)}</small>
      <h3>${escapeText(topic.question)}</h3><p>${escapeText(topic.proposal)}</p>
      <p>${escapeText(topic.tradeoff)}</p>
      <small>${escapeText(topic.boundary)}</small></section>
    <small>第一单元 · 测试环境走查　点图查看原尺寸。回复议题编号和意见即可。</small>
    ${evidence}<a href="Stage1_Global_Review.md" target="_blank" rel="noopener">查阅完整评审与协作方式 ↗</a>`,"global");
  $("#pop .inner").scrollTop=0;
  $("#pop .topics [aria-pressed=true]").focus({preventScroll:true});
  $("#pop").querySelectorAll(".gallery img").forEach(img=>{
    img.onerror=()=>img.parentElement.replaceWith(Object.assign(document.createElement("small"),{textContent:img.alt+" · 本机未留图"}));
  });
}
$("#globalReview").onclick=()=>showGlobal();
function showSummary(){
  const groups=["学生端页面","管理端页面","学生端流程","管理端流程","跨端流程"];
  const lists=[...sides.slice(0,2).map(s=>items.filter(x=>x.side===s && !x.steps)),...sides.map(s=>items.filter(x=>x.side===s && x.steps))];
  const open=items.filter(openCount);
  const counts=lists.map((list,i)=>`<tr><th>${groups[i]}</th><td>${list.length}</td>${states.map((s,k)=>{
    const n=list.filter(x=>status(x)===k).length;
    return '<td>'+(n?`<button data-group="${i}" data-value="${k}" title="筛选${groups[i]} · ${s}">${n}</button>`:"0")+'</td>';
  }).join("")}</tr>`).join("");
  dialog("评审总览",`<div class="tableWrap"><table><thead><tr><th>范围</th><th>总数</th>${states.map(s=>"<th>"+s+"</th>").join("")}</tr></thead><tbody>${counts}</tbody></table></div>
  <p>点数字查看对应清单。设计已确认包括已确认、已实施和已验收。状态由评审人维护。</p>
  <h3>未处理意见 · ${open.reduce((n,x)=>n+openCount(x),0)}</h3>${open.length?links(open):"<p>当前没有未处理意见。</p>"}
  <h3>需调整</h3>${links(items.filter(x=>status(x)===1))||"<p>当前没有标为需调整的对象。</p>"}`);
}
function guide(id) {
  const list=rules.filter(r=>!id || r.id===id);
  dialog(id?id+"　"+list[0].name:"评审规范 · 九项检查",`<p>先看全局与流程，再查页面和控件。无样本保留未查。点同一标记可撤销，本机记录不触发产品变更。</p>`+
    list.map(r=>`<div class="explain"><b>${r.id}　${r.name}</b><p>${r.how}</p><small>例如　${r.example}</small></div>`).join("")+
    '<p>P1 阻断任务或损害结果　·　P2 重要体验问题　·　P3 细节</p><a href="Review_Standard.md" target="_blank">查看完整规范 ↗</a>');
}
function backup(){
  dialog("本地评审记录",`<p>记录跟随当前浏览器和打开地址。换设备、换浏览器或交接评审前，请先导出。文件包含状态、检查结果、文字意见和未提交的草稿，不包含图片。</p>
    <div class="actions"><button class="primary" data-do="download">${icon("download")}导出 JSON</button><button data-do="import">${icon("upload")}导入记录</button></div>
    <p>导入前会校验格式并提示覆盖范围。请勿同时在多个窗口修改。</p>`);
}
function download(){
  const a=document.createElement("a");
  a.href=URL.createObjectURL(new Blob([encode()],{type:"application/json"}));
  a.download="DeerMind-UI-"+Date.now()+".json";
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),5000);
}
$("#restore").onchange=async e=>{
  const file=e.target.files[0];
  if(!file)return;
  e.target.value="";
  try{
    const incoming=decode(JSON.parse(await file.text()));
    const ids=Object.keys(incoming);
    if(!ids.length)throw Error();
    const overlap=ids.filter(id=>records[id]).length;
    dialog("确认导入",`<p>文件有 ${ids.length} 条对象记录，将覆盖本机同编号的 ${overlap} 条。其他记录保持不变。建议先导出当前记录。</p>
      <div class="actions"><button data-do="download">先导出</button><button data-do="close">取消</button><button class="primary" id="confirmImport">确认导入</button></div>`);
    $("#confirmImport").onclick=()=>{
      Object.assign(records,incoming);
      canWrite=true;
      save(); nav(); render(); $("#pop").close(); notify("已导入 "+ids.length+" 条记录");
    };
  }catch{dialog("未导入","<p>文件为空、格式错误或编号不匹配。本机记录保持不变。</p>");}
};
$("#picture").onchange=async e=>{
  const file=e.target.files[0], key=photoTarget;
  if(!file)return;
  e.target.value="";
  if(!["image/png","image/webp","image/jpeg"].includes(file.type))return notify("请选择 PNG、JPEG 或 WebP");
  const src=URL.createObjectURL(file), img=new Image();
  img.src=src;
  try{await img.decode();}catch{URL.revokeObjectURL(src);return notify("图片无法读取");}
  if(temporary.has(key)) URL.revokeObjectURL(temporary.get(key).src);
  temporary.set(key,{src});
  preview();
};
$("#summary").onclick=$("#progress").onclick=showSummary;
$("#guide").onclick=()=>guide();
$("#backup").onclick=backup;
document.addEventListener("change",e=>{
  if(e.target.id!=="status")return;
  const r=currentRecord();
  r.status=Number(e.target.value);
  save(); nav();
  $("#status").className="s"+r.status;
  if(r.status>=2 && (Object.values(r.checks).filter(Boolean).length<rules.length || openCount(current)))
    notify("仍有未查项或未处理意见，请核实");
});
document.addEventListener("click",e=>{
  const btn=e.target.closest("button");
  if(!btn)return;
  const d=btn.dataset, action=d.do;
  if(d.topic)return showGlobal(d.topic);
  if(d.kind)return scope(d.kind,side);
  if(d.side)return scope(mode,d.side);
  if(d.go){$("#pop").close();return go(d.go);}
  if(d.step)return go(d.step,current.id,true,Number(d.order));
  if(d.device){device=Number(d.device);render();return;}
  if(d.group){
    $("#pop").close();
    const i=Number(d.group);
    mode=i<2?"pages":"flows";side=sides[i<2?i:i-2];
    resetFilter();$("#filter").value=d.value;nav();
    return go(visible[0].id);
  }
  if(d.rule)return guide(d.rule);
  if(d.check){
    const c=currentRecord().checks;
    if(c[d.check]===Number(d.value))delete c[d.check];
    else c[d.check]=Number(d.value);
    save();renderReview();
    $(`[data-check="${d.check}"][data-value="${d.value}"]`).focus({preventScroll:true});
    return;
  }
  if(d.note){
    const n=currentRecord().notes[Number(d.note)];
    n.done=!n.done;save();nav();renderReview();return;
  }
  if(!action)return;
  const [cmd,part]=action.split("-");
  switch(cmd){
    case "reset":resetFilter();nav();break;
    case "close":$("#pop").close();break;
    case "download":download();break;
    case "import":$("#restore").click();break;
    case "compare":case "single":comparing=cmd==="compare";preview();break;
    case "attach":photoTarget=imageKey(part);$("#picture").click();break;
    case "remove":{
      const key=imageKey(part);URL.revokeObjectURL(temporary.get(key).src);temporary.delete(key);preview();break;
    }
    case "zoom":{
      const img=btn.closest(".pane").querySelector("img");
      if(img)dialog(current.name+" · "+img.alt.split(" · ").pop(),'<img alt="放大截图" src="'+escapeText(img.src)+'">',"lightbox");
      break;
    }
    case "add":{
      const r=currentRecord();
      if(!r.draft.trim()){notify("请先填写意见");$("#draft").focus();break;}
      r.notes.unshift({text:r.draft.trim(),date:new Date().toLocaleString("zh-CN"),done:false,device:devices[device][2],priority:r.priority});
      r.draft="";r.priority="意见";save();nav();renderReview();notify("已记录意见");break;
    }
  }
});
nav();render();focusRow();
if(location.hash==="#global" || location.hash.startsWith("#D"))followAddress();
