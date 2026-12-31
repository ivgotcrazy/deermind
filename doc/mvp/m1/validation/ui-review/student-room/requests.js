// 教师回复和命题均用可复现的本地样例。学生改写预填内容后，按实际发送的话处理。
function contextualReplies(a){
  if(locked()||a.ref||a.offer)return [];
  const last=a.turns.at(-1);
  if(last.suggest||last.plan||last.type==='ask')return [];
  if(last.replies)return last.replies;
  if(last.item)return [];
  if(last.review)return ['我还有疑问'];
  if(a.key==='free')return ['我想学分数除法','想问一道题'];
  if(a.key==='child')return ['明白了，返回','还有疑问'];
  if(last.type==='explain')return ['换一种方法','我想试一试','还有疑问'];
  if(a.key==='proof')return ['为什么要同时乘？','我明白了'];
  if(last.type==='notice')return ['继续刚才的例题','我想试一试'];
  return ['我明白了','还有疑问'];
}
function handleConversation(a,text,reply){
  if(/学到哪|学习进度|下一步学|学了什么/.test(text)){
    const steps=a.key==='teach'?phases:a.key==='proof'?['写出等式','两边同时乘','归纳法则']:null;
    if(steps)reply(`我们正在学「${steps[a.phase]}」。${steps[a.phase+1]?'接下来一起'+steps[a.phase+1]+'。':'这是这次学习的最后一步。'}`);
    else reply(a.key==='free'?'你可以从能力项里挑一项想学的内容。':`我们在看「${a.title}」。`);
  }else if(/今天先|稍后再|先休息|暂停|先学到这|下次再/.test(text)){
    reply('好，先休息一下。下次回来，我们接着这里学。',null,['接着学']);
    a.resting=true;
  }else if(/结束这次|结束学习|不用再讲|不学了/.test(text)&&!/不.*结束/.test(text)){
    reply('好的，今天就学到这里。以后还可以回来看这次的内容。');
    a.closed=true;
  }else if(a.resting&&/继续|接着/.test(text)){
    a.resting=false;
    reply(a.card?.stage==='open'?'我们接着做刚才那道题。':`我们接着学「${a.title}」。`);
  }else if(/我想看看解法/.test(text)&&a.card?.stage==='done'){
    reply(solutionText(a.card),null,['我还有疑问']);
  }else if(a.turns.at(-2)?.review&&/还有疑问/.test(text)){
    reply('哪一步让你有点困惑？可以对照刚才的作答说说你的想法。',null,[]);
  }else if(a.key==='child'&&/还有疑问/.test(text)){
    reply('把 1 平均分成 4 份，每份是四分之一。4 个四分之一正好合成 1。');
  }else if(/继续刚才的例题/.test(text)){
    reply('回到这张纸上。涂色的 4 格分给两个人，每人能分几格？',bookRef(2,spots[2][1]),[]);
  }else return false;
  return true;
}
function replyToCard(a,t,reply,space){
  const {id,type,k}=t.ref;
  const text=t.text;
  const wrong=type===2;
  if(/测一测|检测|复测|只测/.test(text)&&!/不测|不要测|不想测/.test(text)){
    if(wrong){reply('这道原题可以重做。想检测的话，请从能力项里选你想测的内容。');return}
    const requested=dimensions.findIndex(label=>text.includes(label));
    const target=/请帮我选|老师选/.test(text)?undefined:requested>=0?requested:k;
    const rows=aspectRows(id,space.home);
    let selected=rows.filter(r=>r.k===target);
    if(target===3||/复测/.test(text)){
      selected=rows.filter(r=>r.due&&(target==null||target===3||r.k===target));
    }else if(target==null){
      selected=rows.filter(r=>r.state!==0);
      if(!selected.length||text.includes('全面'))selected=rows;
    }
    if(!selected.length){
      reply(target===3||text.includes('复测')?'这项能力还没到复测时间。':'这项能力没有单独评价这个方面。点开能力卡片，看看能测哪些方面。');
      return;
    }
    const plan={id,parts:selected.map(r=>r.k),retest:text.includes('复测')||target===3};
    plan.missing=space.caseName==='noTest'&&id===8&&plan.parts.includes(2)&&!a.turns.some(t=>t.plan?.id===id&&t.plan.parts.includes(2));
    a.turns.push({...teacherNote('看看这次想测的内容，准备好再开始。'),plan});
    return;
  }
  if(/练一练|试一试|练习|重做|出一道|同类题/.test(text)){
    if(a.key==='challenge'){reply('今天只挑战这一道题。想再练，可以从首页或学习记录回到平时的学习。');return}
    if(a.card?.stage==='open'){
      reply('刚才那道练习还没提交，作答也还在。可以先回到那道题。',null,[]);
      return;
    }
    const redo=wrong&&text.includes('重做');
    if(redo&&id===0){
      addCard(a,'height');
      a.card.answers=['',''];
      a.card.original=id;
      return;
    }
    const item=wrong?mistakeExamples[id]||roomErrors()[id].similar:sampleFor(id,k);
    const originalAnswers=['','依次是 2、4、8。把 1/2 分别看成 2 个 1/4、4 个 1/8 和 8 个 1/16。','2 ÷ 2/5 ＝ 5（升），一天大约喝 5 升水。'];
    addCard(a,'material');
    a.card.content={
      title:redo?'重做原题':wrong?'同类练习':t.ref.name,
      question:redo?'请根据原题写出你的答案。':item.question,
      answer:redo?originalAnswers[id]||roomErrors()[id].answer:item.answer
    };
    if(redo)a.card.original=id;
    return;
  }
  if(wrong){
    reply(roomErrors()[id].hint,t.ref,['我想练一道同类题','我想重做原题']);
    return;
  }
  reply(illustrated(sampleFor(id,k).teach),t.ref,['我想练一练','明白了']);
}
function confirmation(a,t,index){
  const p=t.plan;
  const title=p.retest?'复测':'检测';
  const items=p.parts.map(k=>`<div class="check-row"><b>${dimensions[k]}</b><span>${illustrated(sampleFor(p.id,k).goal)}</span></div>`).join('');
  const ready=t===a.turns.at(-1)&&!a.closed&&!a.pending;
  if(p.missing&&ready&&!p.result){
    return `<div class="test-plan"><b>${names[p.id]}</b>${items}
      <p>暂时没找到合适的迁移题。你可以重试，也可以点卡片上的「练一练」，先做一道不计评价的题。</p>
      <div class="actions">${control('cancelCheck:'+index,'先不测')}${control('retryCheck:'+index,'重试原范围','action primary',offlineNow)}</div></div>`;
  }
  const controls=ready&&!p.result?`<div class="actions">
     ${control('cancelCheck:'+index,'先不测')}
     ${control('beginCheck:'+index,'开始'+title,'action primary',offlineNow)}
   </div>`:`<p>${p.result||'这份题单已收起。'}</p>`;
  const review=p.answers?.some(Boolean)?control('reviewCheck:'+index,'查看作答和参考解法','link'):'';
  return `<div class="test-plan"><b>${names[p.id]}</b><small>${title} · ${p.parts.length} 道题 · 结果计入能力评价</small>${items}${controls}${review}</div>`;
}
function reviewCheck(index){
  const {id,parts,answers}=currentRoom().turns[index].plan;
  const rows=parts.slice(0,answers.length).map((k,i)=>{
    const item=sampleFor(id,k);
    return `<section class="review-answer"><h4>${dimensions[k]}</h4>
      <p>${illustrated(item.question)}</p><b>我的回答</b><p>${esc(answers[i]||'已跳过')}</p>
      <b>参考解法</b><p>${illustrated(item.answer)}</p></section>`;
  });
  showLayer(names[id],rows.join(''));
}
function materialPractice(item){
  const original=item.original!=null?crop(wrongRef(item.original)):'';
  return original+illustrated(item.content.question);
}
function beginCheck(index){
  const a=currentRoom(),t=a.turns[index];
  if(locked()||offlineNow||t!==a.turns.at(-1)||t.plan.result||t.plan.missing)return;
  saveLocation();
  manualKeys=false;
  W.assessment={plan:t.plan,answers:t.plan.parts.map(()=>''),index:0};
  renderApp();
}
function finishCheck(message){
  const {plan,answers,index}=W.assessment;
  plan.result=message;
  plan.answers=answers.slice(0,index);
  W.assessment=null;
  manualKeys=false;closeLayer();renderApp();updateFeed(true);
}
function advanceCheck(skip){
  const check=W.assessment;
  if(offlineNow||!check||(!skip&&!check.answers[check.index].trim()))return;
  closeLayer();
  if(skip)check.answers[check.index]='';
  check.index++;
  if(check.index<check.answers.length){showPaper();return}
  const count=check.answers.filter(v=>v.trim()).length;
  if(count&&check.plan.retest){
    // 本地演示复测完成后的提醒刷新，不推算新概率。
    const {id,parts}=check.plan;
    s.due=s.due.filter(d=>d.id!==id||!check.answers[parts.indexOf(d.k)]?.trim());
  }
  finishCheck(count?`已提交 ${count} 道题。可以回看作答和参考解法。`:'已跳过全部题目，未产生新的评价。');
}
