// 第一单元的局部目标。每张题卡只对应一个能力和一个检测方面。
const allIds=['milk','select','judge','blank','mixed'];
const normal={milk:'独立',select:'独立',judge:'独立',blank:'独立',mixed:'理解'};
const yn=['正确','错误'];
const sampleAnswers={
 milk:{m1:'6 ÷ (3/4) = 6 × 4/3 = 8（盒）',m2:'3/5 ÷ 15 = 1/25',m3:'1500 ÷ (9/2) = 1000/3（米/秒）'},
 select:{s:'1',t:['0','2']},judge:{j:'1',k:'0'},blank:{b1:'4',b2:'0',num:'5',den:'12'},
 mixed:{v:'1',why:'涂色的 4 格平均分成 2 份，每份 2 格。整张纸有 5 格，所以每份占整张纸的 2/5。'}
};
const cards={
 milk:{type:'解答题',name:'分数除法解决生活情境问题',title:'分数除法解决生活情境问题',
  stem:`<p>下面有三个生活情境。</p>
  <div class="situation"><b>情境一</b><p>有 6 升牛奶，每 ${f(3,4)} 升装一盒。</p></div>
  <div class="situation"><b>情境二</b><p>一台机器 15 分钟加工了一批零件的 ${f(3,5)}。</p></div>
  <div class="situation"><b>情境三</b><p>声音在水中的传播速度约是 1500 米/秒，约是在空气中的 ${keep(f(9,2)+' 倍')}。</p></div>`,
  qs:[
   {key:'m1',text:'情境一中，6 升牛奶可以装多少盒？请列式计算，写出带单位的结果。',note:'用总量除以每盒的量。6 ÷（3/4）＝ 8（盒）。'},
   {key:'m2',text:'情境二中，这台机器平均每分钟加工这批零件的几分之几？请列式计算。',note:'把已完成的 3/5 平均分成 15 份，每份是这批零件的 1/25。'},
   {key:'m3',text:'情境三中，声音在空气中的传播速度约是多少米/秒？请列式计算，写出带单位的结果。',note:'水中的速度是空气中的 9/2 倍。1500 ÷（9/2）＝ 1000/3（米/秒），约为 333.3 米/秒。'}]},
 select:{type:'选择题',name:'找出相等的分数除法算式',title:'找出相等的算式',
  stem:`<p>下面是小雨写的两个算式。请为每个算式选出结果相同的算式。</p>
   <div class="calculations"><div class="expr"><b>①</b>${f(2,5)} ÷ ${f(3,4)}</div><div class="expr"><b>②</b>${f(5,6)} ÷ ${f(2,3)}</div></div>`,
  qs:[
   {key:'s',text:'与算式 ① 的结果相同的是哪一项？',options:[`${f(2,5)} × ${f(3,4)}`,`${f(2,5)} × ${f(4,3)}`,`${f(5,2)} × ${f(4,3)}`,`${f(5,2)} × ${f(3,4)}`],note:'被除数不变，把除数 3/4 换成它的倒数 4/3，再相乘。'},
   {key:'t',text:'与算式 ② 的结果相同的有哪些？',multiple:true,options:[`${f(5,6)} × ${f(3,2)}`,`${f(6,5)} × ${f(3,2)}`,`${f(5,4)} × 1`,`${f(5,6)} × ${f(2,3)}`],note:'5/6 乘 3/2 得 5/4，所以 A 和 C 都符合。'}]},
 judge:{type:'判断题',name:'判断商和被除数的大小',title:'商和被除数的大小',
  stem:`<p>小明有两条同样长的彩带，分别用下面的算式求可以剪成多少段。</p>
  <div class="calculations"><div class="expr"><b>①</b>6 ÷ ${f(3,4)}</div><div class="expr"><b>②</b>6 ÷ ${f(3,2)}</div></div><p>判断下面的说法是否正确。</p>`,
  qs:[{key:'j',text:'算式 ① 的商比 6 小。',options:yn,note:'6 ÷（3/4）＝ 8，商比 6 大。这句话不成立。'},
      {key:'k',text:'算式 ② 的商比 6 小。',options:yn,note:'6 ÷（3/2）＝ 4，商比 6 小。这句话成立。'}]},
 blank:{type:'填空题',name:'用乘倒数法计算分数除法',title:'把除法改写成乘法',
  stem:`<p>请把空缺的数填在算式里。最后一题用最简分数表示结果。</p>
  <div class="calculations"><div class="expr">${f(5,6)} ÷ ${f(3,4)}</div><div class="expr">0 ÷ ${f(2,7)}</div><div class="expr">${f(5,6)} ÷ 2</div></div>`,
  qs:[{key:'b1',text:'填上合适的分子',before:`${f(5,6)} ÷ ${f(3,4)} ＝ ${f(5,6)} × `,denominator:3,note:'3/4 的倒数是 4/3，分子填 4。'},
      {key:'b2',text:'填上计算结果',before:`0 ÷ ${f(2,7)} ＝ `,note:'0 除以非零数，商是 0。'},
      {key:'b3',text:'填上最简分数',before:`${f(5,6)} ÷ 2 ＝ `,fraction:true,note:'5/6 × 1/2 ＝ 5/12，已经是最简分数。'}]},
 mixed:{type:'解答题',name:'解释分数平均分的含义',title:'平分一张纸的涂色部分',
  stem:`<p>一张纸平均分成 5 格，涂色部分占整张纸的 ${f(4,5)}。把涂色部分平均分给两人。</p>`,
  after:'<p>小禾说：“每人分到整张纸的一半。”</p>',
  qs:[{key:'v',options:yn,reason:true,text:'小禾说得对吗？请判断并说明理由。可以写一写，也可以在图上画出来。',note:'分到的是涂色部分的一半。一人分到 2 格，整张纸有 5 格，所以每人分到整张纸的 2/5。'}]}
};
const emptyAnswer=()=>({values:{},photos:[],lines:[]});
const exampleFor=id=>({...emptyAnswer(),values:structuredClone(sampleAnswers[id])});
const partKeys=q=>q.fraction?['num','den']:q.reason?['v','why']:[q.key];
function graphic(lines=[]){
 return `<svg viewBox="0 0 400 128" role="img" aria-label="一张纸平均分为五格，前四格涂蓝，第五格留白">
 <rect x="10" y="12" width="380" height="104" fill="white"/>
 <rect x="10" y="12" width="304" height="104" fill="#a8ccff"/>
 <path d="M10 12h380v104H10zM86 12v104M162 12v104M238 12v104M314 12v104" stroke="#345596" stroke-width="2.3" fill="none"/>
 <g stroke="#953126" stroke-width="4" stroke-linejoin="round" stroke-linecap="round" fill="none">${lines.map(line=>`<polyline points="${line}"/>`).join('')}</g></svg>`;
}
function material(id,answer,reading){
 const c=cards[id];
 const pic=id==='mixed'?(D.noImage&&!reading?banner('题图还没加载出来','重新加载后再作答。','reloadPic','重新加载'):
 `<button class="figure" data-do="large" aria-label="放大题图">${graphic(answer.lines)}<span>${icon('zoom-in',17)} 放大题图</span></button>`):'';
 return `<section aria-label="公共题干" tabindex="0"><span class="type">${c.type}</span><h3>${c.title}</h3>${scene==='image'&&id==='mixed'?'<p>如图，把涂色部分平均分给两人。</p>':c.stem}${pic}${c.after||''}</section>`;
}
