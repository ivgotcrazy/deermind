// 第一单元评审数据。原题、检测作答与归属审核记录分别保存。
function questions(){
 const height={id:'height',kind:'height',type:'解答题',title:'由聪聪的身高求妈妈和爸爸的身高',stem:`聪聪身高 150 厘米，是妈妈身高的 ${f(15,16)}。妈妈的身高是爸爸身高的 ${f(8,9)}。`,asks:['妈妈的身高是多少厘米？','爸爸的身高是多少厘米？'],results:['160','180'],notes:['150 ÷ 15/16 = 160（厘米）','160 ÷ 8/9 = 180（厘米）'],source:'both'};
 const rope={id:'rope',kind:'rope',type:'解答题',title:'看线段图，求绳子的全长',stem:'一条绳子被平均分成 5 段，图中蓝色部分长 12 米。',figure:`<svg viewBox="0 0 440 144" width="100%" role="img" aria-label="一条绳子分成五个相等的部分，前三份共长 12 米，全长未知"><path d="M20 54H260V86H20Z" fill="#bedafd"/><path d="M20 54H420V86H20ZM100 54V86M180 54V86M260 54V86M340 54V86M20 47v-9h240v9M20 94v9h400v-9" fill="none" stroke="#315ed8" stroke-width="2"/><g text-anchor="middle" font-size="18" fill="#1c2b45"><text x="140" y="26">12 米</text><text x="220" y="131">？米</text></g></svg>`,asks:['这条绳子全长多少米？'],results:['20'],notes:['12 ÷ 3/5 = 20（米）'],source:'upload'};
 const milk={id:'milk',kind:'milk',title:'分装牛奶',type:'解答题',stem:`有 6 升牛奶，每 ${f(3,4)} 升装一盒。`,asks:['可以装满几盒？请列式计算。','把这些牛奶平均分给 4 人，每人分到多少升？'],results:['8','1.5'],notes:['6 ÷ 3/4 = 8（盒）','6 ÷ 4 = 1.5（升）'],source:'detection'};
 const rows=[height,rope,milk];
 for(let n=2;n<=9;n++){
  const a=f(n,n+1),b=f(n+1,n),v=n*2;
  rows.push(
   {kind:'select',id:'s'+n,type:'选择题',title:'选择相等的算式',stem:`找出与 ${v} ÷ ${a} 的结果相等的算式。`,asks:['下面哪个算式正确？'],options:[[`${v} × ${n%2?b:a}`,`${v} × ${n%2?a:b}`,`${v} + ${a}`]],results:[n%2?'A':'B'],notes:[`除以 ${n}/${n+1}，等于乘它的倒数 ${n+1}/${n}。`],source:n%3?'detection':'upload'},
   {kind:'blank',id:'b'+n,type:'填空题',title:'一共能分成几份',stem:`有 ${n} 千克面粉，每 ${a} 千克装一袋。`,asks:['可以装满 □ 袋。'],results:[String(n+1)],notes:[`${n} ÷ (${n}/${n+1}) = ${n+1}（袋）`],source:n%2?'upload':'detection'},
   {kind:'judge',id:'j'+n,type:'判断题',title:'商和被除数的大小',stem:`${v} ÷ ${n%2?b:a} 的商比 ${v} 大。`,asks:['这个说法正确吗？'],results:[n%2?'错误':'正确'],notes:[`被除数是正数，除数${n%2?'大于':'小于'} 1，商比被除数${n%2?'小':'大'}。`],source:n%2?'detection':'both'}
  );
 }
 rows.forEach((q,i)=>{q.date='12 月 '+(30-i)+' 日';q.seen=true});
 return rows;
}
