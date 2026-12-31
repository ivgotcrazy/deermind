// 今日挑战只认创建时的原题。等待讲评也是已经收到了作答。
function challengeAccepted(a){
 return ['waiting','saved','paused','reviewing','done'].includes(a.challenge?.stage);
}
// 学习室四份样板共用检测操作。题型决定作答控件，入口只决定题单与返回位置。
function checkControls(disabled,last=true,rt=false){
 if(offlineNow)return '<span role="alert">网络断开了，作答已保留在这里。</span>'+control('online','重新连接','action far');
 return control(rt?'rtHelp':'checkHelp','我有疑问','link')+
   control(rt?'rtSkip':'skipCheck','跳过本题','action far')+
   control(rt?'rtFinish':'commitCheck',(last?'提交并结束':'提交作答')+' '+next,'action primary',disabled);
}
function checkDialog(cmd){
 const rt=cmd.startsWith('rt');
 if(offlineNow||(rt?W.retest?.screen!=='answer':!W.assessment))return;
 const last=rt||W.assessment.index===W.assessment.answers.length-1;
 const stop=cmd==='rtStop'||cmd==='interrupt';
 const help=cmd==='rtHelp'||cmd==='checkHelp';
 const title=help?'作答时有疑问？':stop?'要中断这次检测吗？':'跳过这道题吗？';
 const note=help?'检测结束后再一起讲题。现在可以先写下会做的部分，也可以跳过这一整题。跳过后不能补答。':
   stop?'这一题的草稿不会提交。已提交的作答会保留。中断后不能继续这次检测。':
   '本题不会提交，跳过后不能补答，也不会算作答错。'+(last?'这是最后一题，跳过后本次检测会结束。':'');
 const actions=help?control(rt?'rtStop':'interrupt','结束检测','link')+control(rt?'rtSkip':'skipCheck','跳过本题','action'):
   stop?control(rt?'rtConfirmStop':'stopNow','确认中断','link danger'):
   control(rt?'rtConfirmSkip':'skipNow','确认跳过','action');
 showLayer(title,`<p>${note}</p><div class="actions">${actions}${control('dismiss','继续答题','action primary')}</div>`);
 $('layer').querySelector('.actions [data-do=dismiss]').focus();
}
function showPaper(){
 const {plan,answers,index}=W.assessment;
 const k=plan.parts[index],item=sampleFor(plan.id,k),filled=!!answers[index].trim();
 $('app').innerHTML=`<div class="exam check-page">
 <div class="exam-head"><div class="line">${icon('clipboard-check',24)}<h3>学习检测</h3><i class="divider"></i>
 <span>${plan.retest?'复测':'检测'} · ${dimensions[k]}　${index+1} / ${answers.length}</span>${control('interrupt','结束检测','link far',offlineNow)}</div></div>
 <main class="panel exam-body"><section><h3>${names[plan.id]}</h3><p>${illustrated(item.question)}</p></section>
 <article><div class="line"><h3><label for="paperAnswer">我的作答</label></h3><small class="far" id="paperCount">已填写 ${+filled} / 1 项</small></div>
 <div class="answers"><textarea rows="6" id="paperAnswer" placeholder="写下答案或过程">${esc(answers[index])}</textarea>
 ${control('math:paperAnswer',icon('calculator')+'数学符号','link')}</div></article></main>
 <footer class="exam-foot"><div class="line">${checkControls(!filled,index===answers.length-1)}</div></footer></div>`;
 fitBoard();
}

