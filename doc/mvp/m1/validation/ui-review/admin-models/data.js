// 本地交互样例。出处使用第一单元内容树，模型与操作历史为演示副本。
const chapters=['分数除法（一）','分数除法（二）','分数除法（三）','整理与复习'];
const sources=sourceNodes.filter(n=>n.name&&!['book','section','unit','group'].includes(n.kind)).map(n=>{
 const page=n.clipPage||n.pages[0];
 return {id:n.id,title:n.name,text:n.text||n.name,chapter:page<4?1:page<7?2:page<9?3:4,page,box:n.box};
});
const units=[
 ['分数除以整数的等分含义','把一个分数表示的量平均分成几份，除法的商表示其中一份的量。','除数是正整数，平均分的对象是这个分数表示的量。','说明分数除以整数的意义','结合图或文字说明平均分的对象、份数和一份所表示的量。',[62,63],[131]],
 ['按分数单位的个数平均分','可以把分数看成若干个分数单位，平均分这些单位的个数，得到每份的量。','除数是正整数。个数不能整除时，可先改用更小的分数单位。','解释分数单位的等分过程','说明分数单位如何选择，以及每份的单位个数从哪里来。',[62,63],[86]],
 ['除以一个不为零的数等于乘它的倒数','被除数保持不变，把除法转成乘法，乘数是原除数的倒数。','除数不为零。整数也适用这条法则。','说明乘倒数法则的含义','说清变换的是哪个数，以及除数不能是零的原因。',[40,42],[52,90]],
 ['分数除法的包含含义','用总量除以每份的量，商表示总量里有多少个这样的每份量。','两个量单位一致，每份量大于零。','解释分数除法的商表示什么','说明总量与每份量的对应关系，并解释商的实际含义。',[39],[51]],
 ['商与被除数的大小关系','除数大于 1 时商变小，等于 1 时不变，大于 0 且小于 1 时商变大。','被除数和除数都是正数。','解释除数大小如何影响商','用乘倒数的关系解释比较结果，包含等于 1 的边界。',[54],[11,12]],
 ['部分量与整体量的关系','整体量乘对应的分率等于部分量。已知部分量和分率，可以用除法求整体量。','部分量与分率必须对应，反求整体时分率不为零。','说明部分量与分率的对应关系','明确单位整体，并用数量关系说明为何可以反求整体量。',[79,127],[82,83,84]],
 ['乘除互逆与等式性质在分数除法中的应用','将商作为未知数，写成乘法等式。两边同乘除数的倒数，使商的系数化为 1。','等式两边必须同时进行相同的变换，除数非零。','解释用等式性质推导乘倒数法则的依据','说清每一步等价变形成立的原因，并说明除数的限制。',[56,57],[72]],
 ['长方形的面积与边长关系','长方形的面积除以宽等于长。宽为三分之一时，长的数值是面积数值的三倍。','面积与长、宽使用相应单位，宽大于零。','说明面积除以宽得到长的道理','用面积关系解释表中每一列的变化。',[41],[]],
 ['不同计数单位的平均分','整数、小数、分数除以正整数都可通过等分计数单位的个数来理解。','使用适合等分的单位，平均分后要保留单位的含义。','解释三类数除法的共同点','比较三个等分过程，说清个数如何变化以及单位的作用。',[86,113],[]]
];
const intents=units.map((u,i)=>({id:'i'+(i+1),chapter:sources.find(n=>n.id===u[5][0]).chapter,name:u[3],sources:u[5]}));
function newModel(num,published=false,legacy=false){
 const kcs=units.map(([name,meaning,condition,,,main,reuse],i)=>({id:'k'+(i+1),name,meaning,condition,chapter:intents[i].chapter,main,reuse,intents:[intents[i].id]}));
 function task(n,index,name,goal,reqs,main,pre,extra){
  const k=kcs[index-1],own=n<=9;
  return {id:'t'+n,type:own?'understand':'apply',goal,name,chapter:k.chapter,main,reuse:k.reuse.filter(id=>!main.includes(id)),intents:k.intents,core:own?k.id:'',
   related:own?[]:[{id:k.id,reason:'本任务需要运用「'+k.name+'」。',sources:main}],
   prereqs:pre?[{id:'t'+pre,reason:'教材在此直接调用已学方法。',sources:main}]:[],
   requirements:reqs.map(text=>({text,reason:'缺少这一表现，无法判断学生是否能做到「'+name+'」。',sources:main})),
   understanding:extra?{goal:extra,items:['说明变换前后的数量关系','说明这种方法适用的条件']}:null,transfer:''};
 }
 const tasks=units.map((u,i)=>task(i+1,i+1,u[3],u[4],i?[u[4]]:['指出平均分的对象和份数','说明商表示每份的量'],u[5]));
 tasks.push(task(10,3,'用乘倒数法计算分数除法','将分数除法转化为乘法，正确计算并化简。',['保持被除数不变，乘除数的倒数','正确计算并将结果化为最简形式'],[42,52],3,'说明将除法转化为乘法的理由'),
 task(11,3,'辨认并纠正乘倒数时的错误','找出错误的转化步骤并写出正确算式。',['指出首次出错的步骤','改正算式并求出结果'],[42],10),
 task(12,2,'按分数单位个数平均分计算','根据需要细分分数单位，平均分后算出每份。',['选定能等分的单位','计算每份并写出结果'],[62,63],1),
 task(13,6,'已知部分量和分率求整体量','选择与部分量对应的分率，反求整体量。',['列出对应关系','求出整体量并注明单位'],[79,129,130],10,'说明为什么要把这一数量当成整体'),
 task(14,5,'判断商与被除数的大小','根据除数与 1 的关系比较两个数。',['正确比较两个量并说明依据'],[54],3));
 tasks[11].related.push({id:'k1',reason:'用等分意义解释每份的量。',sources:[62]});
 const reviews=[{id:'r1',done:published,ids:['k1','t1'],node:131,name:'画图是否属于必备要求',question:'原稿把画图列为唯一表达方式。对照练习，核对需要学生解释的内容与允许的表达方式。'},
 {id:'r2',done:published,ids:['k3','t10'],node:42,name:'计算法则与推导是否混为一项',question:'对照教材第 5 页的计算与推导，判断两个目标是否各有对应的任务。'}];
 if(published)reviews.forEach(r=>r.reason='已对照教材，保留现有定义。');
 const original=structuredClone({kcs,tasks});
 original.tasks[0].goal='画图表示平均分的过程并说出每份的量。';tasks[0].modified=true;
 return {num,published,legacy,source:3,kcs,tasks,reviews,anchorsReady:published,original};
}
let ctx,versions,current,selected,scene,view,origMode,tab,filters,trail,showDetail,scrollYList,scrollYBody;
const pending=(v=ctx)=>v.reviews.filter(r=>!r.done);
const dataset=()=>origMode&&ctx.original?ctx.original:ctx;
const getItem=id=>[...dataset().kcs,...dataset().tasks].find(x=>x.id===id);
function modelIssues(v=ctx){
 const problems=[];
 v.kcs.forEach(k=>{if(v.tasks.filter(t=>t.core===k.id).length!==1)problems.push('「'+k.name+'」应配套一个理解任务。')});
 v.tasks.forEach(t=>{if(t.core&&!v.kcs.some(k=>k.id===t.core)||t.related.some(r=>!v.kcs.some(k=>k.id===r.id))||t.prereqs.some(r=>!v.tasks.some(p=>p.id===r.id)))problems.push('「'+t.name+'」存在失效关系。')});
 return problems;
}
