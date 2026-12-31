// S25–S27，受控样题只演示输入、按问回显及讲评边界。
const itemCases={
 judge:['判断 · 未选与选错','第一句应选错误，第二句应选正确。试试改选和方向键，提交前只显示自己的选择。'],
 select:['选择 · 单选与多选','第一问选 B，第二问选 A 和 C。试试先选 C，再选 A，重复点按可取消多选。'],
 blank:['填空 · 零和分数','第 1 空填 0，第 2 空填 2。第 3 空只填分子 5，提交后返回补答，焦点应在分母。补上 12 再提交。'],
 mixed:['混合 · 判断并说明','这是一问，两项作答。试试选「正确」但写「每人分到整张纸的2/5」，再试选「错误」却写「每人分到整张纸的1/2」。'],
 derivation:['解答 · 一问多句','读完推导，写一段理由。可以在原文中移动光标，用数学键盘插入符号。只有一个作答区。'],
 longText:['解答 · 接近字数上限','样例已填入一份很长的演算记录。查看剩余容量，试试添加、删改和回看全文。']
};
const itemJudgments=['正确','错误'];
const itemDefs={
 judge:{type:'判断题',title:'商和被除数的大小',stem:'判断下面的说法是否正确。',
  parts:[
   {text:keep('6 ÷ '+f(3,4))+' 的商比 6 小。',fields:[{key:'j1',label:'判断',kind:'radio',options:itemJudgments}],note:'6 除以四分之三等于 8，比 6 大。这句话不成立。'},
   {text:keep('6 ÷ '+f(3,2))+' 的商比 6 小。',fields:[{key:'j2',label:'判断',kind:'radio',options:itemJudgments}],note:'6 除以二分之三等于 4，比 6 小。这句话成立。'}]},
 select:{type:'选择题',title:'找出相等的算式',stem:'计算分数除法时，看看哪些算式和原式的结果相同。',
  parts:[
   {text:'哪一项等于 '+keep(f(2,5)+' ÷ '+f(3,4))+'？',fields:[{key:'single',label:'单选',kind:'radio',options:[
     f(2,5)+' × '+f(3,4),f(2,5)+' × '+f(4,3),f(5,2)+' × '+f(4,3),f(5,2)+' × '+f(3,4)]}],
    note:'被除数不变，乘除数的倒数。'+keep(f(2,5)+' × '+f(4,3)+' ＝ '+f(8,15))+'，所以选 B。'},
   {text:'小禾计算 '+keep(f(5,6)+' ÷ '+f(2,3))+'，哪些说法是对的？',fields:[{key:'multi',label:'多选',kind:'multi',options:[
    '把除数换成它的倒数，改成 '+keep(f(5,6)+' × '+f(3,2))+' 来算。',
    '把被除数和除数都换成各自的倒数，再把除法改成乘法。',
    '计算结果是 '+f(5,4)+'，比被除数大。']}],
    note:'只把除数换成它的倒数。'+keep(f(5,6)+' × '+f(3,2)+' ＝ '+f(5,4))+'，所以 A 和 C 都对。'}]},
 blank:{type:'填空题',title:'把除法改写成乘法',stem:'把空缺的数填在算式中。',
  parts:[
   {text:'算出结果。',fields:[{key:'zero',kind:'blank',label:'第 1 空',prefix:'0 ÷ '+f(2,7)+' ＝ '}],note:'0 除以任何非零数都等于 0。'},
   {text:'补全算式，结果写成最简分数。',fields:[
    {key:'factor',kind:'blank',label:'第 2 空',prefix:f(5,6)+' ÷ 2 ＝ '+f(5,6)+' × ',numerator:'1'},
    {key:'result',kind:'fraction',label:'第 3 空',prefix:' ＝ '}],note:'2 的倒数是二分之一。'+keep(f(5,6)+' × '+f(1,2)+' ＝ '+f(5,12))+'。'}]},
 mixed:{type:'解答题',title:'每人分到多少？',stem:'一张纸平均分成 5 格，涂色部分占整张纸的 '+f(4,5)+'。把涂色部分平均分给两个人。',
  parts:[{text:'小禾说：“每人分到整张纸的一半。”小禾说得对吗？请判断并说明理由。',
   fields:[{key:'v',label:'判断',kind:'radio',options:itemJudgments},{key:'why',label:'理由',kind:'text'}],
   note:'分的是涂色的 4 格，每人分到 2 格，占整张纸的 '+f(2,5)+'。小禾的说法不成立。'}]},
 derivation:{type:'解答题',title:'分数除法转化为乘法的推导依据',
  stem:'□ 表示商。请读下面的推导。<div class="it-steps">'+[
   '□ ＝ '+f(2,5)+' ÷ '+f(3,4),
   '□ × '+f(3,4)+' ＝ '+f(2,5),
   '□ × '+f(3,4)+' × '+f(4,3)+' ＝ '+f(2,5)+' × '+f(4,3),
   '□ ＝ '+f(2,5)+' × '+f(4,3)].map(v=>'<div>'+keep(v)+'</div>').join('')+'</div>',
  parts:[{text:'请说明每一步的依据。为什么能从除法写成乘法？为什么可以在等式两边同时乘同一个数？再说说从中得出的结论，以及它对除数有什么要求。',fields:[{key:'chain',label:'推导说明',kind:'text'}],
   note:'根据乘除互逆，商乘除数等于被除数。在等式两边同时乘除数的倒数，等式仍成立，左边只剩下商。除以一个不为零的数，等于乘它的倒数。'}]},
 longText:{type:'解答题',title:'用例子验证你的想法',stem:'如果给同一个正数除以不同的正数，商会怎样变化？',
  parts:[{text:'请举例说明除数与 1 的关系对商有什么影响。可以分行记录你的算式和发现。',fields:[{key:'long',label:'演算记录',kind:'text'}],note:'被除数为正数时，除数大于 1，商小于被除数。除数等于 1，商等于被除数。正的除数小于 1，商大于被除数。'}]}
};
const itemLimit=4096;
function setupItem(c,key){
 if(key!=='longText'||c.turn!==1)return;
 const lines=['我把被除数固定为 6，分别选大于 1、等于 1 和小于 1 的正数作除数。','6 ÷ 1 ＝ 6，商与被除数相等。'];
 for(let n=2;n<100;n++){
  const line=`6 ÷ ${n} ＝ 6/${n}，商比 6 小。6 ÷ (1/${n}) ＝ 6 × ${n} ＝ ${6*n}，商比 6 大。`;
  if(lines.join('\n').length+line.length>itemLimit-45)break;
  lines.push(line);
 }
 lines.push('我发现，除数越大，商越小。');
 c.values.long=lines.join('\n');
}
function itemChoices(c,field,label,read){
 const {key,kind,options}=field,multi=kind==='multi',judge=options===itemJudgments;
 const value=c.values[key];
 return `<div class="it-choice-group">${judge?'':'<span class="it-kind">'+field.label+'</span>'}
 <div class="it-choices ${multi?'it-wide':''}" role="${multi?'group':'radiogroup'}" aria-label="${esc(label)}">
 ${options.map((text,i)=>{
   const active=multi?value?.includes(String(i)):value===String(i);
   return `<label class="it-option"><input type="${multi?'checkbox':'radio'}" data-field="${key}" ${read?'disabled':'name="item-'+key+'"'} value="${i}" ${active?'checked':''}>
    <span>${judge?'':String.fromCharCode(65+i)+'. '}${text}</span></label>`;
 }).join('')}</div></div>`;
}
function itemEcho(c,key){
 if(c.ink?.[key]?.length)return '见我的图上作答';
 return mediaCovered(c,key)?'见照片':'未作答';
}
function itemBlank(c,field,read){
 const {key,prefix,label,numerator}=field;
 const input=(suffix='',note='')=>{
  const k=key+suffix,v=c.values[k]??'';
  const marker=String.fromCodePoint(0x245f+Number(label.match(/\d+/)[0]));
  const placeholder=note?marker+' '+note.slice(1):marker;
  return read?`<b class="it-echo">${esc(String(v).trim()||itemEcho(c,key))}</b>`:
   `<input id="it-${k}" data-field="${k}" type="text" inputmode="numeric" autocomplete="off" maxlength="12" placeholder="${placeholder}" aria-label="${label+note}" value="${esc(String(v))}">`;
 };
 const cells=field.kind==='fraction'?input('Num','的分子')+'<i></i>'+input('Den','的分母'):numerator?numerator+'<i></i>'+input():input();
 return `<span class="it-eq">${prefix}<span class="it-slot">${cells}</span></span>`;
}
function itemCapacity(n){
 return n>=itemLimit?'已到字数上限，可以删改。':'还可输入 '+(itemLimit-n)+' 字';
}
function renderFields(c,part,i,read){
 const many=c.def.parts.length>1;
 const blanks=part.fields.every(v=>['blank','fraction'].includes(v.kind));
 const fields=part.fields.map(field=>{
  const {key,kind}=field;
  const label=(many?'第 '+(i+1)+' 问 · ':'')+field.label;
  if(kind==='radio'||kind==='multi')return itemChoices(c,field,label,read);
  if(kind==='blank'||kind==='fraction')return itemBlank(c,field,read);
  const text=String(c.values[key]??'');
  if(read)return `<div class="it-written"><small>${esc(field.label)}</small><div>${esc(text.trim()?text:itemEcho(c,key))}</div></div>`;
  const hint=field.label==='理由'?'写下你的理由…':'写下答案或过程…';
  return `<div class="it-text">${part.fields.length>1?'<label for="it-'+key+'">'+esc(field.label)+'</label>':''}
   <textarea id="it-${key}" rows="1" data-field="${key}" maxlength="${itemLimit}" aria-label="${esc(label)}" placeholder="${hint}">${esc(text)}</textarea>
   <small class="it-capacity" aria-live="polite" ${text.length<itemLimit-100?'hidden':''}>${itemCapacity(text.length)}</small></div>`;
 }).join('');
 return `<div class="it-inputs">${blanks?'<div class="it-blanks">'+fields+'</div>':fields}</div>`;
}
function itemMathButton(part){
 const field=part.fields.find(f=>!['radio','multi'].includes(f.kind));
 if(!field)return '';
 const key=field.kind==='fraction'?field.key+'Num':field.key;
 return control('itemMath:'+key,icon('calculator',18)+'数学键盘');
}
function itemEdit(el){
 if(el.id==='it-pad-input')return true;
 const key=el.dataset.field;
 if(!key)return false;
 const c=currentRoom().card;
 if(!c||c.stage!=='open'||el.disabled)return true;
 if(el.type==='checkbox')c.values[key]=[...el.closest('.it-choices').querySelectorAll(':checked')].map(input=>input.value);
 else c.values[key]=el.value;
 if(el.tagName==='TEXTAREA'){
  resizeText(el);
  const cap=el.closest('.it-text').querySelector('.it-capacity');
  cap.hidden=el.value.length<itemLimit-100;cap.textContent=itemCapacity(el.value.length);
 }
 syncPractice();return true;
}
// 键盘只改当前输入的副本，取消、按 Esc 或切换评审场景都不会改动原答。
let itemPad;
document.addEventListener('keydown',e=>{
 if(e.key==='Enter'&&!e.isComposing&&e.target.matches('.it-option input')){
  e.preventDefault();e.target.click();
 }
});
document.addEventListener('focusin',e=>{
 const key=e.target?.dataset?.field;
 if(!key||!e.target.matches('.it-inputs input[type=text],.it-inputs textarea'))return;
 e.target.closest('.it-inputs').dataset.last=key;
});
function itemAction(cmd,arg,extra,el){
 if(cmd==='itemMath'){
  const node=el.closest('.part').querySelector('.it-inputs');
  const field=node.querySelector('[data-field="'+(node.dataset.last||arg)+'"]');
  if(!field||field.disabled)return true;
  const symbols=field.tagName==='TEXTAREA'?['7','8','9','÷','×','4','5','6','＋','−','1','2','3','/','＝','0','.','(',')','□']:['7','8','9','4','5','6','1','2','3','0','.'];
  itemPad={field,symbols};
  const label=field.getAttribute('aria-label');
  const keys=symbols.map((value,i)=>control('itemKey:'+i,value,'action')).join('')+control('itemBack','退格','action');
  showLayer('数学键盘',`<label class="it-pad-label" for="it-pad-input">${esc(label)}</label><textarea id="it-pad-input" maxlength="${field.maxLength}" rows="2" inputmode="none">${esc(field.value)}</textarea>
   <div class="it-pad ${field.tagName==='TEXTAREA'?'it-symbols':''}">${keys}</div>
   <div class="actions">${control('dismiss','取消')+control('itemApply','写入作答','action primary')}</div>`,'it-dialog');
  const draft=$('it-pad-input');
  draft.value=field.value;draft.focus();
  draft.setSelectionRange(field.selectionStart,field.selectionEnd);
  return true;
 }
 if(!['itemKey','itemBack','itemApply'].includes(cmd)||!itemPad)return false;
 const {field,symbols}=itemPad,draft=$('it-pad-input');
 if(!draft||!field.isConnected)return true;
 if(cmd==='itemApply'){
  const pos=draft.selectionStart;
  field.value=draft.value;
  closeLayer();itemEdit(field);field.focus({preventScroll:true});
  field.setSelectionRange(pos,pos);field.scrollIntoView({block:'nearest'});itemPad=null;
  return true;
 }
 let start=draft.selectionStart;
 const end=draft.selectionEnd,back=cmd==='itemBack',value=back?'':symbols[+arg];
 if(back&&start===end)start-=Array.from(draft.value.slice(0,start)).at(-1)?.length||0;
 if(draft.value.length-(end-start)+value.length<=draft.maxLength)draft.setRangeText(value,start,end,'end');
 draft.focus({preventScroll:true});
 return true;
}
function itemVerdict(c,part,i){
 const v=c.values;
 const result=(right,text)=>({status:right==null?'待确认':right?'对了':'再想想',text});
 if(c.kind==='judge')return result(v[i?'j2':'j1']===(i?'0':'1'),part.note);
 if(c.kind==='select')return result(i?v.multi.join(',')==='0,2':v.single==='1',part.note);
 if(c.kind==='blank'){
  const right=i?v.factor.trim()==='2'&&v.resultNum.trim()==='5'&&v.resultDen.trim()==='12':v.zero.trim()==='0';
  return result(right,part.note);
 }
 if(c.kind==='mixed'){
  const correct=v.v==='1';
  const why=v.why.replace(/[，。！\s]/g,'');
  if(['每人分到整张纸的2/5','每人分到2/5','4/5÷2=2/5','4/5÷2＝2/5','2/5'].includes(why))
   return result(correct,(correct?'判断和理由都对。':'理由算出了五分之二，判断却选了「正确」。再对照一下小禾说的“一半”。')+part.note);
  if(['每人分到整张纸的1/2','每人分到1/2','1/2'].includes(why))
   return result(false,(correct?'判断选对了。理由里的一半是整张纸的一半，还是涂色部分的一半？':'先分清楚平均分的是哪一部分。')+part.note);
  return result(null,'你选了「'+itemJudgments[+v.v]+'」。把写下的理由和分得的格数对照一下。');
 }
 return result(null,'你的过程已经保留。可以对照参考解法，再看看每一步的依据。');
}
