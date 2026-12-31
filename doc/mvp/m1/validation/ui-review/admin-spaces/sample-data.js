// 仅供本地交互评审。名单、事件、教材示意及答案均为合成样例。
const groups={
 'A63 学习空间列表':{
 list:'同名学生与不同版本',editing:'改词未搜索',second:'空间列表第二页',long:'长姓名、教材与目标',empty:'暂无学习空间',none:'无匹配空间',loading:'正在搜索',failed:'查询失败',missing:'原空间已不可用',denied:'无查看权限'},
 'A64 空间教材':{
 book:'空间采用的教材',older:'较早课程与目标版本',noBook:'未采用章节',blank:'章节没有内容',chart:'数据表文字替代',bookLoading:'正在读取章节',bookFail:'章节读取失败',broken:'插图暂不可用',source:'核对教材出处'},
 'A65 目标与掌握结果':{
 goal:'本次评价完成',knowledge:'按知识汇总',task:'定位到具体任务',met:'已达标',waiting:'待计算 · 暂无结果',pending:'计算中 · 保留上一次',calcFail:'计算失败 · 暂无结果',retained:'失败 · 保留上一次',unmeasured:'未测与作答依据不足',due:'估计与待复测',notReady:'准备不足 · 资料不完整',noKc:'没有直接考查的知识',methods:'同一任务的多种方法',goalFail:'结果读取失败',changed:'结果与采用版本不符'},
 'A66 评价证据与来源事实':{
 evidence:'当次原题、作答与判读',proofs:'按任务查看证据',more:'加载更多证据',moreFail:'后续证据读取失败',noProof:'暂无评价证据',ineligible:'资格不符 · 没有更新',insufficient:'作答依据不足',estimate:'教学后的估计',picture:'图片作答与多小问',pictureFail:'作答附件不可用',help:'本轮有帮助',sourceMissing:'来源事实缺失',noQuestion:'当次题面缺失',sourceDenied:'来源权限失效',proofFail:'证据读取失败',eventSource:'从事件回查作答'},
 'A67 空间事件':{
 events:'按序号倒序查看',filtered:'指定活动 · 第二页',newEvents:'新事件到达 · 原页未变',eventEdit:'改条件未提交',invalid:'事件编号不完整',invalidAct:'活动编号不完整',directory:'活动目录不可用',noEvents:'尚无记录',noMatch:'无匹配事件',eventLoading:'正在筛选',eventsFail:'筛选失败'},
 'A68 事件详情与证据跳转':{
 detail:'作答事件 · 多条证据',references:'引用本事件的证据',message:'仅消息 · 无引用',change:'目标状态变化',update:'掌握状态更新',unconfirmed:'评价待确认',delayed:'发生与记录时间不同',facts:'关联编号',detailFail:'事件读取失败',gone:'引用已不可访问'}
};
const names=['陈小禾','陈小禾','周予安','李沐','孙雨晴','王成蹊','曹念初','王晨','李可欣','吴越','林晓','方予宁','何安','郑小月','唐子涵','赵一诺','许青','罗文','郑秋','齐平','陈小禾','何知夏','李思源','陆遥'];
const uid=(kind,n)=>'d4c9f70'+kind+'-5968-46cf-802b-'+String(n).padStart(12,'0');
const spaces=names.map((name,i)=>({
 name,account:'math.'+(6101+i),id:uid(1,631+i),title:['分数除法 · 理解与运用','分数除法 · 基础巩固','分数除法 · 计算与推理'][i%3],
 book:'第一单元　分数除法',course:i%3===1?1:2,version:i%3===1?2:3,
 last:i<19?'2026-12-'+(29-Math.floor(i/3))+' '+(16-i%3)+':'+(52-i):'暂无学习记录'
}));
const chapters=['分数除法（一）','分数除法（二）','分数除法（三）','整理与复习'];
const tasks=['用乘倒数法计算分数除法','用每份量解释分数除法的商','根据部分量与分率求整体','用分数单位说明平均分的过程'];
const activityNames=['分数除法单元检测','分数除法的意义','分数除法练习'];
const kinds={AnswerSubmitted:'提交作答',GoalEvaluationCompleted:'完成目标计算',BeliefEvaluationCompleted:'更新掌握状态',ChatMessageRecorded:'保存聊天消息',DetectionRoundStarted:'开始检测轮',DetectionRoundClosed:'结束检测轮',TeachingOpportunityClosed:'结束教学机会',LearningSpaceEntered:'进入学习空间',EvaluationInputPrepared:'准备评价输入'};
const eventTypes=Object.keys(kinds);
const pad=n=>String(n).padStart(2,'0');
function eventAt(n){
 const i=134-n,kind=({135:1,134:5,133:1,132:2,131:0,130:3,129:8,128:6,127:0,126:2,125:1,124:0,123:0,122:2,121:0,120:4,119:3,118:7})[n]??[1,2,0,4,3,6,7][(i+1)%7];
 const type=eventTypes[kind],activity=n===128?1:n>=120?0:n>=111?1:2;
 const day=29-Math.floor(st.space/3);
 const date='2026-12-'+(day-(n>=122?0:n>=120?7:n>=111?8:9));
 const when=pad(16-st.space%3)+':'+pad(55-i-st.space)+':'+pad((n*7)%60);
 return {n,type,activity,date,when,id:uid(2,st.space*1000+n),count:n===123?2:[131,128,124,121].includes(n)?1:0};
}
const chapterData=[
 ['第 2–3 页','把一张纸的 4/5 平均分给 2 个人','每个人分到这张纸的几分之几？','把涂色的 4 格平均分成 2 份，每份有 2 格。','4/5 ÷ 2 = 2/5'],
 ['第 4–6 页','3 张饼，每人分半张','一共能分给几个人？','每张饼可以分成 2 份，3 张饼共有 6 份。','3 ÷ 1/2 = 3 × 2 = 6'],
 ['第 7–8 页','从已知的部分求整体','图书角的科普书有 12 本，占全部图书的 2/5。一共有多少本书？','把全部图书看作单位“1”，其中的 2 份是 12 本。','12 ÷ 2/5 = 30（本）'],
 ['第 9–10 页','观察商和被除数的大小','被除数和除数都大于 0。除数分别大于、等于、小于 1 时，商有什么变化？','对照三组算式，说一说你的发现。','']
];

