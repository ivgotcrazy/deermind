// 评审场景只显示局部交互的外观。无业务请求、账号或持久化。
const icon = (id,s=19)=>`<svg aria-hidden="true" width="${s}" height="${s}" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round"><use href="#i-${id}"/></svg>`;
const stamp = (id,s,h=s)=>`<svg width="${s}" height="${h}" aria-hidden="true"><use href="#${id}"/></svg>`;
const f = (a,b)=>`<span class="frac" aria-label="${a}/${b}"><span>${a}</span><span>${b}</span></span>`;
const keep = text=>`<span class="keep">${text}</span>`;
const symbol = (id,box,body)=>`<symbol id="${id}" viewBox="0 0 ${box}">${body}</symbol>`;

// 仅在问候区出现的远景和近景，文字使用中间的浅色天空。
const garden = `<svg aria-hidden="true" class="scenery" viewBox="0 0 1080 152" preserveAspectRatio="none">
<defs>
<linearGradient id="sky" x2="0" y2="1"><stop stop-color="#D9F0FF"/><stop offset=".78" stop-color="#F4FCFF"/><stop offset="1" stop-color="#FFFADE"/></linearGradient>
<linearGradient id="hill" x2="0" y2="1"><stop stop-color="#D7EDA8"/><stop offset="1" stop-color="#BCE69D"/></linearGradient>
<linearGradient id="grass" x2="0" y2="1"><stop stop-color="#8ED5A1"/><stop offset="1" stop-color="#64BF9D"/></linearGradient>
<g id="pine"><path d="M-2 4h4v-22h-4z" fill="#69A97A"/><path d="M0-78 Q-4-62-14-50l7 1-11 17h9l-14 20Q0-5 23-12L10-32h8L7-49l7-1Q5-62 0-78" fill="currentColor"/><path d="M0-68v57l16-2-12-20 8-1-9-17h6Z" fill="#257B78" opacity=".13"/></g>
<g id="tuft" fill="currentColor"><path d="M0 0Q-27-7-16-17Q-11-19-2-6Q-8-31 0-31Q9-31 3-8Q11-25 17-20Q27-10 0 0"/></g>
<g id="daisy"><path d="M0 0l2 13" stroke="#6DAC69" stroke-width="2"/><path d="M0-4v8M-4 0h8" stroke="white" stroke-width="5" stroke-linecap="round"/><circle r="2.7" fill="#FFB627"/></g>
</defs>
<path fill="url(#sky)" d="M0 0H1080V152H0z"/>
<g fill="#FFF" opacity=".8">
<path d="M0 41Q15 30 26 35Q35 10 55 33Q70 30 81 41Z"/>
<path d="M613 70Q620 61 638 61Q653 31 677 54Q684 47 694 59Q719 59 724 70Z"/>
<path d="M929 32Q943 21 960 24Q977-8 1000 18Q1019 12 1028 25Q1041 25 1056 32Z"/></g>
<g class="sun-art"><circle cx="750" cy="45" r="36" fill="#FFF6D1" opacity=".7"/><circle cx="750" cy="45" r="28" fill="#FFDD87"/></g>
<g stroke="#7CACCF" stroke-width="2" fill="none" stroke-linecap="round"><path d="M652 20q8-1 12 5q4-8 13-9m-39 21q5-1 8 3q2-5 8-6M949 48q6-2 10 2q2-6 9-7"/></g>
<path fill="#C3E6F4" d="M0 60q92 34 149 52t96 19L0 152zM520 152Q690 93 734 80T893 98Q970 86 1080 43v109Z"/>
<path fill="#A9DDCF" d="M0 76q40-34 112 17t150 56L0 152ZM598 152Q745 81 819 95T1080 68v84Z"/>
<path fill="#86CBB7" d="M776 152Q970 83 1080 80v72Z"/>
${[[11,111,.54],[43,119,.91],[62,123,.61],[205,147,.42],[226,151,.35],[693,140,.43],[709,135,.6],[731,130,.3],[1025,114,.57],[1054,102,.92],[1079,108,1.19]].map(([x,y,s],i)=>`<use href="#pine" transform="translate(${x} ${y}) scale(${s})" color="${i%2?'#6EBEAE':'#91D3B6'}"/>`).join('')}
<path fill="url(#hill)" d="M0 91Q98 91 177 121T448 152H0ZM464 152Q611 148 743 116T1080 128V152Z"/>
<path fill="url(#grass)" d="M0 113Q100 129 177 152H0ZM613 152Q752 112 868 125T1080 87v65Z"/>
<path d="M701 152Q734 130 806 128T939 112Q920 132 829 135T771 152" fill="#FFF2BB"/>
${[8,29,56,73,192,221,1001,1026,1060,1084].map((x,i)=>`<use href="#tuft" transform="translate(${x} ${i%2?144:155}) rotate(${i%2?-22:24}) scale(${[1.2,.75,.95][i%3]})" color="${i%2?'#4AAF90':'#8DCE83'}"/>`).join('')}
${[[14,125,.85],[45,139,.85],[197,133,.7],[210,143,.57],[671,143,.62],[694,140,.5],[985,136,.86],[1020,130,.64],[1037,139,.48],[1067,119,.95]].map(([x,y,s])=>`<use href="#daisy" transform="translate(${x} ${y}) scale(${s})"/>`).join('')}
</svg>`;

