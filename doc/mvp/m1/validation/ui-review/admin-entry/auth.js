// 本地会话示例，无网络请求，不持久化任何输入。
window.auth = (() => {
  const scenes = {
    login:'管理员登录', authWrong:'账号或密码有误', authBusy:'正在登录',
    authCheck:'检查会话', authOffline:'无法确认登录状态', authLost:'登录回执中断',
    authRole:'已有学生会话', authExpired:'登录已过期', authOut:'退出结果未知'
  }
  const panel = document.getElementById('auth')
  const find = selector => panel.querySelector(selector)
  const demo = {id:'review.admin',pass:'demo-only'}
  let timer, state, origin
  const symbol = (path) => `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${path}</svg>`
  const eye = symbol('<path d="M2 12q10-15 20 0-10 15-20 0"/><circle cx="12" cy="12" r="3"/>')
  const slashed = symbol('<path d="M2 2l20 20M6 6l-4 6q7 10 15 6M10 5q7-2 12 7l-2 3"/>')
  const arrow = symbol('<path d="M6 18 18 6M7 6h11v11"/>')
  const action = (id,text,kind='') => `<button type="button" data-auth="${id}" class="${kind}">${text}</button>`

  function signInForm(){
    const busy=state==='authBusy'
    const note=state==='authExpired'?'登录已过期，请重新登录。':state==='authWrong'?'账号或密码有误，请检查后重新输入。':''
    return `<h1 id="authTitle" tabindex="-1">登录管理后台</h1>
      <p class="auth-help">使用已分配的管理员账号。</p>
      <form aria-busy="${busy}" novalidate autocomplete="off">
        <div role="alert" id="credentialError" ${note?'':'hidden'}>${note}</div>
        <div class="auth-field">
          <label for="admin-account">账号</label>
          <input id="admin-account" placeholder="请输入管理员账号" autocomplete="off" spellcheck="false" required aria-describedby="accountHint credentialError">
          <span id="accountHint" role="alert" hidden></span>
        </div>
        <div class="auth-field">
          <label for="admin-password">密码</label>
          <div class="auth-password">
            <input id="admin-password" type="password" autocomplete="off" required placeholder="请输入密码" aria-describedby="passHint credentialError">
            <button type="button" data-auth="eye" aria-label="显示密码">${eye}</button>
          </div>
          <span id="passHint" role="alert" hidden></span>
        </div>
        <button id="admin-login" class="auth-primary" type="submit">${busy?'正在登录…':'登录'}</button>
        <div class="auth-demo">仅供评审，请勿输入真实账号或密码。${action('fill','填入示例','auth-link')}</div>
      </form>`
  }
  function body(){
    if(state==='authRole'){
      return `<h1 id="authTitle" tabindex="-1">当前账号属于学生端</h1>
        <p>小禾已登录学生端。要管理课程，请先退出当前账号，再使用管理员账号登录。</p>
        <div class="auth-actions">${action('signout','退出登录')+action('student','前往学生端','auth-primary')}</div>`
    }
    if(state==='student'){
      return `<h1 id="authTitle" tabindex="-1">学生端入口</h1>
        <p>${origin==='authRole'?'小禾的学生会话仍然有效。':'学生需要在学生端登录。'}本地样板仅演示入口切换。</p>
        ${action('back','返回管理端','auth-primary')}`
    }
    if(state==='authCheck'){
      return '<h1 id="authTitle" tabindex="-1">正在确认登录状态…</h1><p role="status">请稍候，确认后将进入对应页面。</p>'
    }
    const errors={
      authOffline:['暂时无法确认登录状态','请检查网络连接后再试。'],
      authLost:['还没有收到登录结果','重新检查只会查询当前登录状态，不会再次提交密码。'],
      authOut:['暂时无法确认是否已退出','请先核对当前登录状态。核对前不会显示管理内容。']
    }
    if(errors[state]){
      const pending=state!=='authOffline'
      return `<h1 id="authTitle" tabindex="-1">${errors[state][0]}</h1><p role="${pending?'status':'alert'}">${errors[state][1]}</p>${action('retry','重新检查连接','auth-primary')}`
    }
    return signInForm()
  }
  function paint(account='',focus=false){
    clearTimeout(timer)
    const busy=state==='authBusy'||state==='authCheck'
    panel.innerHTML=`<div class="auth-bar">
      <strong>${brand}DeerMind</strong><span>管理后台</span>
      ${!busy&&state!=='authRole'&&state!=='student'?action('student','学生端'+arrow,'auth-link'):''}
    </div><div class="auth-area"><section aria-labelledby="authTitle">${body()}</section></div>`
    if(find('form'))find('#admin-account').value=account
    if(busy)panel.querySelectorAll('button,input').forEach(n=>n.disabled=true)
    if(focus)(state==='authWrong'?find('#admin-password'):find('#authTitle')).focus()
  }
  function stop(){
    clearTimeout(timer)
    panel.hidden=true
    panel.replaceChildren()
  }
  function enter(){
    stop()
    window.authSuccess()
  }
  function start(scene){
    state=scene
    panel.hidden=false
    paint(['authBusy','authWrong'].includes(state)?demo.id:'')
    if(scene==='authCheck')timer=setTimeout(()=>start('login'),1800)
    if(scene==='authBusy')timer=setTimeout(enter,2000)
  }
  function fieldError(input,warning){
    const msg=find(input.id==='admin-account'?'#accountHint':'#passHint')
    msg.textContent=warning
    msg.hidden=!warning
    input.setAttribute('aria-invalid',String(!!warning))
  }
  panel.addEventListener('input',e=>{
    if(!e.target.matches('input'))return
    fieldError(e.target,'')
    find('#credentialError').hidden=true
  })
  panel.addEventListener('submit',e=>{
    e.preventDefault()
    if(state==='authBusy')return
    const name=find('#admin-account'),password=find('#admin-password')
    const id=name.value.trim()
    fieldError(name,id?'':'请输入管理员账号。')
    fieldError(password,password.value?'':'请输入密码。')
    if(!id||!password.value)return (!id?name:password).focus()
    const valid=id===demo.id&&password.value===demo.pass
    password.value=''
    state='authBusy'
    paint(id)
    timer=setTimeout(()=>{
      if(valid)return enter()
      state='authWrong'
      paint(id,true)
    },580)
  })
  panel.addEventListener('click',e=>{
    const id=e.target.closest('[data-auth]')?.dataset.auth
    if(!id)return
    if(id==='eye'){
      const pass=find('#admin-password')
      const show=pass.type==='password'
      pass.type=show?'text':'password'
      const toggle=find('[data-auth=eye]')
      toggle.setAttribute('aria-label',show?'隐藏密码':'显示密码')
      toggle.innerHTML=show?slashed:eye
    }else if(id==='fill'){
      state='login'
      paint(demo.id)
      find('#admin-password').value=demo.pass
      find('#admin-login').focus()
    }else if(id==='student'||id==='back'){
      if(id==='student')origin=state
      state=id==='student'?'student':origin
      paint('',true)
    }else if(id==='signout'||id==='retry'){
      const restore=state==='authLost'
      state='authCheck'
      paint('',true)
      timer=setTimeout(()=>restore?enter():start('login'),600)
    }
  })
  return {start,stop,scenes}
})()

