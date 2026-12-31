// 逐项转录本机留档 08、10、14 中可见的内容，仅用于视觉对照。
function icon(name, size = 18) {
  return `<svg width="${size}" height="${size}" viewBox="0 0 24 24" aria-hidden="true"
    fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"
    stroke-linejoin="round">${icons[name]}</svg>`;
}

const brand = `<svg width="32" height="32" viewBox="0 0 32 32" aria-hidden="true">
  <rect width="32" height="32" rx="9" fill="#325bf5"/>
  <path d="M6 6l1 6 9 5 9-5 1-6M11 5v9m10-9v9m-5-6v10" fill="none" stroke="white" stroke-width="1.8" stroke-linecap="round"/>
  <path d="M6 16l9 4 1 7-7-5zm20 0-9 4-1 7 7-5z" fill="#fff"/></svg>`;
const globalItems = [['layers','领域管理'],['target','学习目标'],['graduation-cap','学习空间'],['cpu','AI 模型管理']];
const courseItems = [['files','教材原件'],['layout-panel-left','教材解析'],['book-open','教材内容'],['network','领域模型'],['library','课程题库']];
const rows = [
  ['分数除以整数：改写成乘法并补全规律','2 个小问','解答题'],
  ['分数除以整数：填空计算得数','5 个小问','填空题'],
  ['看懂两数相除转化为乘法的方法','整题 · 含原图','解答题','分数除法（二）',5],
  ['利用宽和面积求长','2 个小问','解答题'],
  ['计算四道分数除以整数','4 个小问 · 含原图','解答题','分数除法（一）',3],
  ['比较商和被除数','整题','解答题'],
  ['宽是1/3时，面积除以宽为什么等于面积乘3','4 个小问','解答题']
];
const knowledgeNames = [
  '分数除以整数表示把该分数平均分成若干份取一份',
  '分子能被整数整除时分子除以整数、分母不变',
  '除以一个不为零的数等于乘这个数的倒数',
  '用长方形面积÷宽=长说明除以1/3等于乘3',
  '两数相除转化为乘法的推导依据',
  '分数除法计算的注意事项'
];
function shell(page) {
  const global = page === 'target';
  const selected = global ? '学习目标' : page === 'bank' ? '课程题库' : '领域模型';
  const crumb = global ? [selected] : ['领域管理','小学数学','小学数学 · 分数除法',selected];
  if (page === 'knowledge') crumb.push('知识与任务');
  const menu = items => items.map(([name,label]) => `<div class="item ${label===selected?'active':''}">${icon(name)}${label}</div>`).join('');
  return `<aside>
      <div class="brand">${brand}DeerMind</div>
      ${global?'':`<div class="course">${icon('book-marked',19)}小学数学 · 分数除法</div>${menu(courseItems)}<hr>`}
      ${menu(globalItems)}
    </aside>
    <section class="space">
      <div class="top">
        <span class="rail">${icon('panel-left-close')}</span>
        <span class="folded">${icon('panel-left')}</span>
        <div class="path">${crumb.map(c=>`<span>${c}</span>`).join(icon('chevron-right',14))}</div>
        <div class="admin">${icon('user-round',17)}管理员</div>
      </div>
      <div class="desk">${{bank:bankPage,target:targetPage,knowledge:knowledgePage}[page]()}</div>
    </section>`;
}
function field(name, search=false) {
  return `<span class="field ${search?'query':''}">${search?icon('search',16):''}<span>${name}</span>${search?'':icon('chevron-down',15)}</span>`;
}
function tabs(items) {
  return `<div class="tabs">${items.map(([label,count]) => `<span>${label}${count===undefined?'':`<small>${count}</small>`}</span>`).join('')}</div>`;
}
const tag = (text,tone) => `<span class="tag ${tone}">${text}</span>`;
function bankPage() {
  const list = rows.map(([name,detail,type,chapter,page]) => {
    const figure = detail.includes('含原图');
    const source = chapter?'教材原题':'系统生成';
    const no = page ? `<span class="link">第 ${page} 页</span>` : '—';
    return `<div class="bankRow">
      <div class="object"><span class="docIcon ${figure?'figure':''}">${icon(figure?'shapes':'file-text')}</span>
        <div><b>${name}</b><small>${detail}<span class="metaType"> · ${type}</span></small>
        <div class="metaMore">${[chapter,source,page?no:null].filter(Boolean).join(' · ')}</div></div>
      </div>
      <span class="type">${type}</span><span class="chapter">${chapter||'—'}</span>
      <span class="source">${source}</span><span class="pageno">${no}</span>
      <span>${page?tag('待核验','warning'):tag('已核验','positive')}</span>
      <span class="rowTools"><span class="link">${page?'核验':'查看'}</span>${icon('ellipsis')}</span>
    </div>`;
  }).join('');
  return `<div class="sheet bank">
    <div class="bankHead">${tabs([['全部题目',78],['待核验',35],['待完善',3],['已核验',40],['已停用',0]])}
    <span class="aux">归属审核</span></div>
    <div class="filters">
      ${field('搜索题名或题干',true)}${['全部章节','全部来源','全部题型','全部状态'].map(n=>field(n)).join('')}
      <span class="link">重置</span><span class="primary">${icon('plus',16)}手工录题</span>
    </div>
    <div class="bankRow heading"><span>题目名称<span class="sortPage">按页码排序 ${icon('arrow-up-down',14)}</span></span><span class="type">题型</span><span class="chapter">所属章节</span>
      <span class="source">来源</span><span class="pageno">页码 ${icon('arrow-up-down',14)}</span>
      <span>状态</span><span>操作</span></div>${list}</div>`;
}
function targetPage() {
  return `<div class="sheet targets">
    <div class="targetFilters">
      <div>所属领域${field('全部领域')}</div><div>所属课程${field('全部课程')}</div>
      <div>学习目标${field('搜索目标或课程',true)}</div><span class="primary">${icon('plus',16)}新建学习目标</span>
    </div>
    <div class="targetRow heading"><span>学习目标</span><span>所属领域</span><span>所属课程</span>
    <span>任务数</span><span>版本</span><span>状态</span><span>操作</span></div>
    <div class="targetRow"><b class="link">第一单元 · 分数除法</b><span>小学数学</span><span>小学数学 · 分数除法</span>
    <span>30</span><span>v1</span><span>${tag('已发布','positive')}</span><span class="danger">删除</span></div>
    <div class="pager">共 1 条<div class="field">10 条/页${icon('chevron-down',14)}</div>
      <span class="muted">${icon('chevron-left',16)}</span><b>1</b><span class="muted">${icon('chevron-right',16)}</span>
      前往<span class="field">1</span>页
    </div>
  </div>`;
}
function knowledgePage() {
  const definition='分数除以整数 n（n 为正整数）表示把这个分数平均分成 n 份，取其中一份，即求这个分数的 1/n；图示中把表示该分数的涂色部分再平均分成 n 份，每份的大小就是商，可用算式表示。';
  const conditions='除数为正整数（平均分的份数），被除数为分数；图示需以同一整体为单位 1 来比较每份与整体的关系。';
  return `<div class="workHead">
      <span class="field">领域模型 v1 · 已发布 · 教材内容 v1${icon('chevron-down',16)}</span>
      <span class="readonly">已发布 · 只读</span>
      <span class="link">查看自动提炼原稿</span><span class="link">${icon('arrow-left',15)}返回领域模型列表</span>
    </div>
    <div class="split">
      <div class="sheet tree">
        ${tabs([['知识',10],['任务',30]])}
        <div class="treeSearch">${field('搜索知识',true)}${field('全部章节')}</div>
        <div class="register">模型整体记录 · 18 ${icon('chevron-right',14)}</div>
        ${knowledgeNames.map((n,i)=>`<div class="node">
          <span>0${i+1}</span><div>${n}<small>直接考查 1</small></div>${icon('chevron-right',15)}
        </div>`).join('')}
      </div>
      <div class="sheet reading">
        <div class="arrows"><span>知识点</span>${icon('chevron-left',18)}${icon('chevron-right',18)}</div>
        <h1>${knowledgeNames[0]}</h1>
        ${tabs([['知识详情'],['提炼依据'],['教材出处']])}
        <h2>知识含义</h2><p>${definition}</p>
        <h2>适用条件</h2><p>${conditions}</p>
        <h2>直接考查 · 1</h2><p class="subtext">选入学习目标后，理解任务的评价结果反映本知识的掌握情况。</p>
        <div class="relation"><span>${icon('list-checks')}</span><div>
          <b>理解${knowledgeNames[0]}</b>
          <p>${definition}适用条件：${conditions}</p>
        </div></div>
        <h2>教学中运用 · 5</h2><p class="subtext">这些任务的成绩不计入本知识。</p>
      </div>
    </div>`;
}
