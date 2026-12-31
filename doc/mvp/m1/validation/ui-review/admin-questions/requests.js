// 本地评审用申请。题目仅保留确认后的题面，没有学生答案、姓名或上传原图。
const scopeCases={
 '审核与裁决':{
  main:'待审核 · 图文与两问',reject:'驳回 · 需说明原因',multiple:'混合问 · 选择与说明',long:'长题面 · 多项比较',
  newItem:'通过 · 新题待完善',reuse:'同题 · 已在待核验中',verified:'同题 · 已核验',collected:'同题 · 已在错题本内',zoom:'查看题图'
 },
 'F61 学生收录与质量核验':{
  studentQueue:'果汁的体积 · 学生提交',student:'果汁的体积 · 归属审核',studentItem:'果汁的体积 · 题面锁定待完善'
 },
 '处理结果':{
  approved:'已通过 · 查看题库题',rejected:'已驳回 · 学生可见意见',withdrawn:'学生已撤回',expired:'已失效 · 课程已变化',removed:'已失效 · 原题已移出'
 },
 '队列与定位':{
  queue:'归属审核 · 待审核',all:'全部申请 · 五种状态',last:'末页仅剩一项',empty:'尚无申请',done:'全部处理完毕',none:'筛选无结果',
  position:'从题库第 2 页进入',inbox:'跨课程待处理',partial:'部分数量读取失败',gone:'待办打开时已撤回'
 },
 '异常与恢复':{
  loading:'队列读取中',listError:'队列读取失败',readError:'详情读取失败',noCard:'待审题面暂缺',picError:'配图加载失败',dirty:'未保存驳回原因',
  busy:'通过时 · 正在检测',disabledMatch:'通过时 · 仅匹配到停用题',race:'提交时 · 学生撤回',taken:'提交时 · 已被处理',
  change:'提交时 · 课程变化',removedNow:'提交时 · 原题已移出',failed:'提交失败 · 保留意见',timeout:'提交后 · 结果未知',
  unresolved:'上次通过 · 核对原请求',pendingReject:'上次驳回 · 重试原请求'
 }
};
function sampleReviews(studentExample=false){
 const part=(prompt,kind='解答')=>({prompt,inputs:[{kind,options:[]}],draw:false});
 const card=(stem,...prompts)=>({stem,parts:prompts.map(s=>typeof s==='string'?part(s):s),pics:[]});
 const fromBank=id=>{
  const q=seedBank.find(q=>q.id===id);
  return {stem:q.stem,parts:q.parts.map(p=>({prompt:p.prompt,draw:p.draw,inputs:p.inputs.map(({kind,options,label})=>({kind,options,label}))})),
    pics:q.pics.filter(p=>p.role!=='仅核原文').map(p=>({...p}))};
 };
 const rows=[];
 function add(id,title,time,basis,body,match='',space=course){
  rows.push({id,title,time,basis,card:body,status:'待审核',reason:'',match,space,rev:1});
 }
 function history(id,title,time,status,reason,basis,item=''){
  rows.push({id,title,time,status,reason,basis,item,card:null,space:course,rev:2});
 }
 const price=card('商场换季促销，这件上衣打八折出售。请根据图中的信息回答问题。','现价是原价的几分之几？','这件上衣原价多少元？请列式计算。');
 price.pics=fromBank('coat').pics;
 if(studentExample)add('u6','果汁的体积','今天 10:32','已知果汁的体积和质量，要求每升的质量。请核对求单位量是否在本课程范围内。',card('','3/4 升果汁重 0.9 千克，每升重多少千克？'));
 else add('price','根据折扣和现价求上衣原价','今天 10:32','图中给出了现价，题目要求根据折扣求原价。需要确认折扣情境下的求整体问题是否属于本课程。',price);
 add('area','按比例尺求操场的实际面积','今天 10:14','题目同时涉及比例尺和面积换算。请核对本课程是否覆盖这两项内容。',card('在比例尺为 1∶500 的平面图上，长方形操场长 16 厘米，宽 9 厘米。','操场的实际面积是多少平方米？'));
 history('pass','根据剩余分率求彩带原长','今天 10:12','已通过','','将剩余米数和对应分率联系起来，求彩带总长。','locked');
 history('reject','根据半径求圆的周长','今天 10:04','已驳回','这道题主要考查圆的周长。请在学习圆的课程中上传。','题目使用圆的周长公式，未涉及分数除法。');
 history('withdraw','用量杯量水','今天 09:58','已撤回','','题目涉及容量与等分。');
 history('expired','从全程的分率求路程','今天 09:50','已失效','课程已变化，请重新上传。','涉及部分量和总量的关系。');
 add('mix','把分数平均分给两个人','今天 09:45','学生需要选择算式并解释除数的含义。请核对这些要求是否属于分数除法。',fromBank('mixed'),'mixed');
 add('group','已知部分量求操场活动总人数','今天 09:36','已知参加跳绳的人数及其所占分率，求参加活动的总人数。',fromBank('approved'),'approved');
 add('tape','根据剩余分率求彩带原长','今天 09:12','题目没有直接给出剩余部分的分率，需要先推得分率，再求原长。',fromBank('locked'),'locked');
 add('hatched','由鸡孵化期求鸭鹅孵化期','昨天 19:24','题目有两层数量关系，需要结合图中的对话判断是否在课程范围内。',fromBank('hen'),'hen');
 add('rule','用倒数改写除法算式','昨天 18:16','改写分数除法算式，涉及整数的倒数。',fromBank('retired'),'retired');
 add('compare','比较商与被除数的大小并解释判断依据','昨天 17:46','除了计算，题目还要求解释数量大小的变化。请核对这些要求是否属于本单元。',card('一组同学用几道算式研究商与被除数之间的关系。先判断，再解释你的想法。',
  '比较 3/4 ÷ 3 和 3/4 的大小。','比较 3/4 ÷ 1 和 3/4 的大小。','比较 3/4 ÷ 1/2 和 3/4 的大小。',
  '小文说，商一定比被除数小。你同意吗？请用一道算式说明。','被除数是一个正数，除数也是正数。除数取什么值，商比被除数大？','把被除数换成 0，上面的结论还成立吗？说说理由。'));
 add('read','根据已读页数求全书页数','昨天 16:37','已知部分量和对应分率，需要确定单位“1”。',card('一本书已经读了 48 页，正好是全书的 3/8。','这本书共有多少页？'));
 add('rope','把一根绳子等分','昨天 15:15','题目以长度为背景，需确认是否涉及分数除以整数。',card('把一根长 7/8 米的绳子平均分成 3 段。',part('每段长 ___ 米。','填空')));
 add('review','判断商与被除数的大小关系','昨天 14:12','比较除数与 1 的大小，判断商的变化。',fromBank('judge'),'judge');
 history('removed','根据图中分率求总量','12-27 15:03','已失效','原题已移出，请重新上传。','涉及线段图与数量关系。');
 add('other','根据总数和分率求女生人数','今天 09:48','已知总人数及女生占比，求其中一部分。请按分数乘法课程核对。',card('社团有 36 人，其中 5/9 是女生。','女生有多少人？'),'',otherCourse);
 return rows;
}