const illustrations = `<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
<linearGradient id="gold" x2=".46" y2="1"><stop stop-color="#FFEF92"/><stop offset="1" stop-color="#FFB22D"/></linearGradient>
${symbol('medal','100 104',`<g stroke-linejoin="round"><path d="M29 59L17 96l16-6 9 10 11-35 12 35 8-11 14 5-15-37" fill="#F08034" stroke="#DB6926" stroke-width="2"/>
<path d="M36 72l-5 14 5-2 3 6 6-16M59 74l6 16 4-7 6 2-6-15" fill="#FFB449"/>
<circle cx="50" cy="43" r="36" fill="#E59220"/><circle cx="50" cy="40" r="36" fill="url(#gold)" stroke="#FFD055" stroke-width="2"/>
<circle cx="50" cy="40" r="29" stroke="#FFFABE" stroke-width="2" fill="#FFB630"/>
<circle cx="50" cy="40" r="26" fill="#FFCB4E"/>
<path d="M50 17l7 14 16 3-12 12 3 15-14-7-14 7 3-15-12-12 16-3Z" fill="#FFF6BB" stroke="#F0921B" stroke-width="2.5"/><path d="M39 39l8 7 14-14" stroke="#CE7319" stroke-width="5" fill="none" stroke-linecap="round"/>
<path d="M11 9l2 6 7 2-7 2-2 6-2-6-7-2 7-2zm81 42 2 6 6 2-6 2-2 6-2-6-6-2 6-2z" fill="#FBB32A"/></g>`)}
${symbol('story','90 76',`<ellipse cx="45" cy="68" rx="37" ry="5" fill="#DAE9FF"/><g transform="rotate(-9 45 40)" stroke-linejoin="round"><rect x="11" y="11" width="59" height="54" rx="6" fill="#305EC4"/><rect x="14" y="8" width="58" height="54" rx="5" fill="#84B5FF"/><path fill="white" d="M42 17q-12-9-26-4v41q11-2 26 5 12-7 28-5V13q-14-4-28 4"/><path fill="#E1EEFF" d="M42 17q16-7 28-4v41q-14-1-28 5Z"/><path d="M49 11h9v21l-5-4-4 4Z" fill="#FFAE3C"/><path d="M22 24l13 2m-13 7 13 2m-13 7 9 2" fill="none" stroke="#8CB4F2" stroke-width="3" stroke-linecap="round"/></g><circle cx="66" cy="50" r="16" fill="#426FE2" stroke="white" stroke-width="3"/><path d="M62 43l11 7-11 7Z" fill="white"/>`)}
${symbol('flag-art','90 76',`<path d="M3 67l23-38q4-5 8 0l23 38Z" fill="#A2E2BF"/><path d="M28 67l20-46q4-6 9 1l26 45Z" fill="#3EAF95"/><path d="M52 27V4" stroke="#395D68" stroke-width="3" stroke-linecap="round"/><path d="M53 5q9-4 14 0t12 1l-4 14q-7 2-12-2t-10-1" fill="#FFAE32"/><path d="M42 37l7-16q4-6 8 1l8 15-9-2-4 5-4-5Z" fill="#DEFAFF"/><path d="M52 39l15 28H47Q62 58 52 39" fill="#71D2A4"/><path d="M15 5l2 7 7 3-7 2-2 7-2-7-7-2 7-3z" fill="#FFD452"/>`)}
${symbol('date-art','90 76',`<ellipse cx="46" cy="68" rx="37" ry="5" fill="#FAEBCF"/><g transform="rotate(7,42,38)"><rect x="12" y="10" width="62" height="54" rx="9" fill="#FFB552"/><rect x="15" y="25" width="56" height="36" rx="6" fill="#FFF9E9"/><path d="M27 6v10M58 6v10" stroke="#865333" stroke-width="6" stroke-linecap="round"/><path d="M24 35h2m11 0h2m11 0h2m-28 12h2m11 0h2" stroke="#F0B862" stroke-width="6" stroke-linecap="round"/></g><circle cx="66" cy="52" r="16" fill="#FF9552" stroke="white" stroke-width="3"/><path d="M66 43v9l6 3" fill="none" stroke="white" stroke-width="3.4" stroke-linecap="round"/>`)}
</defs></svg>`;

