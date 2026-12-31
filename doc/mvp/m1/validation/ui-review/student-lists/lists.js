// 数量来自当前筛选的全部结果。列表本身维护游标、错误和阅读位置。
function listFooter({shown,total,step=20,more,top,unit='条',state='idle',history=false}){
  const busy=state==='busy',error=state==='error';
  if(total<=step&&!busy&&!error)return '';
  const end=shown>=total;
  const label=history?'查看更早的消息':'加载更多';
  const status=error?(history?'暂时没能读到更早的消息':'暂时没能加载更多'):end?(history?'已到最早的消息':'已全部显示'):'';
  const count=history?'':(end?' · 共 '+total:'已显示 '+shown+' / '+total)+' '+unit;
  return `<div class="dm-pager" data-status="${state}">
    <span role="status">${status}${error&&count?' · ':''}${count}</span>
    ${end?'':`<button type="button" class="dm-next" data-do="${more}" ${busy?'disabled':''}>${busy?'加载中…':error?'重试':label}</button>`}
    ${top?`<button type="button" class="dm-top" data-do="${top}">${history?'回到最新':'回到顶部'}</button>`:''}
  </div>`;
}
