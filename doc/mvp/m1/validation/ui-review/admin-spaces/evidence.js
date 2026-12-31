// 源记录和判读分别呈现，缺失题版时不换成当前版本。
function evidenceBody(){
 const id=st.proof,p=proofItem(id),prior=id.startsWith('prior'),estimate=id==='estimate';
 const [question,answer,change,criterion]=({
  main:['把 5/6 ÷ 3/4 改写成乘法，算出最简结果，并说明为什么可以这样改写。','5/6 × 4/3 = 10/9。除数取倒数，被除数不变。','观测概率　86.0% → 92.0%','C-17 · v2'],
  why:['把 5/6 ÷ 3/4 改写成乘法，算出最简结果，并说明为什么可以这样改写。','5/6 × 4/3 = 10/9。除数取倒数，被除数不变。','观测概率　84.0% → 76.0%','C-18 · v2'],
  estimate:['','对照图示讲解平均分和乘倒数的联系。','教学后的估计　81.0% → 83.0%','教学记录'],
  unit:['请用分数单位说明 4/5 ÷ 2。','4 个五分之一平均分成两份，每份 2 个，每人分得 2/5 张。','观测概率　87.0% → 92.0%','C-21 · v1'],
  method:['按分数单位计算 4/5 ÷ 2。','4 个五分之一平均分成两份，每份 2 个，得到 2/5。','观测概率　87.0% → 92.0%','C-21 · v1'],
  transfer:['请改写成乘法并计算 0.8 ÷ 2/3。','4/5 × 3/2 = 6/5','观测概率　89.0% → 94.0%','C-20 · v1'],
  correct:['12 本故事书占全部图书的 2/5。请列式计算总数。','12 ÷ 2/5 = 30（本）','观测概率　86.0% → 92.0%','C-16 · v3'],
  insufficient:['12 本故事书占全部图书的 2/5。请列式计算总数。','30 本','','C-16 · v3'],
  picture:['（1）计算 5/6 ÷ 3/4。\n（2）用图或算式说明理由。','第 1 问　10/9','','C-17 · v2'],
  ineligible:['计算 5/6 ÷ 3/4 并写出过程。','5/6 × 4/3 = 10/9','','C-17 · v2']
 })[id]||['请改写成乘法并计算 3/5 ÷ 4/7。','5/3 × 7/4 = 35/12','观测概率　90.0% → 86.0%','C-17 · v1'];
 const img=id==='picture',hint=id==='ineligible';
 const ref=prior?'历史题 · v1':id==='main'||id==='why'?'Q-36 · v2':id==='transfer'?'Q-25 · v1':id==='unit'||id==='method'?'Q-44 · v1':'Q-39 · v2';
 const result=`<div class="spRow"><b>${p.a} · ${p.key}</b>${badge(p.label,tone(p.label))}</div>
 <p>${p.reason}</p><div class="spChange">${change||'本条证据未更新概率。'}</div>`;
 const origin=`<h3>来源事实</h3><div class="spRow"><small>${p.when}　·　${estimate?'结束教学机会':'学生提交作答'}${prior?'':'　·　序号 '+p.n}</small>
 ${!estimate&&!matches('sourceDenied','sourceMissing','noQuestion')?action('toggleSource',st.answer?'查看题面记录':'查看原始作答'):''}</div>`;
 let detail=estimate?'<p class="answer">'+answer+'</p>':`<div class="answer"><b>当次题面</b>　<small>${matches('noQuestion')?'':'题目 '+ref}</small>
 <p>${matches('noQuestion')?'未保留可核对的当次题面。':math(question)}</p>
 ${st.answer?`<b>学生作答</b><p>${math(answer)}</p>
 ${img?notice(matches('pictureFail')?'第 2 问已提交图片，附件暂时无法读取。':'第 2 问已提交图片，当前账号无权查看原图。',matches('pictureFail')?action('imageRetry','重试'):'','warn'):''}
 <small>${hint?'本轮系统提供了关键提示。':'本轮未记录到系统帮助。'}场外帮助未知。</small>`:''}</div>`;
 if(matches('sourceMissing','sourceDenied'))detail=notice(matches('sourceDenied')?'来源查看权限已失效。':'未找到对应来源，无法核对原答。','','warn');
 return subTitle()+`<h2>${p.title}</h2>${result}${origin}${detail}
 ${!estimate&&!matches('sourceDenied','sourceMissing')?fold('use','用题与判据',`<p>课程题库　·　${criterion}</p><p>${p.title} · ${p.a}。${p.a==='理解'?'核对学生是否解释改写理由。':p.a==='迁移'?'核对输入形式变化后能否正确改写。':'核对题目要求的作答过程和结果。'}</p>`)+
  (img?'':fold('quote','评价引用的原文',`<p>${math(answer)}</p>`)):''}`;
}
function drawer(){
 const event=st.drawer==='event',list=st.drawer==='proofs';
 const title=event?'事件详情':list?'评价证据':'证据详情';
 const body=event?detailBody():list?proofsBody():evidenceBody();
 const back=st.parents.length?(list?'返回事件详情':'返回证据列表'):'';
 appRoot.inert=true;$('#review').inert=true;layer.hidden=false;layer.className='drawer';
 layer.innerHTML=`<section role="dialog" aria-modal="true" aria-label="${title}"><div class="modalTitle"><h2>${title}</h2>${button('closeAll',icon('x'),'closeX','aria-label="关闭全部详情"')}</div>
 <div class="modalBody" id="drawerBody">${body}</div><div class="modalFoot">${back?button('back',icon('arrow-left',16)+back,'aux'):''}${button('closeAll','关闭','aux')}</div></section>`;
 $('#layer .modalFoot button').focus({preventScroll:true});
}