function masthead(n){
  const links = ['首页','学习室','错题本','学习档案'];
  return `<div class="mast"><div class="brand">${stamp('brand',34)}DeerMind</div>
    <div class="links">${links.map((link,i)=>`<span class="${n===i?'here':''}">${link}</span>`).join('')}</div>
    <span class="course">${icon('book-open')}<span>第一单元 · 分数除法</span>${icon('chevron-down',16)}</span>${stamp('avatar',38)}</div>`;
}
function teacher(fresh,full){
  if(!fresh&&!full) return stamp('deer',170,126);
  return `<svg aria-hidden="true" viewBox="0 0 174 137" width="170" height="134">
    <defs><clipPath id="face"><path d="M0 0h174v90h-48q-30 29-74 5H0z"/></clipPath></defs>
    <path d="M42 144q-3-40 43-52t51 52Z" fill="#4576DE"/>
    <path d="M65 98l22 36 21-36" fill="#FFE4B0"/>
    <path d="M50 110l12-13 25 37-24-12-9 2zm72 0-15-13-20 37 20-12 10 2z" fill="#82B2FF"/>
    <use href="#deer" width="174" height="128" clip-path="url(#face)"/>
    ${full?`<g stroke-width="2" stroke="#915338" stroke-linejoin="round">
      <path d="M59 137q-10-8 2-17l23-9q9-4 8 5l-4 12-15 10" fill="#F7A955"/>
      <path d="M116 137q10-7-1-17l-27-7-4 11 11 14" fill="#FAB563"/>
      <path fill="#83503A" d="M80 112q10-8 12 4l-3 14-14-7zm13 1q8-3 8 3l-1 13-11 2z"/>
      </g><path d="M130 106l11-8m-8 17 13-1m-20 10 10 7" fill="none" stroke="#F4A225" stroke-width="4" stroke-linecap="round"/>`
    :`<path d="M52 131Q26 135 20 99l14-5 20 18" fill="#FFB364" stroke="#DF8A43" stroke-width="2"/>
       <path d="M17 102q-12-18-3-18l6 4q1-18 14-4l1 13Z" fill="#804A31"/>
       <path d="M6 78q5-12 19-10M1 73q5-11 14-12" fill="none" stroke="#4B87C5" stroke-width="3" stroke-linecap="round"/>`}
  </svg>`;
}
function home(data){
  const fresh=data===2, sparse=data===1, full=data===0;
  const counts=full?[12,8,3,1]:[2,1,1,0];
  const changes=['+2','+3','−1','持平'];
  const stats=['已评价','已达标','待加强','暂无法判断'].map((s,i)=>`
   <div class="column s${i}">
    <span class="label">${icon(['chart-no-axes-column','circle-check-big','sprout','circle-dashed'][i],20)}${s}</span>
    <div class="count"><b>${counts[i]}</b> 项 ${full?`<small>${changes[i]}</small>`:''}</div>
   </div>`).join('');
  const guides=[
    ['接着学','分数除以整数的意义','上次学到「把分数平均分」','今天 10:20','继续学习','story'],
    ['每日挑战','分数除以整数','还记得怎么算吗？','1 道题 · 只练习，不计入能力评价','开始挑战','flag-art'],
    ['复测提醒','用乘倒数法计算分数除法','上次你能独立算出来，再试试吗？','1 道题 · 结果计入能力评价','去复测','date-art']
  ];
  return masthead(0)+`<div class="home-body">
    <div class="growth ${fresh?'fresh':''}">${garden}
      <div class="teacher">${teacher(fresh,full)}</div>
      <div class="hello"><h2>${full?'那道分彩带的题，这次你做对了！':sparse?'上次，你试着用画图来分一分了。':'你好，我是小鹿老师！'}</h2>
        ${fresh?`<div>哪里不明白，随时都可以问我。</div><div class="days">${icon('footprints',21)}累计学习 <b>0</b> 天 ${icon('chevron-right',17)}</div>`:`<div class="days">${icon('footprints',21)}累计学习 <b>${full?12:2}</b> 天 ${icon('chevron-right',17)} <span class="lit">${icon('circle-check-big',18)}今日已打卡</span></div>`}
      </div>
      ${fresh?'':`<div class="achievement">${stamp('medal',76,80)}<div><b>${full?'错题攻克':'学习足迹'} · ${full?'1 道':'1 天'}</b><div class="link">全部成就 ${icon('chevron-right',17)}</div></div></div>`}
    </div>
    <div class="overview panel">
      <div class="line"><h3>学习概况</h3><span class="summary">分数除法 · 共 30 项能力</span>${full?'<small class="far">与 7 天前相比</small>':''}</div>
      ${fresh?`<div class="empty">${stamp('story',88,76)}<div><h3>这里还没有评价记录</h3><div class="link">看看能学什么 ${icon('arrow-right',18)}</div></div></div>`:
       `<div class="stats">${stats}</div><div class="more">另有 ${30-counts[0]} 项还没在这里评过<span class="link">看看有哪些 ${icon('chevron-right',16)}</span></div>`}
    </div>
    ${fresh?'':`<div class="guides ${sparse?'partial':''}">${guides.slice(0,sparse?2:3).map(([type,name,inv,why,action,ill],i)=>`
      <div class="guide panel g${i}"><div class="ill">${stamp(ill,84,70)}</div>
        <div class="kind">${type}</div>
        <h4>${name}</h4><div class="inv">${inv}</div>
        <small>${why}</small><div class="actions"><span class="action ${!i?'primary':''}">${action} ${icon('arrow-right',17)}</span>
        ${i===2?'<span class="later">明天再说</span>':''}</div>
      </div>`).join('')}</div>`}
    <div class="ask panel"><div class="line">今天想学什么？或者有什么问题想问小鹿老师？<span class="send far">${icon('arrow-up',22)}</span></div>
       <div class="tools"><span>${icon('book-open')}看教材</span><span>${icon('clipboard-check')}测一测</span></div>
    </div>
  </div>`;
}
function study(){
  const part=f(1,5),four=f(4,5);
  return masthead(1)+`<div class="learning">
    <div class="materials panel">
      <div class="line tabs"><b>教材</b><span>能力项</span><span>错题本</span><span class="far">${icon('expand')} ${icon('panel-left-close')}</span></div>
      <div class="line booktools"><span>${icon('list')} 分数除法（一）</span><span class="far link">${icon('scan')}框选提问</span><span>${icon('minus',16)} 100% ${icon('plus',16)}</span></div>
      <div class="reading"><div class="paper"><img src="${asset('book')}" alt="第一单元分数除法第 2 页"><div class="highlight"></div></div></div>
      <div class="line pagebar">${icon('chevron-left',17)} 第 2 页 ${icon('chevron-right',17)}<small class="far">点击或框选，引用到对话</small></div>
    </div>
    <div class="dialog panel">
      <div class="line topic"><h3>分数除以整数 · ${keep(four+' ÷ 2')} 的算理</h3><span class="far link">${icon('list-checks')}学习进度</span><span>稍后继续</span><span>结束</span></div>
      <div class="lesson" tabindex="0" aria-label="滚动查看讲解">
        <div class="line author"><span>${stamp('deer',39,30)}</span>小鹿老师 <small>21:23</small></div>
        <h4>先看被分的是什么</h4>
        <p>${four} 的意思是，把一个整体平均分成 5 份，取其中的 4 份。这里的“4”指的是 ${keep('4 个 '+part+'。')}</p>
        <div class="diagram">
          <div class="line"><b>把整体平均分成 5 份，取其中 4 份</b><small class="far">${icon('chevron-left')} 3 / 3 ${icon('chevron-right')}</small></div>
          <div class="segments"><i></i><i></i><i></i><i></i><i></i></div>
          <div class="caption">每格是整体的 ${part}，涂色部分是整体的 ${keep(four+'。')}</div>
        </div>
        <h4>再平均分成 2 份</h4>
        <p>把 ${keep('4 个 '+part)} 平均分成 2 份，每份分到 ${keep('4 ÷ 2 = 2 个 '+part+'。')}</p>
        <div class="diagram second">
          <div class="line"><b>每份都有两个分数单位</b><small class="far">${icon('chevron-left')} 3 / 3 ${icon('chevron-right')}</small></div>
          <div class="segments"><i></i><i></i><i></i><i></i><i></i></div>
          <div class="caption">每份是 ${keep('2 个 '+part)}，所以 ${keep(four+' ÷ 2 = '+f(2,5)+'。')}</div>
        </div>
      </div>
      <div class="answerbar"><div class="shortcuts">${['换一种方法','我想试一试','明白了，继续','还有疑问'].map((s,i)=>`<span>${i?'':icon('lightbulb',17)}${s}</span>`).join('')}</div>
      <div class="compose">有什么想法，和小鹿老师说说…<div class="line">${icon('calculator',18)} 数学符号<span class="far send">${icon('arrow-up',22)}</span></div></div></div>
    </div>
  </div>`;
}
function exam(){
 const scenes=[
  ['一',`有 6 瓶牛奶，每${keep(' '+f(3,4)+' 瓶')}装一盒。`,'6 瓶牛奶可以装多少盒？'],
  ['二',`一台机器 ${keep('15 分钟')}加工了一批零件的 ${keep(f(3,5)+'。')}`,'这台机器平均每分钟加工这批零件的几分之几？'],
  ['三',`声音在水中的传播速度约是 ${keep('1500 米/秒')}，约是在空气中的 ${keep(f(9,2)+' 倍。')}`,'声音在空气中的传播速度约是多少？']
 ];
 return `<div class="exam">
    <div class="exam-head"><div class="line">${icon('clipboard-check',24)}<h3>学习检测</h3><span class="divider"></span>第 1 题，共 1 题<span class="far">结束检测</span></div></div>
    <div class="exam-body panel">
      <section><span class="type">解答题</span><h3>分数除法解决生活情境问题</h3><p>下面有三个生活情境。</p>
      ${scenes.map(([n,material])=>`<div class="situation"><b>情境${n}</b><p>${material}</p></div>`).join('')}</section>
      <article><div class="line"><h3>我的作答</h3><span class="far">已填写 0 / 3 项</span></div>
        <div class="answers" tabindex="0" aria-label="向下滚动查看三个小问">
          ${scenes.map(([n,,q],i)=>`<div class="item"><div class="prompt"><b>${i+1}</b><p>情境${n}中，${q}请列式计算，并写出带单位的结果或与问题相符的答语。</p></div>
            <div class="field">写下你的想法，或拍照作答…<div class="tools"><span>${icon('calculator')} 数学键盘</span><span>${icon('camera')} 拍照</span><span>${icon('image')} 传图</span></div></div></div>`).join('')}
        </div>
      </article>
    </div>
    <div class="exam-foot"><div class="line"><span class="link">${icon('messages-square')} 我有疑问</span><span class="far action">跳过本题</span><span class="action disabled">提交作答 ${icon('arrow-right',18)}</span></div></div>
   </div>`;
}

